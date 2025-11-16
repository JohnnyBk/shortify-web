# face_tracker.py - OPTIMIZED VERSION
import cv2
import numpy as np
import tempfile
import json
import os

class FaceTracker:
    def __init__(self):
        # Try to import ultralytics, but provide fallback
        try:
            from ultralytics import YOLO
            self.model = YOLO('yolov8n.pt')  # Use standard YOLO for fallback
            self.has_yolo = True
            print("✅ Using YOLO for face detection")
        except ImportError:
            print("⚠️  YOLO not available, using OpenCV face detection")
            self.has_yolo = False
            # Load OpenCV face detector
            self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    
    def detect_faces_in_video(self, video_path, start_time, duration):
        """Detect faces in video segment - OPTIMIZED for speed"""
        print(f"   Scanning for faces from {start_time}s to {start_time + duration}s...")
        
        if self.has_yolo:
            return self._detect_faces_yolo_fast(video_path, start_time, duration)
        else:
            return self._detect_faces_opencv_fast(video_path, start_time, duration)
    
    def _detect_faces_yolo_fast(self, video_path, start_time, duration):
        """Fast YOLO face detection with fewer samples"""
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        if fps == 0:
            fps = 30  # Fallback FPS
        
        # Calculate start frame
        start_frame = int(start_time * fps)
        end_frame = int((start_time + duration) * fps)
        total_frames = end_frame - start_frame
        
        # Sample fewer frames for speed (every 2 seconds)
        sample_interval = max(1, int(fps * 2))
        
        face_tracks = []
        frame_count = start_frame
        
        frames_processed = 0
        while frame_count <= end_frame and frames_processed < 10:  # Max 10 frames
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_count)
            ret, frame = cap.read()
            
            if not ret:
                break
                
            # Detect objects
            results = self.model(frame, verbose=False)
            
            frame_faces = []
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        # Check if it's a person (class 0 in COCO dataset)
                        if box.cls[0] == 0:  # Person class
                            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                            conf = box.conf[0].cpu().numpy()
                            
                            if conf > 0.5:  # Confidence threshold
                                frame_faces.append({
                                    'frame': frame_count,
                                    'time': frame_count / fps,
                                    'bbox': [float(x1), float(y1), float(x2), float(y2)],
                                    'confidence': float(conf)
                                })
            
            face_tracks.append({
                'frame': frame_count,
                'time': frame_count / fps,
                'faces': frame_faces
            })
            
            frame_count += sample_interval
            frames_processed += 1
            
        cap.release()
        print(f"   Processed {frames_processed} frames, found {sum(len(track['faces']) for track in face_tracks)} faces")
        return face_tracks
    
    def _detect_faces_opencv_fast(self, video_path, start_time, duration):
        """Fast OpenCV face detection with fewer samples"""
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        if fps == 0:
            fps = 30
        
        start_frame = int(start_time * fps)
        end_frame = int((start_time + duration) * fps)
        
        # Sample fewer frames for speed
        sample_interval = max(1, int(fps * 2))
        
        face_tracks = []
        frame_count = start_frame
        frames_processed = 0
        
        while frame_count <= end_frame and frames_processed < 10:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_count)
            ret, frame = cap.read()
            
            if not ret:
                break
            
            # Convert to grayscale for face detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray, 1.1, 4)
            
            frame_faces = []
            for (x, y, w, h) in faces:
                frame_faces.append({
                    'frame': frame_count,
                    'time': frame_count / fps,
                    'bbox': [float(x), float(y), float(x + w), float(y + h)],
                    'confidence': 0.8  # Default confidence for OpenCV
                })
            
            face_tracks.append({
                'frame': frame_count,
                'time': frame_count / fps,
                'faces': frame_faces
            })
            
            frame_count += sample_interval
            frames_processed += 1
            
        cap.release()
        print(f"   Processed {frames_processed} frames, found {sum(len(track['faces']) for track in face_tracks)} faces")
        return face_tracks
    
    def calculate_optimal_crop(self, face_tracks, video_width, video_height):
        """Calculate optimal crop position based on face positions"""
        if not face_tracks or not any(track['faces'] for track in face_tracks):
            # No faces detected, return center crop
            return [{'x_center': 0.5, 'y_center': 0.5}]
        
        # Collect all face positions
        all_face_positions = []
        for track in face_tracks:
            if track['faces']:
                # Use the largest face (by area)
                for face in track['faces']:
                    bbox = face['bbox']
                    face_center_x = (bbox[0] + bbox[2]) / 2 / video_width
                    face_center_y = (bbox[1] + bbox[3]) / 2 / video_height
                    all_face_positions.append({
                        'x': face_center_x,
                        'y': face_center_y,
                        'confidence': face['confidence']
                    })
        
        if not all_face_positions:
            return [{'x_center': 0.5, 'y_center': 0.5}]
        
        # Calculate weighted average based on confidence
        total_confidence = sum(pos['confidence'] for pos in all_face_positions)
        avg_x = sum(pos['x'] * pos['confidence'] for pos in all_face_positions) / total_confidence
        avg_y = sum(pos['y'] * pos['confidence'] for pos in all_face_positions) / total_confidence
        
        # Return single position for simple cropping
        return [{
            'x_center': avg_x,
            'y_center': avg_y,
            'raw_x': avg_x,
            'raw_y': avg_y
        }]