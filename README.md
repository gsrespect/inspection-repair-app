# 🏠 Inspection Repair Analyzer

A web app for real estate agents to analyze home inspection reports and extract repair items with cost estimates.

## Features
- Drag & drop PDF/DOCX upload
- Auto-classifies by Trade, Category, Priority
- Cost estimation
- Filter and export to CSV

## Local Development
```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

## Deploy to Render
Push to GitHub, connect to Render, auto-deploys.
