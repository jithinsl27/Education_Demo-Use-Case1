#!/usr/bin/env bash
# Deploy the training AI server to Google Cloud Run. Run it in Google Cloud Shell:
#   cd Education_Demo-Use-Case1/cloud && bash deploy.sh          (CPU only, no GPU needed)
#   bash deploy.sh gpu                                            (with an NVIDIA L4 GPU, faster)
# Settings you can change before running, e.g.  REGION=us-central1 bash deploy.sh
set -euo pipefail

MODE="${1:-cpu}"
PROJECT="${PROJECT:-$(gcloud config get-value project 2>/dev/null)}"
REGION="${REGION:-asia-southeast1}"                     # Singapore: L4 GPUs, close to India
SERVICE="${SERVICE:-genai-edu-ai}"
ORIGINS="${ORIGINS:-https://jithinsl27.github.io}"       # only the playground may use it
OPEN_WINDOW="${OPEN_WINDOW:-2026-11-28T09:00+05:30/2026-11-28T21:00+05:30}"   # 9 AM-9 PM India time

if [ -z "$PROJECT" ]; then
  echo "No Google Cloud project selected. Run:  gcloud config set project YOUR_PROJECT_ID"; exit 1
fi
echo "Project: $PROJECT   Region: $REGION   Mode: $MODE   Open: $OPEN_WINDOW"

# Put the playground page next to the server so the Cloud Run address is a complete web app.
rm -rf site && mkdir site && cp ../docs/index.html ../docs/signature.png site/

gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com --project "$PROJECT"

if [ "$MODE" = "gpu" ]; then
  MODEL="${MODEL:-gemma3:4b}"
  PARALLEL=8
  HW=(--gpu 1 --gpu-type nvidia-l4 --no-gpu-zonal-redundancy --cpu 8 --memory 32Gi
      --concurrency 16 --max-instances 1 --no-cpu-throttling)
else
  # CPU only: several small copies share the room's requests; each answers 2 at a time.
  MODEL="${MODEL:-gemma3:1b}"
  PARALLEL=2
  HW=(--cpu 8 --memory 8Gi --concurrency 4 --max-instances "${MAX_INSTANCES:-5}" --cpu-boost)
fi
echo "$MODEL" > model.txt

# Switching to CPU: if an earlier deploy of this service had a GPU, remove that service first,
# so no GPU setting is carried over (and no GPU can be billed). The new service gets the same link.
if [ "$MODE" != "gpu" ] && gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" \
     --format export 2>/dev/null | grep -q "nvidia.com/gpu"; then
  echo "Found an earlier GPU version of $SERVICE: removing it before deploying the CPU-only version..."
  gcloud run services delete "$SERVICE" --project "$PROJECT" --region "$REGION" --quiet
fi

gcloud run deploy "$SERVICE" \
  --project "$PROJECT" --region "$REGION" --source . --quiet \
  --allow-unauthenticated \
  --min-instances 0 --timeout 600 \
  "${HW[@]}" \
  --set-env-vars "^@^MODEL=$MODEL@OLLAMA_NUM_PARALLEL=$PARALLEL@ALLOWED_ORIGINS=$ORIGINS@OPEN_WINDOW=$OPEN_WINDOW"

URL=$(gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format 'value(status.url)')
echo
echo "============================================================"
echo " Done. Your cloud AI address is:"
echo "   $URL"
echo " Give this link to faculty: it opens the playground and uses this AI."
echo " Quick check (should show ok and the model):  curl $URL/health"
echo "============================================================"
