import os
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, black
from reportlab.lib.utils import ImageReader
from reportlab.lib.pdfencrypt import StandardEncryption

from sqlalchemy.orm import Session
from app.database.db import SessionLocal
from app.models.space import Space
from app.models.material_used import MaterialUsed
from app.models.material import Material

# ==========================================================
# PATHS
# ==========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "pdf_assets")

LOGO_PATH = os.path.join(ASSETS_DIR, "logo.png")
WATERMARK_PATH = os.path.join(ASSETS_DIR, "watermark.png")

# ==========================================================
# BRAND CONFIG
# ==========================================================

FIRM_NAME = "Architectique Interiors"
TAGLINE = "Architecture | Interiors | Construction"
GSTIN = "37AROPC7236M1ZA"
PHONE = "94932 55544 | 83310 55544"
EMAIL = "architectique.sumanth@gmail.com"
WEBSITE = "www.architectiqueinteriors.com"

BANK_DETAILS = {
    "Account Name": "Architectique Interiors",
    "Bank": "HDFC Bank",
    "Account No": "XXXXXX1234",
    "IFSC": "HDFC0000123",
    "Branch": "Madhapur"
}

# ==========================================================
# THEMES
# ==========================================================

THEMES = {
    "luxury": {
        "primary": HexColor("#C9A24D"),
        "text": HexColor("#2B2B2B"),
        "watermark_alpha": 0.06
    },
    "minimal": {
        "primary": HexColor("#444444"),
        "text": black,
        "watermark_alpha": 0.04
    },
    "corporate": {
        "primary": HexColor("#0A3D62"),
        "text": black,
        "watermark_alpha": 0.05
    },
    "dark": {
        "primary": HexColor("#FFFFFF"),
        "text": HexColor("#FFFFFF"),
        "watermark_alpha": 0.10
    }
}

# ==========================================================
# GRID SYSTEM (BASELINE RHYTHM)
# ==========================================================

PAGE_WIDTH, PAGE_HEIGHT = A4

LEFT = 60
RIGHT = PAGE_WIDTH - 60
TOP = PAGE_HEIGHT - 60
BOTTOM = 70

BASELINE = 14  # 🔒 single source of vertical rhythm

def snap(y):
    """Snap Y to baseline grid"""
    return y - (y % BASELINE)

# ==========================================================
# DECORATORS
# ==========================================================

def draw_watermark(c, theme):
    if not os.path.exists(WATERMARK_PATH):
        return

    alpha = THEMES[theme]["watermark_alpha"]
    img = ImageReader(WATERMARK_PATH)
    iw, ih = img.getSize()

    scale = 420 / max(iw, ih)  # DPI-safe scaling
    w, h = iw * scale, ih * scale

    c.saveState()
    c.setFillAlpha(alpha)
    c.translate(PAGE_WIDTH / 2, PAGE_HEIGHT / 2)
    c.drawImage(img, -w / 2, -h / 2, w, h, mask="auto")
    c.restoreState()

def draw_header(c, theme):
    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(THEMES[theme]["text"])

    if os.path.exists(LOGO_PATH):
        img = ImageReader(LOGO_PATH)
        iw, ih = img.getSize()
        scale = 120 / iw
        c.drawImage(img, LEFT, TOP - 40, iw * scale, ih * scale, mask="auto")
    else:
        c.drawString(LEFT, TOP - 30, FIRM_NAME)

    c.drawRightString(RIGHT, TOP - 20, FIRM_NAME)
    c.setFont("Helvetica", 9)
    c.drawRightString(RIGHT, TOP - 35, TAGLINE)
    c.drawRightString(RIGHT, TOP - 50, f"GSTIN: {GSTIN}")

    c.setStrokeColor(THEMES[theme]["primary"])
    c.line(LEFT, TOP - 60, RIGHT, TOP - 60)

def draw_footer(c, theme):
    c.setFont("Helvetica", 8)
    c.setFillColor(THEMES[theme]["text"])
    c.drawCentredString(PAGE_WIDTH / 2, 40, f"{PHONE} | {EMAIL} | {WEBSITE}")

# ==========================================================
# PAGE FLOW
# ==========================================================

def new_page(c, theme):
    c.showPage()
    draw_watermark(c, theme)
    draw_header(c, theme)
    return snap(TOP - 80)

def ensure(c, y, lines, theme):
    if y - (lines * BASELINE) < BOTTOM:
        return new_page(c, theme)
    return y

# ==========================================================
# TABLES
# ==========================================================

def draw_table(c, y, title, rows, theme):
    c.setFont("Helvetica-Bold", 11)
    c.drawString(LEFT, y, title)
    y -= BASELINE

    c.setFont("Helvetica", 10)
    for k, v in rows.items():
        y = snap(y)
        c.drawString(LEFT, y, k)
        c.drawRightString(RIGHT, y, str(v))
        y -= BASELINE
    return y - BASELINE

# ==========================================================
# MAIN GENERATOR
# ==========================================================

def generate_project_pdf(project, theme="luxury"):
    theme = theme if theme in THEMES else "luxury"

    db: Session = SessionLocal()
    spaces = db.query(Space).filter(Space.project_id == project.id).all()

    os.makedirs("generated_pdfs", exist_ok=True)
    path = f"generated_pdfs/quotation_project_{project.id}.pdf"

    encrypt = StandardEncryption(
        userPassword="",
        ownerPassword="architectique",
        canPrint=1,
        canModify=0,
        canCopy=0,
        canAnnotate=0,
        strength=128
    )

    c = canvas.Canvas(path, pagesize=A4, encrypt=encrypt)

    draw_watermark(c, theme)
    draw_header(c, theme)

    y = snap(TOP - 90)

    # ---------- CLIENT ----------
    c.setFont("Helvetica", 11)
    c.drawString(LEFT, y, f"Quotation No: AQ-{project.id:04d}/{datetime.now().year}")
    y -= BASELINE
    c.drawString(LEFT, y, f"Client: {project.client_name}")
    y -= BASELINE
    c.drawString(LEFT, y, f"Project: {project.project_name}")
    y -= BASELINE * 2

    # ---------- COST SUMMARY ----------
    y = draw_table(c, y, "Cost Summary", {
        "Execution Cost": f"₹ {project.total_cost:,.2f}",
        "Design Fee": f"₹ {project.design_fee_amount:,.2f}",
        f"GST ({project.gst_percent}%)": f"₹ {project.gst_amount:,.2f}",
        "Grand Total": f"₹ {project.grand_total:,.2f}"
    }, theme)

    # ---------- ROOMS ----------
    y = ensure(c, y, len(spaces) + 3, theme)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(LEFT, y, "Room-wise Summary")
    y -= BASELINE

    c.setFont("Helvetica", 10)
    for s in spaces:
        y = ensure(c, y, 1, theme)
        c.drawString(LEFT, y, s.space_name or s.space_type)
        c.drawRightString(RIGHT, y, f"₹ {s.final_cost:,.2f}")
        y -= BASELINE

    # ---------- PAYMENT MILESTONES ----------
    y = ensure(c, y, 8, theme)
    y = draw_table(c, y, "Payment Milestones", {
        "Design Finalization": "20%",
        "Production Start": "40%",
        "Installation": "30%",
        "Handover": "10%"
    }, theme)

    # ---------- BANK ----------
    y = ensure(c, y, 8, theme)
    y = draw_table(c, y, "Bank Details", BANK_DETAILS, theme)

    draw_footer(c, theme)
    c.save()
    db.close()

    return path

