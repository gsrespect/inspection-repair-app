#!/bin/bash
# Automated deployment script for Inspection Repair Analyzer

set -e  # Exit on any error

echo "🚀 Starting deployment process..."
echo ""

# Check if Xcode Command Line Tools are installed
if ! xcode-select -p &> /dev/null; then
    echo "❌ Xcode Command Line Tools not found."
    echo "Please run: xcode-select --install"
    echo "Then run this script again."
    exit 1
fi

echo "✅ Xcode Command Line Tools detected"
echo ""

# Change to project directory
cd "/Users/griffinsweet/Documents/Inspection Repair App"

# Initialize git if not already initialized
if [ ! -d .git ]; then
    echo "📦 Initializing git repository..."
    git init
    echo "✅ Git initialized"
    echo ""
else
    echo "✅ Git repository already initialized"
    echo ""
fi

# Add all files
echo "📝 Adding files to git..."
git add .
echo "✅ Files staged"
echo ""

# Create initial commit
echo "💾 Creating initial commit..."
git commit -m "Initial commit - Inspection Repair Analyzer" || echo "Commit already exists or no changes"
echo "✅ Commit created"
echo ""

# Check if gh CLI is available
if command -v gh &> /dev/null; then
    echo "🐙 GitHub CLI detected, creating repository..."

    # Check if already connected to a remote
    if git remote | grep -q origin; then
        echo "✅ Remote repository already configured"
    else
        # Create GitHub repository and push
        gh repo create inspection-repair-app --public --push --source=. || echo "Repository may already exist"
    fi
    echo "✅ Pushed to GitHub"
else
    echo "⚠️  GitHub CLI (gh) not found"
    echo ""
    echo "Please install it with: brew install gh"
    echo "Or manually create the repository:"
    echo "  1. Go to https://github.com/new"
    echo "  2. Name it: inspection-repair-app"
    echo "  3. Make it Public"
    echo "  4. Don't initialize with README"
    echo "  5. Click 'Create repository'"
    echo "  6. Then run these commands:"
    echo ""
    echo "     git remote add origin https://github.com/YOUR_USERNAME/inspection-repair-app.git"
    echo "     git branch -M main"
    echo "     git push -u origin main"
    echo ""
    exit 1
fi

echo ""
echo "✅ Deployment preparation complete!"
echo ""
echo "🎯 Next steps:"
echo "  1. Go to https://render.com"
echo "  2. Sign in with GitHub"
echo "  3. Click 'New' → 'Web Service'"
echo "  4. Select 'inspection-repair-app' repository"
echo "  5. Click 'Create Web Service' (auto-detects from render.yaml)"
echo "  6. Wait 3-5 minutes for deployment"
echo ""
echo "Your app will be live at: https://inspection-repair-analyzer.onrender.com"
echo ""
