"""CampusFlow AI - occupancy prediction model.

IMPORTANT (read before presenting results):
- The training data below is SYNTHETIC. It is generated from the team's
  assumed occupancy table (ASSUMED_PCT), not from measured seat counts.
- The model therefore reproduces those assumptions. It has NO verified
  real-world accuracy yet.
- Real student reports are stored separately (see storage.py) so they can be
  reviewed, compared with predictions and used for retraining later.
  Retraining on real data is NOT automatic in this version.
"""
from __future__ import annotations

from datetime import date as Date

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Pilot location facts (North Campus Library, Istanbul Medipol University)
# ---------------------------------------------------------------------------
CAPACITY = 96
HOURS = list(range(24))

NORMAL = "Normal university day"
EXAM = "Examination period"
WEEKEND = "Weekend"
PERIODS = [NORMAL, EXAM, WEEKEND]

# Hour blocks used by the team's assumption table.
# Block i covers hours [BLOCK_STARTS[i], BLOCK_STARTS[i+1]).
BLOCK_STARTS = [0, 6, 9, 12, 15, 18, 21]
BLOCK_LABELS = [
    "12 AM - 6 AM", "6 AM - 9 AM", "9 AM - 12 PM", "12 PM - 3 PM",
    "3 PM - 6 PM", "6 PM - 9 PM", "9 PM - 12 AM",
]
# Assumed occupancy (%) per block. These are ASSUMPTIONS, not measurements.
ASSUMED_PCT = {
    NORMAL: [5, 15, 50, 75, 65, 40, 20],
    EXAM: [35, 60, 95, 100, 100, 95, 75],
    WEEKEND: [5, 10, 25, 40, 35, 20, 10],
}

FEATURES = ["hour", "day_of_week", "is_weekend", "is_exam"]
SYNTHETIC_REPEATS = 6      # noisy copies per (day, period, hour) cell
SYNTHETIC_NOISE_PCT = 4.0  # standard deviation of the random noise, in %
RANDOM_SEED = 42


def block_index(hour: int) -> int:
    """Return which assumption block an hour (0-23) belongs to."""
    if not 0 <= int(hour) <= 23:
        raise ValueError("hour must be between 0 and 23")
    return int(np.searchsorted(BLOCK_STARTS, int(hour), side="right") - 1)


def assumed_pct(period: str, hour: int) -> int:
    """The team's assumed occupancy (%) for a period and hour."""
    return ASSUMED_PCT[period][block_index(hour)]


def assumption_table() -> pd.DataFrame:
    """The assumption table, ready to display."""
    return pd.DataFrame(
        {"Time": BLOCK_LABELS, **{f"{p} (%)": ASSUMED_PCT[p] for p in PERIODS}}
    )


def is_weekend_date(day: Date) -> bool:
    return day.weekday() >= 5


def period_options(day: Date) -> list[str]:
    """Academic periods that make sense for a date.

    Weekdays: Normal university day or Examination period.
    Saturdays/Sundays: Weekend or Examination period.
    (This prevents impossible combinations such as 'Weekend' on a Tuesday.)
    """
    return [WEEKEND, EXAM] if is_weekend_date(day) else [NORMAL, EXAM]


def feature_row(day: Date, hour: int, period: str) -> dict:
    """Model inputs for one date, hour and academic period."""
    if period not in PERIODS:
        raise ValueError(f"Unknown academic period: {period}")
    return {
        "hour": int(hour),
        "day_of_week": int(day.weekday()),           # Monday = 0 ... Sunday = 6
        "is_weekend": int(is_weekend_date(day) or period == WEEKEND),
        "is_exam": int(period == EXAM),
    }


def synthetic(repeats: int = SYNTHETIC_REPEATS, seed: int = RANDOM_SEED) -> pd.DataFrame:
    """Generate the synthetic training data from the assumption table.

    For every day of the week (7), exam flag (2) and hour (24) we create
    `repeats` noisy rows: 7 x 2 x 24 x 6 = 2,016 rows by default.
    Non-exam weekdays follow the 'Normal' profile, non-exam Saturdays and
    Sundays follow the 'Weekend' profile, and exam days follow the 'Exam'
    profile. Values are clipped to 0-96 seats.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for dow in range(7):
        weekend = dow >= 5
        for exam in (0, 1):
            period = EXAM if exam else (WEEKEND if weekend else NORMAL)
            for hour in HOURS:
                base = assumed_pct(period, hour)
                for _ in range(repeats):
                    pct = base + rng.normal(0, SYNTHETIC_NOISE_PCT)
                    seats = int(np.clip(round(pct * CAPACITY / 100), 0, CAPACITY))
                    rows.append((hour, dow, int(weekend), exam, period, seats))
    return pd.DataFrame(
        rows, columns=FEATURES + ["period", "occupied_seats"]
    )


def train_model(data: pd.DataFrame | None = None):
    """Train a Random Forest regressor that predicts occupied seats."""
    from sklearn.ensemble import RandomForestRegressor  # imported lazily

    data = synthetic() if data is None else data
    model = RandomForestRegressor(
        n_estimators=150, min_samples_leaf=3, random_state=RANDOM_SEED, n_jobs=1
    )
    model.fit(data[FEATURES], data["occupied_seats"])
    return model


def _clip_seats(values) -> np.ndarray:
    return np.clip(np.rint(np.asarray(values, dtype=float)), 0, CAPACITY).astype(int)


def predict_seats(model, day: Date, hour: int, period: str) -> int:
    """Predicted occupied seats (0-96) for one hour."""
    x = pd.DataFrame([feature_row(day, hour, period)], columns=FEATURES)
    return int(_clip_seats(model.predict(x))[0])


def forecast_day(model, day: Date, period: str) -> np.ndarray:
    """Predicted occupied seats (0-96) for all 24 hours of a date."""
    x = pd.DataFrame([feature_row(day, h, period) for h in HOURS], columns=FEATURES)
    return _clip_seats(model.predict(x))
