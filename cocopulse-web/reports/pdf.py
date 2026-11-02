"""PDF rendering for the report exports.

One renderer draws both documents, so the two reports cannot drift apart. The
look follows the web app: warm paper, a single green accent, tabular figures,
and no rules beyond the hairlines a table needs to be read.

The layout is deliberately plain — this is a document a cooperative officer
prints or forwards to an agency, so the numbers lead and the decoration does
not.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from functools import partial
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# The same tokens the stylesheet uses, so print and screen agree.
INK = colors.HexColor("#191815")
MUTED = colors.HexColor("#6d685f")
LINE = colors.HexColor("#e5e2db")
ACCENT = colors.HexColor("#1d6f52")
ACCENT_INK = colors.HexColor("#10402f")
ACCENT_SOFT = colors.HexColor("#e6f1ec")
ZEBRA = colors.HexColor("#f7faf8")

PAGE_W, PAGE_H = A4
MARGIN_X = 20 * mm
TOP = 26 * mm
BOTTOM = 20 * mm
CONTENT_W = PAGE_W - 2 * MARGIN_X

MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------

def _month_label(value):
    """``2026-05`` -> ``May 2026``; anything unexpected is passed through."""
    try:
        year, month = str(value).split("-")[:2]
        return f"{MONTHS[int(month) - 1]} {year}"
    except (ValueError, IndexError):
        return str(value)


def _month_short(value):
    """``2026-07`` -> ``Jul 2026``, for the KPI labels."""
    try:
        year, month = str(value).split("-")[:2]
        return f"{MONTHS[int(month) - 1][:3]} {year}"
    except (ValueError, IndexError):
        return str(value)


def _num(value, places=0):
    """Format a figure the way the screen does.

    Python's own format rounds halves to even, so 108,790.5 kg would print as
    108,790 while the dashboard showed 108,791. Round half up through Decimal
    so the paper and the page never disagree by one.
    """
    try:
        number = Decimal(str(value))
        step = Decimal(1).scaleb(-places)
        rounded = number.quantize(step, rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError):
        return "—"
    return f"{rounded:,.{places}f}"


def _php(value):
    return f"PHP {_num(value, 2)}"


def _pct(current, previous):
    """Month-on-month change, or an em dash for the first month."""
    try:
        current, previous = float(current), float(previous)
    except (TypeError, ValueError):
        return "—"
    if previous == 0:
        return "—"
    change = (current - previous) / previous * 100
    return f"{change:+.1f}%"


def _styles():
    return {
        "eyebrow": ParagraphStyle(
            "eyebrow", fontName="Helvetica-Bold", fontSize=7.4, leading=10,
            textColor=ACCENT, spaceAfter=2,
        ),
        "title": ParagraphStyle(
            "title", fontName="Helvetica-Bold", fontSize=21, leading=25,
            textColor=INK, spaceBefore=2,
        ),
        "sub": ParagraphStyle(
            "sub", fontName="Helvetica", fontSize=9.2, leading=13.5,
            textColor=MUTED, spaceBefore=6,
        ),
        "h2": ParagraphStyle(
            "h2", fontName="Helvetica-Bold", fontSize=10.4, leading=13,
            textColor=INK, spaceBefore=4, spaceAfter=1,
        ),
        "meta_label": ParagraphStyle(
            "meta_label", fontName="Helvetica", fontSize=7.6, leading=11,
            textColor=MUTED,
        ),
        "meta_value": ParagraphStyle(
            "meta_value", fontName="Helvetica-Bold", fontSize=8.6, leading=11,
            textColor=INK,
        ),
        "kpi_label": ParagraphStyle(
            "kpi_label", fontName="Helvetica", fontSize=7.3, leading=10,
            textColor=MUTED,
        ),
        "kpi_value": ParagraphStyle(
            "kpi_value", fontName="Helvetica-Bold", fontSize=14.5, leading=18,
            textColor=ACCENT_INK, spaceBefore=2,
        ),
        "note": ParagraphStyle(
            "note", fontName="Helvetica", fontSize=7.6, leading=11,
            textColor=MUTED, spaceBefore=6,
        ),
        "empty": ParagraphStyle(
            "empty", fontName="Helvetica-Oblique", fontSize=9, leading=14,
            textColor=MUTED, spaceBefore=10,
        ),
    }


# --------------------------------------------------------------------------
# Page furniture
# --------------------------------------------------------------------------

class _NumberedCanvas(Canvas):
    """Canvas that knows its page count, so the footer can say "Page 1 of 2"."""

    def __init__(self, *args, label="", **kwargs):
        self._label = label
        self._states = []
        super().__init__(*args, **kwargs)

    def showPage(self):
        self._states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._states)
        for state in self._states:
            self.__dict__.update(state)
            self._footer(total)
            super().showPage()
        super().save()

    def _footer(self, total):
        self.setFont("Helvetica", 7.2)
        self.setFillColor(MUTED)
        self.drawString(MARGIN_X, 12 * mm, "CocoPulse Analytics · Mati City, Davao Oriental")
        self.drawRightString(
            PAGE_W - MARGIN_X, 12 * mm, f"Page {self._pageNumber} of {total}"
        )
        self.setFont("Helvetica-Bold", 7.6)
        self.setFillColor(ACCENT)
        self.drawString(MARGIN_X, PAGE_H - 15 * mm, "CocoPulse Analytics")
        self.setFont("Helvetica", 7.6)
        self.setFillColor(MUTED)
        self.drawRightString(PAGE_W - MARGIN_X, PAGE_H - 15 * mm, self._label)


# --------------------------------------------------------------------------
# Building blocks
# --------------------------------------------------------------------------

def _meta_block(rows, styles):
    """A quiet two-column grid: label above value, two pairs per row."""
    cells = []
    for label, value in rows:
        cells.append(
            [
                Paragraph(label.upper(), styles["meta_label"]),
                Paragraph(value, styles["meta_value"]),
            ]
        )
    while len(cells) % 2:
        cells.append([Paragraph("", styles["meta_label"]), Paragraph("", styles["meta_value"])])

    data = []
    for index in range(0, len(cells), 2):
        left, right = cells[index], cells[index + 1]
        data.append([left[0], left[1], right[0], right[1]])

    table = Table(
        data,
        colWidths=[30 * mm, 55 * mm, 30 * mm, 55 * mm],
        hAlign="LEFT",
    )
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 1),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def _kpi_strip(items, styles):
    """Three figures on the soft accent tint, divided by space rather than lines."""
    cells = []
    for label, value in items:
        cells.append(
            [
                Paragraph(label.upper(), styles["kpi_label"]),
                Paragraph(value, styles["kpi_value"]),
            ]
        )
    while len(cells) < 3:
        cells.append([Paragraph("", styles["kpi_label"]), Paragraph("", styles["kpi_value"])])

    table = Table([cells], colWidths=[CONTENT_W / 3] * 3, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), ACCENT_SOFT),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 11),
                ("RIGHTPADDING", (0, 0), (-1, -1), 11),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                # A hair of space between the three blocks, painted in paper white.
                ("LINEAFTER", (0, 0), (-2, -1), 6, colors.white),
            ]
        )
    )
    return table


def _data_table(header, rows, widths, aligns):
    data = [header] + rows
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 7.4),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8.4),
        ("TEXTCOLOR", (0, 1), (-1, -1), INK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, 1), (-1, -1), 0.3, LINE),
    ]
    for column, align in enumerate(aligns):
        style.append(("ALIGN", (column, 0), (column, -1), align))
    if len(rows) > 1:
        for index in range(1, len(rows), 2):
            style.append(("BACKGROUND", (0, index), (-1, index), ZEBRA))
    table.setStyle(TableStyle(style))
    return table


def _header(kicker, title, subtitle, styles):
    return [
        Paragraph(kicker.upper(), styles["eyebrow"]),
        Paragraph(title, styles["title"]),
        Paragraph(subtitle, styles["sub"]),
        Spacer(1, 15),
    ]


def _render(story, label):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=TOP,
        bottomMargin=BOTTOM,
        title=label,
        author="CocoPulse Analytics",
        subject=label,
    )
    doc.build(story, canvasmaker=partial(_NumberedCanvas, label=label))
    return buffer.getvalue()


# --------------------------------------------------------------------------
# The two reports
# --------------------------------------------------------------------------

def yield_report(*, scope, generated_by, generated_on, rows, barangays):
    """rows: farm_id, area_ha, total_kg, yield_per_ha. ``scope`` None = citywide."""
    styles = _styles()
    total_kg = sum(float(r["total_kg"]) for r in rows)
    total_area = sum(float(r["area_ha"]) for r in rows)
    average = (total_kg / total_area) if total_area else 0.0

    story = _header(
        "Yield analysis",
        "Yield per farm",
        "Approved harvest records, all periods. Yield per hectare is total "
        "volume divided by farm area.",
        styles,
    )
    story.append(
        _meta_block(
            [
                ("Scope", scope or "Citywide · all cooperatives"),
                ("Farms in report", str(len(rows))),
                ("Generated by", generated_by),
                ("Generated on", generated_on),
            ],
            styles,
        )
    )
    story.append(Spacer(1, 8))
    story.append(
        _kpi_strip(
            [
                ("Total volume", f"{_num(total_kg)} kg"),
                ("Average yield", f"{_num(average, 1)} kg/ha"),
                ("Largest yield", f"{_num(max((float(r['yield_per_ha']) for r in rows), default=0), 1)} kg/ha"),
            ],
            styles,
        )
    )
    story.append(Spacer(1, 18))
    story.append(Paragraph("Farm detail", styles["h2"]))
    story.append(Spacer(1, 4))

    if rows:
        table_rows = []
        for r in rows:
            table_rows.append(
                [
                    f"Farm {int(r['farm_id'])}",
                    barangays.get(int(r["farm_id"]), "—"),
                    _num(r["area_ha"], 2),
                    _num(r["total_kg"]),
                    _num(r["yield_per_ha"], 1),
                ]
            )
        story.append(
            _data_table(
                ["Farm", "Barangay", "Area (ha)", "Total (kg)", "Yield (kg/ha)"],
                table_rows,
                [30 * mm, 46 * mm, 26 * mm, 34 * mm, 34 * mm],
                ["LEFT", "LEFT", "RIGHT", "RIGHT", "RIGHT"],
            )
        )
        story.append(
            Paragraph(
                "Only records whose status is approved are counted, so a harvest "
                "still waiting in the validation queue does not move these figures.",
                styles["note"],
            )
        )
    else:
        story.append(
            Paragraph("No approved harvest records yet, so there is nothing to tabulate.", styles["empty"])
        )

    return _render(story, "Yield per farm")


def price_report(*, scope, generated_by, generated_on, trends, buyers):
    """trends: month, avg_price. ``scope`` None = citywide."""
    styles = _styles()
    prices = [float(r["avg_price"]) for r in trends]
    average = sum(prices) / len(prices) if prices else 0.0
    peak = max(trends, key=lambda r: float(r["avg_price"])) if len(trends) else None
    low = min(trends, key=lambda r: float(r["avg_price"])) if len(trends) else None

    story = _header(
        "Price trends",
        "Copra price trends",
        "Monthly average of approved price records, all periods, in pesos per "
        "kilogram.",
        styles,
    )
    story.append(
        _meta_block(
            [
                ("Scope", scope or "Citywide · all cooperatives"),
                ("Months covered", str(len(trends))),
                ("Generated by", generated_by),
                ("Generated on", generated_on),
            ],
            styles,
        )
    )
    story.append(Spacer(1, 8))
    story.append(
        _kpi_strip(
            [
                ("Average price", _php(average)),
                # The month lives in the label so the figure itself never wraps:
                # a value of "PHP 37.29 · July 2026" broke across two lines and
                # made the three tiles look misaligned.
                (f"Highest · {_month_short(peak['month'])}" if peak else "Highest month",
                 _php(peak["avg_price"]) if peak else "—"),
                (f"Lowest · {_month_short(low['month'])}" if low else "Lowest month",
                 _php(low["avg_price"]) if low else "—"),
            ],
            styles,
        )
    )
    story.append(Spacer(1, 18))
    story.append(Paragraph("Month by month", styles["h2"]))
    story.append(Spacer(1, 4))

    if trends:
        table_rows = []
        previous = None
        for r in trends:
            table_rows.append(
                [
                    _month_label(r["month"]),
                    _num(r["avg_price"], 2),
                    _pct(r["avg_price"], previous) if previous is not None else "—",
                ]
            )
            previous = r["avg_price"]
        story.append(
            _data_table(
                ["Month", "Average (PHP/kg)", "Change"],
                table_rows,
                [60 * mm, 55 * mm, 55 * mm],
                ["LEFT", "RIGHT", "RIGHT"],
            )
        )
    else:
        story.append(
            Paragraph("No approved price records yet, so there is nothing to tabulate.", styles["empty"])
        )

    if buyers:
        story.append(Spacer(1, 18))
        story.append(Paragraph("Average by buyer", styles["h2"]))
        story.append(Spacer(1, 4))
        story.append(
            _data_table(
                ["Buyer", "Average (PHP/kg)", "Records"],
                [
                    [b.get("buyer") or "Unspecified", _num(b["avg_price"], 2), _num(b["records"])]
                    for b in buyers
                ],
                [90 * mm, 45 * mm, 35 * mm],
                ["LEFT", "RIGHT", "RIGHT"],
            )
        )

    story.append(
        Paragraph(
            "Averages use approved price records only. Buyer figures are grouped "
            "by the name recorded at entry.",
            styles["note"],
        )
    )

    return _render(story, "Copra price trends")
