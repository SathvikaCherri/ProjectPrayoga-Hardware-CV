"""Extract aligned mouth crops from a video using MediaPipe Tasks.

This script is a preprocessing utility for offline dataset preparation.
It does not access a microphone or process audio.
Install opencv-python and mediapipe in your training environment.
"""
import argparse
from pathlib import Path
import cv2
import numpy as np

def crop_mouth(frame, landmarks, padding=0.25):
    height, width = frame.shape[:2]
    mouth_ids = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95, 78]
    xs = [landmarks[index].x * width for index in mouth_ids]
    ys = [landmarks[index].y * height for index in mouth_ids]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    pad_x = (x_max - x_min) * padding
    pad_y = (y_max - y_min) * padding
    x1 = max(0, int(x_min - pad_x))
    x2 = min(width, int(x_max + pad_x))
    y1 = max(0, int(y_min - pad_y))
    y2 = min(height, int(y_max + pad_y))
    if x2 <= x1 or y2 <= y1:
        raise ValueError("Invalid mouth crop")
    return frame[y1:y2, x1:x2]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--task-model", required=True, help="Path to MediaPipe face_landmarker.task")
    parser.add_argument("--size", type=int, default=96)
    args = parser.parse_args()

    try:
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
    except ImportError as exc:
        raise SystemExit("Install mediapipe in the preprocessing environment.") from exc

    options = vision.FaceLandmarkerOptions(
        base_options=python.BaseOptions(model_asset_path=args.task_model),
        running_mode=vision.RunningMode.VIDEO,
        num_faces=1
    )
    landmarker = vision.FaceLandmarker.create_from_options(options)
    capture = cv2.VideoCapture(args.video)
    crops = []
    frame_index = 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        import mediapipe as mp
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = landmarker.detect_for_video(mp_image, frame_index * 33)
        if result.face_landmarks:
            crop = crop_mouth(frame, result.face_landmarks[0])
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
            resized = cv2.resize(gray, (args.size, args.size))
            crops.append(resized.astype(np.float32) / 255.0)
        frame_index += 1

    capture.release()
    landmarker.close()
    if not crops:
        raise SystemExit("No face/mouth crops were detected.")
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    tensor = np.stack(crops)[:, None, :, :]
    import torch
    torch.save(torch.from_numpy(tensor), output)
    print(f"Saved {len(crops)} mouth frames to {output}")

if __name__ == "__main__":
    main()
