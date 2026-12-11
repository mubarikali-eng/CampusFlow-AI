"""Automated tests for CampusFlow AI.

Run from the project folder (Windows CMD):
    py -m pip install pytest
    py -m pytest -q
"""
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import core  # noqa: E402
import model  # noqa: E402
from storage import Store, StorageError  # noqa: E402

TZ = core.TZ
WED = date(2026, 12, 9)   # a Wednesday
SAT = date(2026, 12, 12)  # a Saturday


# ----------------------------------------------------------------- model
def test_assumption_table_matches_brief():
    assert model.ASSUMED_PCT[model.NORMAL] == [5, 15, 50, 75, 65, 40, 20]
    assert model.ASSUMED_PCT[model.EXAM] == [35, 60, 95, 100, 100, 95, 75]
    assert model.ASSUMED_PCT[model.WEEKEND] == [5, 10, 25, 40, 35, 20, 10]


@pytest.mark.parametrize("hour,block", [(0, 0), (5, 0), (6, 1), (8, 1), (9, 2), (11, 2), (12, 3),
                                        (14, 3), (15, 4), (17, 4), (18, 5), (20, 5), (21, 6), (23, 6)])
def test_block_boundaries(hour, block):
    assert model.block_index(hour) == block


def test_block_rejects_invalid_hour():
    with pytest.raises(ValueError):
        model.block_index(24)


def test_period_options_by_day():
    assert model.period_options(WED) == [model.NORMAL, model.EXAM]
    assert model.period_options(SAT) == [model.WEEKEND, model.EXAM]


def test_feature_row():
    assert model.feature_row(SAT, 14, model.EXAM) == {"hour": 14, "day_of_week": 5,
                                                       "is_weekend": 1, "is_exam": 1}
    assert model.feature_row(WED, 0, model.NORMAL)["is_weekend"] == 0


def test_synthetic_data_shape_and_bounds():
    d = model.synthetic()
    assert len(d) == 7 * 2 * 24 * model.SYNTHETIC_REPEATS
    assert d["occupied_seats"].between(0, 96).all()
    assert set(d["hour"]) == set(range(24))
    # exam afternoon reaches full capacity in the assumptions
    exam_noon = d[(d.is_exam == 1) & (d.hour == 13)]["occupied_seats"]
    assert exam_noon.max() == 96


def test_random_forest_predictions_in_range():
    pytest.importorskip("sklearn")
    m = model.train_model()
    for day, period in [(WED, model.NORMAL), (WED, model.EXAM), (SAT, model.WEEKEND), (SAT, model.EXAM)]:
        f = model.forecast_day(m, day, period)
        assert len(f) == 24
        assert f.min() >= 0 and f.max() <= 96
    exam = model.forecast_day(m, WED, model.EXAM)
    normal = model.forecast_day(m, WED, model.NORMAL)
    assert exam[13] > normal[13]           # exam afternoons busier
    assert exam[13] >= 90                  # close to full
    assert normal[3] <= 12                 # night quiet
    assert model.predict_seats(m, WED, 13, model.EXAM) == exam[13]


# ----------------------------------------------------------------- maths
@pytest.mark.parametrize("seats,pct,free", [(0, 0.0, 96), (48, 50.0, 48), (96, 100.0, 0), (1, 1.0, 95)])
def test_occupancy_maths(seats, pct, free):
    assert core.pct_from_seats(seats) == pct
    assert core.available_seats(seats) == free


def test_seats_from_pct_clamped():
    assert core.seats_from_pct(0) == 0
    assert core.seats_from_pct(100) == 96
    assert core.seats_from_pct(50) == 48
    assert core.seats_from_pct(150) == 96


def test_crowd_levels():
    assert core.crowd_level(0).label == "Quiet"
    assert core.crowd_level(50).label == "Moderate"
    assert core.crowd_level(75).label == "Busy"
    assert core.crowd_level(100).label == "Very busy"


def test_hour_labels_all_24():
    labels = [core.hour_label(h) for h in range(24)]
    assert labels[0].startswith("00:00") and "12 AM" in labels[0]
    assert "12 PM" in labels[12] and labels[23].startswith("23:00")
    assert len(set(labels)) == 24


def test_recommend_today_only_future_hours():
    seats = [5] * 6 + [50] * 18
    now = datetime(2026, 12, 9, 20, 10, tzinfo=TZ)
    rec = core.recommend(seats, now.date(), now)
    assert rec["quietest"] == 20 and rec["daytime"] == 20
    late = datetime(2026, 12, 9, 22, 30, tzinfo=TZ)
    rec = core.recommend(seats, late.date(), late)
    assert rec["daytime"] is None and rec["quietest"] == 22


def test_recommend_future_day():
    seats = list(range(24, 0, -1))
    now = datetime(2026, 12, 9, 10, tzinfo=TZ)
    rec = core.recommend(seats, date(2026, 12, 10), now)
    assert rec["quietest"] == 23 and rec["daytime"] == 21


# ----------------------------------------------------------------- validation
NOW = datetime(2026, 12, 9, 14, 20, tzinfo=TZ)


def test_valid_report():
    assert core.validate_report(WED, 14, 15, model.NORMAL, 48, NOW) == []
    assert core.validate_report(WED, 14, 0, model.EXAM, 0, NOW) == []
    assert core.validate_report(WED, 14, 0, model.EXAM, 96, NOW) == []


@pytest.mark.parametrize("seats", [-1, 97, 1000, 4.5, "abc"])
def test_invalid_seat_values(seats):
    assert core.validate_report(WED, 14, 0, model.NORMAL, seats, NOW)


def test_missing_seats():
    assert core.validate_report(WED, 14, 0, model.NORMAL, None, NOW)


def test_future_observation_rejected():
    assert core.validate_report(WED, 15, 0, model.NORMAL, 10, NOW)
    assert core.validate_report(date(2026, 12, 10), 0, 0, model.NORMAL, 10, NOW)


def test_midnight_date_change():
    just_after_midnight = datetime(2026, 12, 10, 0, 5, tzinfo=TZ)   # Thursday 00:05
    assert core.validate_report(WED, 23, 45, model.NORMAL, 10, just_after_midnight) == []
    assert core.validate_report(date(2026, 12, 10), 0, 0, model.NORMAL, 10, just_after_midnight) == []
    assert core.validate_report(date(2026, 12, 10), 0, 15, model.NORMAL, 10, just_after_midnight)


def test_too_old_and_wrong_period():
    assert core.validate_report(WED - timedelta(days=8), 10, 0, model.NORMAL, 10, NOW)
    assert core.validate_report(WED, 10, 0, model.WEEKEND, 10, NOW)


def test_auto_moderation():
    assert core.auto_status(48, 45, "")[0] == "pending"
    assert core.auto_status(96, 5, "")[0] == "flagged"
    assert core.auto_status(48, 45, "see http://spam.example")[0] == "flagged"
    assert core.auto_status(48, 45, "call me 0555 123 45 67")[0] == "flagged"


def test_feedback_validation():
    good = {"ease_of_use": 5, "usefulness": 4, "prediction_accuracy": "N/A",
            "design_satisfaction": 5, "overall_rating": 4, "regular_use": "Yes", "improvements": ""}
    assert core.validate_feedback(good) == []
    assert core.validate_feedback({**good, "usefulness": None})
    assert core.validate_feedback({**good, "usefulness": "N/A"})
    assert core.validate_feedback({**good, "regular_use": None})
    assert core.validate_feedback({**good, "improvements": "mail me a@b.com"})


def test_clean_text():
    assert core.clean_text("  hi\x00there  ", 50) == "hithere"
    assert len(core.clean_text("x" * 500, 300)) == 300


def test_cooldown():
    t = datetime(2026, 12, 9, 12, 0, tzinfo=TZ)
    assert core.cooldown_left(None, t, timedelta(minutes=5)) == 0
    assert core.cooldown_left(t, t + timedelta(minutes=1), timedelta(minutes=5)) == 240
    assert core.cooldown_left(t, t + timedelta(minutes=6), timedelta(minutes=5)) == 0


def test_latest_public_report_skips_flagged():
    rows = [{"observed_at": "2026-12-09T10:00:00+00:00", "status": "approved", "occupied_seats": 10},
            {"observed_at": "2026-12-09T11:00:00+00:00", "status": "flagged", "occupied_seats": 96},
            {"observed_at": "2026-12-09T10:30:00+03:00", "status": "pending", "occupied_seats": 20}]
    assert core.latest_public_report(rows)["occupied_seats"] == 10
    assert core.latest_public_report([]) is None


# ----------------------------------------------------------------- export
def test_excel_csv_bom_and_injection_guard():
    df = pd.DataFrame({"comment": ["=HYPERLINK(\"x\")", "Kütüphane çok dolu", "+1"], "pct": [50.5, 1.0, 2.0]})
    out = core.excel_csv(df, ",")
    assert out.startswith(b"\xef\xbb\xbf")
    text = out.decode("utf-8-sig")
    assert "'=HYPERLINK" in text and "Kütüphane çok dolu" in text and "'+1" in text
    semi = core.excel_csv(df, ";").decode("utf-8-sig")
    assert "comment;pct" in semi and "50,5" in semi


def test_frames_handle_empty_tables():
    assert core.reports_frame([]).empty
    assert core.feedback_frame([]).empty
    assert core.mean_absolute_error(core.reports_frame([])) == (None, 0)


def test_mae():
    df = core.reports_frame([{"id": 1, "occupied_seats": 50, "predicted_seats": 40, "status": "approved"},
                             {"id": 2, "occupied_seats": 10, "predicted_seats": 20, "status": "approved"}])
    assert core.mean_absolute_error(df) == (10.0, 2)


# ----------------------------------------------------------------- storage
def test_local_storage_roundtrip_and_persistence(tmp_path):
    path = tmp_path / "t.db"
    s = Store(local_path=path)
    assert s.mode == "local"
    saved = s.insert("occupancy_reports", {"occupied_seats": 0, "status": "pending"})
    s.insert("occupancy_reports", {"occupied_seats": 96, "status": "pending"})
    s.update("occupancy_reports", saved["id"], {"status": "approved"})
    again = Store(local_path=path)          # simulates restarting the app
    rows = again.select("occupancy_reports")
    assert [r["occupied_seats"] for r in rows] == [0, 96]
    assert rows[0]["status"] == "approved" and "submitted_at" in rows[0]


def test_unknown_table_rejected(tmp_path):
    with pytest.raises(ValueError):
        Store(local_path=tmp_path / "x.db").insert("users; drop table x", {})


def test_production_without_database_refuses_to_save(tmp_path):
    s = Store(production=True, local_path=tmp_path / "x.db")
    assert s.mode == "disabled" and not s.writable
    with pytest.raises(StorageError):
        s.insert("student_feedback", {"overall_rating": 5})
    assert not (tmp_path / "x.db").exists()     # never silently falls back to SQLite


def test_incomplete_or_wrong_config_disabled():
    assert Store("https://x.supabase.co", "").mode == "disabled"
    assert Store("", "sb_secret_abc").mode == "disabled"
    assert Store("http://x.supabase.co", "sb_secret_abc").mode == "disabled"
    assert Store("https://x.supabase.co", "sb_publishable_abc").mode == "disabled"


class FakeResponse:
    def __init__(self, status=200, body=None):
        self.status_code, self._body = status, body

    def json(self):
        if self._body is None:
            raise ValueError
        return self._body


class FakeSession:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def request(self, method, url, **kw):
        self.calls.append((method, url, kw))
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def test_cloud_secret_key_headers():
    sess = FakeSession([FakeResponse(201, [{"id": 1}])])
    s = Store("https://abc.supabase.co/", "sb_secret_xyz", session=sess)
    assert s.insert("student_feedback", {"overall_rating": 5}) == {"id": 1}
    method, url, kw = sess.calls[0]
    assert method == "POST" and url == "https://abc.supabase.co/rest/v1/student_feedback"
    assert kw["headers"]["apikey"] == "sb_secret_xyz"
    assert "Authorization" not in kw["headers"]        # new keys are not JWTs
    assert kw["headers"]["Prefer"] == "return=representation"


def test_cloud_legacy_jwt_headers():
    sess = FakeSession([FakeResponse(200, [])])
    Store("https://abc.supabase.co", "eyJhbGciOi.test", session=sess).select("occupancy_reports")
    assert sess.calls[0][2]["headers"]["Authorization"] == "Bearer eyJhbGciOi.test"


def test_cloud_failure_never_reports_success():
    import requests
    for resp in [FakeResponse(500, {"message": "boom"}), FakeResponse(401, {}),
                 FakeResponse(201, []), FakeResponse(201, None), requests.ConnectionError("down")]:
        s = Store("https://abc.supabase.co", "sb_secret_supersecret", session=FakeSession([resp]))
        with pytest.raises(StorageError) as e:
            s.insert("occupancy_reports", {"occupied_seats": 1})
        assert "supersecret" not in str(e.value)          # key never leaks into messages


def test_cloud_pagination():
    page1 = [{"id": i} for i in range(1000)]
    sess = FakeSession([FakeResponse(200, page1), FakeResponse(200, [{"id": 1000}])])
    rows = Store("https://abc.supabase.co", "sb_secret_x", session=sess).select("occupancy_reports")
    assert len(rows) == 1001 and sess.calls[1][2]["params"]["offset"] == 1000


def test_cloud_update_uses_filter():
    sess = FakeSession([FakeResponse(200, [{"id": 7, "status": "approved"}])])
    Store("https://abc.supabase.co", "sb_secret_x", session=sess).update(
        "occupancy_reports", 7, {"status": "approved"})
    method, _, kw = sess.calls[0]
    assert method == "PATCH" and kw["params"] == {"id": "eq.7"}
