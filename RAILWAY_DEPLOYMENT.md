# Railway Deployment Guide

This guide will help you deploy the Soundscape backend to Railway.

## Prerequisites

1. A Railway account (sign up at [railway.app](https://railway.app))
2. Your API keys ready:
   - `GOOGLE_API_KEY`
   - `OPENAI_API_KEY`

## Step-by-Step Deployment

### 1. Install Railway CLI (Optional but Recommended)

```bash
npm i -g @railway/cli
```

Or use the web interface at [railway.app](https://railway.app)

### 2. Create a New Project on Railway

**Option A: Using Web Interface**
1. Go to [railway.app](https://railway.app)
2. Click "New Project"
3. Select "Deploy from GitHub repo" (recommended) or "Empty Project"

**Option B: Using CLI**
```bash
railway login
railway init
```

### 3. Connect Your Repository

If using GitHub:
1. In Railway dashboard, click "New Project"
2. Select "Deploy from GitHub repo"
3. Choose your repository
4. Railway will automatically detect it's a Python project

### 4. Configure Environment Variables

In the Railway dashboard:
1. Go to your project → Variables tab
2. Add the following environment variables:

```
GOOGLE_API_KEY=your_google_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
PORT=8080
```

**Note:** Railway automatically sets the `PORT` environment variable, but you can set it explicitly if needed.

### 5. Configure Build Settings

Railway should automatically detect:
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** (from Procfile) `cd backend && hypercorn main:app --bind 0.0.0.0:$PORT`

If not detected automatically:
1. Go to Settings → Build & Deploy
2. Set Root Directory: `/` (project root)
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `cd backend && hypercorn main:app --bind 0.0.0.0:$PORT`

### 6. Handle System Dependencies (ffmpeg)

Railway uses Nixpacks which can install system packages. If ffmpeg is not available:

**Option A: Add nixpacks.toml** (already created)
The `nixpacks.toml` file will install ffmpeg automatically.

**Option B: Manual Configuration**
1. Go to Settings → Build & Deploy
2. Add buildpack or use custom Dockerfile if needed

### 7. Deploy

Railway will automatically deploy when you:
- Push to your connected GitHub branch, OR
- Click "Deploy" in the Railway dashboard

### 8. Get Your Domain

Once deployed:
1. Go to your service → Settings → Networking
2. Click "Generate Domain" to get a free Railway domain (e.g., `your-app.up.railway.app`)
3. Or add a custom domain in the same section

## Testing Your Deployment

Once deployed, test your endpoints:

```bash
# Health check
curl https://your-app.up.railway.app/health

# Song endpoint
curl "https://your-app.up.railway.app/song?prompt=jazz&latitude=40.35&longitude=-74.66"
```

## Important Notes

1. **File Storage**: Railway uses an ephemeral filesystem. Downloaded MP3 files will be lost on redeploy. Consider using:
   - Railway's volume storage (paid feature)
   - External storage (S3, etc.)
   - Or stream files directly without saving

2. **Free Tier Limits**:
   - Railway free tier includes $5 credit/month
   - After that, pay-as-you-go pricing applies
   - Monitor usage in the dashboard

3. **Environment Variables**: Never commit `.env.local` to git. Use Railway's environment variables instead.

4. **Logs**: View logs in Railway dashboard → Deployments → View Logs

## Troubleshooting

### Build Fails
- Check logs in Railway dashboard
- Ensure all dependencies in `requirements.txt` are correct
- Verify Python version in `runtime.txt` matches your local version

### App Crashes on Start
- Check environment variables are set correctly
- Verify PORT is being used (Railway sets this automatically)
- Check logs for specific error messages

### ffmpeg Not Found
- Ensure `nixpacks.toml` is in the root directory
- Or add ffmpeg installation to build command

### API Keys Not Working
- Double-check environment variables in Railway dashboard
- Ensure no extra spaces or quotes around values
- Redeploy after adding/changing environment variables

## Updating Your Deployment

1. Push changes to your connected GitHub branch
2. Railway will automatically redeploy
3. Or manually trigger deployment in Railway dashboard

## Cost Optimization

- Use Railway's free tier ($5/month credit)
- Monitor resource usage in dashboard
- Consider optimizing file downloads/storage
- Use Railway's sleep feature for development (free tier)

