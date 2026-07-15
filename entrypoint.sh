#!/usr/bin/env bash
# Container entrypoint: start the local model server, wait for it, then run the router.
set -e

# Start Ollama (serves the local model, zero Fireworks tokens)
ollama serve &

# Wait until the local model server is ready
echo "waiting for local model server..."
until curl -s http://localhost:11434/api/tags >/dev/null 2>&1; do
  sleep 1
done
echo "local model server ready."

# Run the router. Pass through any args (prompt, --batch file, or stdin).
exec python solve.py "$@"
