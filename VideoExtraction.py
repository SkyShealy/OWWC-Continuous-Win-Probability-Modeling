# -*- coding: utf-8 -*-
"""
Created on Thu Oct  8 18:26:45 2026

@author: sheal
"""

import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

os.chdir(Path(__file__).parent)

# ---------- settings ----------
RUN = [1,2,3,4,5,6]               # which videos to process this run (1 to 6)
HEARTBEAT_MIN = 15      # print a "still running" update every N minutes
SAMPLE_SEC = 5          # one frame every 5 seconds
CROP = "crop=iw:250:0:0"

URLS = [
    "https://www.youtube.com/watch?v=mV3D7vRq9Zo",
    "https://www.youtube.com/watch?v=E-3NDmyUDWw",
    "https://www.youtube.com/watch?v=jvWHAbdZ7kU",
    "https://www.youtube.com/watch?v=S3jhKosqHGw",
    "https://www.youtube.com/watch?v=oBcta85_RMA",
    "https://www.youtube.com/watch?v=YKS066sN_-o",
]
VIDEO_EXTS = {".mp4", ".webm", ".mkv"}

SCRIPT_START = time.time()
Path("logs").mkdir(exist_ok=True)


def fmt(seconds):
    return str(timedelta(seconds=int(seconds)))


def stamp():
    return datetime.now().strftime("%H:%M")


def tail(path, n=1500):
    try:
        return Path(path).read_text(errors="ignore")[-n:]
    except OSError:
        return ""


def run(cmd, label, log_path, progress=None):
    """Run a command, log its output to a file, and print a heartbeat."""
    step_start = time.time()
    last_beat = step_start
    print(f"[{stamp()}] START: {label}", flush=True)
    with open(log_path, "w", encoding="utf-8", errors="ignore") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
        try:
            while True:
                try:
                    proc.wait(timeout=30)
                    break
                except subprocess.TimeoutExpired:
                    if time.time() - last_beat >= HEARTBEAT_MIN * 60:
                        extra = f" | {progress()}" if progress else ""
                        print(f"[{stamp()}] still running: {label} | "
                              f"step {fmt(time.time() - step_start)} | "
                              f"total {fmt(time.time() - SCRIPT_START)}{extra}",
                              flush=True)
                        last_beat = time.time()
        except KeyboardInterrupt:
            proc.terminate()
            print("Stopped by you. Child process terminated.", flush=True)
            raise
    if proc.returncode != 0:
        print(tail(log_path), flush=True)
        raise RuntimeError(f"{label} failed (code {proc.returncode}). See {log_path}")
    print(f"[{stamp()}] DONE: {label} in {fmt(time.time() - step_start)}", flush=True)


def finished_video(name):
    for p in Path(".").glob(f"{name}.*"):
        if p.suffix.lower() in VIDEO_EXTS:
            return p
    return None


def get_duration(path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(path)],
            capture_output=True, text=True, check=True).stdout
        return float(out.strip())
    except Exception:
        return None


for i in RUN:
    url = URLS[i - 1]
    name = f"video{i:02d}"
    frames_dir = Path("frames") / name
    frames_dir.mkdir(parents=True, exist_ok=True)
    marker = frames_dir / "DONE.txt"

    if marker.exists():
        print(f"{name} already done ({marker.read_text().strip()}). Skipping.")
        continue

    print(f"\n===== {name} =====", flush=True)

    # 1. download (yt-dlp resumes automatically if interrupted)
    video = finished_video(name)
    if video is None:
        def dl_progress():
            size = sum(p.stat().st_size for p in Path(".").glob(f"{name}.*")
                       if p.is_file())
            return f"{size / 1e9:.2f} GB downloaded so far"

        run([sys.executable, "-m", "yt_dlp",
             "-f", "bestvideo[height<=1080]", "-N", "4", "--no-progress",
             "-o", f"{name}.%(ext)s", url],
            f"download {name}", f"logs/{name}_download.log", dl_progress)
        video = finished_video(name)
        if video is None:
            raise RuntimeError(f"Download finished but no video file found for {name}")
    else:
        print(f"Found {video}, skipping download.", flush=True)

    # 2. extract cropped frames every SAMPLE_SEC seconds
    duration = get_duration(video)
    expected = round(duration / SAMPLE_SEC) if duration else None

    def ex_progress():
        n = len(list(frames_dir.glob("*.jpg")))
        if expected:
            return f"{n:,} / ~{expected:,} frames ({n / expected:.0%})"
        return f"{n:,} frames so far"

    run(["ffmpeg", "-y", "-nostats", "-loglevel", "warning",
         "-i", str(video),
         "-vf", f"fps=1/{SAMPLE_SEC},{CROP}",
         "-q:v", "2", "-start_number", "0",
         str(frames_dir / "f_%05d.jpg")],
        f"extract frames {name}", f"logs/{name}_extract.log", ex_progress)

    # 3. verify, then mark as done
    n = len(list(frames_dir.glob("*.jpg")))
    if expected and abs(n - expected) / expected > 0.02:
        print(f"WARNING: {name} has {n} frames, expected about {expected}.", flush=True)
    dur_txt = fmt(duration) if duration else "unknown"
    marker.write_text(f"{n} frames, video length {dur_txt}")
    print(f"{name}: {n} frames (video length {dur_txt})", flush=True)

    # video.unlink()  # uncomment only after checking the frames
    # Manually deleting the videos when done is also valid at this point

print(f"\nAll done. Total time {fmt(time.time() - SCRIPT_START)}", flush=True)