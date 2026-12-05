import { chromium } from "playwright";
import { setPriority, constants } from "node:os";
import { spawn } from "node:child_process";
import { pathToFileURL } from "node:url";

const [inputPath, outputPath, ffmpeg, ffprobe] = process.argv.slice(2);
if (!inputPath || !outputPath || !ffmpeg || !ffprobe) throw new Error("Expected input, output, FFmpeg and FFprobe paths.");
const input = JSON.parse(await (await import("node:fs/promises")).readFile(inputPath, "utf8"));
let browser, encoder, encoded;
process.once("SIGTERM", () => { encoder?.kill(); void browser?.close(); });
try {
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  await page.goto(`${pathToFileURL(input.htmlPath).href}?video-export=1`);
  await page.waitForFunction(() => window.__zetVideoReady === true, null, { timeout: 120000 });
  const durationMs = await page.evaluate(() => window.__zetVideoDurationMs());
  const total = Math.ceil(durationMs * 30 / 1000);
  const session = await page.context().newCDPSession(page);
  const bounds = await page.locator("canvas").boundingBox();
  if (!bounds || bounds.width !== 1920 || bounds.height !== 1080) throw new Error("Unexpected export canvas dimensions.");
  const captureStarted = performance.now();
  const args = ["-hide_banner", "-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", "30", "-i", "pipe:0"];
  if (input.audioPath) args.push("-i", input.audioPath);
  args.push("-t", String(total / 30), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-metadata", `comment=zet-export-${input.attemptId}`);
  if (input.audioPath) args.push("-af", `volume=${input.volume},apad`, "-c:a", "aac", "-ar", "48000", "-shortest");
  args.push(outputPath);
  encoder = spawn(ffmpeg, args, { stdio: ["pipe", "ignore", "pipe"], windowsHide: true });
  try { setPriority(encoder.pid, constants.priority.PRIORITY_BELOW_NORMAL); } catch {}
  let diagnostic = "";
  encoder.stderr.on("data", chunk => { diagnostic = (diagnostic + chunk.toString()).slice(-8000); });
  encoder.stdin.on("error", () => {});
  encoded = new Promise((resolve, reject) => {
    encoder.once("error", reject);
    encoder.once("close", code => code === 0 ? resolve() : reject(new Error(diagnostic || `Encoder exited ${code}`)));
  });
  encoded.catch(() => {});
  for (let i = 0; i < total; i++) {
    await page.evaluate(ms => window.__zetRenderFrame(ms), i * 1000 / 30);
    const { data } = await session.send("Page.captureScreenshot", {
      format: "png", optimizeForSpeed: true,
      clip: { ...bounds, scale: 1 }, captureBeyondViewport: false,
    });
    const png = Buffer.from(data, "base64");
    if (png.readUInt32BE(16) !== 1920 || png.readUInt32BE(20) !== 1080) throw new Error("Unexpected captured frame dimensions.");
    // Await each write callback so only one PNG can be queued at a time.
    await new Promise((resolve, reject) => encoder.stdin.write(png, error => error ? reject(error) : resolve()));
    if (i % 30 === 0) process.stdout.write(JSON.stringify({ frame: i + 1, total, phase: "capture" }) + "\n");
  }
  const captureSeconds = (performance.now() - captureStarted) / 1000;
  const drainStarted = performance.now();
  encoder.stdin.end();
  await browser.close(); browser = undefined;
  process.stdout.write(JSON.stringify({ frame: total, total, phase: "encoding", capture_seconds: captureSeconds }) + "\n");
  await encoded;
  const probe = await run(ffprobe, ["-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate", "-of", "json", outputPath]);
  const streams = JSON.parse(probe).streams || [];
  const video = streams.find(stream => stream.codec_name === "h264" && stream.width === 1920 && stream.height === 1080 && stream.r_frame_rate === "30/1");
  if (!video) throw new Error("Encoded video does not match the 1920 by 1080, 30 fps preset.");
  if (input.audioPath && !streams.some(stream => stream.codec_name === "aac")) throw new Error("Encoded MP4 is missing its AAC soundtrack.");
  process.stdout.write(JSON.stringify({ done: true, frames: total, seconds: total / 30, capture_seconds: captureSeconds, drain_seconds: (performance.now() - drainStarted) / 1000 }) + "\n");
} catch (error) {
  process.stderr.write(`${error.stack || error}\n`); process.exitCode = 1;
} finally {
  if (browser) await browser.close().catch(() => {});
  if (encoder && encoder.exitCode === null) encoder.kill();
  if (encoded) await encoded.catch(() => {});
}

function run(command, args) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, { stdio: ["ignore", "pipe", "pipe"], windowsHide: true });
    let stderr = "", stdout = "";
    child.stdout.on("data", chunk => { stdout += chunk.toString(); }); child.stderr.on("data", chunk => { stderr += chunk.toString(); });
    child.on("error", reject); child.on("close", code => code === 0 ? resolve(stdout) : reject(new Error(stderr || `${command} exited ${code}`)));
  });
}
