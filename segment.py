# segment.py - COMPLETE VERSION
import cv2
import numpy as np
from scipy.io import wavfile
import subprocess
import tempfile
import re

def parse_srt_timestamp(ts):
    h, m, s = ts.replace(",", ":").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)

def parse_srt_timestamps(line):
    start, end = line.split(" --> ")
    return parse_srt_timestamp(start), parse_srt_timestamp(end)

def build_segments_from_srt(srt_file):
    segments = []
    with open(srt_file, "r") as f:
        lines = f.read().strip().split("\n")

    i = 0
    while i < len(lines):
        if "-->" in lines[i]:
            start, end = parse_srt_timestamps(lines[i])
            text = ""
            j = i + 1
            while j < len(lines) and lines[j].strip() != "":
                text += lines[j] + " "
                j += 1

            segments.append({
                "start": start,
                "end": end,
                "text": text.strip()
            })

            i = j
        else:
            i += 1

    return segments

def find_silence_periods(audio_path, silence_threshold=-40, min_silence_duration=0.5):
    """Detect silence periods in audio for better cutting points"""
    try:
        # Use ffmpeg silence detection
        cmd = [
            'ffmpeg', '-i', audio_path, '-af',
            f'silencedetect=noise={silence_threshold}dB:d={min_silence_duration}',
            '-f', 'null', '-'
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        silence_periods = []
        lines = result.stderr.split('\n')
        
        for i, line in enumerate(lines):
            if 'silence_start:' in line:
                start = float(line.split('silence_start: ')[1])
                # Find corresponding end
                for j in range(i+1, len(lines)):
                    if 'silence_end:' in lines[j]:
                        end = float(lines[j].split('silence_end: ')[1].split(' ')[0])
                        silence_periods.append({'start': start, 'end': end})
                        break
        
        return silence_periods
    except:
        return []

def detect_scenes_ffmpeg(video_path, threshold=0.3):
    """Detect scene changes using ffmpeg"""
    cmd = [
        'ffmpeg', '-i', video_path, '-vf', 
        f'select=gt(scene\,{threshold}),showinfo', 
        '-f', 'null', '-'
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    scene_changes = []
    lines = result.stderr.split('\n')
    
    for line in lines:
        if 'pts_time:' in line and 'scene_score' in line:
            try:
                time_str = line.split('pts_time:')[1].split()[0]
                scene_changes.append(float(time_str))
            except:
                continue
    
    return scene_changes

def detect_scenes_and_candidates(video_path, words, silence_periods, max_duration, out_dir):
    """Find best segments with proper cuts (max 90 seconds)"""
    
    # Get scene changes
    scene_changes = detect_scenes_ffmpeg(video_path)
    
    # If no scene changes detected, create segments from transcript
    if not scene_changes:
        print("⚠️  No scene changes detected, using transcript-based segmentation")
        return create_candidates_from_transcript(words, max_duration)
    
    # Group words into sentences
    sentences = group_words_into_sentences(words)
    
    # Create candidate segments (max 90 seconds)
    candidates = []
    
    for scene_start in scene_changes:
        # Find sentences that fit within max_duration
        segment_sentences = []
        current_end = scene_start
        
        for sentence in sentences:
            if sentence['start'] >= scene_start and sentence['end'] <= scene_start + max_duration:
                segment_sentences.append(sentence)
                current_end = sentence['end']
        
        if segment_sentences:
            # Calculate score based on content density and duration
            duration = current_end - scene_start
            word_count = sum(len(s['words']) for s in segment_sentences)
            density_score = word_count / max(duration, 1)
            
            # Avoid segments that are too short
            if duration >= 15:  # Minimum 15 seconds
                candidates.append({
                    'start': scene_start,
                    'end': current_end,
                    'duration': duration,
                    'score': density_score * min(duration, 90),  # Prefer longer up to 90s
                    'words': [w for s in segment_sentences for w in s['words']],
                    'sentences': [s['text'] for s in segment_sentences]
                })
    
    # If no good candidates found, fall back to transcript-based
    if not candidates:
        print("⚠️  No scene-based candidates found, using transcript-based segmentation")
        return create_candidates_from_transcript(words, max_duration)
    
    return candidates

def group_words_into_sentences(words):
    """Group individual words into complete sentences"""
    sentences = []
    current_sentence = []
    sentence_start = None
    
    for word in words:
        if sentence_start is None:
            sentence_start = word['start']
        
        current_sentence.append(word)
        
        # Sentence end: punctuation or pause
        word_text = word['word'].strip()
        if (word_text.endswith(('.', '!', '?')) or 
            len(current_sentence) > 10 or
            _is_sentence_end(word, words)):
            
            if current_sentence:
                sentences.append({
                    'start': sentence_start,
                    'end': word['end'],
                    'text': ' '.join(w['word'] for w in current_sentence),
                    'words': current_sentence.copy()
                })
                current_sentence = []
                sentence_start = None
    
    # Add any remaining words
    if current_sentence:
        sentences.append({
            'start': sentence_start,
            'end': words[-1]['end'],
            'text': ' '.join(w['word'] for w in current_sentence),
            'words': current_sentence.copy()
        })
    
    return sentences

def _is_sentence_end(word, words, max_pause=2.0):
    """Check if there's a significant pause indicating sentence end"""
    word_idx = words.index(word)
    if word_idx < len(words) - 1:
        next_word = words[word_idx + 1]
        pause_duration = next_word['start'] - word['end']
        return pause_duration > max_pause
    return False

def create_candidates_from_transcript(words, max_duration):
    """Fallback: create segments directly from transcript when scene detection fails"""
    sentences = group_words_into_sentences(words)
    candidates = []
    
    current_segment = []
    segment_start = 0
    segment_duration = 0
    
    for sentence in sentences:
        sentence_duration = sentence['end'] - sentence['start']
        
        # If adding this sentence would exceed max duration, finalize current segment
        if segment_duration + sentence_duration > max_duration and current_segment:
            # Create candidate from current segment
            candidates.append({
                'start': segment_start,
                'end': current_segment[-1]['end'],
                'duration': segment_duration,
                'score': len([w for s in current_segment for w in s['words']]) / max(segment_duration, 1),
                'words': [w for s in current_segment for w in s['words']],
                'sentences': [s['text'] for s in current_segment]
            })
            
            # Start new segment
            current_segment = []
            segment_start = sentence['start']
            segment_duration = 0
        
        # Add sentence to current segment
        if not current_segment:
            segment_start = sentence['start']
        
        current_segment.append(sentence)
        segment_duration += sentence_duration
    
    # Add final segment if any
    if current_segment:
        candidates.append({
            'start': segment_start,
            'end': current_segment[-1]['end'],
            'duration': segment_duration,
            'score': len([w for s in current_segment for w in s['words']]) / max(segment_duration, 1),
            'words': [w for s in current_segment for w in s['words']],
            'sentences': [s['text'] for s in current_segment]
        })
    
    return candidates