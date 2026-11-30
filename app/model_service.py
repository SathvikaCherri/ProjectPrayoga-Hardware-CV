
import os
import sys
from argparse import Namespace
from pathlib import Path

import torch
import torchvision

from .config import MODEL_PATH, get_device


VENDOR_PATH = (
    Path(__file__).resolve().parents[1] / "vendor" / "auto_avsr"
)

sys.path.insert(0, str(VENDOR_PATH))


class ModelService:
    def __init__(self):
        self.device = get_device()
        self.model = None
        self.landmarks_detector = None
        self.video_process = None
        self.video_transform = None
        self.load_error = None

        self._load_model()

    def _load_model(self):
        try:
            from lightning import ModelModule
            from datamodule.transforms import VideoTransform
            from preparation.detectors.mediapipe.detector import (
                LandmarksDetector
            )
            from preparation.detectors.mediapipe.video_process import (
                VideoProcess
            )

            if not MODEL_PATH.is_file():
                raise FileNotFoundError(
                    f"AUTO-AVSR checkpoint not found: {MODEL_PATH}"
                )

            args = Namespace(
                modality="video",
                ctc_weight=0.1,
                pretrained_model_path=None,
                transfer_frontend=False,
                transfer_encoder=False,
            )

            model = ModelModule(args)

            checkpoint = torch.load(
                MODEL_PATH,
                map_location="cpu",
                weights_only=True
            )

            model.model.load_state_dict(checkpoint)
            model.to(self.device)
            model.eval()

            self.landmarks_detector = LandmarksDetector()
            self.video_process = VideoProcess(convert_gray=False)
            self.video_transform = VideoTransform(subset="test")

            self.model = model
            self.load_error = None

            print("AUTO-AVSR inference engine initialized successfully.")

        except Exception as exc:
            self.model = None
            self.load_error = f"{type(exc).__name__}: {exc}"
            print("AUTO-AVSR initialization failed:", self.load_error)

    @property
    def ready(self):
        return self.model is not None

    def recognize_video(self, video_path, language="en"):

        if not self.ready:
            raise RuntimeError(self.load_error or "Model is not ready.")

        if language != "en":
            raise ValueError(
                "This pretrained AUTO-AVSR tokenizer is configured "
                "for English recognition."
            )

        video, _, _ = torchvision.io.read_video(
            str(video_path),
            pts_unit="sec"
        )

        if video.numel() == 0 or len(video) < 5:
            raise ValueError("Video contains insufficient frames.")

        video = video.numpy()

        landmarks = self.landmarks_detector(video)

        processed_video = self.video_process(video, landmarks)

        if processed_video is None:
            raise ValueError("Could not detect a usable face.")

        video_tensor = torch.tensor(processed_video)

        video_tensor = video_tensor.permute(0, 3, 1, 2)

        video_tensor = self.video_transform(video_tensor)

        video_tensor = video_tensor.to(self.device)

        with torch.inference_mode():
            transcript = self.model(video_tensor)

        return {
            "status": "success",
            "text": str(transcript).strip(),
            "message": "Visual speech recognition completed.",
            "model_loaded": True,
            "language": language
        }

    def recognize(self, frames, language):
        return {
            "status": "error",
            "text": None,
            "message": (
                "Use the video recognition endpoint. "
                "AUTO-AVSR requires a preprocessed video sequence."
            ),
            "model_loaded": self.ready,
            "language": language
        }
