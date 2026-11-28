#!/usr/bin/env bash
# Re-open the cloud AI after stop.sh. Optional new time window, e.g.:
#   OPEN_WINDOW="2026-12-05T10:00+05:30/2026-12-05T13:00+05:30" bash open.sh
set -euo pipefail
REGION="${REGION:-asia-southeast1}"; SERVICE="${SERVICE:-genai-edu-ai}"
ARGS=(--ingress all)
[ -n "${OPEN_WINDOW:-}" ] && ARGS+=(--update-env-vars "OPEN_WINDOW=$OPEN_WINDOW")
gcloud run services update "$SERVICE" --region "$REGION" "${ARGS[@]}" --quiet
echo "Open: the playground can use the cloud AI again."
