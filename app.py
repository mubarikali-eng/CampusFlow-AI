"""CampusFlow AI - Smart University Library Occupancy Prediction System.

Pilot: North Campus Library, Kavacık North Campus, Istanbul Medipol University.
Independent student project (not an official university service).

Run locally (Windows CMD):
    py -m pip install -r requirements.txt
    py -m streamlit run app.py
"""
from __future__ import annotations

import base64
import hmac
import os
import time
from datetime import date as Date, timedelta
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import core
import ui
from model import (CAPACITY, EXAM, HOURS, NORMAL, PERIODS, WEEKEND, assumption_table,
                   feature_row, forecast_day, period_options, predict_seats,
                   synthetic, train_model)
from storage import Store, StorageError, env_flag_production, running_on_streamlit_cloud

APP_DIR = Path(__file__).parent
st.set_page_config(
    page_title="CampusFlow AI | Find your space. Study smarter.",
    page_icon=str(APP_DIR / "assets" / "favicon.png"),
    layout="wide",
    initial_sidebar_state="collapsed",
)

PAGES = {"home": "Home", "report": "Report", "feedback": "Feedback",
         "about": "About", "team": "Team"}
PERIOD_COLORS = {NORMAL: "#257DE0", EXAM: "#F47230", WEEKEND: "#00B894"}  # validated palette
FEEDBACK_TARGET, REPORT_TARGET = 100, 200
ADMIN_SESSION_MINUTES = 60
ADMIN_MAX_ATTEMPTS, ADMIN_LOCK_MINUTES = 5, 5


# =============================================================================
# Configuration & cached resources
# =============================================================================
def setting(name: str) -> str:
    """Read a secret from Streamlit secrets, then from environment variables."""
    value = None
    try:
        value = st.secrets.get(name)
    except Exception:  # no secrets.toml file -> that's fine locally
        value = None
    if value in (None, ""):
        value = os.getenv(name, "")
    return str(value).strip()


@st.cache_resource(show_spinner=False)
def get_store() -> Store:
    production = (running_on_streamlit_cloud() or env_flag_production()
                  or setting("CAMPUSFLOW_ENV").lower() == "production")
    key = setting("SUPABASE_SECRET_KEY") or setting("SUPABASE_SERVICE_ROLE_KEY")
    return Store(setting("SUPABASE_URL"), key, production=production)


@st.cache_resource(show_spinner="Training the prediction model...")
def get_model():
    return train_model()


@st.cache_data(show_spinner=False)
def forecast(day_iso: str, period: str) -> list[int]:
    return [int(v) for v in forecast_day(get_model(), Date.fromisoformat(day_iso), period)]


@st.cache_data(show_spinner=False)
def synthetic_size() -> int:
    return len(synthetic())


@st.cache_data(show_spinner=False)
def photo_b64() -> str:
    return base64.b64encode((APP_DIR / "assets" / "library.jpg").read_bytes()).decode()


@st.cache_data(show_spinner=False)
def background_b64() -> str:
    return base64.b64encode((APP_DIR / "assets" / "background.jpg").read_bytes()).decode()


@st.cache_data(ttl=60, show_spinner=False)
def public_reports() -> tuple[list[dict], str]:
    """Reports for the public pages (cached for 60 s). Returns (rows, error)."""
    try:
        return get_store().select("occupancy_reports"), ""
    except StorageError as exc:
        return [], str(exc)


store = get_store()
NOW = core.now_local()
TODAY = NOW.date()
st.markdown(ui.CSS, unsafe_allow_html=True)
st.markdown(ui.page_background(background_b64()), unsafe_allow_html=True)


# =============================================================================
# Navigation (synchronised with ?page=... so QR codes can link to a page)
# =============================================================================
def _sync_query() -> None:
    st.query_params["page"] = st.session_state.nav


if "nav" not in st.session_state:
    wanted = st.query_params.get("page", "home")
    st.session_state.nav = wanted if wanted in PAGES else "home"

left, right = st.columns([1, 1.6], vertical_alignment="center")
with left:
    st.markdown(ui.logo_html(), unsafe_allow_html=True)
with right:
    st.radio("Navigation", list(PAGES), format_func=PAGES.get, key="nav",
             horizontal=True, label_visibility="collapsed", on_change=_sync_query)
page = st.session_state.nav


def storage_banner() -> None:
    if store.mode == "local":
        st.markdown(ui.note(
            "<b>Test mode.</b> Responses are saved only in a local file on this computer "
            "(campusflow_local.db). Configure Supabase before sharing the website publicly.",
            "warn", "database"), unsafe_allow_html=True)
    elif store.mode == "disabled":
        st.markdown(ui.note(
            f"<b>Submissions are paused.</b> {ui.escape(store.problem)} "
            "Predictions still work. (Project team: add the Supabase secrets in the app settings.)",
            "bad", "alert"), unsafe_allow_html=True)


# =============================================================================
# Shared chart
# =============================================================================
def day_chart(seats: list[int], selected_hour: int, reports: list[dict], day: Date):
    rows = []
    for h in HOURS:
        pct = core.pct_from_seats(seats[h])
        rows.append({"hour": core.short_hour(h), "pct": pct, "seats": seats[h],
                     "free": core.available_seats(seats[h]),
                     "level": core.crowd_level(pct).label, "selected": h == selected_hour})
    df = pd.DataFrame(rows)
    hour_axis = alt.X("hour:N", sort=None, title="Hour (Istanbul time)",
                      axis=alt.Axis(labelAngle=0, values=[core.short_hour(h) for h in range(0, 24, 3)],
                                    labelColor=ui.MUTED, titleColor=ui.MUTED, tickColor=ui.LINE,
                                    domainColor=ui.LINE))
    bars = alt.Chart(df).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=hour_axis,
        y=alt.Y("pct:Q", scale=alt.Scale(domain=[0, 100]), title="Predicted occupancy (%)",
                axis=alt.Axis(gridColor="#EDF1F5", labelColor=ui.MUTED, titleColor=ui.MUTED,
                              domain=False, tickCount=5)),
        color=alt.Color("level:N", title=None,
                        scale=alt.Scale(domain=core.LEVEL_ORDER, range=core.LEVEL_COLORS),
                        legend=alt.Legend(orient="top", labelColor=ui.INK, symbolType="square")),
        opacity=alt.condition("datum.selected", alt.value(1.0), alt.value(0.45)),
        tooltip=[alt.Tooltip("hour:N", title="Hour"),
                 alt.Tooltip("pct:Q", title="Predicted occupancy (%)", format=".0f"),
                 alt.Tooltip("seats:Q", title="Occupied seats (est.)"),
                 alt.Tooltip("free:Q", title="Available seats (est.)"),
                 alt.Tooltip("level:N", title="Crowd level")],
    )
    marker = alt.Chart(df[df["selected"]]).mark_text(
        dy=-10, fontWeight="bold", color=ui.NAVY, text="▼ your time").encode(
        x=alt.X("hour:N", sort=None), y=alt.Y("pct:Q"))
    layers = [bars, marker]

    pts = []
    for r in reports:
        when = core.to_local(r.get("observed_at"))
        if when and when.date() == day and r.get("status") in ("pending", "approved"):
            pts.append({"hour": core.short_hour(when.hour),
                        "pct": core.pct_from_seats(r.get("occupied_seats", 0)),
                        "seats": int(r.get("occupied_seats", 0)),
                        "time": when.strftime("%H:%M"),
                        "status": "Reviewed" if r.get("status") == "approved" else "Unverified"})
    if pts:
        layers.append(alt.Chart(pd.DataFrame(pts)).mark_point(
            shape="diamond", filled=True, size=110, color=ui.AMBER, stroke="#fff", strokeWidth=1.5
        ).encode(x=alt.X("hour:N", sort=None), y="pct:Q",
                 tooltip=[alt.Tooltip("time:N", title="Student report at"),
                          alt.Tooltip("seats:Q", title="Occupied seats (reported)"),
                          alt.Tooltip("pct:Q", title="Occupancy (%)", format=".0f"),
                          alt.Tooltip("status:N", title="Status")]))
    chart = alt.layer(*layers).properties(height=300).configure_view(stroke=None)
    return chart, bool(pts)


# =============================================================================
# Page: Home / prediction dashboard
# =============================================================================
def page_home() -> None:
    hero_period = period_options(TODAY)[0]
    now_seats = forecast(TODAY.isoformat(), hero_period)[NOW.hour]
    now_pct = core.pct_from_seats(now_seats)
    lvl = core.crowd_level(now_pct)
    st.markdown(ui.hero(photo_b64(), ui.hero_now_card(
        f"today {core.short_hour(NOW.hour)}", now_pct, core.available_seats(now_seats),
        lvl.label, lvl.color, hero_period)), unsafe_allow_html=True)
    storage_banner()

    st.markdown(ui.section("Plan your study session", "calendar"), unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    day = c1.date_input("Study date", value=TODAY, min_value=TODAY,
                        max_value=TODAY + timedelta(days=60), format="DD/MM/YYYY")
    hour = c2.selectbox("Study time", HOURS, index=NOW.hour, format_func=core.hour_label,
                        key="plan_hour")
    options = period_options(day)
    period = c3.selectbox("Academic period", options,
                          key=f"plan_period_{'weekend' if day.weekday() >= 5 else 'weekday'}",
                          help="Choose 'Examination period' during exam weeks. "
                               "Exam dates are selected manually (no official calendar is connected yet).")

    seats = forecast(day.isoformat(), period)
    occ = seats[hour]
    pct = core.pct_from_seats(occ)
    free = core.available_seats(occ)
    level = core.crowd_level(pct)
    rows, read_error = public_reports()

    left_col, right_col = st.columns([1.25, 1], gap="medium")
    with left_col:
        past = " &middot; this hour has already started or passed" if (day == TODAY and hour < NOW.hour) else ""
        st.markdown(f"""
<div class="cf-card">
  <span class="cf-tag ai">{ui.icon('sparkles', 13)} AI prediction</span>
  <div style="color:{ui.MUTED};font-size:.92rem;margin-top:10px">
    {day:%A, %d %B %Y} &middot; {core.short_hour(hour)} &middot; {ui.escape(period)}{past}</div>
  <div class="cf-pct">{pct:.0f}%</div>
  <div class="cf-level"><span class="cf-dot" style="background:{level.color}"></span>
    {ui.escape(level.label)} <span style="color:{ui.MUTED};font-weight:500">&middot; {ui.escape(level.hint)}</span></div>
  <div class="cf-track"><div class="cf-fill" style="width:{pct}%;background:{level.color}"></div></div>
  <div class="cf-stats">
    {ui.stat('users', 'Occupied (est.)', str(occ), 'seats')}
    {ui.stat('seat', 'Available (est.)', str(free), 'seats')}
    {ui.stat('building', 'Total capacity', str(CAPACITY), 'seats')}
  </div>
</div>""", unsafe_allow_html=True)

    with right_col:
        rec = core.recommend(seats, day, NOW)
        items = []
        if rec["daytime"] is not None:
            h = rec["daytime"]
            items.append(("target", f"Best daytime slot: {core.short_hour(h)}",
                          f"about {core.available_seats(seats[h])} free seats "
                          f"({core.pct_from_seats(seats[h]):.0f}% full)"))
        else:
            items.append(("target", "No daytime hours left today",
                          "Try tomorrow, or see the quietest hour below."))
        if rec["quietest"] is not None:
            h = rec["quietest"]
            items.append(("clock", f"Quietest hour: {core.short_hour(h)}",
                          f"about {core.available_seats(seats[h])} free seats &middot; library is open 24/7"))
        rec_html = "".join(
            f'<div class="cf-rec"><div class="cf-ibox">{ui.icon(i, 19)}</div><div>'
            f'<div class="cf-t">{ui.escape(t)}</div><div class="cf-d">{d}</div></div></div>'
            for i, t, d in items)
        st.markdown(f"""<div class="cf-card"><span class="cf-tag ai">{ui.icon('sparkles', 13)}
            Recommended study time</span><div style="margin-top:6px">{rec_html}</div></div>""",
                    unsafe_allow_html=True)

        latest = core.latest_public_report(rows)
        if read_error:
            body = (f'<p style="margin-top:10px">Student reports are temporarily unavailable. '
                    f'Predictions still work.</p>')
        elif latest is None:
            body = ('<p style="margin-top:10px">No student reports yet. Visiting the library? '
                    'Open <b>Report</b> and share how busy it is.</p>')
        else:
            when = core.to_local(latest["observed_at"])
            seats_r = int(latest["occupied_seats"])
            old = (NOW - when) > timedelta(hours=3)
            status = ('<span class="cf-tag good">Reviewed by team</span>'
                      if latest.get("status") == "approved"
                      else '<span class="cf-tag neutral">Unverified</span>')
            body = f"""
  <div style="display:flex;align-items:baseline;gap:10px;margin-top:10px">
    <div class="cf-display" style="font-size:2.1rem;font-weight:800;color:{ui.INK}">{seats_r}<span style="font-size:1rem;color:{ui.MUTED}"> / 96 occupied</span></div>
  </div>
  <p>{core.pct_from_seats(seats_r):.0f}% full &middot; {core.available_seats(seats_r)} seats available</p>
  <p style="font-size:.85rem">Observed {when:%d %b %Y, %H:%M} ({core.time_ago(when, NOW)}) {status}</p>
  {'<p style="font-size:.82rem;color:#B86E00">May be outdated - the library changes quickly.</p>' if old else ''}"""
        st.markdown(f"""<div class="cf-card"><span class="cf-tag student">{ui.icon('user_check', 13)}
            Latest student report</span>{body}</div>""", unsafe_allow_html=True)

    st.markdown(ui.section(f"24-hour forecast - {day:%A %d %B}", "chart"), unsafe_allow_html=True)
    chart, has_points = day_chart(seats, hour, rows, day)
    st.altair_chart(chart)
    legend = (f'<span>{ui.icon("sparkles", 14, ui.TEAL)} Bars = AI prediction</span>')
    if has_points:
        legend += f'<span><span style="color:{ui.AMBER};font-size:1.1rem">◆</span> Student reports (unverified unless reviewed)</span>'
    st.markdown(f'<div class="cf-legend">{legend}</div>', unsafe_allow_html=True)
    st.markdown(ui.note(
        "<b>How to read this:</b> predictions come from a model trained on the team's <b>assumed</b> "
        "occupancy patterns (synthetic data), not live sensors. Their real-world accuracy has not "
        "been verified yet. Student reports help us check and improve them.", "", "alert"),
        unsafe_allow_html=True)


# =============================================================================
# Page: Report occupancy
# =============================================================================
def page_report() -> None:
    st.markdown(ui.page_header(photo_b64(), "Community observations", "Report library occupancy",
                               "In the library? Tell us how many seats are taken. "
                               "It takes 20 seconds and no names are needed."), unsafe_allow_html=True)
    storage_banner()
    saved = st.session_state.pop("report_flash", None)
    if saved:
        st.success(saved, icon="✅")
    if not store.writable:
        st.error("Reporting is not available right now because the database is not configured. "
                 "Nothing can be saved, so the form is hidden.")
        return

    n = st.session_state.setdefault("report_nonce", 0)
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        day = c1.date_input("Observation date", value=TODAY,
                            min_value=TODAY - timedelta(days=core.MAX_REPORT_AGE_DAYS),
                            max_value=TODAY, format="DD/MM/YYYY", key=f"r_day_{n}")
        hour = c2.selectbox("Hour", HOURS, index=NOW.hour, format_func=core.hour_label,
                            key=f"r_hour_{n}")
        minute = c3.selectbox("Minute", [0, 15, 30, 45], index=NOW.minute // 15,
                              format_func=lambda m: f":{m:02d}", key=f"r_min_{n}")
        period = st.selectbox("Academic period", period_options(day),
                              key=f"r_period_{n}_{day.weekday() >= 5}")
        method = st.radio("How would you like to report?",
                          ["Count occupied seats", "Estimate a percentage"],
                          horizontal=True, key=f"r_method_{n}")
        if method == "Count occupied seats":
            raw = st.number_input("Occupied seats (0 to 96)", min_value=0, max_value=CAPACITY,
                                  value=None, step=1, placeholder="e.g. 48", key=f"r_seats_{n}")
            seats = None if raw is None else int(raw)
            input_method = "seat_count"
        else:
            raw = st.number_input("Estimated occupancy (%)", min_value=0, max_value=100,
                                  value=None, step=5, placeholder="e.g. 50", key=f"r_pct_{n}")
            seats = None if raw is None else core.seats_from_pct(raw)
            input_method = "percentage"

        if seats is not None and 0 <= seats <= CAPACITY:
            p = core.pct_from_seats(seats)
            lv = core.crowd_level(p)
            st.markdown(f"""<div class="cf-stats" style="margin:4px 0 14px">
              {ui.stat('users', 'Occupied', str(seats), 'seats')}
              {ui.stat('chart', 'Occupancy', f'{p:.0f}', '%')}
              {ui.stat('seat', 'Available', str(core.available_seats(seats)), 'seats')}
              {ui.stat('target', 'Crowd level', lv.label)}</div>""", unsafe_allow_html=True)

        comment = st.text_area("Comment (optional)", max_chars=core.REPORT_COMMENT_MAX,
                               placeholder="e.g. Almost every desk near the windows is taken.",
                               help="Please do not include names or personal information.",
                               key=f"r_comment_{n}")
        honest = st.checkbox("I was in the North Campus Library at this time and this is my honest count or estimate.",
                             key=f"r_honest_{n}")
        clicked = st.button("Submit report", type="primary", key="submit_report")

    if not clicked:
        st.caption("Your report is stored separately from the AI predictions. The team reviews reports "
                   "before using them to evaluate or retrain the model.")
        return

    errors = core.validate_report(day, hour, minute, period, seats, core.now_local())
    comment_clean = core.clean_text(comment, core.REPORT_COMMENT_MAX)
    if not honest:
        errors.append("Please tick the confirmation box.")
    pd_warning = core.personal_data_warning(comment_clean)
    if pd_warning:
        errors.append(pd_warning)
    wait = core.cooldown_left(st.session_state.get("last_report"), core.now_local(), core.REPORT_COOLDOWN)
    if wait:
        errors.append(f"Thanks! You recently sent a report. Please wait {wait // 60 + 1} min before sending another.")
    if errors:
        for e in errors:
            st.error(e)
        return

    observed = core.combine_local(day, hour, minute)
    predicted = predict_seats(get_model(), day, hour, period)
    status, reason = core.auto_status(seats, predicted, comment_clean)
    feats = feature_row(day, hour, period)
    row = {
        "observed_at": observed.isoformat(),
        "academic_period": period,
        "day_of_week": feats["day_of_week"],
        "is_weekend": bool(feats["is_weekend"]),
        "is_exam": bool(feats["is_exam"]),
        "occupied_seats": int(seats),
        "occupancy_pct": core.pct_from_seats(seats),
        "available_seats": core.available_seats(seats),
        "input_method": input_method,
        "predicted_seats": int(predicted),
        "comment": comment_clean,
        "status": status,
        "flag_reason": reason,
    }
    try:
        with st.spinner("Saving your report..."):
            store.insert("occupancy_reports", row)
    except StorageError as exc:
        st.error(f"Your report was NOT saved. {exc}")
        return
    public_reports.clear()
    st.session_state.last_report = core.now_local()
    st.session_state.report_nonce = n + 1
    st.session_state.report_flash = (
        f"Report saved - thank you! {seats} of 96 seats occupied "
        f"({core.pct_from_seats(seats):.0f}%, {core.available_seats(seats)} available) "
        f"at {observed:%d %b %Y, %H:%M}.")
    st.rerun()


# =============================================================================
# Page: Feedback
# =============================================================================
def page_feedback() -> None:
    st.markdown(ui.page_header(photo_b64(), "Anonymous survey - about 1 minute",
                               "Help us improve CampusFlow AI",
                               "No names, student numbers, phone numbers or emails. "
                               "Just your honest opinion."), unsafe_allow_html=True)
    storage_banner()
    if not store.writable:
        st.error("The survey is not available right now because the database is not configured.")
        return
    if st.session_state.get("feedback_done"):
        st.markdown(f"""<div class="cf-card" style="text-align:center;padding:34px">
          <div style="color:{ui.TEAL}">{ui.icon('check', 44)}</div>
          <h3 class="cf-display">Thank you! Your feedback was saved.</h3>
          <p>It helps us improve CampusFlow AI and evaluate the project.</p></div>""",
                    unsafe_allow_html=True)
        if st.button("Send another response"):
            st.session_state.feedback_done = False
            st.rerun()
        return

    scale = [1, 2, 3, 4, 5]
    with st.form("feedback_form"):
        st.markdown("**1 = very poor / very difficult, 5 = excellent / very easy**")
        a = {}
        a["ease_of_use"] = st.radio("1. How easy is CampusFlow AI to use?", scale, index=None, horizontal=True)
        a["usefulness"] = st.radio("2. How useful is the application?", scale, index=None, horizontal=True)
        a["prediction_accuracy"] = st.radio(
            "3. How accurate did you find the prediction, if you visited the library?",
            scale + [core.NOT_APPLICABLE], index=None, horizontal=True,
            format_func=lambda v: "Not applicable" if v == core.NOT_APPLICABLE else str(v))
        a["regular_use"] = st.radio("4. Would you use CampusFlow AI regularly?",
                                    core.REGULAR_USE_OPTIONS, index=None, horizontal=True)
        a["design_satisfaction"] = st.radio("5. How satisfied are you with the website design?",
                                            scale, index=None, horizontal=True)
        a["overall_rating"] = st.radio("6. Overall rating out of five", scale, index=None,
                                       horizontal=True, format_func=lambda v: "★" * v)
        a["improvements"] = st.text_area("7. What improvements would you suggest? (optional)",
                                         max_chars=core.FEEDBACK_TEXT_MAX,
                                         placeholder="Anything we could do better?")
        sent = st.form_submit_button("Send feedback", type="primary")

    if not sent:
        return
    a["improvements"] = core.clean_text(a["improvements"], core.FEEDBACK_TEXT_MAX)
    errors = core.validate_feedback(a)
    wait = core.cooldown_left(st.session_state.get("last_feedback"), core.now_local(), core.FEEDBACK_COOLDOWN)
    if wait:
        errors.append(f"You have just sent feedback. Please wait {wait // 60 + 1} min before sending another.")
    if errors:
        for e in errors:
            st.error(e)
        return
    row = {k: (None if v == core.NOT_APPLICABLE else v) for k, v in a.items()}
    row["status"] = "visible"
    try:
        with st.spinner("Saving..."):
            store.insert("student_feedback", row)
    except StorageError as exc:
        st.error(f"Your feedback was NOT saved. {exc}")
        return
    st.session_state.feedback_done = True
    st.session_state.last_feedback = core.now_local()
    st.rerun()


# =============================================================================
# Page: About
# =============================================================================
def page_about() -> None:
    st.markdown(ui.page_header(photo_b64(), "About the project", "How CampusFlow AI works",
                               "A student startup prototype that predicts library crowding "
                               "and learns from real student observations."), unsafe_allow_html=True)
    rows, err = public_reports()
    n_reports = "unavailable" if err else str(len(rows))

    st.markdown('<div class="cf-grid">' + "".join([
        ui.feature("alert", "The problem",
                   "<p>Students walk to the library without knowing whether a seat is free. "
                   "During exam periods the North Campus Library (96 seats) can fill up completely, "
                   "and time is lost searching for space.</p>"),
        ui.feature("sparkles", "The solution",
                   "<p>CampusFlow AI estimates how busy the library will be for any date and hour, "
                   "recommends quieter study times, and shows the latest student-reported occupancy.</p>"),
        ui.feature("users", "Built with students",
                   "<p>Students report what they actually see. These observations are reviewed by the "
                   "team and will be used to check and improve the predictions.</p>"),
    ]) + "</div>", unsafe_allow_html=True)

    st.markdown(ui.section("How the AI model makes predictions", "brain"), unsafe_allow_html=True)
    c1, c2 = st.columns([1.1, 1], gap="medium")
    with c1:
        st.markdown(f"""<div class="cf-card">
<p><b>Algorithm:</b> Random Forest Regression (scikit-learn, 150 decision trees).</p>
<p><b>Inputs (features):</b> hour of the day, day of the week, weekend status and examination-period status.</p>
<p><b>Output:</b> predicted occupied seats, always limited to 0-96, converted to occupancy % = seats / 96 &times; 100
and available seats = 96 &minus; occupied.</p>
<p><b>Training data:</b> {synthetic_size():,} <b>synthetic</b> records generated from the team's assumed
occupancy table below, plus small random variation (&plusmn;4 points) to mimic day-to-day differences.</p>
<p><b>Exam periods</b> are selected manually; automatic detection can be added once a verified academic
calendar is available.</p></div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("**Assumed occupancy (%) used to create the training data**")
        st.dataframe(assumption_table(), hide_index=True)
        st.caption("These values are the team's assumptions based on experience, not measured data.")

    st.markdown(ui.section("Synthetic data vs. real observations", "database"), unsafe_allow_html=True)
    st.markdown('<div class="cf-grid">' + "".join([
        ui.feature("layers", "Synthetic data (used today)",
                   f"<ul><li>Generated by code from assumptions</li><li>{synthetic_size():,} records</li>"
                   "<li>Lets the prototype work before real data exists</li>"
                   "<li>Cannot prove real-world accuracy</li></ul>"),
        ui.feature("user_check", "Real observations (being collected)",
                   f"<ul><li>Submitted by students in the library</li><li>{n_reports} reports so far</li>"
                   "<li>Stored separately, with observation time and submission time</li>"
                   "<li>Reviewed by the team before being trusted</li></ul>"),
    ]) + "</div>", unsafe_allow_html=True)

    st.markdown(ui.section("Data workflow", "refresh"), unsafe_allow_html=True)
    steps = [
        ("Generate initial synthetic training data", "good", "Done"),
        ("Train the Random Forest model", "good", "Done"),
        ("Generate occupancy predictions", "good", "Done"),
        ("Display predictions to students", "good", "Live"),
        ("Collect real occupancy reports", "warn", "Collecting"),
        ("Store reports in the online database", "good", "Built"),
        ("Review and clean the collected data", "good", "Tools ready"),
        ("Compare predictions with real observations", "warn", "Tool ready, needs data"),
        ("Retrain the model when enough reliable data exists", "neutral", "Planned"),
    ]
    st.markdown('<div class="cf-card"><ol class="cf-steps">' + "".join(
        f'<li><span class="cf-st">{ui.escape(s)}</span><span class="cf-tag {k}">{ui.escape(t)}</span></li>'
        for s, k, t in steps) + "</ol></div>", unsafe_allow_html=True)
    st.markdown(ui.note(
        "<b>Validation &amp; moderation:</b> impossible values (below 0, above 96, future times, wrong period "
        "for the date) are blocked in the app <i>and</i> in the database. Reports that differ strongly from the "
        "prediction, or contain links or personal data, are automatically flagged and hidden until the team "
        "reviews them. The team can approve or reject every report.", "", "shield"),
        unsafe_allow_html=True)

    st.markdown(ui.section("Current limitations", "alert"), unsafe_allow_html=True)
    st.markdown("""<div class="cf-card"><ul style="margin:0 0 0 18px;color:#5B6B7F">
<li>Predictions are based on assumptions, so their real-world accuracy is <b>not yet verified</b>.</li>
<li>No live sensors: the app cannot see actual free seats right now.</li>
<li>Student reports are self-reported and may be inaccurate until reviewed.</li>
<li>Examination periods are chosen manually by the user.</li>
<li>Retraining with real data is planned, not automatic in this version.</li>
<li>Pilot covers one library (North Campus, 96 seats, one study area).</li></ul></div>""",
                unsafe_allow_html=True)

    st.markdown(ui.section("For universities (proposed business model)", "briefcase"), unsafe_allow_html=True)
    st.markdown('<div class="cf-grid">' + "".join([
        ui.feature("users", "Free for students",
                   "<p>The basic occupancy prediction service stays free for students.</p>"),
        ui.feature("building", "Paid by institutions",
                   "<ul><li>Institutional subscriptions</li><li>Licensing</li><li>Implementation services</li>"
                   "<li>Premium analytics dashboards</li></ul>"),
        ui.feature("chart", "Why not build it themselves?",
                   "<ul><li>Ready-made, tested system: no in-house development project</li>"
                   "<li>Data collection and moderation workflow included</li>"
                   "<li>Ongoing model maintenance and support</li>"
                   "<li>Low cost compared with hiring developers</li></ul>"),
        ui.feature("globe", "Expanding to other universities",
                   "<ul><li>Onboarding: library capacity, opening hours, study areas</li>"
                   "<li>Academic calendar for exam periods</li><li>QR-code reporting posters in each library</li>"
                   "<li>Later: optional entry counters or Wi-Fi counts, with the university's permission</li></ul>"),
        ui.feature("message", "Customer relationships",
                   "<ul><li>Free pilot with one library</li><li>Dedicated onboarding and training</li>"
                   "<li>Regular usage and occupancy reports</li><li>Feedback channel for library staff</li></ul>"),
        ui.feature("target", "Expected benefits (not yet demonstrated)",
                   "<ul><li>Better use of library capacity</li><li>Less student frustration</li>"
                   "<li>Understanding of peak demand</li><li>Better resource planning</li></ul>"),
    ]) + "</div>", unsafe_allow_html=True)
    st.markdown(ui.note(
        "<b>Privacy:</b> no names, student numbers, phone numbers or emails are collected. The library photo is "
        "shows no identifiable students. CampusFlow AI is an independent student project, not an "
        "official Istanbul Medipol University service.", "", "lock"), unsafe_allow_html=True)


# =============================================================================
# Page: Team (private admin dashboard)
# =============================================================================
def admin_login(password: str) -> bool:
    ss = st.session_state
    now_ts = time.time()
    if ss.get("admin_ok") and now_ts - ss.get("admin_since", 0) < ADMIN_SESSION_MINUTES * 60:
        return True
    ss["admin_ok"] = False
    locked_until = ss.get("admin_locked_until", 0)
    if now_ts < locked_until:
        st.error(f"Too many wrong attempts. Try again in {int(locked_until - now_ts) // 60 + 1} min.")
        return False
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        with st.form("admin_login"):
            st.markdown(f"<div style='color:{ui.NAVY}'>{ui.icon('lock', 28)}</div>"
                        "<h3 class='cf-display' style='margin:6px 0'>Team login</h3>"
                        "<p style='color:#5B6B7F'>Private dashboard for the CampusFlow AI project team.</p>",
                        unsafe_allow_html=True)
            entered = st.text_input("Team password", type="password")
            go = st.form_submit_button("Sign in", type="primary")
    if go:
        if entered and hmac.compare_digest(entered.encode("utf-8"), password.encode("utf-8")):
            ss["admin_ok"], ss["admin_since"], ss["admin_attempts"] = True, now_ts, 0
            st.rerun()
        ss["admin_attempts"] = ss.get("admin_attempts", 0) + 1
        time.sleep(1.0)  # slows down password guessing
        if ss["admin_attempts"] >= ADMIN_MAX_ATTEMPTS:
            ss["admin_locked_until"], ss["admin_attempts"] = now_ts + ADMIN_LOCK_MINUTES * 60, 0
        with mid:
            st.error("Incorrect password.")
    return False


def period_line_chart(f: pd.DataFrame):
    g = (f.assign(hour=f["observed_at"].dt.hour)
         .groupby(["academic_period", "hour"], as_index=False)
         .agg(avg=("occupancy_pct", "mean"), n=("id", "count")))
    g["hour_label"] = g["hour"].map(core.short_hour)
    present = [p for p in PERIODS if p in set(g["academic_period"])]
    return alt.Chart(g).mark_line(point=alt.OverlayMarkDef(size=60, filled=True), strokeWidth=2).encode(
        x=alt.X("hour:Q", scale=alt.Scale(domain=[0, 23]), title="Hour (Istanbul time)",
                axis=alt.Axis(values=list(range(0, 24, 3)), labelExpr="datum.value + ':00'")),
        y=alt.Y("avg:Q", scale=alt.Scale(domain=[0, 100]), title="Average reported occupancy (%)"),
        color=alt.Color("academic_period:N", title=None,
                        scale=alt.Scale(domain=present, range=[PERIOD_COLORS[p] for p in present]),
                        legend=alt.Legend(orient="top")),
        tooltip=[alt.Tooltip("academic_period:N", title="Period"), alt.Tooltip("hour_label:N", title="Hour"),
                 alt.Tooltip("avg:Q", title="Average %", format=".0f"), alt.Tooltip("n:Q", title="Reports")],
    ).properties(height=300)


def single_bar(df: pd.DataFrame, x: str, y: str, x_title: str, y_title: str, sort=None,
               horizontal: bool = False, y_max: float | None = None):
    scale = alt.Scale(domain=[0, y_max]) if y_max else alt.Undefined
    if horizontal:
        enc = dict(y=alt.Y(f"{x}:N", sort=sort, title=None),
                   x=alt.X(f"{y}:Q", title=y_title, scale=scale))
        mark = alt.Chart(df).mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4, color=ui.TEAL)
    else:
        enc = dict(x=alt.X(f"{x}:N", sort=sort, title=x_title, axis=alt.Axis(labelAngle=0)),
                   y=alt.Y(f"{y}:Q", title=y_title, scale=scale))
        mark = alt.Chart(df).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, color=ui.TEAL)
    tips = [alt.Tooltip(f"{c}:{'Q' if pd.api.types.is_numeric_dtype(df[c]) else 'N'}", title=c,
                        format=".2f" if pd.api.types.is_float_dtype(df[c]) else "")
            for c in df.columns]
    return mark.encode(**enc, tooltip=tips).properties(height=260)


def page_team() -> None:
    password = setting("ADMIN_PASSWORD")
    if not password:
        st.markdown(ui.page_header(photo_b64(), "Private", "Team dashboard",
                                   "Only for the CampusFlow AI project team."), unsafe_allow_html=True)
        st.info("The team dashboard is switched off because ADMIN_PASSWORD is not set. "
                "Add it to .streamlit/secrets.toml (local) or the app's Secrets (Streamlit Cloud).")
        return
    if not admin_login(password):
        return

    top_l, top_r = st.columns([3, 1], vertical_alignment="center")
    with top_l:
        st.markdown(ui.section("Team dashboard", "shield"), unsafe_allow_html=True)
    with top_r:
        if st.button("Sign out"):
            st.session_state["admin_ok"] = False
            st.rerun()
    ok, msg = store.health()
    st.markdown(ui.note(f"<b>Database:</b> {ui.escape(msg)}", "" if ok else "bad", "database"),
                unsafe_allow_html=True)
    if len(password) < 12:
        st.warning("Your ADMIN_PASSWORD is short. Use at least 12 random characters.")
    if not ok:
        return
    try:
        rdf = core.reports_frame(store.select("occupancy_reports"))
        fdf_all = core.feedback_frame(store.select("student_feedback"))
    except StorageError as exc:
        st.error(f"Could not load data: {exc}")
        return
    fdf = fdf_all[fdf_all["status"] != "hidden"]
    usable = rdf[rdf["status"].isin(["pending", "approved"])]
    review_n = int(rdf["status"].isin(["pending", "flagged"]).sum())
    avg_overall = fdf["overall_rating"].mean()

    st.markdown('<div class="cf-kpis">' + "".join([
        ui.kpi("message", "Feedback responses", str(len(fdf)),
               f"{len(fdf_all) - len(fdf)} hidden" if len(fdf_all) != len(fdf) else "visible responses"),
        ui.kpi("target", "Average overall rating",
               "-" if pd.isna(avg_overall) else f"{avg_overall:.2f} / 5", "from visible feedback"),
        ui.kpi("user_check", "Occupancy reports", str(len(rdf)),
               f"{int((rdf['status'] == 'approved').sum())} approved"),
        ui.kpi("alert", "Waiting for review", str(review_n), "pending + flagged"),
    ]) + "</div>", unsafe_allow_html=True)

    tabs = st.tabs(["Overview", "Occupancy trends", "Feedback", "Review & moderate", "Export"])

    # ---------------- Overview
    with tabs[0]:
        st.markdown('<div class="cf-card">' +
                    ui.progress("Feedback responses (target)", len(fdf), FEEDBACK_TARGET) +
                    ui.progress("Usable occupancy observations (target)", len(usable), REPORT_TARGET, ui.NAVY_2) +
                    "<p style='font-size:.82rem'>Targets are goals, not achieved results.</p></div>",
                    unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Recent occupancy reports**")
            recent = rdf.head(10)[["observed_at", "academic_period", "occupied_seats",
                                   "occupancy_pct", "status"]].copy()
            recent["observed_at"] = recent["observed_at"].dt.strftime("%d %b %H:%M")
            st.dataframe(recent, hide_index=True)
        with c2:
            st.markdown("**Recent feedback**")
            recent_f = fdf_all.head(10)[["submitted_at", "overall_rating", "regular_use",
                                         "improvements", "status"]].copy()
            recent_f["submitted_at"] = recent_f["submitted_at"].dt.strftime("%d %b %H:%M")
            st.dataframe(recent_f, hide_index=True)

    # ---------------- Occupancy trends
    with tabs[1]:
        scope = st.radio("Include", ["Approved + unverified (pending)", "Approved only"], horizontal=True)
        f = usable if scope.startswith("Approved +") else rdf[rdf["status"] == "approved"]
        f = f.dropna(subset=["observed_at", "occupancy_pct"])
        if f.empty:
            st.info("No reports in this selection yet. Charts appear once students submit reports.")
        else:
            st.markdown("**Average reported occupancy by hour and academic period**")
            st.altair_chart(period_line_chart(f))
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**By day of the week**")
                days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
                d = (f.assign(day=f["observed_at"].dt.dayofweek.map(lambda i: days[i]))
                     .groupby("day", as_index=False).agg(avg_pct=("occupancy_pct", "mean"),
                                                         reports=("id", "count")))
                st.altair_chart(single_bar(d, "day", "avg_pct", "Day", "Average occupancy (%)",
                                           sort=days, y_max=100))
            with c2:
                st.markdown("**Normal days vs. exam periods vs. weekends**")
                comp = (f.groupby("academic_period").agg(
                    reports=("id", "count"), avg_reported_pct=("occupancy_pct", "mean"),
                    max_reported_pct=("occupancy_pct", "max"),
                    avg_predicted_pct=("predicted_seats", lambda s: (s * 100 / CAPACITY).mean()))
                        .reindex([p for p in PERIODS if p in set(f["academic_period"])]).round(1)
                        .reset_index())
                st.dataframe(comp, hide_index=True)
            mae, n = core.mean_absolute_error(f)
            if mae is not None:
                st.markdown(ui.note(
                    f"<b>Prediction vs. reports:</b> mean absolute error = <b>{mae} seats</b> "
                    f"({mae * 100 / CAPACITY:.1f} percentage points) across <b>{n}</b> reports in this selection. "
                    + ("<br>Fewer than 30 reports: this number is not reliable yet. " if n < 30 else "")
                    + "Student reports are not independent measurements, so treat this as an early indication, "
                      "not a validated accuracy.", "warn" if n < 30 else "", "target"),
                    unsafe_allow_html=True)

    # ---------------- Feedback
    with tabs[2]:
        if fdf.empty:
            st.info("No feedback yet.")
        else:
            labels = {"ease_of_use": "Ease of use", "usefulness": "Usefulness",
                      "prediction_accuracy": "Prediction accuracy",
                      "design_satisfaction": "Design satisfaction", "overall_rating": "Overall rating"}
            avg = pd.DataFrame([{"question": labels[k], "average": round(fdf[k].mean(), 2),
                                 "answers": int(fdf[k].notna().sum())} for k in labels]).dropna()
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Average score per question (1-5)**")
                st.altair_chart(single_bar(avg, "question", "average", "", "Average (1-5)",
                                           sort=list(labels.values()), horizontal=True, y_max=5))
                st.caption("'Not applicable' answers to the accuracy question are excluded.")
            with c2:
                st.markdown("**Overall rating distribution**")
                dist = (fdf["overall_rating"].value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
                        .rename_axis("stars").reset_index(name="responses"))
                dist["stars"] = dist["stars"].map(lambda v: f"{int(v)}★")
                st.altair_chart(single_bar(dist, "stars", "responses", "Rating", "Responses",
                                           sort=[f"{i}★" for i in range(1, 6)]))
            reg = (fdf["regular_use"].value_counts().reindex(core.REGULAR_USE_OPTIONS, fill_value=0)
                   .rename_axis("answer").reset_index(name="responses"))
            st.markdown("**Would you use CampusFlow AI regularly?**")
            st.dataframe(reg, hide_index=True)
            st.markdown("**Suggested improvements**")
            txt = fdf[fdf["improvements"].fillna("").str.len() > 0][["submitted_at", "overall_rating", "improvements"]].copy()
            txt["submitted_at"] = txt["submitted_at"].dt.strftime("%d %b %Y %H:%M")
            st.dataframe(txt, hide_index=True)

    # ---------------- Review & moderate
    with tabs[3]:
        st.markdown("Change the **status** column, then press **Save changes**. "
                    "Approved reports are labelled 'Reviewed' on the homepage; rejected and flagged "
                    "reports are hidden from students. Nothing is deleted.")
        show = st.radio("Show", ["Needs review (pending + flagged)", "All reports"], horizontal=True)
        rv = rdf if show == "All reports" else rdf[rdf["status"].isin(["pending", "flagged"])]
        rv = rv[["id", "status", "observed_at", "submitted_at", "academic_period", "occupied_seats",
                 "occupancy_pct", "predicted_seats", "comment", "flag_reason"]].copy()
        for c in ("observed_at", "submitted_at"):
            rv[c] = rv[c].dt.strftime("%d %b %Y %H:%M")
        if rv.empty:
            st.success("Nothing to review right now.")
        else:
            edited = st.data_editor(
                rv, hide_index=True, key="review_reports",
                disabled=[c for c in rv.columns if c != "status"],
                column_config={"status": st.column_config.SelectboxColumn(
                    "status", options=core.REPORT_STATUSES, required=True)})
            if st.button("Save changes", type="primary", key="save_reports"):
                save_status_changes("occupancy_reports", rv, edited, reviewed=True)

        st.markdown("**Feedback moderation** - hide spam or offensive responses (hidden feedback is "
                    "excluded from statistics).")
        fv = fdf_all[["id", "status", "submitted_at", "overall_rating", "improvements"]].copy()
        fv["submitted_at"] = fv["submitted_at"].dt.strftime("%d %b %Y %H:%M")
        if fv.empty:
            st.info("No feedback yet.")
        else:
            edited_f = st.data_editor(
                fv, hide_index=True, key="review_feedback",
                disabled=[c for c in fv.columns if c != "status"],
                column_config={"status": st.column_config.SelectboxColumn(
                    "status", options=core.FEEDBACK_STATUSES, required=True)})
            if st.button("Save feedback changes", key="save_feedback"):
                save_status_changes("student_feedback", fv, edited_f, reviewed=False)

    # ---------------- Export
    with tabs[4]:
        sep_label = st.radio("Excel format", ["Comma (,) - most computers",
                                              "Semicolon (;) - Turkish/European Excel settings"],
                             help="If Excel shows everything in one column, use the semicolon version.")
        sep = ";" if sep_label.startswith("Semicolon") else ","
        stamp = NOW.strftime("%Y%m%d_%H%M")
        c1, c2, c3 = st.columns(3)
        c1.download_button("All occupancy reports (.csv)", core.excel_csv(rdf, sep),
                           file_name=f"campusflow_occupancy_reports_{stamp}.csv", mime="text/csv")
        c2.download_button("Approved reports only (.csv)",
                           core.excel_csv(rdf[rdf["status"] == "approved"], sep),
                           file_name=f"campusflow_approved_reports_{stamp}.csv", mime="text/csv")
        c3.download_button("Student feedback (.csv)", core.excel_csv(fdf_all, sep),
                           file_name=f"campusflow_feedback_{stamp}.csv", mime="text/csv")
        st.caption("Files open directly in Microsoft Excel (UTF-8 with BOM, Turkish characters preserved). "
                   "Text starting with = + - @ is prefixed with ' to prevent spreadsheet formula injection.")


def save_status_changes(table: str, before: pd.DataFrame, after: pd.DataFrame, reviewed: bool) -> None:
    old = dict(zip(before["id"].astype(int), before["status"]))
    changes = {int(i): s for i, s in zip(after["id"], after["status"]) if old.get(int(i)) != s}
    if not changes:
        st.info("No changes to save.")
        return
    done, failed = 0, []
    for row_id, status in changes.items():
        fields = {"status": status}
        if reviewed:
            fields["reviewed_at"] = core.now_local().isoformat()
        try:
            store.update(table, row_id, fields)
            done += 1
        except StorageError as exc:
            failed.append(f"#{row_id}: {exc}")
    public_reports.clear()
    if failed:
        st.error(f"{done} saved, {len(failed)} failed: " + "; ".join(failed))
    else:
        st.toast(f"Saved {done} change(s).")
        st.rerun()


# =============================================================================
# Router
# =============================================================================
{"home": page_home, "report": page_report, "feedback": page_feedback,
 "about": page_about, "team": page_team}[page]()
st.markdown(ui.footer(), unsafe_allow_html=True)
