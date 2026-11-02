"""Bulk import for every record type CocoPulse collects.

A cooperative already keeps its numbers in spreadsheets, so the importer takes
both the CSV the documentation describes and the .xlsx workbook people
actually maintain. One row never blocks the batch: every row is validated on
its own and the page reports exactly which rows landed and which were skipped,
with the reason and the spreadsheet row number so the fix is obvious.
"""

from __future__ import annotations

import csv
import io
import os
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

import pandas as pd
from django.db import transaction
from django.utils import timezone

from collection.models import (
    HarvestRecord,
    PriceRecord,
    TreeConditionRecord,
    WeatherObservation,
)
from registry.models import Cooperative, Farm, Farmer

MAX_BYTES = 8 * 1024 * 1024  # 8 MB — far beyond a season of cooperative records


class FileError(Exception):
    """A problem with the file as a whole, not with an individual row."""


class RowError(Exception):
    """A problem with one row. ``kind`` is "error" or "duplicate"."""

    def __init__(self, message: str, kind: str = "error"):
        super().__init__(message)
        self.kind = kind


@dataclass
class ImportResult:
    kind: str
    created: int = 0
    duplicates: int = 0
    failed: int = 0
    total: int = 0
    issues: list[dict] = field(default_factory=list)

    @property
    def skipped(self) -> int:
        return self.duplicates + self.failed

    @property
    def ok(self) -> bool:
        return self.failed == 0


# --------------------------------------------------------------------------
# Column handling
# --------------------------------------------------------------------------

ALIASES = {
    # identity
    "farm": "farm_id",
    "farmid": "farm_id",
    "farm_no": "farm_id",
    "farm_number": "farm_id",
    "farm_code": "farm_id",
    "coop": "cooperative_id",
    "cooperative": "cooperative_id",
    "cooperativeid": "cooperative_id",
    "coop_id": "cooperative_id",
    "farmer": "farmer_id",
    "farmerid": "farmer_id",
    # harvest
    "volume": "volume_kg",
    "volume_kg": "volume_kg",
    "kg": "volume_kg",
    "kgs": "volume_kg",
    "kilos": "volume_kg",
    "weight": "volume_kg",
    "weight_kg": "volume_kg",
    "harvest_kg": "volume_kg",
    # price
    "price": "price_per_kg",
    "price_kg": "price_per_kg",
    "price_per_kilo": "price_per_kg",
    "php_per_kg": "price_per_kg",
    "peso_per_kg": "price_per_kg",
    "rate": "price_per_kg",
    "buyer_name": "buyer",
    "trader": "buyer",
    # tree / weather
    "tree_condition": "condition",
    "condition_notes": "condition",
    "pest": "pest_notes",
    "pests": "pest_notes",
    "remarks": "notes",
    "rainfall": "rainfall_mm",
    "rain": "rainfall_mm",
    "rain_mm": "rainfall_mm",
    # registry
    "area": "area_ha",
    "area_hectares": "area_ha",
    "hectares": "area_ha",
    "ha": "area_ha",
    "tree_age": "tree_age_years",
    "age_years": "tree_age_years",
    "consent": "consent_given",
    "consented": "consent_given",
}


def _key(value) -> str:
    """Normalise a header cell: 'Farm ID' / 'farm-id' / 'FarmID' -> 'farm_id'."""
    if value is None:
        return ""
    text = str(value).replace("\ufeff", "").strip()
    if not text or text.lower() in {"nan", "none", "nat"}:
        return ""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[\s\-.]+", "_", text)
    text = re.sub(r"[^0-9a-zA-Z_%]", "", text).lower()
    return ALIASES.get(text, text)


# --------------------------------------------------------------------------
# Dataset catalogue
# --------------------------------------------------------------------------

DATASETS = {
    "harvest": {
        "label": "Harvest volume",
        "short": "Harvest",
        "queue": True,
        "verb": "harvest record",
        "columns": ["farm_id", "date", "volume_kg", "variety"],
        "spec": [
            ("farm_id", True, "Farm number from the registry"),
            ("date", True, "Harvest date"),
            ("volume_kg", True, "Kilograms harvested"),
            ("variety", False, "Mature / Young — defaults to Mature"),
        ],
        "example": [
            ["1", "2026-01-15", "420.50", "Mature"],
            ["2", "2026-01-15", "318.00", "Mature"],
            ["3", "2026-01-16", "505.20", "Young"],
        ],
    },
    "price": {
        "label": "Copra prices",
        "short": "Prices",
        "queue": True,
        "verb": "price record",
        "columns": ["cooperative_id", "date", "grade", "price_per_kg", "buyer"],
        "spec": [
            ("cooperative_id", True, "Cooperative number from the registry"),
            ("date", True, "Date the price was quoted"),
            ("grade", False, "Copra grade — defaults to Copra Grade 1"),
            ("price_per_kg", True, "Buying price per kilogram in PHP"),
            ("buyer", False, "Trader or buyer name"),
        ],
        "example": [
            ["1", "2026-01-15", "Copra Grade 1", "48.50", "Mati Copra Traders"],
            ["1", "2026-02-15", "Copra Grade 1", "51.20", "Mati Copra Traders"],
            ["2", "2026-02-15", "Copra Grade 2", "46.00", "Davao Oil Mills"],
        ],
    },
    "tree": {
        "label": "Tree condition",
        "short": "Tree health",
        "queue": True,
        "verb": "tree-condition record",
        "columns": ["farm_id", "date", "condition", "pest_notes"],
        "spec": [
            ("farm_id", True, "Farm number from the registry"),
            ("date", True, "Observation date"),
            ("condition", True, "Healthy / Pest damage / Nutrient stress"),
            ("pest_notes", False, "What was seen and on how many trees"),
        ],
        "example": [
            ["1", "2026-01-20", "Healthy", ""],
            ["4", "2026-01-22", "Pest damage", "Brontispa on 12 young palms"],
        ],
    },
    "weather": {
        "label": "Weather notes",
        "short": "Weather",
        "queue": True,
        "verb": "weather observation",
        "columns": ["barangay", "date", "rainfall_mm", "notes"],
        "spec": [
            ("barangay", True, "Barangay the reading covers"),
            ("date", True, "Observation date"),
            ("rainfall_mm", True, "Rainfall in millimetres (0 is valid)"),
            ("notes", False, "Free text"),
        ],
        "example": [
            ["Central", "2026-01-15", "12.40", "Afternoon showers"],
            ["Dahican", "2026-01-16", "0", "Dry all day"],
        ],
    },
    "farmer": {
        "label": "Farmers",
        "short": "Farmers",
        "queue": False,
        "verb": "farmer",
        "columns": ["cooperative_id", "name", "contact", "consent_given"],
        "spec": [
            ("cooperative_id", True, "Cooperative the farmer belongs to"),
            ("name", True, "Full name"),
            ("contact", False, "Mobile number or email"),
            ("consent_given", False, "yes / no — defaults to no"),
        ],
        "example": [
            ["1", "Maria Santos", "0917 555 0142", "yes"],
            ["2", "Jose Dela Cruz", "0918 555 0199", "no"],
        ],
    },
    "farm": {
        "label": "Farms",
        "short": "Farms",
        "queue": False,
        "verb": "farm",
        "columns": ["farmer_id", "barangay", "area_ha", "tree_age_years"],
        "spec": [
            ("farmer_id", True, "Farmer number from the registry"),
            ("barangay", True, "Barangay where the farm sits"),
            ("area_ha", True, "Area in hectares"),
            ("tree_age_years", False, "Average tree age — defaults to 0"),
        ],
        "example": [
            ["1", "Central", "2.50", "12"],
            ["2", "Dahican", "1.75", "8"],
        ],
    },
}

DEFAULT_KIND = "harvest"


# --------------------------------------------------------------------------
# Value coercion
# --------------------------------------------------------------------------

def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and pd.isna(value):
        return ""
    text = str(value).replace("\ufeff", "").strip()
    if text.lower() in {"nan", "none", "nat", "<na>"}:
        return ""
    return text


def _number(value, label: str, minimum: Decimal | None = None) -> Decimal:
    text = _text(value)
    if not text:
        raise RowError(f"{label} is required.")
    cleaned = (
        text.replace("PHP", "")
        .replace("php", "")
        .replace("₱", "")
        .replace(",", "")
        .replace(" ", "")
    )
    try:
        number = Decimal(cleaned)
    except (InvalidOperation, ValueError):
        raise RowError(f"{label} '{text}' is not a number.")
    if minimum is not None and number < minimum:
        raise RowError(f"{label} must be at least {minimum}.")
    return number


def _integer(value, label: str, minimum: int | None = 0) -> int:
    number = _number(value, label)
    if number != number.to_integral_value():
        raise RowError(f"{label} must be a whole number.")
    integer = int(number)
    if minimum is not None and integer < minimum:
        raise RowError(f"{label} must be at least {minimum}.")
    return integer


_DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%m/%d/%Y",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%b %d, %Y",
    "%B %d, %Y",
    "%d %b %Y",
    "%d %B %Y",
)


def _date(value, label: str = "date") -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value == value:
        # Excel stores dates as days since 1899-12-30.
        if 1 <= float(value) <= 80000:
            return (datetime(1899, 12, 30) + timedelta(days=float(value))).date()
    text = _text(value)
    if not text:
        raise RowError(f"{label} is required.")
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    try:  # last resort: pandas handles ISO timestamps and other formats
        stamp = pd.to_datetime(text, errors="coerce")
        if stamp is not pd.NaT and not pd.isna(stamp):
            return stamp.date()
    except Exception:  # noqa: BLE001
        pass
    raise RowError(f"{label} '{text}' is not a date. Use YYYY-MM-DD.")


def _boolean(value) -> bool:
    return _text(value).lower() in {"1", "true", "yes", "y", "t", "on", "✓"}


# --------------------------------------------------------------------------
# Lookups (one query per table per import, not one per row)
# --------------------------------------------------------------------------

@dataclass
class Context:
    # When an officer is limited to one cooperative, rows pointing anywhere else
    # are refused with a plain reason instead of being written under a name the
    # officer cannot see afterwards.
    cooperative: Cooperative | None = None
    farms: dict = field(default_factory=dict)
    cooperatives: dict = field(default_factory=dict)
    farmers: dict = field(default_factory=dict)
    seen: set = field(default_factory=set)

    def _outside(self, label: str, value, cooperative_id: int) -> None:
        if self.cooperative is not None and cooperative_id != self.cooperative.pk:
            raise RowError(
                f"{label} {value} belongs to another cooperative. "
                f"This account imports for {self.cooperative.name} only."
            )

    def farm(self, row: dict) -> Farm:
        pk = _integer(row.get("farm_id"), "farm_id", minimum=1)
        if not self.farms:
            self.farms = {
                f.pk: f for f in Farm.objects.select_related("farmer")
            }
        farm = self.farms.get(pk)
        if farm is None:
            raise RowError(f"farm_id {pk} does not exist in the registry.")
        self._outside("farm_id", pk, farm.farmer.cooperative_id)
        return farm

    def cooperative(self, row: dict) -> Cooperative:
        pk = _integer(row.get("cooperative_id"), "cooperative_id", minimum=1)
        if not self.cooperatives:
            self.cooperatives = {c.pk: c for c in Cooperative.objects.all()}
        coop = self.cooperatives.get(pk)
        if coop is None:
            raise RowError(f"cooperative_id {pk} does not exist in the registry.")
        self._outside("cooperative_id", pk, coop.pk)
        return coop

    def farmer(self, row: dict) -> Farmer:
        pk = _integer(row.get("farmer_id"), "farmer_id", minimum=1)
        if not self.farmers:
            self.farmers = {f.pk: f for f in Farmer.objects.all()}
        farmer = self.farmers.get(pk)
        if farmer is None:
            raise RowError(f"farmer_id {pk} does not exist in the registry.")
        self._outside("farmer_id", pk, farmer.cooperative_id)
        return farmer


def _seen_before(table: str) -> set:
    """Load the duplicate-key set for one table once per import."""
    if table == "harvest":
        return {(h.farm_id, h.date, h.volume_kg) for h in HarvestRecord.objects.all()}
    if table == "price":
        return {
            (p.cooperative_id, p.date, p.grade, p.price_per_kg, p.buyer)
            for p in PriceRecord.objects.all()
        }
    if table == "tree":
        return {
            (t.farm_id, t.date, t.condition)
            for t in TreeConditionRecord.objects.all()
        }
    if table == "weather":
        return {
            (w.barangay.lower(), w.date, w.rainfall_mm)
            for w in WeatherObservation.objects.all()
        }
    if table == "farmer":
        return {(f.cooperative_id, f.name.lower()) for f in Farmer.objects.all()}
    if table == "farm":
        return {(f.farmer_id, f.barangay.lower(), f.area_ha) for f in Farm.objects.all()}
    return set()


def _dedupe(ctx: Context, key: tuple) -> None:
    if key in ctx.seen:
        raise RowError("This row is already in the database.", kind="duplicate")
    ctx.seen.add(key)


# --------------------------------------------------------------------------
# Row handlers
# --------------------------------------------------------------------------

def _harvest(row: dict, ctx: Context) -> None:
    farm = ctx.farm(row)
    when = _date(row.get("date"))
    volume = _number(row.get("volume_kg"), "volume_kg", minimum=Decimal("0.01"))
    variety = _text(row.get("variety")) or "Mature"
    _dedupe(ctx, (farm.pk, when, volume))
    HarvestRecord.objects.create(farm=farm, date=when, volume_kg=volume, variety=variety)


def _price(row: dict, ctx: Context) -> None:
    coop = ctx.cooperative(row)
    when = _date(row.get("date"))
    grade = _text(row.get("grade")) or "Copra Grade 1"
    price = _number(row.get("price_per_kg"), "price_per_kg", minimum=Decimal("0.01"))
    buyer = _text(row.get("buyer"))
    _dedupe(ctx, (coop.pk, when, grade, price, buyer))
    PriceRecord.objects.create(
        cooperative=coop, date=when, grade=grade, price_per_kg=price, buyer=buyer
    )


def _tree(row: dict, ctx: Context) -> None:
    farm = ctx.farm(row)
    when = _date(row.get("date"))
    condition = _text(row.get("condition"))
    if not condition:
        raise RowError("condition is required.")
    _dedupe(ctx, (farm.pk, when, condition))
    TreeConditionRecord.objects.create(
        farm=farm,
        date=when,
        condition=condition,
        pest_notes=_text(row.get("pest_notes")),
    )


def _weather(row: dict, ctx: Context) -> None:
    barangay = _text(row.get("barangay"))
    if not barangay:
        raise RowError("barangay is required.")
    when = _date(row.get("date"))
    rainfall = _number(row.get("rainfall_mm"), "rainfall_mm", minimum=Decimal("0"))
    _dedupe(ctx, (barangay.lower(), when, rainfall))
    WeatherObservation.objects.create(
        barangay=barangay, date=when, rainfall_mm=rainfall, notes=_text(row.get("notes"))
    )


def _farmer(row: dict, ctx: Context) -> None:
    coop = ctx.cooperative(row)
    name = _text(row.get("name"))
    if not name:
        raise RowError("name is required.")
    _dedupe(ctx, (coop.pk, name.lower()))
    created = Farmer.objects.create(
        cooperative=coop,
        name=name,
        contact=_text(row.get("contact")),
        consent_given=_boolean(row.get("consent_given")),
    )
    ctx.farmers[created.pk] = created


def _farm(row: dict, ctx: Context) -> None:
    farmer = ctx.farmer(row)
    barangay = _text(row.get("barangay"))
    if not barangay:
        raise RowError("barangay is required.")
    area = _number(row.get("area_ha"), "area_ha", minimum=Decimal("0"))
    age = row.get("tree_age_years")
    age_value = _integer(age, "tree_age_years") if _text(age) else 0
    _dedupe(ctx, (farmer.pk, barangay.lower(), area))
    created = Farm.objects.create(
        farmer=farmer, barangay=barangay, area_ha=area, tree_age_years=age_value
    )
    ctx.farms[created.pk] = created


HANDLERS = {
    "harvest": _harvest,
    "price": _price,
    "tree": _tree,
    "weather": _weather,
    "farmer": _farmer,
    "farm": _farm,
}


# --------------------------------------------------------------------------
# File reading
# --------------------------------------------------------------------------

def _decode(raw: bytes) -> tuple[str, str]:
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise FileError("The file's text encoding could not be read. Save it as UTF-8 CSV.")


def _sniff_separator(text: str) -> str:
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        return dialect.delimiter
    except csv.Error:
        head = sample.splitlines()[0] if sample.splitlines() else ""
        counts = {sep: head.count(sep) for sep in (";", "\t", "|", ",")}
        best = max(counts, key=counts.get)
        return best if counts[best] else ","


def _raw_frame(upload) -> pd.DataFrame:
    name = (getattr(upload, "name", "") or "").lower()
    extension = os.path.splitext(name)[1]
    raw = upload.read()
    if not raw:
        raise FileError("That file is empty.")
    if len(raw) > MAX_BYTES:
        raise FileError("That file is larger than 8 MB. Split it into smaller batches.")

    if extension in {".xlsx", ".xlsm"}:
        try:
            return pd.read_excel(io.BytesIO(raw), engine="openpyxl", header=None, dtype=object)
        except Exception as exc:  # noqa: BLE001
            raise FileError(f"The workbook could not be opened: {exc}") from exc

    if extension == ".xls":
        raise FileError(
            "Old .xls workbooks are not supported. Open it in Excel and use "
            "Save As > Excel Workbook (.xlsx), then upload that."
        )

    if extension in {".csv", ".txt", ".tsv", ""}:
        text, _encoding = _decode(raw)
        separator = "\t" if extension == ".tsv" else _sniff_separator(text)
        # csv.reader tolerates ragged rows (title lines, trailing commas) that
        # pandas' fast parser rejects, and we pad every row to the widest one.
        try:
            rows = list(csv.reader(io.StringIO(text), delimiter=separator))
        except csv.Error as exc:
            raise FileError(f"The CSV could not be read: {exc}") from exc
        width = max((len(row) for row in rows), default=0)
        if not width:
            raise FileError("The file has no rows.")
        padded = [row + [""] * (width - len(row)) for row in rows]
        return pd.DataFrame(padded, dtype=object)

    raise FileError(
        f"'{extension}' files are not supported. Upload a .csv or .xlsx file."
    )


def _header_row(raw: pd.DataFrame, known: set[str]) -> int:
    """Find the header row. Real sheets often start with a title or blank rows."""
    best_index, best_score = 0, 0
    for index in range(min(len(raw), 15)):
        cells = {_key(value) for value in raw.iloc[index].tolist()}
        score = len(cells & known)
        if score > best_score:
            best_index, best_score = index, score
    return best_index


def _frame(
    raw: pd.DataFrame, columns: list[str], required: list[str], upload_name: str
) -> tuple[pd.DataFrame, int]:
    if raw.empty:
        raise FileError("The file has no rows.")

    known = set(columns) | {alias for alias, target in ALIASES.items() if target in columns}
    header_index = _header_row(raw, known)
    header = [_key(value) for value in raw.iloc[header_index].tolist()]

    # de-duplicate blank or repeated header cells so row["x"] stays a Series
    seen: dict[str, int] = {}
    clean: list[str] = []
    for position, cell in enumerate(header):
        name = cell or f"column_{position + 1}"
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 0
        clean.append(name)

    body = raw.iloc[header_index + 1 :].copy()
    body.columns = clean
    body = body.dropna(how="all")
    # CSV blanks arrive as "" rather than NaN, so drop those rows too
    if not body.empty:
        body = body[body.apply(lambda r: any(_text(v) for v in r), axis=1)]
    if body.empty:
        raise FileError(
            f"No data rows found under the header in {upload_name}. "
            "The header row is row " + str(header_index + 1) + "."
        )

    missing = [c for c in required if c not in body.columns]
    if missing:
        found = ", ".join(c for c in clean if c) or "none"
        raise FileError(
            "Missing column(s): "
            + ", ".join(missing)
            + ". Found: "
            + found
            + ". Download the template to see the expected layout."
        )
    # Keep the original row index: blank rows are dropped above, and it is the
    # index that keeps every error pointing at the right spreadsheet row.
    return body, header_index


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def run(kind: str, upload, cooperative=None) -> ImportResult:
    if kind not in DATASETS:
        raise FileError("Unknown import type.")

    dataset = DATASETS[kind]
    raw = _raw_frame(upload)
    required = [name for name, is_required, _note in dataset["spec"] if is_required]
    frame, header_index = _frame(
        raw, dataset["columns"], required, getattr(upload, "name", "the file")
    )

    result = ImportResult(kind=kind, total=len(frame))
    context = Context(seen=_seen_before(kind), cooperative=cooperative)
    handler = HANDLERS[kind]

    with transaction.atomic():
        for position, row in frame.iterrows():
            # The frame keeps the spreadsheet's own index, which is 0-based and
            # already counts the header row, so Excel's gutter is index + 1.
            row_number = int(position) + 1
            try:
                # A savepoint per row means one broken write cannot poison the
                # transaction for the rows that follow it.
                with transaction.atomic():
                    handler(row.to_dict(), context)
                result.created += 1
            except RowError as exc:
                if exc.kind == "duplicate":
                    result.duplicates += 1
                else:
                    result.failed += 1
                if len(result.issues) < 50:
                    result.issues.append(
                        {"row": row_number, "kind": exc.kind, "message": str(exc)}
                    )
            except Exception as exc:  # noqa: BLE001 — a bad row must not abort the batch
                result.failed += 1
                if len(result.issues) < 50:
                    result.issues.append(
                        {
                            "row": row_number,
                            "kind": "error",
                            "message": str(exc) or exc.__class__.__name__,
                        }
                    )
    return result


# --------------------------------------------------------------------------
# Template generation
# --------------------------------------------------------------------------

def _template_rows(kind: str) -> tuple[list[str], list[list[str]]]:
    dataset = DATASETS[kind]
    return dataset["columns"], dataset["example"]


def csv_template(kind: str) -> bytes:
    """Header-only so nobody imports the sample rows by accident."""
    columns, _rows = _template_rows(kind)
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(columns)
    # Excel needs the BOM to pick UTF-8, otherwise names with ñ render wrong.
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


def xlsx_template(kind: str) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    dataset = DATASETS[kind]
    columns, rows = _template_rows(kind)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = dataset["short"][:31]

    header_fill = PatternFill("solid", fgColor="0B5F3E")
    header_font = Font(bold=True, color="FFFFFF")
    for index, name in enumerate(columns, start=1):
        cell = sheet.cell(row=1, column=index, value=name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(vertical="center")
        sheet.column_dimensions[get_column_letter(index)].width = max(14, len(name) + 6)
    sheet.row_dimensions[1].height = 22
    sheet.freeze_panes = "A2"

    guide = workbook.create_sheet("How to fill this in")
    guide.column_dimensions["A"].width = 22
    guide.column_dimensions["B"].width = 12
    guide.column_dimensions["C"].width = 58
    guide.column_dimensions["D"].width = 22
    for cell, title in zip(guide[1], ("Column", "Required", "What to put there", "Example")):
        cell.value = title
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
    for row_index, (name, required, note) in enumerate(dataset["spec"], start=2):
        position = columns.index(name) if name in columns else -1
        example = rows[0][position] if rows and 0 <= position < len(rows[0]) else ""
        guide.cell(row=row_index, column=1, value=name)
        guide.cell(row=row_index, column=2, value="Yes" if required else "No")
        guide.cell(row=row_index, column=3, value=note)
        guide.cell(row=row_index, column=4, value=str(example) or "—")
    note_row = len(dataset["spec"]) + 3
    guide.cell(row=note_row, column=1, value="Row 1 of the first sheet is the header. Start your data on row 2.")
    guide.cell(row=note_row, column=1).font = Font(bold=True)

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
