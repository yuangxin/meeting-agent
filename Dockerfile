FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HUB_DISABLE_TELEMETRY=1 HF_HOME=/app/model-cache \
    MEETING_CLOUD=1 MEETING_HISTORY_ROOT=/app/data/history PORT=7860

WORKDIR /app
RUN useradd --create-home --uid 1000 meeting \
    && mkdir -p /app/model-cache /app/data \
    && chown -R meeting:meeting /app
COPY requirements.txt .
RUN python -m pip install --index-url https://download.pytorch.org/whl/cpu torch \
    && python -m pip install -r requirements.txt

USER meeting
RUN python -c "from huggingface_hub import snapshot_download; models = ('sentence-transformers/all-MiniLM-L6-v2', 'BAAI/bge-small-zh'); [snapshot_download(model, allow_patterns=['*.json', '*.safetensors', '*.txt', '*.model']) for model in models]"
COPY --chown=meeting:meeting demo.py fun_asr.py retrieval.py text_ai.py transcribe.py ./
COPY --chown=meeting:meeting web/ ./web/
EXPOSE 7860
CMD ["sh", "-c", "exec python -m uvicorn demo:app --host 0.0.0.0 --port ${PORT}"]
