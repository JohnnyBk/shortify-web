# Shortify — Long-form to Multi-Shorts Prototype
This repository contains a prototype backend that:
1. Downloads a long-form video (YouTube / Dailymotion / many sites) using `yt-dlp`.
2. Extracts audio and transcribes with `whisperx` (or OpenAI Speech-to-Text as fallback).
3. Detects scenes and creates candidate clips (15/30/60s windows aligned to speech).
4. Scores candidate clips and selects top-N.
5. Crops / resizes to target aspect ratios (9:16, 1:1, 4:5) using face-aware cropping when possible.
6. Burns captions and exports final short MP4 files ready for TikTok/Instagram/Twitter.

## What's included
- `main.py` — orchestrator CLI
- `downloader.py` — uses `yt-dlp`
- `transcribe.py` — uses `whisperx` or OpenAI API (env var)
- `segment.py` — PySceneDetect helper + sliding-window candidate generator
- `crop.py` — face-aware cropping (uses OpenCV/mediapipe if available) + ffmpeg invocation
- `captions.py` — SRT/ASS generation and burn
- `utils.py` — helper functions
- `requirements.txt` and `Dockerfile` for a simple container

## Quickstart (local)
1. Install system deps: `ffmpeg`, `yt-dlp` (and optionally GPU drivers for faster upscaling).
2. Create virtualenv and install Python deps:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Run example:
   ```bash
   python main.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --out ./outputs --top_n 8
   ```

## Notes
- This is an MVP scaffold: for production you'd add stronger error handling, auth, storage (S3), job queues, GPU acceleration, and UI.
- Transcription requires either `whisperx` installed locally or an OpenAI API key (set `OPENAI_API_KEY` env var).

# shortify-web
