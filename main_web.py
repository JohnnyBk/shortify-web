# main_web.py - UPDATED MAIN FOR WEB
import argparse
import os
import pathlib
import json
import time
from app.downloader import download_video
from transcribe import transcribe_audio, detect_language
from segment import detect_scenes_and_candidates, find_silence_periods
from app.crop import render_shorts_with_face_tracking
from app.crop_simple import render_shorts_simple  # Simple fallback
from utils import ensure_dir, run_cmd

def process(url, out_dir, top_n=5, duration=60, enable_face_tracking=True):
    """Main processing function adapted for web use"""
    
    ensure_dir(out_dir)
    
    # Progress tracking
    progress_data = {
        'current_step': 0,
        'total_steps': 6,
        'message': 'Starting...'
    }
    
    try:
        # Step 1: Download
        progress_data.update({'current_step': 1, 'message': 'Downloading video...'})
        print(f"📥 Downloading {url}...")
        video_path, meta = download_video(url, out_dir)
        print(f"✅ Downloaded → {video_path}")

        # Step 2: Extract audio
        progress_data.update({'current_step': 2, 'message': 'Extracting audio...'})
        audio_path = os.path.join(out_dir, pathlib.Path(video_path).stem + ".wav")
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vn", "-acodec", "pcm_s16le",
            "-ar", "16000", "-ac", "1",
            audio_path
        ]
        run_cmd(cmd)

        # Step 3: Detect language and transcribe
        progress_data.update({'current_step': 3, 'message': 'Transcribing audio...'})
        language = detect_language(audio_path)
        print(f"🗣️  Detected language: {language}")
        
        words = transcribe_audio(audio_path, out_dir, language)
        
        # Step 4: Detect silence and scenes
        progress_data.update({'current_step': 4, 'message': 'Analyzing scenes...'})
        silence_periods = find_silence_periods(audio_path)
        
        candidates = detect_scenes_and_candidates(
            video_path, words, silence_periods, duration, out_dir
        )
        
        candidates = sorted(candidates, key=lambda c: c["score"], reverse=True)[:top_n]
        
        print(f"🎯 Found {len(candidates)} candidate segments")
        
        # Step 5: Generate shorts
        progress_data.update({'current_step': 5, 'message': 'Generating shorts...'})
        if enable_face_tracking:
            outputs = render_shorts_with_face_tracking(video_path, candidates, out_dir)
        else:
            outputs = render_shorts_simple(video_path, candidates, out_dir)
        
        # Step 6: Complete
        progress_data.update({'current_step': 6, 'message': 'Processing complete!'})
        print("✅ Processing complete!")
        
        return outputs
        
    except Exception as e:
        progress_data.update({'message': f'Error: {str(e)}'})
        raise e