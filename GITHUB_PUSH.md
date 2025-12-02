# Push to GitHub - Quick Guide

Your code is committed locally. Follow these steps to push to GitHub:

## Step 1: Create a GitHub Repository

1. Go to [github.com](https://github.com) and sign in
2. Click the "+" icon in the top right → "New repository"
3. Name it (e.g., `soundscape-backend`)
4. **Don't** initialize with README, .gitignore, or license (we already have these)
5. Click "Create repository"

## Step 2: Add Remote and Push

After creating the repository, GitHub will show you commands. Use these:

```bash
cd "/Users/anishkataria/Desktop/soundscape FINAL"

# Add your GitHub repository as remote (replace YOUR_USERNAME and REPO_NAME)
git remote add origin https://github.com/YOUR_USERNAME/REPO_NAME.git

# Push to GitHub
git push -u origin main
```

**Or if you prefer SSH:**
```bash
git remote add origin git@github.com:YOUR_USERNAME/REPO_NAME.git
git push -u origin main
```

## Step 3: Verify

After pushing, refresh your GitHub repository page. You should see all your files including:
- `Procfile`
- `nixpacks.toml`
- `runtime.txt`
- `RAILWAY_DEPLOYMENT.md`
- All backend code

## Next: Deploy to Railway

Once your code is on GitHub:
1. Go to [railway.app](https://railway.app)
2. Create new project → "Deploy from GitHub repo"
3. Select your repository
4. Add environment variables (`GOOGLE_API_KEY`, `OPENAI_API_KEY`)
5. Deploy!

See `RAILWAY_DEPLOYMENT.md` for detailed Railway deployment instructions.

