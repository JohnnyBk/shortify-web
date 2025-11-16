# crop.py - SIMPLIFIED FACE TRACKING
import os
import subprocess
import json
from utils import ensure_dir
from face_tracker import FaceTracker

def run(cmd):
    print("RUN:", cmd)
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print("STDERR:", result.stderr)
        raise subprocess.CalledProcessError(result.returncode, cmd)
    return result

def get_video_dimensions(video_path):
    """Get video width and height"""
    cmd = f'ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "{video_path}"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    width, height = map(int, result.stdout.strip().split(','))
    return width, height

def render_shorts_with_face_tracking(video_path, segments, out_dir):
    """
    Create 9:16 vertical shorts with SIMPLIFIED face tracking
    """
    ensure_dir(out_dir)
    face_tracker = FaceTracker()

    print("🎬 Generating 9:16 vertical shorts with simplified face tracking...")

    video_width, video_height = get_video_dimensions(video_path)
    outputs = []

    for i, seg in enumerate(segments):
        start = seg["start"]
        duration = seg["duration"]
        
        print(f"🔍 Tracking faces in segment {i+1}...")
        
        # Detect and track faces
        face_tracks = face_tracker.detect_faces_in_video(video_path, start, duration)
        crop_positions = face_tracker.calculate_optimal_crop(face_tracks, video_width, video_height)
        
        # Save crop data for debugging
        crop_data_path = os.path.join(out_dir, f"short_{i+1:03d}_crop_data.json")
        with open(crop_data_path, 'w') as f:
            json.dump({
                'positions': crop_positions,
                'video_dimensions': [video_width, video_height],
                'segment': seg
            }, f, indent=2)
        
        # Generate output file
        out_file = os.path.join(out_dir, f"short_{i+1:03d}.mp4")
        
        # Use simplified approach - average face position
        if len(crop_positions) > 1 and any(pos.get('raw_x') is not None for pos in crop_positions):
            create_smart_crop_short(video_path, start, duration, crop_positions, out_file, video_width, video_height)
        else:
            # Fallback to center crop
            create_center_crop_short(video_path, start, duration, out_file)
        
        outputs.append({
            'path': out_file,
            'start': start,
            'duration': duration,
            'has_face_tracking': len(crop_positions) > 1
        })

    print(f"\n✅ Created {len(outputs)} face-tracked 9:16 shorts")
    return outputs

def create_smart_crop_short(video_path, start, duration, crop_positions, out_file, video_width, video_height):
    """Create short with smart cropping based on average face position"""
    
    # Calculate average face position
    valid_positions = [pos for pos in crop_positions if pos.get('raw_x') is not None]
    
    if not valid_positions:
        create_center_crop_short(video_path, start, duration, out_file)
        return
    
    avg_x = sum(pos['raw_x'] for pos in valid_positions) / len(valid_positions)
    avg_y = sum(pos['raw_y'] for pos in valid_positions) / len(valid_positions)
    
    # Convert to pixel coordinates
    crop_x = f"iw*{avg_x} - 540"
    crop_y = f"ih*{avg_y} - 960"
    
    # Ensure crop stays within bounds
    crop_x = f"max(0, min(iw-1080, {crop_x}))"
    crop_y = f"max(0, min(ih-1920, {crop_y}))"
    
    # Simple single crop command
    cmd = (
        f'ffmpeg -y -ss {start} -t {duration} -i "{video_path}" '
        f'-vf "crop=1080:1920:{crop_x}:{crop_y}" '
        f'-preset veryfast -c:v libx264 -c:a aac -b:a 128k '
        f'"{out_file}"'
    )
    
    print(f"🤖 Using smart crop at position: x={avg_x:.3f}, y={avg_y:.3f}")
    run(cmd)

def create_center_crop_short(video_path, start, duration, out_file):
    """Fallback: create short with center crop"""
    cmd = (
        f'ffmpeg -y -ss {start} -t {duration} -i "{video_path}" '
        f'-vf "scale=1080:-1:force_original_aspect_ratio=increase,crop=1080:1920" '
        f'-preset veryfast -c:v libx264 -c:a aac -b:a 128k '
        f'"{out_file}"'
    )
    
    print("🎯 Using center crop (no faces detected)")
    run(cmd)