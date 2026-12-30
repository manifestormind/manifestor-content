#!/bin/bash
# ffmpeg + ffprobe for every robot (12/30/2026: the apt mirror hung for 14 minutes and stopped the guard). Never longer than about 4 minutes, never stops the job.
command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null && { echo "ffmpeg is here"; exit 0; }
timeout 100 pip install -q static-ffmpeg 2>/dev/null && timeout 60 python3 - <<'P'
import subprocess
from static_ffmpeg import run
for n, p in zip(("ffmpeg", "ffprobe"), run.get_or_fetch_platform_executables_else_raise()): subprocess.run(["sudo", "ln", "-sf", p, "/usr/local/bin/" + n], check=True)
P
command -v ffprobe >/dev/null || timeout 90 bash -c 'sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg >/dev/null'
ffprobe -version 2>/dev/null | head -1 || echo "NO FFMPEG: work without video tools goes on"
exit 0
