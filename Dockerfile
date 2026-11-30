
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV MODEL_PATH=/models/auto_avsr_vsr.pth
ENV DEVICE=cpu

COPY requirements.txt .

RUN python -m pip install --upgrade pip

RUN pip install --no-cache-dir \
    --default-timeout=1000 \
    --retries=10 \
    --index-url https://download.pytorch.org/whl/cpu \
    torch==2.5.1 \
    torchvision==0.20.1 \
    torchaudio==2.5.1

RUN pip install --no-cache-dir \
    --default-timeout=1000 \
    --retries=10 \
    --index-url https://pypi.org/simple \
    --extra-index-url https://download.pytorch.org/whl/cpu \
    -r requirements.txt

COPY app ./app
COPY vendor ./vendor

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
