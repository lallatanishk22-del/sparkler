FROM python:3.11-slim

# System deps + Ollama (runs the local model, zero Fireworks tokens)
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates zstd \
    && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://ollama.com/install.sh | sh

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Bake the local model into the image so it's present at scoring time (no
# runtime download). This makes the image large (~5GB) but self-contained.
RUN ollama serve & \
    sleep 8 && \
    ollama pull qwen2.5:7b && \
    pkill -f "ollama serve" || true

COPY . .
RUN chmod +x entrypoint.sh

# Fireworks endpoint (the only inference that counts toward the token score).
# FIREWORKS_API_KEY must be supplied at run time: -e FIREWORKS_API_KEY=...
ENV FIREWORKS_BASE_URL=https://api.fireworks.ai/inference/v1

ENTRYPOINT ["/app/entrypoint.sh"]
