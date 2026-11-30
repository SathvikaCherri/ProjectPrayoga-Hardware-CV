
import os
import tempfile

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
)
from fastapi.middleware.cors import CORSMiddleware

from .config import (
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
    MODEL_PATH,
    get_device,
)
from .schemas import RecognitionRequest, RecognitionResponse
from .model_service import ModelService


app = FastAPI(
    title="ProjectPrayogaCV API",
    description="Visual-only speech recognition API.",
    version="0.2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)

model_service = ModelService()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "application": "ProjectPrayogaCV",
        "model_loaded": model_service.ready
    }


@app.get("/status")
def status():
    return {
        "model_loaded": model_service.ready,
        "model_path": str(MODEL_PATH),
        "device": get_device(),
        "default_language": DEFAULT_LANGUAGE,
        "supported_language_options": sorted(SUPPORTED_LANGUAGES),
        "message": (
            model_service.load_error
            or "AUTO-AVSR inference engine initialized."
        )
    }


@app.post("/recognize", response_model=RecognitionResponse)
def recognize(request: RecognitionRequest):
    language = (
        request.language
        if request.language in SUPPORTED_LANGUAGES
        else DEFAULT_LANGUAGE
    )

    result = model_service.recognize(request.frames, language)

    return RecognitionResponse(**result)


@app.post("/recognize-video")
async def recognize_video(
    file: UploadFile = File(...),
    language: str = DEFAULT_LANGUAGE
):
    if not file.filename or not file.filename.lower().endswith(
        (".mp4", ".mov", ".avi", ".mkv", ".webm")
    ):
        raise HTTPException(
            status_code=400,
            detail="Unsupported video format."
        )

    if not model_service.ready:
        raise HTTPException(
            status_code=503,
            detail=model_service.load_error or "Model not ready."
        )

    if language not in SUPPORTED_LANGUAGES:
        language = DEFAULT_LANGUAGE

    contents = await file.read()

    if len(contents) > 30 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Video exceeds the 30 MB limit."
        )

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Empty video received."
        )

    suffix = os.path.splitext(file.filename)[1].lower()

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=suffix,
            delete=False
        ) as temp:
            temp.write(contents)
            temp_path = temp.name

        result = model_service.recognize_video(
            temp_path,
            language
        )

        return result

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Recognition failed: {type(exc).__name__}: {exc}"
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        await file.close()

