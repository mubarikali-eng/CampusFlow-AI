"""CampusFlow AI - visual design: CSS, logo, icons and small HTML components.

Everything that is inserted into HTML from data is escaped with html.escape.
"""
from __future__ import annotations

from html import escape

NAVY = "#0B2545"
NAVY_2 = "#13315C"
TEAL = "#0E9AA7"
TEAL_DARK = "#08707A"
AMBER = "#B86E00"     # student-report accent (distinct from AI teal)
INK = "#14213D"
MUTED = "#5B6B7F"
LINE = "#E3E9F0"
BG = "#F5F8FB"

# --------------------------------------------------------------------------
# Icons (stroke icons, 24x24 grid)
# --------------------------------------------------------------------------
_ICONS = {
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>'
             '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "seat": '<path d="M7 11V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v6"/><path d="M5 11h14a1 1 0 0 1 1 1v3H4v-3a1 1 0 0 1 1-1z"/>'
            '<path d="M6 15v6M18 15v6"/>',
    "sparkles": '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/>'
                '<path d="M19 3v4M17 5h4"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "check": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="M22 4 12 14.01l-3-3"/>',
    "alert": '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
             '<path d="M12 9v4M12 17h.01"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M7 16v-4M12 16V8M17 16v-7"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "building": '<rect x="4" y="2" width="16" height="20" rx="2"/>'
                '<path d="M9 22v-4h6v4M8 6h.01M12 6h.01M16 6h.01M8 10h.01M12 10h.01M16 10h.01M8 14h.01M12 14h.01M16 14h.01"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>'
                '<path d="M3 12c0 1.66 4 3 9 3s9-1.34 9-3"/>',
    "user_check": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>'
                  '<path d="m16 11 2 2 4-4"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "ban": '<circle cx="12" cy="12" r="10"/><path d="m4.9 4.9 14.2 14.2"/>',
    "layers": '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "globe": '<circle cx="12" cy="12" r="10"/>'
             '<path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "brain": '<path d="M9 3a3 3 0 0 0-3 3v.2A3 3 0 0 0 4 9a3 3 0 0 0 .8 2A3 3 0 0 0 4 13a3 3 0 0 0 2 2.8V16a3 3 0 0 0 3 3h0a3 3 0 0 0 3-3V6a3 3 0 0 0-3-3z"/>'
             '<path d="M15 3a3 3 0 0 1 3 3v.2A3 3 0 0 1 20 9a3 3 0 0 1-.8 2 3 3 0 0 1 .8 2 3 3 0 0 1-2 2.8V16a3 3 0 0 1-3 3h0a3 3 0 0 1-3-3"/>',
    "refresh": '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
    "briefcase": '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
}


def icon(name: str, size: int = 18, color: str = "currentColor", stroke: float = 2) -> str:
    body = _ICONS.get(name, _ICONS["sparkles"])
    return (f'<svg class="cf-ic" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{body}</svg>')


LOGO_MARK = f"""<svg width="38" height="38" viewBox="0 0 40 40" aria-hidden="true">
  <defs><linearGradient id="cfg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{NAVY_2}"/><stop offset="1" stop-color="{NAVY}"/></linearGradient></defs>
  <rect width="40" height="40" rx="11" fill="url(#cfg)"/>
  <rect x="9" y="21" width="5" height="10" rx="2.5" fill="#FFFFFF" opacity=".55"/>
  <rect x="17.5" y="15" width="5" height="16" rx="2.5" fill="#FFFFFF" opacity=".8"/>
  <rect x="26" y="9" width="5" height="22" rx="2.5" fill="{TEAL}"/>
</svg>"""


def logo_html() -> str:
    return (f'<div class="cf-logo">{LOGO_MARK}<div><div class="cf-wordmark">CampusFlow'
            f'<span class="cf-ai">AI</span></div><div class="cf-logo-sub">North Campus Library</div>'
            f'</div></div>')


# --------------------------------------------------------------------------
# Global CSS
# --------------------------------------------------------------------------
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=Inter:wght@400;500;600;700&display=swap');

html, body, .stApp, .stMarkdown, .stTextInput, .stSelectbox, .stDateInput, .stNumberInput,
.stRadio, .stTextArea, .stButton button, .stDownloadButton button, .stFormSubmitButton button {{
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
}}
h1, h2, h3, h4, .cf-wordmark, .cf-hero h1, .cf-display {{
  font-family: 'Plus Jakarta Sans', 'Inter', system-ui, sans-serif !important;
  letter-spacing: -0.02em;
}}
.stApp {{ background: {BG}; }}
[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}
.block-container, [data-testid="stMainBlockContainer"] {{
  max-width: 1180px; padding-top: 1.2rem; padding-bottom: 3rem;
}}

/* ---------- top bar ---------- */
.cf-logo {{ display:flex; align-items:center; gap:12px; padding:4px 0; }}
.cf-wordmark {{ font-weight:800; font-size:1.32rem; color:{NAVY}; line-height:1.1; }}
.cf-ai {{ margin-left:6px; font-size:.72rem; font-weight:800; color:#fff; background:{TEAL};
  padding:2px 7px; border-radius:6px; vertical-align:3px; letter-spacing:.04em; }}
.cf-logo-sub {{ font-size:.72rem; color:{MUTED}; letter-spacing:.06em; text-transform:uppercase; font-weight:600; }}

/* navigation (radio styled as pills) */
.st-key-nav div[role="radiogroup"] {{
  display:flex; flex-wrap:wrap; gap:6px; justify-content:flex-end;
  background:#fff; border:1px solid {LINE}; border-radius:14px; padding:6px;
  box-shadow:0 1px 2px rgba(11,37,69,.04);
}}
.st-key-nav div[role="radiogroup"] > label {{
  margin:0 !important; padding:7px 14px; border-radius:10px; cursor:pointer;
  transition:background .15s ease, color .15s ease;
}}
.st-key-nav div[role="radiogroup"] > label > div:first-child {{ display:none; }}
.st-key-nav div[role="radiogroup"] > label p {{ font-weight:600; color:{MUTED}; font-size:.92rem; }}
.st-key-nav div[role="radiogroup"] > label:hover {{ background:#EEF4F8; }}
.st-key-nav div[role="radiogroup"] > label:has(input:checked) {{ background:{NAVY}; }}
.st-key-nav div[role="radiogroup"] > label:has(input:checked) p {{ color:#fff; }}

/* ---------- hero ---------- */
.cf-hero {{
  position:relative; border-radius:24px; overflow:hidden; color:#fff;
  background-size:cover; background-position:center 62%;
  padding:clamp(28px,5vw,56px) clamp(22px,4vw,48px);
  display:grid; grid-template-columns: minmax(0,1.5fr) minmax(0,1fr); gap:28px; align-items:end;
  box-shadow:0 18px 40px -18px rgba(11,37,69,.55); margin:6px 0 22px;
  animation: cfFade .5s ease both;
}}
.cf-hero h1 {{ color:#fff; font-size:clamp(2.1rem,5.2vw,3.6rem); line-height:1.04; margin:14px 0 12px; font-weight:800; padding:0; }}
.cf-hero h1 span {{ color:#7FE3EA; }}
.cf-hero p.cf-lead {{ color:#DCEBF5; font-size:clamp(1rem,1.6vw,1.15rem); max-width:560px; margin:0 0 20px; }}
.cf-eyebrow {{ display:inline-flex; align-items:center; gap:8px; font-size:.78rem; font-weight:700;
  letter-spacing:.08em; text-transform:uppercase; color:#BFE9EE;
  background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.16); padding:6px 12px; border-radius:999px; }}
.cf-facts {{ display:flex; flex-wrap:wrap; gap:8px; }}
.cf-chip {{ display:inline-flex; align-items:center; gap:7px; font-size:.86rem; font-weight:600;
  background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.18); color:#fff;
  padding:7px 12px; border-radius:999px; backdrop-filter: blur(6px); }}
.cf-glass {{ background:rgba(9,27,51,.55); border:1px solid rgba(255,255,255,.16); border-radius:20px;
  padding:20px 22px; backdrop-filter: blur(10px); }}
.cf-glass .cf-k {{ font-size:.75rem; letter-spacing:.08em; text-transform:uppercase; color:#A9C6DA; font-weight:700; }}
.cf-glass .cf-big {{ font-family:'Plus Jakarta Sans',sans-serif; font-size:3rem; font-weight:800; line-height:1; margin:8px 0 4px; }}
.cf-glass .cf-s {{ color:#DCEBF5; font-size:.9rem; }}

.cf-pagehead {{ border-radius:20px; overflow:hidden; color:#fff; background-size:cover; background-position:center 60%;
  padding:clamp(22px,4vw,36px) clamp(20px,4vw,40px); margin:6px 0 20px; animation: cfFade .4s ease both; }}
.cf-pagehead h2 {{ color:#fff; margin:6px 0 4px; font-size:clamp(1.5rem,3.4vw,2.1rem); font-weight:800; padding:0; }}
.cf-pagehead p {{ color:#DCEBF5; margin:0; max-width:680px; }}

/* ---------- cards ---------- */
.cf-card {{ background:#fff; border:1px solid {LINE}; border-radius:18px; padding:20px 22px;
  box-shadow:0 1px 2px rgba(11,37,69,.04), 0 8px 24px -16px rgba(11,37,69,.18);
  margin-bottom:16px; animation: cfFade .45s ease both; }}
.cf-card h3, .cf-card h4 {{ margin:0 0 6px; color:{INK}; padding:0; }}
.cf-card p {{ color:{MUTED}; margin:0 0 6px; }}
.cf-tag {{ display:inline-flex; align-items:center; gap:6px; font-size:.72rem; font-weight:800;
  letter-spacing:.08em; text-transform:uppercase; padding:5px 10px; border-radius:999px; }}
.cf-tag.ai {{ background:#E3F6F7; color:{TEAL_DARK}; }}
.cf-tag.student {{ background:#FFF2DC; color:{AMBER}; }}
.cf-tag.neutral {{ background:#EEF2F7; color:{NAVY_2}; }}
.cf-tag.good {{ background:#E5F7E8; color:#0B7A1D; }}
.cf-tag.warn {{ background:#FFF2DC; color:{AMBER}; }}
.cf-tag.bad {{ background:#FDE8E8; color:#B42323; }}

.cf-pct {{ font-family:'Plus Jakarta Sans',sans-serif; font-size:clamp(3rem,7vw,4.2rem); font-weight:800;
  color:{NAVY}; line-height:1; margin:12px 0 6px; }}
.cf-level {{ display:inline-flex; align-items:center; gap:8px; font-weight:700; color:{INK}; }}
.cf-dot {{ width:10px; height:10px; border-radius:50%; display:inline-block; }}
.cf-track {{ height:12px; background:#EAF0F5; border-radius:999px; margin:14px 0 18px; overflow:hidden; }}
.cf-fill {{ height:100%; border-radius:999px; transition: width .6s ease; }}

.cf-stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(96px,1fr)); gap:10px; }}
.cf-stat {{ background:{BG}; border:1px solid {LINE}; border-radius:14px; padding:12px 14px; }}
.cf-stat .cf-k {{ display:flex; align-items:center; gap:6px; font-size:.78rem; color:{MUTED}; font-weight:600; }}
.cf-stat .cf-v {{ font-family:'Plus Jakarta Sans',sans-serif; font-size:1.6rem; font-weight:800; color:{INK}; margin-top:2px; }}
.cf-stat .cf-v small {{ font-size:.85rem; color:{MUTED}; font-weight:600; }}

.cf-kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:14px; margin-bottom:16px; }}
.cf-kpi {{ background:#fff; border:1px solid {LINE}; border-radius:16px; padding:16px 18px;
  box-shadow:0 1px 2px rgba(11,37,69,.04); }}
.cf-kpi .cf-k {{ display:flex; align-items:center; gap:8px; color:{MUTED}; font-size:.82rem; font-weight:600; }}
.cf-kpi .cf-v {{ font-family:'Plus Jakarta Sans',sans-serif; font-size:2rem; font-weight:800; color:{NAVY}; margin-top:4px; }}
.cf-kpi .cf-n {{ color:{MUTED}; font-size:.8rem; }}

.cf-rec {{ display:flex; gap:14px; align-items:flex-start; padding:12px 0; border-bottom:1px solid {LINE}; }}
.cf-rec:last-child {{ border-bottom:0; padding-bottom:0; }}
.cf-rec .cf-ibox {{ flex:0 0 40px; height:40px; border-radius:12px; display:grid; place-items:center;
  background:#E3F6F7; color:{TEAL_DARK}; }}
.cf-rec .cf-t {{ font-weight:700; color:{INK}; }}
.cf-rec .cf-d {{ color:{MUTED}; font-size:.9rem; }}

.cf-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:16px; margin-bottom:16px; }}
.cf-feature {{ background:#fff; border:1px solid {LINE}; border-radius:18px; padding:20px; }}
.cf-feature .cf-ibox {{ width:42px; height:42px; border-radius:12px; display:grid; place-items:center;
  background:#E3F6F7; color:{TEAL_DARK}; margin-bottom:12px; }}
.cf-feature h4 {{ margin:0 0 6px; color:{INK}; font-size:1.05rem; padding:0; }}
.cf-feature p, .cf-feature li {{ color:{MUTED}; font-size:.94rem; margin:0; }}
.cf-feature ul {{ margin:6px 0 0 18px; padding:0; }}

.cf-steps {{ list-style:none; padding:0; margin:0; counter-reset: s; }}
.cf-steps li {{ display:flex; gap:12px; align-items:center; padding:10px 0; border-bottom:1px dashed {LINE}; }}
.cf-steps li:last-child {{ border-bottom:0; }}
.cf-steps li::before {{ counter-increment:s; content:counter(s); flex:0 0 28px; height:28px; border-radius:50%;
  display:grid; place-items:center; background:{NAVY}; color:#fff; font-weight:700; font-size:.85rem; }}
.cf-steps .cf-st {{ flex:1; color:{INK}; font-weight:500; }}

.cf-note {{ display:flex; gap:10px; align-items:flex-start; background:#fff; border:1px solid {LINE};
  border-left:4px solid {TEAL}; border-radius:12px; padding:12px 14px; color:{MUTED}; font-size:.9rem; margin:4px 0 16px; }}
.cf-ic {{ flex:0 0 auto; }}
.cf-note.warn {{ border-left-color:#E09B00; }}
.cf-note.bad {{ border-left-color:#DC3C3D; }}
.cf-note b {{ color:{INK}; }}

.cf-progress-row {{ margin:8px 0 14px; }}
.cf-progress-row .cf-lbl {{ display:flex; justify-content:space-between; font-size:.9rem; color:{INK}; font-weight:600; }}

.cf-section {{ font-family:'Plus Jakarta Sans',sans-serif; font-size:1.25rem; font-weight:800; color:{INK};
  margin:10px 0 10px; display:flex; align-items:center; gap:10px; }}
.cf-legend {{ display:flex; flex-wrap:wrap; gap:14px; color:{MUTED}; font-size:.85rem; margin-top:-4px; }}
.cf-legend span {{ display:inline-flex; align-items:center; gap:6px; }}

.cf-footer {{ margin-top:36px; padding:22px 0 6px; border-top:1px solid {LINE}; color:{MUTED};
  font-size:.84rem; display:flex; flex-wrap:wrap; gap:8px 22px; justify-content:space-between; }}

/* ---------- widgets ---------- */
.stButton button[kind="primary"], .stFormSubmitButton button,
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{
  background:{TEAL}; border:1px solid {TEAL}; color:#fff; font-weight:700; border-radius:12px;
  padding:.6rem 1.2rem; min-height:46px; box-shadow:0 6px 16px -8px rgba(14,154,167,.8);
}}
.stButton button[kind="primary"]:hover, .stFormSubmitButton button:hover {{ background:{TEAL_DARK}; border-color:{TEAL_DARK}; color:#fff; }}
.st-key-submit_report button, .stFormSubmitButton button {{ width:100%; }}
.stButton button, .stDownloadButton button {{ border-radius:12px; font-weight:600; }}
div[data-baseweb="select"] > div, .stDateInput input, .stNumberInput input, .stTextInput input, .stTextArea textarea {{
  border-radius:12px !important;
}}
[data-testid="stForm"] {{ background:#fff; border:1px solid {LINE}; border-radius:18px; padding:22px; }}
.stTabs [data-baseweb="tab-list"] {{ gap:4px; flex-wrap:wrap; }}
.stTabs [data-baseweb="tab"] {{ font-weight:600; }}
[data-testid="stRadio"] label p {{ font-size:.95rem; }}

@keyframes cfFade {{ from {{ opacity:0; transform:translateY(6px); }} to {{ opacity:1; transform:none; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation:none !important; transition:none !important; }} }}

@media (max-width: 820px) {{
  .cf-hero {{ grid-template-columns: 1fr; }}
  .st-key-nav div[role="radiogroup"] {{ justify-content:flex-start; }}
}}
@media (max-width: 480px) {{
  .st-key-nav div[role="radiogroup"] > label {{ padding:6px 10px; }}
  .st-key-nav div[role="radiogroup"] > label p {{ font-size:.85rem; }}
  .cf-card {{ padding:16px; }}
  .cf-glass .cf-big {{ font-size:2.4rem; }}
}}
</style>
"""


def page_background(photo_b64: str) -> str:
    """Whole-page library photo under a pale wash so all text stays readable.

    A fixed layer behind the app is used (works on phones too, where
    'background-attachment: fixed' is ignored).
    """
    return f"""
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] {{
  background: transparent !important;
}}
.stApp {{ isolation:isolate; }}
.stApp::before {{
  content:""; position:fixed; inset:0; z-index:-1; pointer-events:none;
  background:
    linear-gradient(180deg, rgba(245,248,251,.80) 0%, rgba(245,248,251,.88) 45%, rgba(245,248,251,.94) 100%),
    url('data:image/jpeg;base64,{photo_b64}') center 60% / cover no-repeat;
}}
html, body {{ background:{BG}; }}
</style>"""


# --------------------------------------------------------------------------
# Components
# --------------------------------------------------------------------------
OVERLAY = ("linear-gradient(100deg, rgba(8,24,46,.93) 0%, rgba(11,37,69,.82) 45%, "
           "rgba(11,37,69,.55) 100%)")


def hero(photo_b64: str, now_card: str) -> str:
    chips = [
        ("building", "North Campus Library"),
        ("seat", "96 seats"),
        ("clock", "Open 24/7"),
        ("layers", "One study area"),
        ("ban", "No food or drinks"),
    ]
    chip_html = "".join(f'<span class="cf-chip">{icon(i, 15)}{escape(t)}</span>' for i, t in chips)
    return f"""
<section class="cf-hero" style="background-image:{OVERLAY}, url('data:image/jpeg;base64,{photo_b64}')">
  <div>
    <span class="cf-eyebrow">{icon('pin', 14)} Istanbul Medipol University &middot; Kavacık North Campus</span>
    <h1>Find your space.<br><span>Study smarter.</span></h1>
    <p class="cf-lead">Plan your study sessions with AI-powered library occupancy predictions.</p>
    <div class="cf-facts">{chip_html}</div>
  </div>
  {now_card}
</section>"""


def hero_now_card(time_label: str, pct: float, free: int, level_label: str,
                  level_color: str, period: str) -> str:
    return f"""
  <div class="cf-glass">
    <div class="cf-k">{icon('sparkles', 14)} AI estimate &middot; {escape(time_label)}</div>
    <div class="cf-big">{pct:.0f}%</div>
    <div class="cf-s"><span class="cf-dot" style="background:{level_color}"></span>
      &nbsp;{escape(level_label)} &middot; about <b>{free}</b> of 96 seats free</div>
    <div class="cf-s" style="margin-top:8px;font-size:.78rem;opacity:.8">Assumes: {escape(period)}.
      Estimate only, not a live seat count.</div>
  </div>"""


def page_header(photo_b64: str, eyebrow: str, title: str, text: str) -> str:
    return f"""
<section class="cf-pagehead" style="background-image:{OVERLAY}, url('data:image/jpeg;base64,{photo_b64}')">
  <span class="cf-eyebrow">{escape(eyebrow)}</span>
  <h2>{escape(title)}</h2>
  <p>{escape(text)}</p>
</section>"""


def stat(icon_name: str, label: str, value: str, unit: str = "") -> str:
    unit_html = f" <small>{escape(unit)}</small>" if unit else ""
    return (f'<div class="cf-stat"><div class="cf-k">{icon(icon_name, 15)}{escape(label)}</div>'
            f'<div class="cf-v">{escape(value)}{unit_html}</div></div>')


def kpi(icon_name: str, label: str, value: str, note: str = "") -> str:
    return (f'<div class="cf-kpi"><div class="cf-k">{icon(icon_name, 16)}{escape(label)}</div>'
            f'<div class="cf-v">{escape(value)}</div><div class="cf-n">{escape(note)}</div></div>')


def note(text_html: str, kind: str = "", icon_name: str = "alert") -> str:
    """text_html must already be safe HTML (only static text from code)."""
    return f'<div class="cf-note {kind}">{icon(icon_name, 18)}<div>{text_html}</div></div>'


def section(title: str, icon_name: str = "sparkles") -> str:
    return f'<div class="cf-section">{icon(icon_name, 20, TEAL)}{escape(title)}</div>'


def progress(label: str, value: int, target: int, color: str = TEAL) -> str:
    pct = min(100, round(100 * value / target)) if target else 0
    return (f'<div class="cf-progress-row"><div class="cf-lbl"><span>{escape(label)}</span>'
            f'<span>{value} / {target}</span></div><div class="cf-track" style="margin:6px 0 0">'
            f'<div class="cf-fill" style="width:{pct}%;background:{color}"></div></div></div>')


def feature(icon_name: str, title: str, body_html: str) -> str:
    return (f'<div class="cf-feature"><div class="cf-ibox">{icon(icon_name, 20)}</div>'
            f'<h4>{escape(title)}</h4>{body_html}</div>')


def footer() -> str:
    return ('<div class="cf-footer"><span><b>CampusFlow AI</b> &middot; Independent student project, '
            'Innovation &amp; Entrepreneurship course. Not an official Istanbul Medipol University service.</span>'
            '<span>Predictions are estimates based on synthetic assumptions, not live seat counts.</span></div>')
