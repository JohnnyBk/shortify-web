# transcribe.py - UPDATED
from faster_whisper import WhisperModel
from utils import ensure_dir
import os

def detect_language(audio_path):
    """Detect spoken language automatically"""
    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, info = model.transcribe(audio_path, beam_size=1)
    
    # Force detection of first segment only for speed
    first_segment = next(segments)
    detected_language = info.language
    language_probability = info.language_probability
    
    print(f"🔍 Language detection: {detected_language} (confidence: {language_probability:.2f})")
    return detected_language

def transcribe_audio(audio_path, out_dir, language="en"):
    ensure_dir(out_dir)

    print("🔊 Transcribing audio...")

    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, info = model.transcribe(audio_path, language=language, beam_size=5)

    words = []
    transcript_text = []

    for seg in segments:
        transcript_text.append(seg.text)

        if seg.words:
            for w in seg.words:
                words.append({
                    "word": w.word,
                    "start": w.start,
                    "end": w.end
                })
        else:
            # Fallback for models without word-level timestamps
            seg_words = seg.text.strip().split()
            if not seg_words:
                continue

            dur = seg.end - seg.start
            step = dur / len(seg_words)

            for i, w in enumerate(seg_words):
                w_start = seg.start + i * step
                w_end = w_start + step
                words.append({
                    "word": w,
                    "start": w_start,
                    "end": w_end
                })

    # Save transcript
    transcript_path = os.path.join(out_dir, "transcript.txt")
    with open(transcript_path, "w", encoding="utf-8") as f:
        f.write(" ".join(transcript_text))

    print(f"✅ Transcription complete: {len(words)} words")
    return words