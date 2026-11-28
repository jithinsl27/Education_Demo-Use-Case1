#!/bin/sh
# Start Ollama inside the container (private), load the model, then the public gateway.
ollama serve &
for i in $(seq 1 60); do
  ollama list >/dev/null 2>&1 && break
  sleep 0.5
done
# Load the model into memory now so the first person doesn't wait for it.
python3 -c "import json,os,urllib.request as u; u.urlopen(u.Request('http://127.0.0.1:11434/api/generate', json.dumps({'model': os.environ.get('MODEL','gemma3:4b'), 'keep_alive': -1}).encode(), {'Content-Type':'application/json'}), timeout=300)" >/dev/null 2>&1 &
exec python3 /app/gateway.py
