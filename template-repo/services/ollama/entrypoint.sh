#!/bin/sh
# Start Ollama server and pull model
set -e

# Start ollama serve in the background
ollama serve &
SERVER_PID=$!

# Wait for the server to be ready
echo "Waiting for Ollama server..."
for i in $(seq 1 30); do
    if curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "Ollama server is ready"
        break
    fi
    sleep 2
done

# Pull model if not already present
MODEL="${OLLAMA_MODEL:-llama3.2:3b}"
echo "Pulling model: $MODEL"
ollama pull "$MODEL" || echo "Model pull failed (may already exist or network unavailable)"

# Keep the server in the foreground
wait "$SERVER_PID"
