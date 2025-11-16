# crop_simple.py - SIMPLE FALLBACK
import os
import subprocess
from utils import ensure_dir

def run(cmd):
    print("RUN:", cmd)
    subprocess.run(cmd, shell=True, check=True)

def render_shorts_simple(video_path, segments, out_dir):
    """
    Create 9:16 vertical shorts WITHOUT face tracking (fast & reliable)
    """
    ensure_dir(out_dir)

    print("🎬 Generating 9:16 vertical shorts (simple center crop)...")

    outputs = []
    for i, seg in enumerate(segments):
        start = seg["start"]
        duration = seg["duration"]
        out_file = os.path.join(out_dir, f"short_{i+1:03d}.mp4")

        cmd = (
            f'ffmpeg -y -ss {start} -t {duration} -i "{video_path}" '
            f'-vf "scale=1080:1920:force_original_aspect_ratio=decrease:flags=lanczos,'
            f'pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black" '
            f'-preset fast -c:v libx264 -c:a aac -b:a 128k '
            f'"{out_file}"'
        )

        run(cmd)
        outputs.append({
            'path': out_file,
            'start': start,
            'duration': duration,
            'has_face_tracking': False
        })
        print(f"✅ Created short {i+1}: {out_file}")

    print(f"\n✅ All {len(segments)} shorts created successfully!")
    return outputs