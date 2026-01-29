# 🚀 Deployment Guide - Inspection Repair Analyzer

## Prerequisites
Your macOS system needs Xcode Command Line Tools for git. Install them first:

```bash
xcode-select --install
```

Click "Install" in the dialog that appears, wait for it to complete (5-10 minutes), then proceed.

---

## Step 1: Initialize Git & Push to GitHub

Once Xcode tools are installed, run these commands:

```bash
cd "/Users/griffinsweet/Documents/Inspection Repair App"

# Initialize git repository
git init

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit - Inspection Repair Analyzer"

# Create GitHub repository and push
gh repo create inspection-repair-app --public --push --source=.
```

**Alternative if `gh` CLI is not installed:**

1. Go to https://github.com/new
2. Name it: `inspection-repair-app`
3. Make it Public
4. Don't initialize with README (we already have files)
5. Click "Create repository"
6. Then run:

```bash
git remote add origin https://github.com/YOUR_USERNAME/inspection-repair-app.git
git branch -M main
git push -u origin main
```

---

## Step 2: Deploy to Render

### Option A: Automatic Deployment (Recommended)

1. Go to https://render.com
2. Sign in with GitHub
3. Click **"New"** → **"Web Service"**
4. Click **"Connect account"** if needed to authorize Render to access GitHub
5. Find and select **"inspection-repair-app"** repository
6. Render will auto-detect the `render.yaml` configuration
7. Click **"Create Web Service"**
8. Wait 3-5 minutes for deployment

Your app will be live at: `https://inspection-repair-analyzer.onrender.com`

### Option B: Manual Configuration (if auto-detect fails)

1. Follow steps 1-5 above
2. If Render doesn't auto-detect, manually configure:
   - **Name:** `inspection-repair-analyzer`
   - **Region:** Choose closest to you (e.g., Oregon USA)
   - **Branch:** `main`
   - **Root Directory:** leave blank
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
3. Click **"Create Web Service"**

---

## Step 3: Test Your Deployed App

1. Once deployment completes, Render will show you the URL
2. Click the URL to open your app
3. Test by uploading a sample inspection report (PDF or DOCX)
4. Verify it extracts items and shows cost estimates

---

## Local Testing (Before Deployment)

Want to test locally first?

```bash
cd "/Users/griffinsweet/Documents/Inspection Repair App"

# Install dependencies
pip install -r requirements.txt

# Run server
uvicorn main:app --reload
```

Then open: http://localhost:8000

---

## Troubleshooting

### Git not working
- Make sure Xcode Command Line Tools are fully installed
- Run: `xcode-select -p` (should show a path)
- If not: `xcode-select --install`

### Render build fails
- Check logs in Render dashboard
- Verify all files were pushed to GitHub
- Python version should be 3.11+

### App loads but crashes on file upload
- Check Render logs for Python errors
- Free tier may be slow - give it 30-60 seconds on first upload
- Verify file is a valid PDF/DOCX with extractable text

---

## What's Included

✅ FastAPI backend with PDF/DOCX parsing
✅ Machine learning-style classification (trade, category, priority)
✅ Cost estimation based on LA market rates
✅ Responsive frontend with drag & drop
✅ Filter by trade, category, priority
✅ Export to CSV
✅ Docker support
✅ Render auto-deploy configuration

---

## Next Steps After Deployment

1. **Custom Domain**: In Render, go to Settings → Custom Domain
2. **Environment Variables**: Add any API keys if you expand features
3. **Monitoring**: Render provides basic metrics on free tier
4. **Upgrades**:
   - Add OCR for scanned PDFs (pytesseract)
   - Integrate with OpenAI for better classification
   - Add user authentication
   - Store analysis history in database

---

## Support

Issues? Check:
- GitHub repo README
- Render logs (Dashboard → Logs)
- FastAPI docs at your-url.onrender.com/docs

Happy analyzing! 🏠
