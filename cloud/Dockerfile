# Ollama + secure gateway for Google Cloud Run (GPU or CPU).
FROM ollama/ollama:latest

RUN apt-get update && apt-get install -y --no-install-recommends python3 \
 && rm -rf /var/lib/apt/lists/*

ENV OLLAMA_HOST=127.0.0.1:11434 \
    OLLAMA_MODELS=/models \
    OLLAMA_KEEP_ALIVE=-1 \
    OLLAMA_NUM_PARALLEL=8 \
    OLLAMA_MAX_QUEUE=64

# Bake both models into the image so a cold start needs no download.
# gemma3:4b is used with a GPU, gemma3:1b on CPU-only (choose with the MODEL setting).
RUN ollama serve & sleep 5 \
 && ollama pull gemma3:4b \
 && ollama pull gemma3:1b \
 && pkill ollama || true

COPY gateway.py start.sh /app/
COPY site /app/site
RUN chmod +x /app/start.sh
ENTRYPOINT ["/app/start.sh"]
