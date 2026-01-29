# ⚡ Quick Start - Deploy in 3 Minutes

## Current Status: Waiting for Xcode Command Line Tools

A dialog box should be visible on your screen. **Click "Install"** and wait for it to complete.

---

## Once Installation Completes

### Option 1: Automated Script (Easiest)
```bash
cd "/Users/griffinsweet/Documents/Inspection Repair App"
./deploy.sh
```

This script will:
- ✅ Initialize git
- ✅ Commit all files
- ✅ Create GitHub repository
- ✅ Push code

### Option 2: Manual Commands
```bash
cd "/Users/griffinsweet/Documents/Inspection Repair App"

# Initialize git
git init
git add .
git commit -m "Initial commit - Inspection Repair Analyzer"

# Create GitHub repo (if you have gh CLI installed)
gh repo create inspection-repair-app --public --push --source=.

# Or push to existing repo
git remote add origin https://github.com/YOUR_USERNAME/inspection-repair-app.git
git branch -M main
git push -u origin main
```

---

## Deploy to Render (Final Step)

1. Go to **https://render.com**
2. Click **"Sign in with GitHub"**
3. Click **"New"** → **"Web Service"**
4. Find and select **"inspection-repair-app"**
5. Click **"Create Web Service"** (it auto-detects everything!)
6. Wait 3-5 minutes ☕

**Your app will be live at:** `https://inspection-repair-analyzer.onrender.com`

---

## Test Locally First? (Optional)

```bash
cd "/Users/griffinsweet/Documents/Inspection Repair App"
pip install -r requirements.txt
uvicorn main:app --reload
```

Open: http://localhost:8000

---

## What You're Deploying

🏠 **Inspection Repair Analyzer** - A web app that:
- Accepts PDF/DOCX inspection reports
- Extracts repair items automatically
- Classifies by trade (plumbing, electrical, roofing, etc.)
- Estimates costs based on LA market rates
- Exports to CSV for clients

**Perfect for real estate agents!**

---

## Need Help?

- Check `DEPLOYMENT_GUIDE.md` for detailed troubleshooting
- Or just ask! I'm here to help 😊
