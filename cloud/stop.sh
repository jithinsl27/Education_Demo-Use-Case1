#!/usr/bin/env bash
# Close the cloud AI to the internet (no traffic = no cost). Undo with: bash start.sh
set -euo pipefail
REGION="${REGION:-asia-southeast1}"; SERVICE="${SERVICE:-genai-edu-ai}"
gcloud run services update "$SERVICE" --region "$REGION" --ingress internal --quiet
echo "Stopped: the cloud AI no longer accepts requests from the internet."
