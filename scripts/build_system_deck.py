"""Build the CocoPulse system presentation in the web app's brand.

Palette, font and radii come from cocopulse-web/static/css/app.css: warm cream
background (#F6F5F2), a single green accent (#1D6F52), Outfit for text and
JetBrains Mono for code. Screenshots live in docs/screens, so the deck can be
rebuilt after the UI changes. Usage:

    python scripts/build_system_deck.py "CocoPulse System Presentation.pptx"
"""

import sys

from PIL import Image

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

BG = RGBColor(0xF6, 0xF5, 0xF2)
SURFACE = RGBColor(0xFF, 0xFF, 0xFF)
SURFACE_2 = RGBColor(0xFB, 0xFA, 0xF8)
LINE = RGBColor(0xE5, 0xE2, 0xDB)
INK = RGBColor(0x19, 0x18, 0x15)
MUTED = RGBColor(0x6D, 0x68, 0x5F)
SUBTLE = RGBColor(0x6E, 0x69, 0x60)
ACCENT = RGBColor(0x1D, 0x6F, 0x52)
ACCENT_SOFT = RGBColor(0xE6, 0xF1, 0xEC)
ACCENT_INK = RGBColor(0x10, 0x40, 0x2F)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x19, 0x18, 0x15)
DARK_ACCENT = RGBColor(0x58, 0xC3, 0x9A)

FONT = "Outfit"
MONO = "JetBrains Mono"
SW, SH = 13.333, 7.5


def base_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = BG
    return slide


def shape(slide, kind, x, y, w, h, fill=None, line=None, line_w=1, radius=None):
    item = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    item.shadow.inherit = False
    if fill is None:
        item.fill.background()
    else:
        item.fill.solid()
        item.fill.fore_color.rgb = fill
    if line is None:
        item.line.fill.background()
    else:
        item.line.color.rgb = line
        item.line.width = Pt(line_w)
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        item.adjustments[0] = radius
    return item


def rect(slide, x, y, w, h, fill=None, line=None, line_w=1):
    return shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, fill, line, line_w)


def card(slide, x, y, w, h):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, SURFACE, LINE, 1, 0.05)


def text(slide, x, y, w, h, runs, size=17, color=INK, bold=False, italic=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=6, font=FONT):
    """``runs`` is a string or a list of paragraphs (each a string or list of run tuples)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    paragraphs = [runs] if isinstance(runs, str) else runs
    for i, para in enumerate(paragraphs):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        pieces = [(para, {})] if isinstance(para, str) else para
        for piece, style in pieces:
            run = p.add_run()
            run.text = piece
            run.font.name = style.get("font", font)
            run.font.size = Pt(style.get("size", size))
            run.font.bold = style.get("bold", bold)
            run.font.italic = style.get("italic", italic)
            run.font.color.rgb = style.get("color", color)
    return box


def wordmark(slide, x, y, size=13, suffix=None):
    runs = [
        ("Coco", {"bold": True, "color": INK}),
        ("Pulse", {"bold": True, "italic": True, "color": ACCENT}),
    ]
    if suffix:
        runs.append((suffix, {"color": MUTED, "size": size - 2}))
    text(slide, x, y, 6.5, 0.35, [runs], size=size)


def header(slide, title):
    wordmark(slide, 0.62, 0.34, 14, "  Analytics")
    text(slide, 8.7, 0.4, 4.0, 0.25, "SYSTEM PRESENTATION", size=8, color=MUTED,
         align=PP_ALIGN.RIGHT)
    text(slide, 0.6, 0.72, 12.1, 0.55, title, size=27, bold=True, color=INK)
    rect(slide, 0.6, 1.36, 12.13, 0.015, LINE)


def footer(slide, number):
    text(slide, 0.6, 7.12, 7, 0.25,
         [[("CocoPulse", {"bold": True, "color": ACCENT}),
           ("  Analytics  \u00b7  System Presentation", {"color": MUTED})]],
         size=9.5)
    text(slide, 11.9, 7.12, 0.85, 0.25, str(number), size=9.5, color=MUTED, align=PP_ALIGN.RIGHT)


def bullets(slide, x, y, w, h, items, size=16, color=INK):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = 0
    frame.margin_top = 0
    for i, item in enumerate(items):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.space_after = Pt(9)
        mark = p.add_run()
        mark.text = "\u25aa  "
        mark.font.name = FONT
        mark.font.size = Pt(size)
        mark.font.color.rgb = ACCENT
        if isinstance(item, tuple):
            lead, rest = item
            run = p.add_run()
            run.text = lead
            run.font.name = FONT
            run.font.size = Pt(size)
            run.font.bold = True
            run.font.color.rgb = ACCENT_INK
            run = p.add_run()
            run.text = rest
            run.font.name = FONT
            run.font.size = Pt(size)
            run.font.color.rgb = color
        else:
            run = p.add_run()
            run.text = item
            run.font.name = FONT
            run.font.size = Pt(size)
            run.font.color.rgb = color


MAX_BOTTOM = 6.95


def picture(slide, path, width, top, left=None, framed=True):
    """Keep the image (and its frame) above the footer, whatever its ratio."""
    with Image.open(path) as image:
        ratio = image.height / image.width
    if top + width * ratio > MAX_BOTTOM:
        width = (MAX_BOTTOM - top) / ratio
    if left is None:
        left = (SW - width) / 2
    else:
        left = min(left, SW - 0.6 - width)
    if framed:
        rect(slide, left - 0.06, top - 0.06, width + 0.12, width * ratio + 0.12, SURFACE, LINE)
    return slide.shapes.add_picture(path, Inches(left), Inches(top), width=Inches(width))


def takeaway(slide, sentence):
    text(slide, 0.6, 1.52, 12.1, 0.35, sentence, size=13, color=MUTED)


def table(slide, rows, widths, top, size=13, header_size=12):
    width = sum(widths)
    tbl_shape = slide.shapes.add_table(
        len(rows), len(rows[0]), Inches((SW - width) / 2), Inches(top),
        Inches(width), Inches(0.45 * len(rows))
    )
    tbl = tbl_shape.table
    for i, w in enumerate(widths):
        tbl.columns[i].width = Inches(w)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = str(value)
            cell.margin_left = Inches(0.12)
            cell.margin_right = Inches(0.12)
            cell.margin_top = Inches(0.05)
            cell.margin_bottom = Inches(0.05)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = ACCENT_SOFT if r == 0 else (
                SURFACE if r % 2 else SURFACE_2
            )
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.name = FONT
                    run.font.size = Pt(header_size if r == 0 else size)
                    run.font.bold = r == 0
                    run.font.color.rgb = ACCENT_INK if r == 0 else INK
    return tbl


def notes(slide, body):
    slide.notes_slide.notes_text_frame.text = body


def build(path):
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    total = 13

    # 1 ---------------------------------------------------------------- title
    slide = base_slide(prs)
    wordmark(slide, 0.62, 0.5, 16, "  Analytics")
    rect(slide, 0.6, 2.0, 1.1, 0.09, ACCENT)
    text(slide, 0.6, 2.3, 11.6, 0.7,
         [[("CocoPulse", {"bold": True, "color": INK}),
           (" Analytics", {"bold": True, "color": ACCENT})]],
         size=44)
    text(slide, 0.6, 3.25, 11.6, 0.55, "The system behind the study",
         size=22, color=MUTED)
    text(slide, 0.6, 4.0, 9.6, 0.8,
         "One workspace for cooperatives, analysts and buyers in Mati City, Davao Oriental.",
         size=16, color=INK)
    pill = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.6, 4.95, 2.75, 0.42, ACCENT, None, radius=0.5)
    text(slide, 0.6, 5.02, 2.75, 0.3, "SYSTEM PRESENTATION", size=9, bold=True,
         color=WHITE, align=PP_ALIGN.CENTER)
    rect(slide, 0.6, 6.05, 12.13, 0.015, LINE)
    text(slide, 0.6, 6.22, 11.6, 0.85,
         ["Christopher Lyod B. Mercado  |  Kenth Justine B. Sumalinab  |  Maria Stefani Celine A. Dela Salde",
          "BSIT \u2014 Major in Business Analytics  \u00b7  Davao Oriental State University"],
         size=12, color=MUTED, spacing=4)
    notes(slide, "This deck presents the working system, not the research proposal. "
                 "It covers what was built, who uses it, and how each role sees a different workspace. "
                 "The proposal deck remains the academic companion.")

    # 2 ---------------------------------------------------------------- stages
    slide = base_slide(prs)
    header(slide, "What the system does")
    footer(slide, 2)
    stages = [
        ("Collect", "Harvest, price, tree-condition and weather records from field forms and file imports."),
        ("Validate", "Every row is checked on entry; doubtful records wait in a queue before analysis."),
        ("Analyse", "Yield per hectare, monthly production, price trends and farm benchmarking."),
        ("Advise", "Plain SMS advisories: when to sell, which farms to replant first."),
        ("Report", "PDF briefs and Excel workbooks for cooperatives, agencies and processors."),
    ]
    x = 0.6
    for i, (title, body) in enumerate(stages):
        card(slide, x, 1.75, 2.3, 2.6)
        text(slide, x + 0.22, 1.98, 1.9, 0.35, str(i + 1), size=22, bold=True, color=ACCENT)
        text(slide, x + 0.22, 2.45, 1.9, 0.4, title, size=17, bold=True, color=INK)
        text(slide, x + 0.22, 2.95, 1.92, 1.7, body, size=12.5, color=MUTED)
        if i < len(stages) - 1:
            text(slide, x + 2.3, 3.0, 0.3, 0.5, "\u203a", size=20, color=ACCENT, bold=True,
                 align=PP_ALIGN.CENTER)
        x += 2.47
    text(slide, 0.6, 5.25, 12.1, 0.8,
         "Django web application  \u00b7  pandas analytics engine  \u00b7  SQLite  \u00b7  Chart.js dashboards  \u00b7  read-only JSON API",
         size=14, color=MUTED, align=PP_ALIGN.CENTER)
    notes(slide, "Five stages, matching the service design. The web app covers all five; "
                 "SMS dispatch uses a provider interface that logs locally until a gateway is configured.")

    # 3 ---------------------------------------------------------------- architecture
    slide = base_slide(prs)
    header(slide, "Three-tier architecture")
    footer(slide, 3)
    takeaway(slide, "A Django application server, a relational database, and a browser client \u2014 no separate front-end build.")
    picture(slide, "cocopulse_system_architecture.png", 9.1, 1.95)
    notes(slide, "Presentation tier: server-rendered templates, Tailwind CDN, Chart.js and GSAP. "
                 "Application tier: Django views, role guards, the pandas analytics service. "
                 "Data tier: SQLite locally, PostgreSQL-ready settings for deployment.")

    # 4 ---------------------------------------------------------------- roles
    slide = base_slide(prs)
    header(slide, "Three roles, three workspaces")
    footer(slide, 4)
    text(slide, 0.6, 1.55, 12.1, 0.4,
         "The role is enforced on the server, not just hidden in the menu. A refused action returns 403, never a quiet no-op.",
         size=13, color=MUTED)
    role_rows = [
        ("Capability", "Administrator / Analyst", "Cooperative Officer", "Agency / Buyer"),
        ("Dashboard", "Citywide totals", "Own cooperative only", "Citywide market and supply"),
        ("Record and import data", "All cooperatives", "Own cooperative", "No access"),
        ("Validate records", "Every cooperative", "Own cooperative", "No access"),
        ("Advisories", "Compose for all", "Own cooperative", "No access"),
        ("Reports and exports", "Every cooperative", "Own cooperative", "Citywide, read-only"),
        ("Benchmarking", "All farms", "Own farms", "Cooperative-level only"),
        ("API keys and Django admin", "Staff accounts only", "No access", "No access"),
    ]
    table(slide, role_rows, [3.6, 3.0, 2.9, 2.73], top=1.95, size=13)
    text(slide, 0.6, 5.72, 12.1, 0.5,
         "Roles are assigned in the Django admin. The workspace follows the role automatically at sign-in.",
         size=12.5, color=MUTED)
    notes(slide, "Scoping lives in accounts.scoping; action permission lives in accounts.permissions. "
                 "Agency accounts are read-only by design: they see aggregates and downloads, never farmer names. "
                 "Public signup can create officers and agency accounts only; analyst accounts are made by staff.")

    # 5-7 -------------------------------------------------------------- dashboards
    screens = [
        ("Cooperative officer workspace", "officer-dashboard.png",
         "Own-cooperative KPIs, the review queue, record shortcuts, and the market board \u2014 nothing from another cooperative.",
         "The officer's landing page is operational: what needs review, what to record next. "
         "Every figure is narrowed by cooperative_for(), so the same page shows Badas only to Badas."),
        ("Administrator / analyst workspace", "admin-dashboard.png",
         "Citywide totals, data quality, the highest and lowest yielding farms, plus every operational link in one place.",
         "The analyst sees the citywide picture and the exceptions: pending and rejected records, "
         "top and bottom farms by yield per hectare. Staff accounts also get API keys and the Django admin."),
        ("Agency / buyer workspace", "agency-dashboard.png",
         "Market board first, then supply and price movement, with a cooperative comparison that never exposes a farmer.",
         "Agency accounts are read-only. They get the market board, citywide production and price charts, "
         "a cooperative-level comparison, and the PDF reports. No record forms, no queue, no advisories."),
    ]
    for i, (title, image, caption, note) in enumerate(screens, start=5):
        slide = base_slide(prs)
        header(slide, title)
        footer(slide, i)
        takeaway(slide, caption)
        picture(slide, "docs/screens/" + image, 8.45, 1.95)
        notes(slide, note)

    # 8 ---------------------------------------------------------------- collect
    slide = base_slide(prs)
    header(slide, "Collect, import, validate")
    footer(slide, 8)
    picture(slide, "docs/screens/validation-queue.png", 7.95, 1.7, left=0.6)
    bullets(slide, 8.9, 1.85, 3.85, 4.9, [
        ("Six datasets. ", "Harvest, price, tree condition, weather, farms, farmers."),
        ("CSV or Excel. ", "Templates ship with the app; row numbers stay Excel-accurate."),
        ("Checked on entry. ", "Duplicates flagged, foreign-cooperative rows refused."),
        ("Reversible. ", "Approved or rejected records can be reopened from the admin."),
    ], size=13)
    notes(slide, "The importer validates row by row and reports every skipped line with its spreadsheet number. "
                 "Only approved records reach the analytics, market board and exports.")

    # 9 ---------------------------------------------------------------- analytics
    slide = base_slide(prs)
    header(slide, "Analytics engine")
    footer(slide, 9)
    picture(slide, "docs/screens/yield-analysis.png", 7.95, 1.7, left=0.6)
    bullets(slide, 8.9, 1.85, 3.85, 4.9, [
        ("Yield per hectare. ", "Volume divided by farm area, ranked per farm."),
        ("Price trends. ", "Monthly average per kilogram, and per buyer."),
        ("Market board. ", "Latest approved quote per buyer with its change."),
        ("Benchmarking. ", "Percentile against neighbouring farms."),
        ("One engine. ", "The dashboard, reports and API read the same numbers."),
    ], size=13)
    notes(slide, "analytics/services.py is the single source of truth. Every function takes an optional cooperative; "
                 "the API and the web views pass the same scope rule, so a screen answer and an API answer cannot drift.")

    # 10 --------------------------------------------------------------- reports
    slide = base_slide(prs)
    header(slide, "Advisories and reports")
    footer(slide, 10)
    picture(slide, "docs/screens/reports.png", 7.95, 1.7, left=0.6)
    bullets(slide, 8.9, 1.85, 3.85, 4.9, [
        ("SMS advisories. ", "Compose, review, then dispatch through a provider interface."),
        ("PDF briefs. ", "Scoped one-page yield and price reports."),
        ("Excel workbooks. ", "Every row, ready for the cooperative's own analysis."),
        ("Audit trail. ", "Each export is logged with its scope and author."),
    ], size=13)
    notes(slide, "The report filename and masthead carry the cooperative's name. "
                 "The export log is filtered the same way the data is, so an officer cannot see another cooperative's activity.")

    # 11 --------------------------------------------------------------- API
    slide = base_slide(prs)
    header(slide, "Read-only API")
    footer(slide, 11)
    bullets(slide, 0.65, 1.75, 6.2, 5.0, [
        ("Same numbers. ", "Every endpoint calls the analytics service the screens use."),
        ("Scoped keys. ", "A key is citywide or tied to one cooperative."),
        ("Hashed at rest. ", "Only a SHA-256 hash is stored; the token shows once."),
        ("Throttled. ", "120 requests per minute per key by default."),
        ("JSON errors. ", "Every failure answers with a code and a message."),
    ], size=14)
    box = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 7.15, 1.75, 5.55, 2.35, DARK, None, radius=0.06)
    text(slide, 7.4, 1.95, 5.05, 0.35, "GET /api/v1/kpis/", size=13, color=DARK_ACCENT, font=MONO)
    text(slide, 7.4, 2.35, 5.05, 1.5, [
        [("curl -H ", {"font": MONO, "size": 12, "color": RGBColor(0xD8, 0xDE, 0xE9)}),
         ('"Authorization: Bearer cp_..."', {"font": MONO, "size": 12, "color": RGBColor(0xF0, 0xC0, 0x80)})],
        [("  https://your-host/api/v1/kpis/", {"font": MONO, "size": 12, "color": RGBColor(0xD8, 0xDE, 0xE9)})],
    ], spacing=9)
    text(slide, 0.65, 4.45, 12.1, 0.4,
         "Eight endpoints: kpis, market, prices, yield, harvests, advisories, cooperatives, index.",
         size=13, color=MUTED)
    notes(slide, "The key management screens are staff-only and use the same role check as the rest of the app. "
                 "The public API documentation page lists the contract and a sample request.")

    # 12 --------------------------------------------------------------- trust
    slide = base_slide(prs)
    header(slide, "Built for trust")
    footer(slide, 12)
    blocks = [
        ("Privacy by law", "Data Privacy Act of 2012 (RA 10173). Consent is recorded per farmer; agency accounts never see a farmer or farm name."),
        ("Scoped by default", "One helper decides the data slice for every screen, export and API key. A wrong id is a 404, not a leak."),
        ("Accountable actions", "Imports, record edits, approvals and exports are logged. API keys record last use and request count."),
        ("Honest limits", "No external price feed yet: the market board is only as fresh as the last validated quote, and says so."),
    ]
    y = 1.7
    for title, body in blocks:
        rect(slide, 0.65, y, 0.07, 1.0, ACCENT)
        text(slide, 0.95, y - 0.03, 5.4, 0.4, title, size=16, bold=True, color=INK)
        text(slide, 0.95, y + 0.38, 5.35, 0.9, body, size=11.5, color=MUTED)
        y += 1.28
    text(slide, 6.85, 1.7, 5.9, 0.4, "Stack", size=16, bold=True, color=ACCENT_INK)
    bullets(slide, 6.85, 2.12, 5.9, 2.4, [
        ("Django 5.2 LTS ", "with server-rendered templates"),
        ("pandas ", "for the analytics engine"),
        ("SQLite locally, ", "PostgreSQL-ready for deployment"),
        ("Chart.js and GSAP ", "for charts and motion"),
    ], size=13)
    text(slide, 6.85, 4.5, 5.9, 0.4, "Verification", size=16, bold=True, color=ACCENT_INK)
    bullets(slide, 6.85, 4.92, 5.9, 1.7, [
        ("96 automated tests ", "covering scope, roles, imports, API and exports"),
        ("Manual smoke sweep ", "16 routes, phone and desktop, light and dark"),
    ], size=13)
    notes(slide, "This is the part to emphasise in a defence: the roles are enforced in code, the data slice is one rule, "
                 "and the limitations are stated instead of hidden.")

    # 13 --------------------------------------------------------------- close
    slide = base_slide(prs)
    header(slide, "Where it goes next")
    footer(slide, 13)
    bullets(slide, 0.7, 1.85, 6.5, 4.4, [
        ("External price feed. ", "Replace the cooperative-entered quotes with a validated market source."),
        ("Live SMS gateway. ", "The provider interface is shipped; only credentials and a provider are missing."),
        ("PostgreSQL deployment. ", "The settings already read the environment for a hosted database."),
        ("Account approval. ", "Staff review before a new cooperative officer is activated."),
    ], size=15)
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 7.55, 1.85, 5.15, 3.1, ACCENT_SOFT, None, radius=0.05)
    text(slide, 7.95, 2.15, 4.5, 0.4, "In one sentence", size=14, bold=True, color=ACCENT_INK)
    text(slide, 7.95, 2.6, 4.4, 2.2,
         "CocoPulse turns records that cooperatives already keep into decisions they can see \u2014 "
         "each role with the view and the limits its work needs.",
         size=18, color=INK)
    text(slide, 0.7, 6.15, 12.0, 0.6, "Thank you  \u00b7  Questions", size=22, bold=True, color=ACCENT)
    notes(slide, "Close on the roadmap and invite questions. The working demo runs locally with seeded data: "
                 "admin/admin123, officer/officer123, agency/agency123.")

    prs.save(path)
    print("saved", path, "with", total, "slides")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "CocoPulse System Presentation.pptx")