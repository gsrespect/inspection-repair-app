"""
Inspection Repair Strategy API
Analyzes home inspection reports and extracts repair items with cost estimates.
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from typing import List, Optional
import re
import io
import uuid

# PDF and DOCX processing
import pdfplumber
from docx import Document

app = FastAPI(
    title="Inspection Repair Strategy API",
    description="Analyze home inspection reports and extract repair items",
    version="1.0.0"
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# CLASSIFICATION CONFIGURATION
# ============================================================================

# Trade classification keywords
TRADE_KEYWORDS = {
    "plumbing": [
        "leak", "pipe", "drain", "water heater", "fixture", "faucet", "toilet",
        "sewer", "septic", "plumb", "water supply", "supply line", "shutoff",
        "valve", "copper", "pvc", "galvanized", "water pressure", "hot water",
        "garbage disposal", "p-trap", "overflow", "bathtub", "shower", "sink"
    ],
    "electrical": [
        "panel", "breaker", "outlet", "wiring", "gfci", "electrical", "circuit",
        "receptacle", "switch", "junction box", "wire", "volt", "amp", "ground",
        "arc fault", "afci", "smoke detector", "carbon monoxide", "light fixture",
        "ceiling fan", "doorbell", "220v", "240v", "subpanel", "service panel"
    ],
    "roofing": [
        "shingle", "flashing", "roof leak", "roof", "gutter", "downspout",
        "fascia", "soffit", "eave", "ridge", "valley", "chimney cap", "vent boot",
        "skylight", "tile roof", "metal roof", "membrane", "tar", "flat roof"
    ],
    "hvac": [
        "furnace", "ac", "condenser", "duct", "hvac", "air conditioning",
        "heating", "cooling", "thermostat", "heat pump", "compressor", "coil",
        "evaporator", "blower", "air filter", "ventilation", "return air",
        "supply vent", "refrigerant", "mini split", "package unit"
    ],
    "pest": [
        "termite", "rodent", "infestation", "pest", "insect", "ant", "roach",
        "cockroach", "mice", "mouse", "rat", "bee", "wasp", "spider", "wood rot",
        "wood damage", "drywood", "subterranean", "fumigation", "exterminator"
    ],
    "structural": [
        "foundation", "crack", "settlement", "structural", "beam", "joist",
        "load bearing", "footing", "slab", "pier", "retaining wall", "crawlspace",
        "basement", "floor framing", "ceiling framing", "wall framing", "header"
    ],
    "general_contractor": [
        "drywall", "paint", "door", "window", "cabinet", "countertop", "flooring",
        "tile", "carpet", "hardwood", "laminate", "trim", "baseboard", "caulk",
        "grout", "siding", "stucco", "exterior", "interior", "fence", "deck",
        "patio", "garage door", "weather stripping", "insulation"
    ]
}

# Category classification keywords
CATEGORY_KEYWORDS = {
    "mandatory": [
        "must", "required", "safety", "code violation", "immediate", "hazard",
        "danger", "urgent", "critical", "necessary", "essential", "needs repair",
        "needs replacement", "failed", "defective", "inoperable", "not functioning",
        "fire hazard", "health hazard", "unsafe", "improper", "missing", "damaged"
    ],
    "optional": [
        "recommended", "consider", "upgrade", "cosmetic", "suggest", "could",
        "may want", "optional", "enhancement", "improvement", "worn", "aging",
        "older", "dated", "at end of life", "showing wear", "minor"
    ],
    "recommendation": [
        "monitor", "observe", "future", "watch", "keep an eye", "periodic",
        "maintenance", "routine", "annual", "seasonal", "preventive", "typical",
        "normal wear", "acceptable", "functional", "adequate", "satisfactory"
    ]
}

# Priority keywords
PRIORITY_KEYWORDS = {
    "high": [
        "immediate", "urgent", "critical", "safety", "hazard", "danger",
        "fire", "health", "code violation", "failed", "inoperable", "leak",
        "flooding", "electrical shock", "gas leak", "structural"
    ],
    "medium": [
        "should", "needs", "required", "repair", "replace", "fix", "address",
        "defective", "damaged", "worn", "deteriorated", "corroded"
    ],
    "low": [
        "monitor", "cosmetic", "minor", "routine", "maintenance", "consider",
        "optional", "upgrade", "future", "acceptable", "typical"
    ]
}

# Cost estimation patterns and defaults by trade
COST_RANGES = {
    "plumbing": {"min": 150, "max": 500, "major_min": 500, "major_max": 3000},
    "electrical": {"min": 150, "max": 400, "major_min": 400, "major_max": 2500},
    "roofing": {"min": 300, "max": 1000, "major_min": 1000, "major_max": 15000},
    "hvac": {"min": 150, "max": 500, "major_min": 500, "major_max": 8000},
    "pest": {"min": 200, "max": 600, "major_min": 600, "major_max": 5000},
    "structural": {"min": 500, "max": 2000, "major_min": 2000, "major_max": 25000},
    "general_contractor": {"min": 100, "max": 400, "major_min": 400, "major_max": 3000}
}

# Keywords that indicate major work
MAJOR_WORK_KEYWORDS = [
    "replace", "replacement", "install", "new", "complete", "full",
    "entire", "system", "re-roof", "rewire", "repipe"
]

# ============================================================================
# TEXT EXTRACTION FUNCTIONS
# ============================================================================

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from a PDF file using pdfplumber."""
    text_content = []
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_content.append(page_text)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error reading PDF: {str(e)}"
        )
    return "\n".join(text_content)


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from a DOCX file."""
    text_content = []
    try:
        doc = Document(io.BytesIO(file_bytes))
        for para in doc.paragraphs:
            if para.text.strip():
                text_content.append(para.text)
        # Also extract from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    text_content.append(row_text)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error reading DOCX: {str(e)}"
        )
    return "\n".join(text_content)


# ============================================================================
# CLASSIFICATION FUNCTIONS
# ============================================================================

def classify_trade(text: str) -> str:
    """Determine the trade category for a text snippet."""
    text_lower = text.lower()
    scores = {}

    for trade, keywords in TRADE_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword in text_lower)
        if score > 0:
            scores[trade] = score

    if scores:
        return max(scores, key=scores.get)
    return "general_contractor"


def classify_category(text: str) -> str:
    """Determine if repair is mandatory, optional, or recommendation."""
    text_lower = text.lower()
    scores = {"mandatory": 0, "optional": 0, "recommendation": 0}

    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text_lower:
                scores[category] += 1

    # If no clear category, default based on context
    if all(v == 0 for v in scores.values()):
        # Check for action words that suggest mandatory
        if any(word in text_lower for word in ["repair", "fix", "replace", "install"]):
            return "mandatory"
        return "recommendation"

    return max(scores, key=scores.get)


def classify_priority(text: str, category: str) -> str:
    """Determine priority level based on text and category."""
    text_lower = text.lower()

    # High priority check
    if any(keyword in text_lower for keyword in PRIORITY_KEYWORDS["high"]):
        return "high"

    # If mandatory category, default to at least medium
    if category == "mandatory":
        if any(keyword in text_lower for keyword in PRIORITY_KEYWORDS["medium"]):
            return "medium"
        return "medium"

    # Low priority check
    if any(keyword in text_lower for keyword in PRIORITY_KEYWORDS["low"]):
        return "low"

    # Default to medium
    return "medium"


def extract_cost(text: str, trade: str, is_major: bool) -> tuple:
    """Extract cost range from text or estimate based on trade."""
    # Try to find explicit dollar amounts in text
    # Patterns: $1,500, $1500, $1,500-$2,000, $1500 to $2000
    dollar_pattern = r'\$[\d,]+(?:\.\d{2})?'
    amounts = re.findall(dollar_pattern, text)

    if amounts:
        # Parse found amounts
        parsed = []
        for amt in amounts:
            try:
                value = float(amt.replace('$', '').replace(',', ''))
                parsed.append(value)
            except:
                pass

        if len(parsed) >= 2:
            return min(parsed), max(parsed)
        elif len(parsed) == 1:
            # Single amount - create range
            value = parsed[0]
            return value * 0.8, value * 1.2

    # Estimate based on trade and work type
    cost_range = COST_RANGES.get(trade, COST_RANGES["general_contractor"])

    if is_major:
        return cost_range["major_min"], cost_range["major_max"]
    else:
        return cost_range["min"], cost_range["max"]


def is_major_work(text: str) -> bool:
    """Check if the repair description indicates major work."""
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in MAJOR_WORK_KEYWORDS)


def parse_inspection_items(text: str, source_file: str) -> List[dict]:
    """
    Parse inspection report text and extract individual repair items.
    Returns a list of classified items with cost estimates.
    """
    items = []

    # Split text into potential items
    # Look for numbered items, bullet points, or line-separated items
    patterns = [
        r'^\d+[.)]\s*(.+?)(?=^\d+[.)]|\Z)',  # Numbered: 1. or 1)
        r'^[•●○■□▪▫-]\s*(.+?)(?=^[•●○■□▪▫-]|\Z)',  # Bullets
        r'^(?:Item|Issue|Finding|Concern|Recommendation):\s*(.+?)(?=^(?:Item|Issue|Finding|Concern|Recommendation):|\Z)',
    ]

    # Try to find structured items first
    found_items = []

    # Split by common delimiters
    lines = text.split('\n')
    current_item = []

    for line in lines:
        line = line.strip()
        if not line:
            if current_item:
                found_items.append(' '.join(current_item))
                current_item = []
            continue

        # Check if this looks like a new item
        is_new_item = (
            re.match(r'^\d+[.)]\s', line) or
            re.match(r'^[•●○■□▪▫-]\s', line) or
            re.match(r'^(?:Item|Issue|Finding|Concern|Deficiency|Recommendation):', line, re.I)
        )

        if is_new_item and current_item:
            found_items.append(' '.join(current_item))
            current_item = []

        # Clean the line
        cleaned = re.sub(r'^[\d.)\-•●○■□▪▫]+\s*', '', line)
        cleaned = re.sub(r'^(?:Item|Issue|Finding|Concern|Deficiency|Recommendation):\s*', '', cleaned, flags=re.I)

        if cleaned:
            current_item.append(cleaned)

    # Don't forget the last item
    if current_item:
        found_items.append(' '.join(current_item))

    # If we found very few items, try splitting by sentences that mention repairs
    if len(found_items) < 3:
        repair_keywords = ['repair', 'replace', 'fix', 'install', 'recommend',
                          'should', 'must', 'need', 'require', 'consider']
        sentences = re.split(r'(?<=[.!?])\s+', text)
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 20 and any(kw in sentence.lower() for kw in repair_keywords):
                if sentence not in found_items:
                    found_items.append(sentence)

    # Process each found item
    for idx, item_text in enumerate(found_items):
        if len(item_text) < 10:  # Skip very short items
            continue

        trade = classify_trade(item_text)
        category = classify_category(item_text)
        priority = classify_priority(item_text, category)
        major = is_major_work(item_text)
        cost_min, cost_max = extract_cost(item_text, trade, major)

        items.append({
            "id": str(uuid.uuid4())[:8],
            "trade": trade,
            "category": category,
            "priority": priority,
            "description": item_text[:500],  # Limit description length
            "cost_min": round(cost_min, 2),
            "cost_max": round(cost_max, 2),
            "source_file": source_file
        })

    return items


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """Serve the main HTML interface."""
    return HTML_TEMPLATE


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "1.0.0"}


@app.post("/api/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    """
    Upload and analyze inspection report files.
    Accepts PDF and DOCX files.
    Returns classified repair items with cost estimates.
    """
    all_items = []
    errors = []

    for file in files:
        filename = file.filename or "unknown"
        file_ext = filename.lower().split('.')[-1] if '.' in filename else ''

        try:
            content = await file.read()

            if file_ext == 'pdf':
                text = extract_text_from_pdf(content)
            elif file_ext in ['docx', 'doc']:
                text = extract_text_from_docx(content)
            elif file_ext == 'txt':
                text = content.decode('utf-8', errors='ignore')
            else:
                errors.append({
                    "file": filename,
                    "error": f"Unsupported file type: {file_ext}. Use PDF, DOCX, or TXT."
                })
                continue

            if not text.strip():
                errors.append({
                    "file": filename,
                    "error": "Could not extract text from file. It may be scanned/image-based."
                })
                continue

            items = parse_inspection_items(text, filename)
            all_items.extend(items)

        except HTTPException:
            raise
        except Exception as e:
            errors.append({
                "file": filename,
                "error": str(e)
            })

    # Calculate totals
    mandatory_min = sum(item['cost_min'] for item in all_items if item['category'] == 'mandatory')
    mandatory_max = sum(item['cost_max'] for item in all_items if item['category'] == 'mandatory')
    optional_min = sum(item['cost_min'] for item in all_items if item['category'] == 'optional')
    optional_max = sum(item['cost_max'] for item in all_items if item['category'] == 'optional')
    recommendation_min = sum(item['cost_min'] for item in all_items if item['category'] == 'recommendation')
    recommendation_max = sum(item['cost_max'] for item in all_items if item['category'] == 'recommendation')

    return {
        "items": all_items,
        "totals": {
            "mandatory": {"min": round(mandatory_min, 2), "max": round(mandatory_max, 2)},
            "optional": {"min": round(optional_min, 2), "max": round(optional_max, 2)},
            "recommendation": {"min": round(recommendation_min, 2), "max": round(recommendation_max, 2)},
            "grand_total": {
                "min": round(mandatory_min + optional_min + recommendation_min, 2),
                "max": round(mandatory_max + optional_max + recommendation_max, 2)
            }
        },
        "summary": {
            "total_items": len(all_items),
            "by_category": {
                "mandatory": len([i for i in all_items if i['category'] == 'mandatory']),
                "optional": len([i for i in all_items if i['category'] == 'optional']),
                "recommendation": len([i for i in all_items if i['category'] == 'recommendation'])
            },
            "by_trade": {
                trade: len([i for i in all_items if i['trade'] == trade])
                for trade in set(i['trade'] for i in all_items)
            }
        },
        "errors": errors if errors else None
    }


# ============================================================================
# HTML FRONTEND TEMPLATE
# ============================================================================

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Inspection Repair Analyzer</title>
    <style>
        :root {
            --primary: #2563eb;
            --primary-dark: #1d4ed8;
            --success: #16a34a;
            --warning: #ca8a04;
            --danger: #dc2626;
            --gray-50: #f9fafb;
            --gray-100: #f3f4f6;
            --gray-200: #e5e7eb;
            --gray-300: #d1d5db;
            --gray-500: #6b7280;
            --gray-700: #374151;
            --gray-900: #111827;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: var(--gray-100);
            color: var(--gray-900);
            line-height: 1.5;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }

        header {
            background: white;
            padding: 20px;
            border-radius: 12px;
            margin-bottom: 20px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }

        h1 {
            font-size: 1.75rem;
            color: var(--gray-900);
            margin-bottom: 8px;
        }

        .subtitle {
            color: var(--gray-500);
            font-size: 0.95rem;
        }

        /* Upload Zone */
        .upload-zone {
            background: white;
            border: 2px dashed var(--gray-300);
            border-radius: 12px;
            padding: 40px;
            text-align: center;
            cursor: pointer;
            transition: all 0.2s;
            margin-bottom: 20px;
        }

        .upload-zone:hover, .upload-zone.dragover {
            border-color: var(--primary);
            background: var(--gray-50);
        }

        .upload-icon {
            font-size: 48px;
            margin-bottom: 16px;
        }

        .upload-text {
            font-size: 1.1rem;
            color: var(--gray-700);
            margin-bottom: 8px;
        }

        .upload-hint {
            font-size: 0.875rem;
            color: var(--gray-500);
        }

        #fileInput {
            display: none;
        }

        /* File List */
        .file-list {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 16px;
        }

        .file-tag {
            background: var(--gray-100);
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 0.875rem;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .file-tag .remove {
            cursor: pointer;
            color: var(--gray-500);
            font-weight: bold;
        }

        .file-tag .remove:hover {
            color: var(--danger);
        }

        /* Analyze Button */
        .analyze-btn {
            background: var(--primary);
            color: white;
            border: none;
            padding: 12px 32px;
            border-radius: 8px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.2s;
            margin-top: 16px;
        }

        .analyze-btn:hover {
            background: var(--primary-dark);
        }

        .analyze-btn:disabled {
            background: var(--gray-300);
            cursor: not-allowed;
        }

        /* Loading State */
        .loading {
            display: none;
            text-align: center;
            padding: 40px;
        }

        .loading.active {
            display: block;
        }

        .spinner {
            width: 40px;
            height: 40px;
            border: 3px solid var(--gray-200);
            border-top-color: var(--primary);
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 16px;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }

        /* Results Section */
        .results {
            display: none;
        }

        .results.active {
            display: block;
        }

        /* Summary Cards */
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 20px;
        }

        .summary-card {
            background: white;
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }

        .summary-card.mandatory {
            border-left: 4px solid var(--danger);
        }

        .summary-card.optional {
            border-left: 4px solid var(--warning);
        }

        .summary-card.recommendation {
            border-left: 4px solid var(--success);
        }

        .summary-card.total {
            border-left: 4px solid var(--primary);
        }

        .summary-label {
            font-size: 0.875rem;
            color: var(--gray-500);
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 8px;
        }

        .summary-value {
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--gray-900);
        }

        .summary-count {
            font-size: 0.875rem;
            color: var(--gray-500);
            margin-top: 4px;
        }

        /* Filters */
        .filters {
            background: white;
            padding: 16px 20px;
            border-radius: 12px;
            margin-bottom: 20px;
            display: flex;
            flex-wrap: wrap;
            gap: 16px;
            align-items: center;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }

        .filter-group {
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .filter-label {
            font-size: 0.875rem;
            color: var(--gray-500);
            font-weight: 500;
        }

        select {
            padding: 8px 12px;
            border: 1px solid var(--gray-300);
            border-radius: 6px;
            font-size: 0.875rem;
            background: white;
            min-width: 150px;
        }

        /* Results Table */
        .table-container {
            background: white;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        th {
            background: var(--gray-50);
            padding: 14px 16px;
            text-align: left;
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--gray-500);
            font-weight: 600;
            border-bottom: 1px solid var(--gray-200);
        }

        td {
            padding: 14px 16px;
            border-bottom: 1px solid var(--gray-100);
            font-size: 0.875rem;
            vertical-align: top;
        }

        tr:hover {
            background: var(--gray-50);
        }

        .description-cell {
            max-width: 400px;
        }

        /* Badges */
        .badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: capitalize;
        }

        .badge.mandatory { background: #fef2f2; color: var(--danger); }
        .badge.optional { background: #fefce8; color: var(--warning); }
        .badge.recommendation { background: #f0fdf4; color: var(--success); }

        .badge.high { background: #fef2f2; color: var(--danger); }
        .badge.medium { background: #fefce8; color: var(--warning); }
        .badge.low { background: #f0fdf4; color: var(--success); }

        .trade-badge {
            background: var(--gray-100);
            color: var(--gray-700);
        }

        /* Cost Range */
        .cost-range {
            font-weight: 600;
            white-space: nowrap;
        }

        /* Source File */
        .source-file {
            color: var(--gray-500);
            font-size: 0.75rem;
            max-width: 150px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        /* Export Button */
        .export-btn {
            background: var(--success);
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 6px;
            font-size: 0.875rem;
            font-weight: 600;
            cursor: pointer;
            margin-left: auto;
        }

        .export-btn:hover {
            background: #15803d;
        }

        /* Error Message */
        .error-message {
            background: #fef2f2;
            color: var(--danger);
            padding: 16px;
            border-radius: 8px;
            margin-bottom: 20px;
        }

        /* Empty State */
        .empty-state {
            text-align: center;
            padding: 60px 20px;
            color: var(--gray-500);
        }

        /* Responsive */
        @media (max-width: 768px) {
            .container { padding: 12px; }
            .upload-zone { padding: 24px; }
            .filters { flex-direction: column; align-items: stretch; }
            .filter-group { justify-content: space-between; }
            .table-container { overflow-x: auto; }
            table { min-width: 800px; }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🏠 Inspection Repair Analyzer</h1>
            <p class="subtitle">Upload inspection reports to extract and categorize repair items with cost estimates</p>
        </header>

        <div class="upload-zone" id="uploadZone">
            <div class="upload-icon">📄</div>
            <div class="upload-text">Drop inspection reports here or click to browse</div>
            <div class="upload-hint">Supports PDF, DOCX, and TXT files</div>
            <input type="file" id="fileInput" multiple accept=".pdf,.docx,.doc,.txt">
            <div class="file-list" id="fileList"></div>
            <button class="analyze-btn" id="analyzeBtn" disabled>Analyze Reports</button>
        </div>

        <div class="loading" id="loading">
            <div class="spinner"></div>
            <div>Analyzing inspection reports...</div>
        </div>

        <div class="results" id="results">
            <div class="summary-grid" id="summaryGrid"></div>

            <div class="filters">
                <div class="filter-group">
                    <span class="filter-label">Trade:</span>
                    <select id="filterTrade">
                        <option value="">All Trades</option>
                    </select>
                </div>
                <div class="filter-group">
                    <span class="filter-label">Category:</span>
                    <select id="filterCategory">
                        <option value="">All Categories</option>
                        <option value="mandatory">Mandatory</option>
                        <option value="optional">Optional</option>
                        <option value="recommendation">Recommendation</option>
                    </select>
                </div>
                <div class="filter-group">
                    <span class="filter-label">Priority:</span>
                    <select id="filterPriority">
                        <option value="">All Priorities</option>
                        <option value="high">High</option>
                        <option value="medium">Medium</option>
                        <option value="low">Low</option>
                    </select>
                </div>
                <button class="export-btn" id="exportBtn">📥 Export CSV</button>
            </div>

            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>Trade</th>
                            <th>Category</th>
                            <th>Priority</th>
                            <th>Description</th>
                            <th>Cost Range</th>
                            <th>Source</th>
                        </tr>
                    </thead>
                    <tbody id="resultsTable"></tbody>
                </table>
            </div>
        </div>
    </div>

    <script>
        // State
        let selectedFiles = [];
        let analysisData = null;

        // DOM Elements
        const uploadZone = document.getElementById('uploadZone');
        const fileInput = document.getElementById('fileInput');
        const fileList = document.getElementById('fileList');
        const analyzeBtn = document.getElementById('analyzeBtn');
        const loading = document.getElementById('loading');
        const results = document.getElementById('results');
        const summaryGrid = document.getElementById('summaryGrid');
        const resultsTable = document.getElementById('resultsTable');
        const filterTrade = document.getElementById('filterTrade');
        const filterCategory = document.getElementById('filterCategory');
        const filterPriority = document.getElementById('filterPriority');
        const exportBtn = document.getElementById('exportBtn');

        // Upload Zone Events
        uploadZone.addEventListener('click', (e) => {
            if (e.target !== analyzeBtn) {
                fileInput.click();
            }
        });

        uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadZone.classList.add('dragover');
        });

        uploadZone.addEventListener('dragleave', () => {
            uploadZone.classList.remove('dragover');
        });

        uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadZone.classList.remove('dragover');
            handleFiles(e.dataTransfer.files);
        });

        fileInput.addEventListener('change', (e) => {
            handleFiles(e.target.files);
        });

        function handleFiles(files) {
            for (const file of files) {
                const ext = file.name.split('.').pop().toLowerCase();
                if (['pdf', 'docx', 'doc', 'txt'].includes(ext)) {
                    if (!selectedFiles.find(f => f.name === file.name)) {
                        selectedFiles.push(file);
                    }
                }
            }
            updateFileList();
        }

        function updateFileList() {
            fileList.innerHTML = selectedFiles.map((file, idx) => `
                <div class="file-tag">
                    📄 ${file.name}
                    <span class="remove" data-idx="${idx}">×</span>
                </div>
            `).join('');

            fileList.querySelectorAll('.remove').forEach(btn => {
                btn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    selectedFiles.splice(parseInt(e.target.dataset.idx), 1);
                    updateFileList();
                });
            });

            analyzeBtn.disabled = selectedFiles.length === 0;
        }

        // Analyze Button
        analyzeBtn.addEventListener('click', async () => {
            if (selectedFiles.length === 0) return;

            loading.classList.add('active');
            results.classList.remove('active');

            const formData = new FormData();
            selectedFiles.forEach(file => formData.append('files', file));

            try {
                const response = await fetch('/api/upload', {
                    method: 'POST',
                    body: formData
                });

                if (!response.ok) {
                    throw new Error('Analysis failed');
                }

                analysisData = await response.json();
                displayResults(analysisData);
            } catch (error) {
                alert('Error analyzing files: ' + error.message);
            } finally {
                loading.classList.remove('active');
            }
        });

        // Display Results
        function displayResults(data) {
            // Summary Cards
            summaryGrid.innerHTML = `
                <div class="summary-card mandatory">
                    <div class="summary-label">Mandatory Repairs</div>
                    <div class="summary-value">$${formatNumber(data.totals.mandatory.min)} - $${formatNumber(data.totals.mandatory.max)}</div>
                    <div class="summary-count">${data.summary.by_category.mandatory || 0} items</div>
                </div>
                <div class="summary-card optional">
                    <div class="summary-label">Optional Repairs</div>
                    <div class="summary-value">$${formatNumber(data.totals.optional.min)} - $${formatNumber(data.totals.optional.max)}</div>
                    <div class="summary-count">${data.summary.by_category.optional || 0} items</div>
                </div>
                <div class="summary-card recommendation">
                    <div class="summary-label">Recommendations</div>
                    <div class="summary-value">$${formatNumber(data.totals.recommendation.min)} - $${formatNumber(data.totals.recommendation.max)}</div>
                    <div class="summary-count">${data.summary.by_category.recommendation || 0} items</div>
                </div>
                <div class="summary-card total">
                    <div class="summary-label">Grand Total</div>
                    <div class="summary-value">$${formatNumber(data.totals.grand_total.min)} - $${formatNumber(data.totals.grand_total.max)}</div>
                    <div class="summary-count">${data.summary.total_items} total items</div>
                </div>
            `;

            // Populate trade filter
            const trades = Object.keys(data.summary.by_trade || {});
            filterTrade.innerHTML = '<option value="">All Trades</option>' +
                trades.map(t => `<option value="${t}">${formatTrade(t)}</option>`).join('');

            // Show results
            results.classList.add('active');
            renderTable(data.items);
        }

        function renderTable(items) {
            const trade = filterTrade.value;
            const category = filterCategory.value;
            const priority = filterPriority.value;

            const filtered = items.filter(item => {
                if (trade && item.trade !== trade) return false;
                if (category && item.category !== category) return false;
                if (priority && item.priority !== priority) return false;
                return true;
            });

            if (filtered.length === 0) {
                resultsTable.innerHTML = `
                    <tr>
                        <td colspan="6" class="empty-state">No items match the current filters</td>
                    </tr>
                `;
                return;
            }

            resultsTable.innerHTML = filtered.map(item => `
                <tr>
                    <td><span class="badge trade-badge">${formatTrade(item.trade)}</span></td>
                    <td><span class="badge ${item.category}">${item.category}</span></td>
                    <td><span class="badge ${item.priority}">${item.priority}</span></td>
                    <td class="description-cell">${escapeHtml(item.description)}</td>
                    <td class="cost-range">$${formatNumber(item.cost_min)} - $${formatNumber(item.cost_max)}</td>
                    <td class="source-file" title="${escapeHtml(item.source_file)}">${escapeHtml(item.source_file)}</td>
                </tr>
            `).join('');
        }

        // Filters
        filterTrade.addEventListener('change', () => renderTable(analysisData.items));
        filterCategory.addEventListener('change', () => renderTable(analysisData.items));
        filterPriority.addEventListener('change', () => renderTable(analysisData.items));

        // Export CSV
        exportBtn.addEventListener('click', () => {
            if (!analysisData) return;

            const headers = ['Trade', 'Category', 'Priority', 'Description', 'Cost Min', 'Cost Max', 'Source File'];
            const rows = analysisData.items.map(item => [
                item.trade,
                item.category,
                item.priority,
                '"' + item.description.replace(/"/g, '""') + '"',
                item.cost_min,
                item.cost_max,
                item.source_file
            ]);

            const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\\n');
            const blob = new Blob([csv], { type: 'text/csv' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'inspection-repairs.csv';
            a.click();
            URL.revokeObjectURL(url);
        });

        // Helpers
        function formatNumber(num) {
            return num.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
        }

        function formatTrade(trade) {
            return trade.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
        }

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
    </script>
</body>
</html>
"""

# ============================================================================
# RUN SERVER
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
