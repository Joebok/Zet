"""Locate the local tools required for an animation video export."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


class AnimationVideoRuntime:
    def __init__(self, project_root: Path | None = None):
        self.project_root = Path(project_root or Path(__file__).resolve().parents[2])

    def locate(self):
        node = shutil.which("node.exe" if os.name == "nt" else "node")
        ffmpeg = shutil.which("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
        ffprobe = shutil.which("ffprobe.exe" if os.name == "nt" else "ffprobe")
        package = self.project_root / "node_modules" / "playwright" / "package.json"
        if not node: raise FileNotFoundError("Node.js is required for animation video export.")
        if not ffmpeg or not ffprobe: raise FileNotFoundError("FFmpeg and FFprobe must be available on the Zet machine.")
        if not package.is_file(): raise FileNotFoundError("The Zet release is missing its Playwright browser tools.")
        return {"node": node, "ffmpeg": ffmpeg, "ffprobe": ffprobe,
                "worker": self.project_root / "Scripts" / "render-story-animation-video.mjs",
                "project_root": self.project_root}

    def check(self):
        tools = self.locate()
        browser = subprocess.run([tools["node"], "-e",
            "const {chromium}=require('playwright');process.stdout.write(chromium.executablePath())"],
            cwd=tools["project_root"], capture_output=True, text=True, timeout=15, check=True).stdout
        if not Path(browser).is_file(): raise FileNotFoundError("The Chromium browser matching Zet's Playwright package is missing.")
        encoders = subprocess.run([tools["ffmpeg"], "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=15, check=True).stdout
        if "libx264" not in encoders or " aac " not in encoders: raise FileNotFoundError("FFmpeg must provide H.264 and AAC encoders.")
        return {**tools, "chromium": browser}
