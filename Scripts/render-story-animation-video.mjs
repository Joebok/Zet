import { chromium } from "playwright";
import { mkdir, rm } from "node:fs/promises";
import { spawn } from "node:child_process";
import path from "node:path";
import { pathToFileURL } from "node:url";

const [inputPath, outputPath, ffmpeg, ffprobe] = process.argv.slice(2);
if (!inputPath || !outputPath || !ffmpeg || !ffprobe) throw new Error("Expected input, output, FFmpeg and FFprobe paths.");
const input = JSON.parse(await (await import("node:fs/promises")).readFile(inputPath, "utf8"));
const frames = `${outputPath}.frames`;
await mkdir(frames, { recursive: true });
let browser;
try {
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  await page.goto(`${pathToFileURL(input.htmlPath).href}?video-export=1`);
  await page.waitForFunction(() => window.__zetVideoReady === true, null, { timeout: 120000 });
  const durationMs = await page.evaluate(() => window.__zetVideoDurationMs());
  const total = Math.ceil(durationMs * 30 / 1000);
  for (let i = 0; i < total; i++) {
    await page.evaluate(ms => window.__zetRenderFrame(ms), i * 1000 / 30);
    await page.locator("canvas").screenshot({ path: path.join(frames, `frame-${String(i).padStart(8, "0")}.png`) });
    if (i % 30 === 0) process.stdout.write(JSON.stringify({ frame: i + 1, total }) + "\n");
  }
  await browser.close(); browser = undefined;
  const args = ["-hide_banner", "-loglevel", "error", "-y", "-framerate", "30", "-i", path.join(frames, "frame-%08d.png")];
  if (input.audioPath) args.push("-i", input.audioPath);
  args.push("-t", String(total / 30), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-metadata", `comment=zet-export-${input.attemptId}`);
  if (input.audioPath) args.push("-af", `volume=${input.volume},apad`, "-c:a", "aac", "-ar", "48000", "-shortest");
  args.push(outputPath);
  await run(ffmpeg, args);
  const probe = await run(ffprobe, ["-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate", "-of", "json", outputPath]);
  const streams = JSON.parse(probe).streams || [];
  const video = streams.find(stream => stream.codec_name === "h264" && stream.width === 1920 && stream.height === 1080 && stream.r_frame_rate === "30/1");
  if (!video) throw new Error("Encoded video does not match the 1920 by 1080, 30 fps preset.");
  if (input.audioPath && !streams.some(stream => stream.codec_name === "aac")) throw new Error("Encoded MP4 is missing its AAC soundtrack.");
  process.stdout.write(JSON.stringify({ done: true, frames: total, seconds: total / 30 }) + "\n");
} catch (error) {
  process.stderr.write(`${error.stack || error}\n`); process.exitCode = 1;
} finally {
  if (browser) await browser.close().catch(() => {});
  await rm(frames, { recursive: true, force: true }).catch(() => {});
}

function run(command, args) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, { stdio: ["ignore", "pipe", "pipe"], windowsHide: true });
    let stderr = "", stdout = "";
    child.stdout.on("data", chunk => { stdout += chunk.toString(); }); child.stderr.on("data", chunk => { stderr += chunk.toString(); });
    child.on("error", reject); child.on("close", code => code === 0 ? resolve(stdout) : reject(new Error(stderr || `${command} exited ${code}`)));
  });
}
