# Multi-stage Dockerfile: builds React frontend, then serves FastAPI + static build
FROM node:22-slim AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY pixelproof/ ./pixelproof/
COPY data/ ./data/
COPY docs/ ./docs/
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

# Ensure full 312-task image set (216 standard + 96 hard) is present if needed
RUN python -c "from pathlib import Path; import subprocess; imgs = list(Path('data/images').glob('pp_*.png')); print('Images present:', len(imgs)); subprocess.check_call(['python', '-m', 'pixelproof', 'generate']) if len(imgs) < 216 else None; subprocess.check_call(['python', '-m', 'pixelproof', 'generate', '--hard-only']) if len(list(Path('data/images').glob('pp_*.png'))) < 312 else None"

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"

CMD ["sh", "-c", "python -m uvicorn pixelproof.api.app:create_app --factory --host 0.0.0.0 --port ${PORT:-8000}"]
