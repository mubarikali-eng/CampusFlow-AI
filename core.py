"""CampusFlow AI - pure helper logic (no Streamlit), so it can be unit-tested.

Contains: time helpers, occupancy maths, crowd levels, recommendations,
input validation, automatic moderation rules and Excel-friendly CSV export.
"""
from __future__ import annotations

import io
import re
import unicodedata
from dataclasses import dataclass
from datetime import date as Date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

from model import CAPACITY, period_options

TZ = ZoneInfo("Europe/Istanbul")

MAX_REPORT_AGE_DAYS = 7        # reports older than this are rejected
FUTURE_TOLERANCE = timedelta(minutes=2)
REPORT_COMMENT_MAX = 300
FEEDBACK_TEXT_MAX = 1000
REPORT_COOLDOWN = timedelta(minutes=5)
FEEDBACK_COOLDOWN = timedelta(minutes=10)
FLAG_DIFFERENCE_PCT = 60       # |report - prediction| above this -> flagged
DAYTIME_HOURS = range(8, 22)   # 08:00 - 21:00 starts count as "daytime"

REPORT_STATUSES = ["pending", "approved", "flagged", "rejected"]
FEEDBACK_STATUSES = ["visible", "hidden"]


# ---------------------------------------------------------------------------
# Time
# ---------------------------------------------------------------------------
def now_local() -> datetime:
    return datetime.now(TZ)


def hour_label(hour: int) -> str:
    """'14:00 (2 PM)' style label used in dropdowns."""
    h12 = hour % 12 or 12
    return f"{hour:02d}:00  ({h12} {'AM' if hour < 12 else 'PM'})"


def short_hour(hour: int) -> str:
    return f"{hour:02d}:00"


def combine_local(day: Date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, int(hour), int(minute), tzinfo=TZ)


def to_local(value) -> datetime | None:
    """Parse an ISO timestamp (from Supabase/SQLite) into Istanbul time."""
    if value is None or value == "":
        return None
    ts = pd.to_datetime(value, utc=True, errors="coerce")
    if pd.isna(ts):
        return None
    return ts.tz_convert(TZ).to_pydatetime()


def time_ago(then: datetime, now: datetime) -> str:
    minutes = int((now - then).total_seconds() // 60)
    if minutes < 1:
        return "just now"
    if minutes < 60:
        return f"{minutes} min ago"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} h ago"
    days = hours // 24
    return f"{days} day{'s' if days != 1 else ''} ago"


# ---------------------------------------------------------------------------
# Occupancy maths
# ---------------------------------------------------------------------------
def pct_from_seats(seats: int) -> float:
    """Occupancy % = occupied seats / 96 x 100 (rounded to 1 decimal)."""
    return round(int(seats) * 100 / CAPACITY, 1)


def available_seats(seats: int) -> int:
    """Available seats = 96 - occupied seats."""
    return CAPACITY - int(seats)


def seats_from_pct(pct: float) -> int:
    """Convert an estimated percentage into a whole number of seats."""
    return int(min(CAPACITY, max(0, round(float(pct) * CAPACITY / 100))))


@dataclass(frozen=True)
class CrowdLevel:
    label: str
    color: str
    hint: str


LEVELS = [
    (35, CrowdLevel("Quiet", "#0AAC23", "Plenty of free seats")),
    (65, CrowdLevel("Moderate", "#E09B00", "Seats usually available")),
    (90, CrowdLevel("Busy", "#F18A59", "Finding a seat may take time")),
    (101, CrowdLevel("Very busy", "#DC3C3D", "Library may be full")),
]
LEVEL_ORDER = [lvl.label for _, lvl in LEVELS]
LEVEL_COLORS = [lvl.color for _, lvl in LEVELS]


def crowd_level(pct: float) -> CrowdLevel:
    for upper, level in LEVELS:
        if pct < upper:
            return level
    return LEVELS[-1][1]


def recommend(seats_by_hour, day: Date, now: datetime) -> dict:
    """Pick the quietest hour and the quietest daytime hour.

    For today, only hours from the current hour onwards are considered.
    Ties go to the earliest hour. Returns None values if nothing is left.
    """
    start = now.hour if day == now.date() else 0
    remaining = [h for h in range(24) if h >= start]
    if day < now.date():
        remaining = []

    def best(hours):
        hours = list(hours)
        if not hours:
            return None
        return min(hours, key=lambda h: (int(seats_by_hour[h]), h))

    return {
        "quietest": best(remaining),
        "daytime": best(h for h in remaining if h in DAYTIME_HOURS),
    }


# ---------------------------------------------------------------------------
# Text cleaning
# ---------------------------------------------------------------------------
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_text(text: str | None, max_len: int) -> str:
    """Normalise free text: strip control characters, trim, limit length."""
    if not text:
        return ""
    text = unicodedata.normalize("NFC", str(text))
    text = _CONTROL.sub("", text).strip()
    return text[:max_len]


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE = re.compile(r"(?:\+?\d[\s-]?){10,}")
_LINK = re.compile(r"(https?://|www\.)", re.I)


def personal_data_warning(text: str) -> str | None:
    """Detect obvious personal data that students should not submit."""
    if _EMAIL.search(text):
        return "Please remove the email address - feedback is anonymous."
    if _PHONE.search(text):
        return "Please remove the phone number - feedback is anonymous."
    return None


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def validate_report(day: Date, hour: int, minute: int, period: str,
                    seats, now: datetime) -> list[str]:
    """Return a list of problems (empty list = valid)."""
    errors = []
    if seats is None:
        errors.append("Enter the number of occupied seats (0-96) or a percentage.")
    else:
        try:
            ok = float(seats) == int(seats) and 0 <= int(seats) <= CAPACITY
        except (TypeError, ValueError):
            ok = False
        if not ok:
            errors.append(f"Occupied seats must be a whole number from 0 to {CAPACITY}.")
    if not (0 <= int(hour) <= 23 and 0 <= int(minute) <= 59):
        errors.append("Choose a valid observation time.")
        return errors
    observed = combine_local(day, hour, minute)
    if observed > now + FUTURE_TOLERANCE:
        errors.append("The observation time cannot be in the future.")
    if observed < now - timedelta(days=MAX_REPORT_AGE_DAYS):
        errors.append(f"Reports must be from the last {MAX_REPORT_AGE_DAYS} days.")
    if period not in period_options(day):
        errors.append("Choose an academic period that matches the selected date.")
    return errors


def auto_status(reported_seats: int, predicted_seats: int | None,
                comment: str) -> tuple[str, str]:
    """First-pass moderation. Every report starts unverified.

    - 'flagged' reports are hidden from the public page until the team
      reviews them (very different from the prediction, or contain links).
    - 'pending' reports are shown publicly but labelled 'unverified'.
    """
    reasons = []
    if predicted_seats is not None:
        diff = abs(pct_from_seats(reported_seats) - pct_from_seats(predicted_seats))
        if diff > FLAG_DIFFERENCE_PCT:
            reasons.append(f"differs from AI prediction by {diff:.0f} points")
    if comment and _LINK.search(comment):
        reasons.append("comment contains a link")
    if comment and personal_data_warning(comment):
        reasons.append("comment may contain personal data")
    if reasons:
        return "flagged", "; ".join(reasons)
    return "pending", ""


FEEDBACK_SCALE_QUESTIONS = {
    "ease_of_use": "How easy is CampusFlow AI to use?",
    "usefulness": "How useful is the application?",
    "prediction_accuracy": "How accurate was the prediction (if you visited the library)?",
    "design_satisfaction": "How satisfied are you with the website design?",
    "overall_rating": "Overall rating out of five",
}
REGULAR_USE_OPTIONS = ["Yes", "Maybe", "No"]
NOT_APPLICABLE = "N/A"


def validate_feedback(answers: dict) -> list[str]:
    errors = []
    for key, question in FEEDBACK_SCALE_QUESTIONS.items():
        value = answers.get(key)
        if value is None:
            errors.append(f"Please answer: {question}")
        elif value != NOT_APPLICABLE and value not in (1, 2, 3, 4, 5):
            errors.append(f"Invalid answer for: {question}")
        elif value == NOT_APPLICABLE and key != "prediction_accuracy":
            errors.append(f"Invalid answer for: {question}")
    if answers.get("regular_use") not in REGULAR_USE_OPTIONS:
        errors.append("Please answer: Would you use CampusFlow AI regularly?")
    warning = personal_data_warning(answers.get("improvements") or "")
    if warning:
        errors.append(warning)
    return errors


def cooldown_left(last: datetime | None, now: datetime, wait: timedelta) -> int:
    """Seconds the visitor still has to wait (0 = may submit)."""
    if last is None:
        return 0
    return max(0, int((last + wait - now).total_seconds()))


# ---------------------------------------------------------------------------
# Data preparation for the admin dashboard
# ---------------------------------------------------------------------------
def reports_frame(rows: list[dict]) -> pd.DataFrame:
    cols = ["id", "observed_at", "submitted_at", "academic_period", "day_of_week",
            "is_weekend", "is_exam", "occupied_seats", "occupancy_pct",
            "available_seats", "input_method", "predicted_seats", "comment",
            "status", "flag_reason", "reviewed_at"]
    df = pd.DataFrame(rows)
    for c in cols:
        if c not in df.columns:
            df[c] = None
    df = df[cols].copy()
    for c in ("observed_at", "submitted_at", "reviewed_at"):
        df[c] = pd.to_datetime(df[c], utc=True, errors="coerce").dt.tz_convert(TZ)
    for c in ("occupied_seats", "predicted_seats", "day_of_week", "id"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["occupancy_pct"] = pd.to_numeric(df["occupancy_pct"], errors="coerce")
    return df.sort_values("observed_at", ascending=False, na_position="last")


def feedback_frame(rows: list[dict]) -> pd.DataFrame:
    cols = ["id", "submitted_at", *FEEDBACK_SCALE_QUESTIONS.keys(), "regular_use",
            "improvements", "status"]
    df = pd.DataFrame(rows)
    for c in cols:
        if c not in df.columns:
            df[c] = None
    df = df[cols].copy()
    df["submitted_at"] = pd.to_datetime(df["submitted_at"], utc=True,
                                        errors="coerce").dt.tz_convert(TZ)
    for c in FEEDBACK_SCALE_QUESTIONS:
        df[c] = pd.to_numeric(df[c], errors="coerce")  # None/N-A -> NaN
    return df.sort_values("submitted_at", ascending=False, na_position="last")


def latest_public_report(rows: list[dict]) -> dict | None:
    """Most recent report that is not flagged or rejected."""
    usable = [r for r in rows if r.get("status", "pending") in ("pending", "approved")
              and to_local(r.get("observed_at")) is not None]
    if not usable:
        return None
    return max(usable, key=lambda r: to_local(r["observed_at"]))


def mean_absolute_error(df: pd.DataFrame) -> tuple[float | None, int]:
    """MAE (in seats) between stored predictions and reported seats."""
    both = df.dropna(subset=["occupied_seats", "predicted_seats"])
    if both.empty:
        return None, 0
    mae = (both["occupied_seats"] - both["predicted_seats"]).abs().mean()
    return round(float(mae), 1), int(len(both))


# ---------------------------------------------------------------------------
# CSV export for Microsoft Excel
# ---------------------------------------------------------------------------
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _safe_cell(value):
    """Prevent CSV/formula injection when a file is opened in Excel."""
    if isinstance(value, str) and value.startswith(_FORMULA_START):
        return "'" + value
    return value


def excel_csv(df: pd.DataFrame, separator: str = ",") -> bytes:
    """CSV with a UTF-8 BOM so Excel shows Turkish characters correctly.

    Use separator ';' for Excel installations with Turkish/European regional
    settings (they use a comma as the decimal mark).
    """
    out = df.copy()
    for c in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[c]):
            out[c] = out[c].dt.strftime("%Y-%m-%d %H:%M")
        elif not pd.api.types.is_numeric_dtype(out[c]):   # text (object or string dtype)
            out[c] = out[c].map(_safe_cell)
    decimal = "," if separator == ";" else "."
    buf = io.StringIO()
    out.to_csv(buf, index=False, sep=separator, decimal=decimal)
    return buf.getvalue().encode("utf-8-sig")
