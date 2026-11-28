# Trainer's cloud AI on Google Cloud Run

One Cloud Run service that runs the AI model (Ollama + Gemma 3) **and** the playground page.
Faculty open one link in any browser. Nothing to install, no WebGPU, no API key.

- **Model:** gemma3:4b on an NVIDIA L4 GPU (or gemma3:1b with `deploy.sh cpu`).
- **Who can use it:** anyone with the link, no sign-in.
- **Open hours:** 28 Nov 2026, 9:00 AM to 9:00 PM India time. Outside that window the page
  still opens, but the AI politely says when it opens or that the session has ended.
- **Cost:** you pay only while it's running. It switches itself off (scales to zero) after
  it has been idle for a while, and nobody can use it outside the open hours.
- **Safety:** Ollama is private inside the container. The only public part is a small
  gateway that allows chat only, uses one fixed model, caps answer length, and limits
  each network (a whole college Wi-Fi counts as one) to 90 requests a minute, with a daily cap. It doesn't save what people type.

## Deploy (about 15 minutes, once)

1. Open **https://console.cloud.google.com**, pick your project (top bar), and make sure
   **billing** is turned on for it.
2. Click the **Cloud Shell** icon (`>_`, top right). In the terminal that opens, run:

   ```bash
   git clone https://github.com/jithinsl27/Education_Demo-Use-Case1.git
   cd Education_Demo-Use-Case1/cloud
   bash deploy.sh
   ```

   If it asks to authorize Cloud Shell, click **Authorize**. Building takes 10 to 15
   minutes the first time, because the AI model is packed into the server.
3. At the end it prints your link, like `https://genai-edu-ai-xxxxxxxx.asia-southeast1.run.app`.
   **That link is the web app to give to faculty.**

## On the day

- About 10 minutes before your session, open the link yourself and click **Load AI model**. The
  first load wakes the server, which can take up to a minute. Then run one use case.
- Share the link with faculty (Google Meet chat, WhatsApp, etc.).

## Other commands (run in Cloud Shell, inside `Education_Demo-Use-Case1/cloud`)

| What | Command |
|---|---|
| Close it completely (no one can reach it) | `bash stop.sh` |
| Open it again for a new session | `OPEN_WINDOW="2026-12-05T10:00+05:30/2026-12-05T13:00+05:30" bash open.sh` |
| Update after changes on GitHub | `git pull && bash deploy.sh` |
| CPU only (no GPU, cheaper, slower with many users) | `bash deploy.sh cpu` |
| Delete everything | `gcloud run services delete genai-edu-ai --region asia-southeast1` |

## If something goes wrong

- **"GPU quota" or "not allowed" error:** try another region, e.g.
  `REGION=us-central1 bash deploy.sh`, or deploy without a GPU: `bash deploy.sh cpu`.
- **"allow-unauthenticated" / permission error:** your organization blocks public links.
  Use a personal Google Cloud project, or ask your admin to allow public Cloud Run services.
- **Page says "opens at ...":** that's the time window working. To change it, run
  `OPEN_WINDOW="START/END" bash open.sh` with your times.
- **Slow first answer:** the server was asleep. Wait up to a minute; later answers are fast.
