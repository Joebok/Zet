"""Cleanup for the retained Zet file worker's HTTP image capture."""
from __future__ import annotations

import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import stat


def cleanup_captured_temp_images(server_url: str, captured_images: list[tuple[dict, Path]]) -> None:
    """Use only a managed root supplied by AI_Proxy, after successful capture."""
    directory = os.environ.get("AI_PROXY_COMFYUI_TEMP_DIR")
    if not directory or server_url.rstrip("/") != os.environ.get("AI_PROXY_COMFYUI_UPSTREAM", "").rstrip("/"):
        return
    try:
        root = Path(directory).resolve(strict=True)
    except OSError:
        return
    for artifact, captured in captured_images:
        if artifact.get("type") != "temp":
            continue
        filename, subfolder = artifact.get("filename", ""), artifact.get("subfolder", "")
        if not isinstance(filename, str) or not isinstance(subfolder, str):
            continue
        name, windows_name = PurePosixPath(filename), PureWindowsPath(filename)
        folder, windows_folder = PurePosixPath(subfolder), PureWindowsPath(subfolder)
        if (not filename or filename in {".", ".."} or len(name.parts) != 1 or
                len(windows_name.parts) != 1 or name.is_absolute() or windows_name.drive or
                windows_name.root or folder.is_absolute() or windows_folder.drive or
                windows_folder.root or ".." in folder.parts or ".." in windows_folder.parts or
                "\\" in subfolder or ":" in filename or ":" in subfolder):
            continue
        try:
            target = root / folder / filename
            current = target
            linked = False
            while current != root:
                metadata = current.lstat()
                if stat.S_ISLNK(metadata.st_mode) or getattr(metadata, "st_file_attributes", 0) & 0x400:
                    linked = True
                    break
                current = current.parent
            resolved = target.resolve(strict=True)
            resolved.relative_to(root)
            if linked or not resolved.is_file() or resolved == captured.resolve():
                continue
            if captured.stat().st_size and resolved.read_bytes() == captured.read_bytes():
                with captured.open("r+b") as saved:
                    saved.flush()
                    os.fsync(saved.fileno())
                resolved.unlink()
        except (OSError, ValueError):
            # Cleanup must not turn a saved result into a failed render.
            continue
