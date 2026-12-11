# CampusFlow AI – Smart University Library Occupancy Prediction System

**Find your space. Study smarter.**

CampusFlow AI predicts how crowded the **North Campus Library** (Istanbul Medipol University, Kavacık North Campus – 96 seats, open 24/7, one study area) will be, recommends quieter study times, and collects real occupancy reports and anonymous feedback from students.

> Independent student project for the Innovation and Entrepreneurship course. **Not an official Istanbul Medipol University service.**
> Predictions come from **synthetic data** (the team's assumptions). Their real-world accuracy has **not been verified** yet.

---

## Contents

1. [What is in this folder](#1-what-is-in-this-folder)
2. [Run the website on your Windows laptop](#2-run-the-website-on-your-windows-laptop)
3. [Run the automatic tests](#3-run-the-automatic-tests)
4. [Set up the permanent database (Supabase)](#4-set-up-the-permanent-database-supabase)
5. [Upload the code to GitHub](#5-upload-the-code-to-github)
6. [Publish the website (Streamlit Community Cloud)](#6-publish-the-website-streamlit-community-cloud)
7. [Test the public website](#7-test-the-public-website)
8. [Custom domain (campusflowai.com) – read before buying](#8-custom-domain-campusflowaicom--read-before-buying)
9. [Using the Team dashboard](#9-using-the-team-dashboard)
10. [QR code posters](#10-qr-code-posters)
11. [Security and privacy](#11-security-and-privacy)
12. [How the AI model works](#12-how-the-ai-model-works)
13. [What changed in this version](#13-what-changed-in-this-version)
14. [What was tested and what was not](#14-what-was-tested-and-what-was-not)
15. [Known limitations](#15-known-limitations)

---

## 1. What is in this folder

```text
CampusFlow_AI/
├── app.py                         Website pages (Home, Report, Feedback, About, Team)
├── core.py                        Calculations, validation, moderation rules, Excel export
├── model.py                       Synthetic training data + Random Forest model
├── storage.py                     Database code (Supabase online / SQLite for local testing)
├── ui.py                          Design: colours, logo, icons, cards
├── setup_database.sql             Run once in Supabase to create the tables and security rules
├── requirements.txt               Python libraries
├── README.md                      This guide
├── .gitignore                     Stops secrets and private data from being uploaded to GitHub
├── .streamlit/
│   ├── config.toml                Theme settings
│   └── secrets.toml.example       Template for your passwords/keys (copy it, don't upload the copy)
├── assets/
│   ├── library.jpg                Library photo (no people in it) – used in the banners
│   ├── background.jpg             Small softened copy – whole-page background
│   └── favicon.png                Browser tab icon
└── tests/
    └── test_campusflow.py         Automatic tests
```

---

## 2. Run the website on your Windows laptop

1. Unzip `CampusFlow_AI.zip` (right-click → **Extract All**).
2. Open the `CampusFlow_AI` folder (the one that contains `app.py`).
3. Click the address bar at the top of File Explorer, type `cmd` and press **Enter**. A black Command Prompt window opens in this folder.
4. Install the libraries (only needed the first time, or after `requirements.txt` changes):

   ```bash
   py -m pip install -r requirements.txt
   ```

5. Start the website:

   ```bash
   py -m streamlit run app.py
   ```

6. Your browser opens at `http://localhost:8501`. To stop the website, go back to the Command Prompt and press **Ctrl + C**.

**Local test mode:** if you have not added Supabase keys, the website saves responses in a file called `campusflow_local.db` on your laptop and shows a yellow **"Test mode"** message. This is only for testing. Do not share the website publicly in this mode.

> If `py` is not recognised, try `python` instead of `py`.

---

## 3. Run the automatic tests

```bash
py -m pip install pytest
py -m pytest -q
```

You should see something like `56 passed`. The tests check the occupancy maths (0 and 96 seats), all 24 hours, midnight/date changes, invalid and future reports, feedback validation, Excel export, local database persistence and the Supabase connection code.

---

## 4. Set up the permanent database (Supabase)

Supabase keeps every report and feedback response safely online, even when the website restarts or is redeployed.

### 4.1 Create the project

1. Go to **https://supabase.com** → **Start your project** → sign in with GitHub.
2. Click **New project**. Name: `campusflow-ai`. Choose a strong database password (save it somewhere safe). Region: choose a European region (closest to Istanbul). Plan: **Free**.
3. Wait 1–2 minutes until the project is ready.

### 4.2 Create the tables

1. In the left menu click **SQL Editor** → **New query**.
2. Open `setup_database.sql` from this folder in Notepad, select everything (Ctrl + A), copy (Ctrl + C) and paste it into Supabase.
3. Click **Run**. You should see "Success. No rows returned".
4. Click **Table Editor**: you should see `occupancy_reports` and `student_feedback`, both marked **RLS enabled**.

> It is safe to run the script again later – it does not delete data.

### 4.3 Copy your two connection values

In Supabase open **Project Settings** (gear icon) → **API Keys** (in some layouts: **Data API** / **API**):

- **Project URL** – looks like `https://abcdefghijk.supabase.co`
- **Secret key** – starts with `sb_secret_...` (click **Create new secret key** if there is none).

Supabase is replacing the old `service_role` key with these new secret keys, so use the **secret key**. If your project only shows the legacy `service_role` key (a long text starting with `eyJ...`), the app also accepts it under the name `SUPABASE_SERVICE_ROLE_KEY`.

⚠️ **Never** use the **publishable** / **anon** key – the app will refuse it.
⚠️ **Never** paste the secret key into GitHub, WhatsApp, a report, a screenshot or the website text.

### 4.4 Connect your laptop to Supabase (optional, to test online storage locally)

1. In the `.streamlit` folder, copy `secrets.toml.example` and rename the copy to `secrets.toml`.
   (In File Explorer turn on **View → File name extensions** so the file is not accidentally called `secrets.toml.txt`.)
2. Open `secrets.toml` in Notepad and fill in your real values:

   ```toml
   SUPABASE_URL = "https://abcdefghijk.supabase.co"
   SUPABASE_SECRET_KEY = "sb_secret_..."
   ADMIN_PASSWORD = "a-long-random-password-only-the-team-knows"
   ```

3. Restart the website (`Ctrl + C`, then `py -m streamlit run app.py`). The yellow "Test mode" message disappears.
4. Submit one test report, then check Supabase **Table Editor → occupancy_reports**: the row should be there. Stop and restart the website – the report is still shown. That proves permanent storage works.
5. Before sharing with students, delete test rows in the Supabase Table Editor (select the rows → Delete), or mark them `rejected` in the Team dashboard.

`.streamlit/secrets.toml` is listed in `.gitignore`, so it will not be uploaded if you use Git. If you upload files through the GitHub website, **do not select it** (see section 5).

---

## 5. Upload the code to GitHub

Your repository: **https://github.com/mubarikali-eng/CampusFlow-AI**

### Easiest way – GitHub website (no extra software)

1. Open the repository page and sign in.
2. Click **Add file → Upload files**.
3. Open the `CampusFlow_AI` folder on your laptop, select **everything inside it** – `app.py`, `core.py`, `model.py`, `storage.py`, `ui.py`, `setup_database.sql`, `requirements.txt`, `README.md`, `.gitignore`, and the folders `.streamlit`, `assets` and `tests` – and drag them onto the GitHub page.
   - Upload the files, **not** the ZIP file.
   - **Do NOT upload** `.streamlit/secrets.toml` or `campusflow_local.db` if they exist. (`secrets.toml.example` is fine – it contains no real secrets.)
   - If `.gitignore` or `.streamlit` is hidden in File Explorer, turn on **View → Hidden items**.
4. At the bottom, write a message such as `CampusFlow AI website v2` and click **Commit changes**.
5. Check the repository: `app.py` must be at the top level (not inside another folder), and the `.streamlit` folder must contain `config.toml`.

**If you accidentally upload a secret:** delete the key in Supabase immediately (Project Settings → API Keys → delete it), create a new one, and change `ADMIN_PASSWORD`. Deleting the file from GitHub is not enough because the history keeps it.

### Updating later

Upload the changed files the same way. Streamlit Cloud automatically updates the website a minute after each commit.

---

## 6. Publish the website (Streamlit Community Cloud)

1. Go to **https://share.streamlit.io** and sign in with your GitHub account (`mubarikali-eng`). Allow Streamlit to access your repositories.
2. Click **Create app** → **Deploy a public app from GitHub** (wording may vary slightly).
3. Fill in:
   - **Repository:** `mubarikali-eng/CampusFlow-AI`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **App URL:** type `campusflow-ai` → address `https://campusflow-ai.streamlit.app` (if it is taken, try `campusflow-medipol`).
4. Click **Advanced settings**:
   - **Python version:** choose **3.12** (this version was used when preparing the project; newer versions sometimes lack ready-made libraries).
   - **Secrets:** paste the same three lines as in your `secrets.toml`:

     ```toml
     SUPABASE_URL = "https://abcdefghijk.supabase.co"
     SUPABASE_SECRET_KEY = "sb_secret_..."
     ADMIN_PASSWORD = "a-long-random-password-only-the-team-knows"
     ```

   - Click **Save**.
5. Click **Deploy**. The first start takes a few minutes.

**Safety feature:** on Streamlit Cloud the app never falls back to the local SQLite file. If the secrets are missing or wrong, the website still shows predictions, but the Report and Feedback forms are disabled with a clear message – so no student response is ever lost while pretending to be saved.

**Changing secrets later:** open your app → **Manage app** (bottom right) → **⋮ → Settings → Secrets**.

**Sleeping apps:** free Streamlit apps go to sleep after a period without visitors. The first visitor then sees a "wake up" button and waits about a minute. Open the website yourself shortly before your presentation.

---

## 7. Test the public website

Do this on a **phone** and a **computer** before sharing:

- [ ] Homepage loads, the library photo appears, text is readable.
- [ ] Change date, all 24 hours, and the academic period → numbers and chart change.
- [ ] No yellow "Test mode" or red "Submissions are paused" message.
- [ ] Submit a report (e.g. 48 seats) → green "Report saved" message → row appears in Supabase.
- [ ] Try 97 seats, or a time in the future → error, nothing saved.
- [ ] Submit feedback → "Thank you" → row appears in Supabase.
- [ ] Reboot the app (Manage app → ⋮ → Reboot) → data is still there.
- [ ] Team page: wrong password rejected, correct password opens dashboard, CSV downloads open in Excel.
- [ ] Remove or reject your test rows before sharing.

---

## 8. Custom domain (campusflowai.com) – read before buying

**Streamlit Community Cloud does not support your own domain.** You can only choose the part before `.streamlit.app` (for example `campusflow-ai.streamlit.app`). Your options:

| Option | Cost | Result | Recommendation |
|---|---|---|---|
| **A. Use `campusflow-ai.streamlit.app`** | Free | Works now, HTTPS included | ✅ **Best for the 13 Dec deadline** |
| B. Buy `campusflowai.com` and set up **URL forwarding/redirect** at the domain seller to the streamlit.app address | ≈ $10–15/year | Typing campusflowai.com opens the app, but the address bar then shows `...streamlit.app` | OK later for posters/branding |
| C. Domain + small static page (e.g. GitHub Pages) that shows the app in an **iframe** | Domain only | Address stays campusflowai.com, but layout can be worse on phones and `?page=` links do not pass through | Not recommended |
| D. Move hosting to a paid service (e.g. Render, Railway, a VPS) that supports custom domains | ≈ $5–25/month + domain | Real custom domain | Only if the project continues after the course |

**Recommendation:** submit the free `streamlit.app` address. Buy the domain only if you want it for branding later, and use option B. Before buying, check that the seller offers free URL forwarding and HTTPS (SSL) for the forwarded address.

---

## 9. Using the Team dashboard

Open the **Team** tab and enter `ADMIN_PASSWORD`.

- **Overview:** totals, progress towards the targets (100 feedback responses, 200 observations – targets, not results), recent submissions.
- **Occupancy trends:** average reported occupancy by hour (normal / exam / weekend), by day of week, period comparison, and the **mean absolute error** between the AI prediction stored at submission time and the student's report. With fewer than 30 reports this number is marked as unreliable. Student reports are not independent measurements, so present it as an early indication, not validated accuracy.
- **Feedback:** average score per question, rating distribution, "would use regularly", suggestions.
- **Review & moderate:** change a report's status to `approved`, `rejected`, `flagged` or `pending`, then **Save changes**. Hide spam feedback. Nothing is deleted.
- **Export:** CSV files for Excel. If Excel shows everything in one column (common with Turkish settings), download the **semicolon** version.

**How moderation works**

| Status | Shown on homepage? | Meaning |
|---|---|---|
| `pending` | Yes, labelled **Unverified** | New normal report |
| `flagged` | No | Automatically flagged: very different from prediction (>60 points), or contains a link or personal data |
| `approved` | Yes, labelled **Reviewed by team** | Checked by the team |
| `rejected` | No | Wrong or malicious |

Other protections: one report per browser session every 5 minutes, one feedback every 10 minutes, a confirmation checkbox, limits in the database itself (0–96 seats, no future or >7-day-old observations, period must match the date), and a database-level limit of 60 reports / 150 feedback responses per 10 minutes against flooding. The login locks for 5 minutes after 5 wrong passwords and signs out after 60 minutes.

---

## 10. QR code posters

You can link straight to a page:

- Report page: `https://campusflow-ai.streamlit.app/?page=report`
- Feedback page: `https://campusflow-ai.streamlit.app/?page=feedback`

(Replace the address with your real one.) Create QR codes with any free QR generator, test them with your phone, and **ask the library for permission** before putting posters up.

---

## 11. Security and privacy

- The Supabase secret key is used only by the Python server code. It is never sent to the browser and never shown on the website, including in error messages.
- Row Level Security is on and the public (anon/publishable) role has **no** access to the tables; the API cannot delete rows.
- Secrets live only in `.streamlit/secrets.toml` (local, ignored by Git) and Streamlit Cloud's Secrets box.
- The admin password is compared in constant time; failed attempts are slowed and locked out.
- No names, student numbers, phone numbers or emails are requested. Text that looks like an email or phone number is refused (feedback) or flagged (reports).
- CSV exports are protected against spreadsheet formula injection.
- **Photo:** the library photo shows no people, so no student can be identified. Because it shows university signage, ask the library/university whether you may publish it. Do not assume permission has been given. If they say no, replace `assets/library.jpg` and `assets/background.jpg` with other images (keep the same file names).

---

## 12. How the AI model works

- **Algorithm:** Random Forest Regression (scikit-learn, 150 trees).
- **Inputs:** hour of the day, day of the week, weekend status, examination-period status.
- **Output:** predicted occupied seats, always between 0 and 96. Occupancy % = seats ÷ 96 × 100; available seats = 96 − occupied.
- **Training data:** 2,016 synthetic rows (7 days × 2 exam states × 24 hours × 6 noisy copies) generated from the team's assumption table:

| Time | Normal days | Exam periods | Weekends |
|---|---:|---:|---:|
| 12 AM–6 AM | 5% | 35% | 5% |
| 6 AM–9 AM | 15% | 60% | 10% |
| 9 AM–12 PM | 50% | 95% | 25% |
| 12 PM–3 PM | 75% | 100% | 40% |
| 3 PM–6 PM | 65% | 100% | 35% |
| 6 PM–9 PM | 40% | 95% | 20% |
| 9 PM–12 AM | 20% | 75% | 10% |

These are **assumptions, not measurements**, so the model reproduces them; it cannot yet be called accurate.
- **Academic period:** weekdays offer *Normal university day* / *Examination period*; Saturdays and Sundays offer *Weekend* / *Examination period*. Exam periods are chosen manually.
- **Real data:** each student report stores the observation time, the submission time (set by the database) and the AI prediction shown at that moment, so predictions can be compared with reality. **Retraining on real data is not automatic** – it is the planned next step once enough reviewed reports exist.

---

## 13. What changed in this version

**Design**
- New startup-style look: CampusFlow AI logo/wordmark, pill navigation bar, navy/teal colour system, modern fonts (Plus Jakarta Sans + Inter), rounded cards, soft shadows, subtle fade-in animations, consistent icons, browser tab icon.
- Homepage hero with the library photo under a dark overlay, the slogan, university, campus, 96 seats, 24/7, one study area and no-food rule, plus a "right now" AI estimate.
- Whole-page library photo background under a pale overlay (text stays readable), fixed while scrolling.
- Responsive layout for phones, tablets and computers.

**Prediction dashboard**
- Model now uses hour, day of week, weekend status and exam status (was: hour and period only).
- Date, hour (all 24, dropdown) and academic period selectors; impossible combinations (e.g. "Weekend" on a Tuesday) are no longer offered.
- Predicted %, occupied / available / total seats, colour-coded crowd level (with text labels, not colour alone), recommended daytime slot and quietest hour, 24-hour colour-coded chart with your selected hour marked and student reports shown as separate ◆ markers.
- "AI prediction" (teal) and "Student report" (amber) are clearly labelled and kept separate; latest report shows date, time, "x min ago" and Unverified/Reviewed status.

**Reporting**
- Count seats (0–96) or estimate a percentage; live preview of %, available seats and crowd level.
- Separate observation date + time (15-minute steps) and database-set submission time.
- Validation: no negatives, no >96, no future times, max 7 days old, period must match date, confirmation checkbox, no personal data in comments, per-session cooldown.
- Automatic flagging of suspicious reports; moderation statuses.

**Feedback**
- The 7 requested questions (1–5 scales, "Not applicable" for accuracy, Yes/Maybe/No, star rating, optional suggestions), mobile-friendly, anonymous.

**About page**
- Problem, solution, model details, assumption table, synthetic vs real data, 9-step data workflow with honest status labels, limitations, proposed business model (why universities would pay, customer relationships, expansion and data collection at other universities), privacy.

**Team dashboard**
- Password login with lockout and session timeout; KPIs; target progress; trends by hour/day/period; normal vs exam comparison; prediction-vs-report error; feedback charts; moderation editor; Excel-compatible CSV export (comma or semicolon, UTF-8 BOM, formula-injection safe); database health check.

**Database & security**
- New `setup_database.sql`: richer tables, database-side validation and calculations, server-set submission time, flood limits, RLS with no public access, no API deletes.
- Supports the new Supabase `sb_secret_` keys (sent correctly in the `apikey` header) as well as legacy `service_role` keys; refuses publishable keys.
- Never shows success unless the database confirms the save; clear error messages; secret never displayed.
- Production safety: on Streamlit Cloud (or with `CAMPUSFLOW_ENV=production`) the app refuses to silently use local SQLite.
- Predictions keep working even if the database is down.

**Reliability**
- Sliders removed; dropdowns, date pickers, number inputs and radio buttons only.
- Code split into small, testable files; 56 automatic tests added.

---

## 14. What was tested and what was not

Honest summary of the checks run while preparing this version (in a Linux test environment with Python 3.13, scikit-learn 1.9, pandas 3.0):

**Tested ✅**
- 56 automatic tests (`tests/`): assumption table, hour blocks, all 24 hours, period rules, synthetic data size and bounds, Random Forest predictions within 0–96 and in the expected pattern, 0/48/96-seat maths, percentage conversion, crowd levels, recommendations, midnight/date change, invalid/future/old reports, moderation rules, feedback validation, text cleaning, cooldowns, Excel CSV (BOM, Turkish characters, semicolon/decimal comma, formula injection), local database save + update + persistence after "restart", unknown-table rejection, production mode refusing local storage, Supabase request headers for new and legacy keys, error handling (no false success, no key in messages), pagination and moderation updates (with a simulated Supabase).
- `setup_database.sql` was run (twice) on a real PostgreSQL 16 server with Supabase-style roles: valid inserts, 0 and 96 seats, database-calculated %/available seats, rejected 97 / negative / future / 8-day-old / wrong-period reports, Istanbul-time day-of-week at midnight, anon/authenticated access denied, delete denied, submission time protected during moderation, flood limit, ratings 1–5, N/A stored as empty.
- An end-to-end run of `app.py` through every page (41 checks) using a **simulated** Streamlit: homepage for all 24 hours, exam weekend, report saving, cooldown, invalid reports, feedback, About, admin login/lockout/dashboard/moderation/CSV, production mode without database, and an unreachable cloud database.
- The custom HTML/CSS design was rendered in a real browser at desktop (1280 px) and phone (390 px) widths.

**Not tested ❌ (please check these yourself – section 7)**
- The app running inside **real Streamlit** (Streamlit could not be installed in the preparation environment). Widget appearance, the pill navigation styling, charts (Altair) and the admin table editor have therefore not been seen running.
- A real **Supabase** project (none exists yet) – including the new secret key in practice.
- Deployment on **Streamlit Community Cloud**, and Python 3.12 on Windows.
- Real phones and tablets with the full app, and the Google Fonts loading.

If something fails when you run it, copy the red error text from the Command Prompt or the Streamlit page – it usually points to the exact line.

---

## 15. Known limitations

- Predictions are based on the team's assumptions; **no verified real-world accuracy**.
- No live sensors; reports are self-reported and only as reliable as the moderation.
- Exam periods are selected manually; no official academic calendar is connected.
- Retraining with real data is planned, not automatic.
- Anti-spam protections reduce, but cannot fully prevent, fake submissions from a public form.
- Free tiers have limits (Supabase free projects may pause after a week without activity; Streamlit apps sleep when unused).
- One library only (North Campus, 96 seats).
