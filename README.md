# ProjectPrayogaCV

Camera-only visual speech recognition (VSR) research application.

## What this starter does

- Serves a React application at `http://localhost:3000`.
- Requests camera video only (`audio: false`); it never requests microphone access.
- Uses MediaPipe Face Landmarker in the browser to draw facial landmarks and inspect mouth movement.
- Tracks a basic visual activity/rest state.
- Provides a FastAPI backend with health, status and inference endpoints.
- Includes original dataset-preparation and PyTorch training scaffolding.
- Starts without `.env`, API keys, or model weights.

## Important current limitation

This is the first development milestone, not a completed lip-reading model. Facial landmarks and mouth-motion measurements are not enough to recover arbitrary speech. The inference API deliberately reports that a trained checkpoint is missing instead of inventing a transcript. You must prepare licensed video/transcript data, train or adapt a VSR model, evaluate it, and place its compatible checkpoint at `models/model.pt`.

The included small temporal model is a research baseline for experimenting with cropped mouth-frame sequences. It is not a replacement for a strong pretrained sentence-level VSR model such as Auto-AVSR. The training script expects a prepared manifest and frame tensors; see `backend/README-training.md`.

## Requirements

- Docker Desktop with Docker Compose.
- A modern browser.
- Camera permission.
- Internet access in the browser on first launch to download the MediaPipe face-landmarker task model. The app itself and Docker startup do not require API keys.
- Optional: Google Colab GPU for model training.

## Run

From this directory:

```powershell
docker compose up --build
```

Open:

- App: http://localhost:3000
- Backend health: http://localhost:8000/health
- API docs: http://localhost:8000/docs

Stop:

```powershell
docker compose down
```

The frontend is served by Nginx on port 3000. Nginx forwards `/api` requests to FastAPI.

## Camera-only policy

The browser requests `{ video: true, audio: false }`. The video element is muted, and no microphone permission is requested. Audio is generated only from recognised text in a later phase.

## Model files

Put model checkpoints under `models/`. This directory is mounted read-only into the backend container and is excluded from the Docker build. Do not commit large or license-restricted weights to Git.

## Languages

The UI includes a language selector, but selecting a language does not make the current baseline multilingual. Each language needs suitable visual speech training/evaluation data and a compatible decoder/tokenizer. Start with one language, establish a reliable pipeline, then add languages systematically.

## Troubleshooting

- Camera access generally requires `localhost` or HTTPS.
- If the camera is blocked, allow camera permission in browser site settings.
- If MediaPipe model download fails, the camera preview still works but landmarks remain unavailable; check browser internet access.
- If `/api` is unavailable, check `docker compose logs -f backend`.
- If Docker reports port 3000 or 8000 is occupied, change the host-side port mapping in `docker-compose.yml`.
