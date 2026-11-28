#!/usr/bin/env bash
# Deploy the training AI server to Google Cloud Run. Run it in Google Cloud Shell:
#   cd Education_Demo-Use-Case1/cloud && bash deploy.sh          (GPU, recommended)
#   bash deploy.sh cpu                                            (CPU only, cheaper, slower)
# Settings you can change before running, e.g.  REGION=us-central1 bash deploy.sh
set -euo pipefail

MODE="${1:-gpu}"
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

if [ "$MODE" = "cpu" ]; then
  MODEL="${MODEL:-gemma3:1b}"
  HW=(--cpu 8 --memory 16Gi --concurrency 8)
else
  MODEL="${MODEL:-gemma3:4b}"
  HW=(--gpu 1 --gpu-type nvidia-l4 --no-gpu-zonal-redundancy --cpu 8 --memory 32Gi --concurrency 16)
fi

gcloud run deploy "$SERVICE" \
  --project "$PROJECT" --region "$REGION" --source . --quiet \
  --allow-unauthenticated --no-cpu-throttling \
  --min-instances 0 --max-instances 1 --timeout 600 \
  "${HW[@]}" \
  --set-env-vars "^@^MODEL=$MODEL@ALLOWED_ORIGINS=$ORIGINS@OPEN_WINDOW=$OPEN_WINDOW"

URL=$(gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format 'value(status.url)')
echo
echo "============================================================"
echo " Done. Your cloud AI address is:"
echo "   $URL"
echo " Give this link to faculty: it opens the playground and uses this AI."
echo " Quick check (should show ok and the model):  curl $URL/health"
echo "============================================================"
