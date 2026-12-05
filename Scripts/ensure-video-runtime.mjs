import { existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import path from "node:path";

const require = createRequire(import.meta.url);
function run(command, args, options = {}) {
  const result = spawnSync(command, args, { stdio: "inherit", windowsHide: true, ...options });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status ?? 1);
}

try { require.resolve("playwright"); }
catch {
  const env = Object.fromEntries(Object.entries(process.env).filter(([key]) => !/^npm_config_allow[-_]scripts$/i.test(key)));
  run(process.platform === "win32" ? "cmd.exe" : "npm", process.platform === "win32" ? ["/d", "/s", "/c", "npm.cmd ci"] : ["ci"], { env });
}
const { chromium } = require("playwright");
if (!existsSync(chromium.executablePath())) {
  run(process.execPath, [path.join(path.dirname(require.resolve("playwright")), "cli.js"), "install", "chromium"]);
}
for (const name of ["ffmpeg", "ffprobe"]) {
  const executable = process.platform === "win32" ? `${name}.exe` : name;
  if (!process.env.PATH.split(path.delimiter).some(folder => existsSync(path.join(folder, executable)))) {
    console.warn(`${name} is not on PATH; video export will report that this host tool is unavailable.`);
  }
}
console.log("Animation video runtime is ready in the staged release.");
