from pydantic import BaseModel, Field
from typing import Literal

class RecognitionRequest(BaseModel):
    language: str = "en"
    source: Literal["camera_visual_only"] = "camera_visual_only"
    # Future API: sampled, normalised mouth-frame tensors or encoded video.
    # The first UI milestone sends no frames and only checks checkpoint readiness.
    frames: list[list[float]] = Field(default_factory=list)

class RecognitionResponse(BaseModel):
    status: str
    text: str | None = None
    message: str
    model_loaded: bool
    language: str
