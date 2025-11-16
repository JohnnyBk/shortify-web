# downloader.py
import subprocess, os
from utils import run_cmd, ensure_dir

def download_video(url, out_dir):
    ensure_dir(out_dir)

    # Get ID
    vid_id = os.popen(f"yt-dlp --get-id {url}").read().strip()
    out_file = os.path.join(out_dir, f"{vid_id}.mp4")

    # Skip download if exists
    if os.path.exists(out_file):
        print(f"✔ Video already exists: {out_file}")
        return out_file, {"id": vid_id, "source": url}

    print("⬇ Downloading video...")

    cmd = [
        "yt-dlp",
        "-f", "bv*+ba/best",
        "--merge-output-format", "mp4",
        "-o", os.path.join(out_dir, "%(id)s.%(ext)s"),
        url
    ]
    run_cmd(cmd)

    return out_file, {"id": vid_id, "source": url}
