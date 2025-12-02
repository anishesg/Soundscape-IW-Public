## AWS App Runner Deployment Guide (Full Audio Support)

This backend is already Dockerized, so the easiest way to run it on AWS (with `yt-dlp` + `ffmpeg` working) is **AWS App Runner**.

### 1. Prerequisites

- AWS account with permissions for:
  - ECR (Elastic Container Registry)
  - App Runner
- AWS CLI installed and configured (`aws configure`)
- Your GitHub repo: `anishesg/soundscape-iw`
- API keys ready:
  - `GOOGLE_API_KEY`
  - `OPENAI_API_KEY`

### 2. Confirm Dockerfile (already in repo)

The project root contains a `Dockerfile` that:
- Uses `python:3.11-slim`
- Installs `ffmpeg` + `nodejs`
- Installs Python deps from `requirements.txt`
- Runs Hypercorn from the `backend` folder:

```startLine:endLine:Dockerfile
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends ffmpeg nodejs && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

WORKDIR /app/backend
CMD ["sh", "-c", "hypercorn main:app --bind 0.0.0.0:${PORT:-8080}"]
```

You should not need to change this for App Runner.

### 3. Build & Push Image to ECR (one-time setup)

You can let App Runner build from GitHub directly, OR you can build a Docker image and push it to ECR. The ECR route is more explicit and reliable.

#### 3.1. Create an ECR repository

```bash
AWS_REGION=us-east-1  # or your preferred region
REPO_NAME=soundscape-backend

aws ecr create-repository --repository-name "$REPO_NAME" --region "$AWS_REGION"
```

Note the `repositoryUri` from the output, e.g.
`ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/soundscape-backend`

#### 3.2. Authenticate Docker to ECR

```bash
aws ecr get-login-password --region "$AWS_REGION" \
  | docker login --username AWS --password-stdin ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com
```

#### 3.3. Build and push the image

From the project root (`soundscape FINAL`):

```bash
cd "/Users/anishkataria/Desktop/soundscape FINAL"

docker build -t soundscape-backend .

docker tag soundscape-backend:latest ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/soundscape-backend:latest

docker push ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/soundscape-backend:latest
```

### 4. Create App Runner Service

1. Go to **AWS Console → App Runner**.
2. Click **Create service**.
3. **Source**:
   - Choose **Container registry** → **Amazon ECR**.
   - Select your `soundscape-backend` repository and the `latest` tag.
4. **Deployment settings**:
   - Select **Automatic** (or Manual if you prefer).
5. **Service settings**:
   - Service name: `soundscape-backend`.
6. **Runtime configuration**:
   - Port: `8080` (matches the `PORT` default in `backend/main.py` and Docker CMD).
   - Health check path: `/health`.
7. **Environment variables**:
   - Add:
     - `GOOGLE_API_KEY=your_google_api_key_here`
     - `OPENAI_API_KEY=your_openai_api_key_here`
     - (Optional) `PORT=8080` (App Runner will set it, but this is safe.)
8. **Auto scaling & networking**:
   - Leave defaults for now (1–2 instances is fine).
9. Click **Create & deploy**.

App Runner will build and start your container. When it’s ready, you’ll get a public HTTPS URL like:

`https://soundscape-backend-xxxxxxxx.us-east-1.awsapprunner.com`

### 5. Test the AWS Endpoint

From your Mac:

```bash
APP_URL="https://soundscape-backend-xxxxxxxx.us-east-1.awsapprunner.com"

curl -sSL "$APP_URL/health"

curl -sSL "$APP_URL/song?prompt=jazz&latitude=40.35&longitude=-74.66"
```

You should see a JSON response like:

- `song_recommendation` with title/artist/genre/mood
- `audio_base64` (long base64 PCM16 string)
- `location_data`, `weather_data`

If you see an error mentioning `yt-dlp` or `ffmpeg`, check the App Runner logs and verify:
- The Dockerfile has `apt-get install ffmpeg`.
- The container is using this Dockerfile (ECR image built from it).

### 6. Point Lens Studio to AWS

1. Open `Assets/Scripts/BackendClient.ts` in your Lens Studio project.
2. Set `BACKEND_URL` to your App Runner URL:

```ts
static BACKEND_URL: string = "https://soundscape-backend-xxxxxxxx.us-east-1.awsapprunner.com";
```

3. Rebuild / reload the Lens.
4. Trigger music generation; Lens Studio logs should show:
   - A GET request to the AWS URL `/song?...`
   - A non-zero `status` (e.g., 200)
   - A long `audio_base64` field, followed by playback.

### 7. Notes & Troubleshooting

- **Cold starts**: First App Runner request may be slightly slower; this is normal.
- **Costs**: App Runner is pay-as-you-go; consider setting lower concurrency / auto-scaling caps.
- **Updating**:
  - Rebuild and push a new image to ECR with tag `latest`.
  - In App Runner, deploy the new image (or enable automatic deployments).
- **Logs**:
  - App Runner → your service → **Logs** tab shows both build and runtime logs.


