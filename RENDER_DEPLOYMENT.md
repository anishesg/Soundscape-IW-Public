# Render.com Deployment Guide (EASIEST OPTION)

Render.com is the **easiest** platform to deploy your backend with ffmpeg and yt-dlp. It has:
- ✅ Free tier (750 hours/month)
- ✅ Native Docker support (your Dockerfile works perfectly)
- ✅ Automatic HTTPS
- ✅ Simple web interface
- ✅ Environment variables management
- ✅ Automatic deployments from GitHub

## Why Render.com?

1. **Docker Support**: Your existing Dockerfile works out of the box
2. **No Complex Config**: Unlike Railway/AWS, Render is very straightforward
3. **Free Tier**: 750 hours/month free (enough for always-on service)
4. **Automatic HTTPS**: Free SSL certificate included
5. **Easy Updates**: Just push to GitHub, auto-deploys

## Step-by-Step Deployment

### 1. Create Render Account

1. Go to [render.com](https://render.com)
2. Sign up with GitHub (recommended) or email
3. Verify your email

### 2. Create New Web Service

1. In Render dashboard, click **"New +"** → **"Web Service"**
2. Connect your GitHub repository (`soundscape-iw`)
3. Select the repository

### 3. Configure Service

**Basic Settings:**
- **Name**: `soundscape-backend` (or any name you like)
- **Region**: Choose closest to you (e.g., `Oregon (US West)`)
- **Branch**: `main` (or your default branch)
- **Root Directory**: Leave empty (project root)

**Build & Deploy:**
- **Environment**: `Docker`
- **Dockerfile Path**: `Dockerfile` (should auto-detect)
- **Docker Context**: Leave empty (or `.` if needed)

**Advanced Settings:**
- **Docker Command**: Leave empty (uses CMD from Dockerfile)
- **Health Check Path**: `/health`

### 4. Set Environment Variables

In the **Environment** section, add:

```
GOOGLE_API_KEY=your_google_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
PORT=8080
```

**Note**: Render automatically sets `PORT`, but setting it explicitly is safe.

### 5. Deploy

1. Click **"Create Web Service"**
2. Render will:
   - Build your Docker image (installs ffmpeg, nodejs, Python deps)
   - Start the container
   - Give you a URL like: `https://soundscape-backend.onrender.com`

### 6. Get Your URL

Once deployed (takes 5-10 minutes first time):
1. Your service URL will be: `https://soundscape-backend-XXXX.onrender.com`
2. Or you can set a custom name: `https://soundscape-backend.onrender.com`

### 7. Test Your Deployment

```bash
# Health check
curl https://soundscape-backend.onrender.com/health

# Test song endpoint
curl "https://soundscape-backend.onrender.com/song?prompt=jazz&latitude=40.35&longitude=-74.66"
```

### 8. Update Lens Studio Client

Edit `AI Music Gen 2/Assets/Scripts/BackendClient.ts`:

```typescript
static BACKEND_URL: string = "https://soundscape-backend.onrender.com";
```

## Important Notes

### Free Tier Limitations:
- **Sleeps after 15 minutes of inactivity** (wakes up on next request, ~30s delay)
- **750 hours/month free** (enough for always-on if you upgrade)
- **512MB RAM** (should be enough for your backend)

### To Keep Service Always Awake (Free Tier):
- Use a service like [UptimeRobot](https://uptimerobot.com) to ping `/health` every 5 minutes
- Or upgrade to paid plan ($7/month) for always-on

### File Storage:
- Render uses ephemeral storage (files deleted on redeploy)
- Your MP3s are downloaded temporarily, converted, and sent as base64
- This is fine for your use case (no persistent storage needed)

## Troubleshooting

### Build Fails:
- Check logs in Render dashboard
- Ensure Dockerfile is in project root
- Verify all dependencies in requirements.txt

### ffmpeg Not Found:
- Your Dockerfile already installs ffmpeg correctly
- Check build logs to confirm installation

### Service Crashes:
- Check logs in Render dashboard
- Verify environment variables are set
- Check that PORT is being used correctly

### Slow First Request:
- Free tier services "sleep" after inactivity
- First request after sleep takes ~30 seconds to wake up
- Subsequent requests are fast

## Updating Your Deployment

1. Push changes to GitHub
2. Render automatically detects and redeploys
3. Or manually trigger in Render dashboard → "Manual Deploy"

## Cost

- **Free**: 750 hours/month (enough for always-on if you use UptimeRobot)
- **Starter**: $7/month (always-on, 512MB RAM)
- **Standard**: $25/month (always-on, 1GB RAM)

## Alternative: Fly.io (Also Easy)

If Render doesn't work, try Fly.io:

1. Install Fly CLI: `curl -L https://fly.io/install.sh | sh`
2. Login: `fly auth login`
3. Create app: `fly launch` (in project root)
4. Deploy: `fly deploy`

Fly.io is also very easy and has a generous free tier.

---

**Recommendation**: Start with Render.com - it's the easiest and most reliable for your use case.

