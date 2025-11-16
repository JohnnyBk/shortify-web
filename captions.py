import os, json, datetime, subprocess
from utils import run_cmd

def generate_srt_from_words(words, out_path):
    # words: list of {'word','start','end'} — we group into lines ~ max 6 words or 3s
    lines = []
    cur = []
    cur_start = None
    for w in words:
        if cur_start is None:
            cur_start = w['start']
        cur.append(w['word'])
        # flush if too long (6 words) or time > 3s
        if len(cur) >= 6 or (w['end'] - cur_start) > 3.0:
            lines.append((cur_start, w['end'], ' '.join(cur)))
            cur = []; cur_start = None
    if cur:
        lines.append((cur_start, words[-1]['end'], ' '.join(cur)))
    # write SRT
    with open(out_path,'w',encoding='utf-8') as f:
        for i,(s,e,t) in enumerate(lines, start=1):
            f.write(str(i) + '\n')
            f.write(_fmt_time(s) + ' --> ' + _fmt_time(e) + '\n')
            f.write(t + '\n\n')
    return out_path

def _fmt_time(t):
    ms = int((t - int(t)) * 1000)
    hh = int(t//3600); mm = int((t%3600)//60); ss = int(t%60)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"

def generate_subtitles_and_burn(video_path, words, out_dir):
    # create SRT, then burn using ffmpeg (ASS/placement could be improved)
    srt = os.path.join(out_dir, os.path.basename(video_path) + '.srt')
    generate_srt_from_words(words, srt)
    out_burn = os.path.join(out_dir, os.path.basename(video_path).replace('.mp4','.burn.mp4'))
    cmd = ['ffmpeg','-y','-i',video_path,'-vf',f"subtitles={srt}:force_style='FontName=Arial,Outline=1,Fontsize=48'",'-c:v','libx264','-crf','18','-preset','veryfast','-c:a','copy',out_burn]
    run_cmd(cmd)
    return out_burn
