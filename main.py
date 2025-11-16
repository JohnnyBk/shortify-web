# main.py - UPDATED
import argparse, os, pathlib, json
from app.downloader import download_video
from transcribe import transcribe_audio, detect_language
from segment import detect_scenes_and_candidates, find_silence_periods
from app.crop import render_shorts_with_face_tracking
from utils import ensure_dir, run_cmd

def process(url, out_dir, top_n=8, short_duration=90):
    ensure_dir(out_dir)

    print(f"📥 Downloading {url}...")
    video_path, meta = download_video(url, out_dir)
    print(f"✅ Downloaded → {video_path}")

    # Extract audio for analysis
    audio_path = os.path.join(out_dir, pathlib.Path(video_path).stem + ".wav")
    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-vn", "-acodec", "pcm_s16le",
        "-ar", "16000", "-ac", "1",
        audio_path
    ]
    run_cmd(cmd)

    # Detect language and transcribe
    language = detect_language(audio_path)
    print(f"🗣️  Detected language: {language}")
    
    words = transcribe_audio(audio_path, out_dir, language)
    
    # Detect silence periods for better cuts
    silence_periods = find_silence_periods(audio_path)
    
    # Find best segments (max 90 seconds, no mid-sentence cuts)
    candidates = detect_scenes_and_candidates(
        video_path, words, silence_periods, short_duration, out_dir
    )
    
    # Take top N candidates
    candidates = sorted(candidates, key=lambda c: c["score"], reverse=True)[:top_n]
    
    print(f"🎯 Found {len(candidates)} candidate segments")
    
    # Generate 9:16 shorts with face tracking
    outputs = render_shorts_with_face_tracking(video_path, candidates, out_dir)
    
    print("✅ Processing complete!")
    print(json.dumps(outputs, indent=2))
    return outputs

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--out", default="./outputs")
    parser.add_argument("--top_n", type=int, default=8)
    parser.add_argument("--duration", type=int, default=90, help="Short duration in seconds")

    args = parser.parse_args()
    process(args.url, args.out, args.top_n, args.duration)