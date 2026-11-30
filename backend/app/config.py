
import os
from pathlib import Path

MODEL_PATH = Path(
    os.getenv("MODEL_PATH", "/models/auto_avsr_vsr.pth")
)

DEVICE_SETTING = os.getenv("DEVICE", "auto")
DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "en")

SUPPORTED_LANGUAGES = {"en", "hi", "te", "ta", "other"}


def get_device():
    if DEVICE_SETTING != "auto":
        return DEVICE_SETTING

    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"

