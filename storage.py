"""CampusFlow AI - database storage.

Modes
-----
cloud    : Supabase (PostgreSQL) through its REST API. Used when SUPABASE_URL
           and a secret key are configured. Data survives restarts/redeploys.
local    : SQLite file on this computer (campusflow_local.db). For local
           development and testing ONLY.
disabled : The app is running on Streamlit Community Cloud (or
           CAMPUSFLOW_ENV=production) but the database is not configured.
           Submissions are refused, so responses are never silently lost.

Security
--------
The secret key is only used here, on the server. It is never sent to the
browser. Row Level Security in setup_database.sql blocks the public
(anon/publishable) key from reading or writing any table.
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import requests

TABLES = ("occupancy_reports", "student_feedback")
LOCAL_DB = Path(__file__).with_name("campusflow_local.db")
TIMEOUT = 12  # seconds


class StorageError(Exception):
    """A friendly, secret-free error message suitable for showing users."""


def running_on_streamlit_cloud() -> bool:
    """Streamlit Community Cloud runs apps from /mount/src/<repo>."""
    return Path(__file__).resolve().as_posix().startswith("/mount/src/")


class Store:
    def __init__(self, url: str = "", key: str = "", production: bool = False,
                 local_path: Path = LOCAL_DB, session: requests.Session | None = None):
        self.url = (url or "").strip().rstrip("/")
        self.key = (key or "").strip()
        self.local_path = Path(local_path)
        self.http = session or requests.Session()
        self.problem = ""

        if self.url and self.key:
            if not self.url.startswith("https://"):
                self.mode, self.problem = "disabled", "SUPABASE_URL must start with https://"
            elif self.key.startswith("sb_publishable_"):
                self.mode, self.problem = "disabled", (
                    "A publishable (public) key was configured. Use the secret key "
                    "(sb_secret_...) or the legacy service_role key instead.")
            else:
                self.mode = "cloud"
        elif self.url or self.key:
            self.mode, self.problem = "disabled", (
                "Database configuration is incomplete (URL or key missing).")
        elif production:
            self.mode, self.problem = "disabled", (
                "The online database has not been configured yet.")
        else:
            self.mode = "local"
            self._init_local()

    # ------------------------------------------------------------------ info
    @property
    def cloud(self) -> bool:
        return self.mode == "cloud"

    @property
    def writable(self) -> bool:
        return self.mode in ("cloud", "local")

    # --------------------------------------------------------------- helpers
    @staticmethod
    def _check_table(table: str) -> None:
        if table not in TABLES:
            raise ValueError(f"Unknown table: {table}")

    def _headers(self, prefer: str | None = None) -> dict:
        headers = {"apikey": self.key, "Content-Type": "application/json",
                   "Accept": "application/json"}
        # Legacy service_role keys are JWTs ("eyJ...") and go in Authorization too.
        # New sb_secret_ keys are NOT JWTs and must only be sent as 'apikey'.
        if self.key.startswith("eyJ"):
            headers["Authorization"] = f"Bearer {self.key}"
        if prefer:
            headers["Prefer"] = prefer
        return headers

    def _request(self, method: str, table: str, **kwargs) -> requests.Response:
        try:
            response = self.http.request(
                method, f"{self.url}/rest/v1/{table}", timeout=TIMEOUT, **kwargs)
        except requests.RequestException:
            raise StorageError("Could not reach the online database. "
                               "Check your internet connection and try again.") from None
        if response.status_code >= 400:
            detail = ""
            try:
                body = response.json()
                detail = str(body.get("message") or body.get("hint") or "")[:200]
            except ValueError:
                pass
            if response.status_code in (401, 403):
                msg = "The database refused access (check the secret key and table permissions)."
            elif response.status_code == 404:
                msg = "Database table not found (run setup_database.sql in Supabase)."
            else:
                msg = "The database rejected the request."
            raise StorageError(f"{msg} [HTTP {response.status_code}] {detail}".strip())
        return response

    # ------------------------------------------------------------- SQLite
    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.local_path, timeout=10)

    def _init_local(self) -> None:
        with self._connect() as con:
            for table in TABLES:
                con.execute(f"CREATE TABLE IF NOT EXISTS {table} "
                            "(id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL)")

    # ----------------------------------------------------------------- API
    def insert(self, table: str, row: dict) -> dict:
        """Save one row. Returns the saved row, or raises StorageError."""
        self._check_table(table)
        if not self.writable:
            raise StorageError(self.problem or "Database is not available.")
        row = dict(row)
        if self.cloud:
            response = self._request("POST", table, json=row,
                                     headers=self._headers("return=representation"))
            try:
                saved = response.json()
            except ValueError:
                saved = None
            if not isinstance(saved, list) or len(saved) != 1:
                raise StorageError("The database did not confirm the save. Please try again.")
            return saved[0]
        row.setdefault("submitted_at", datetime.now(timezone.utc).isoformat())
        try:
            with self._connect() as con:
                cur = con.execute(f"INSERT INTO {table}(payload) VALUES (?)",
                                  (json.dumps(row, default=str),))
                row["id"] = cur.lastrowid
        except sqlite3.Error:
            raise StorageError("Could not save to the local test database.") from None
        return row

    def select(self, table: str) -> list[dict]:
        """Return all rows (oldest first)."""
        self._check_table(table)
        if self.mode == "disabled":
            raise StorageError(self.problem or "Database is not available.")
        if self.cloud:
            rows, offset, page = [], 0, 1000
            while True:
                batch = self._request("GET", table, headers=self._headers(), params={
                    "select": "*", "order": "id.asc", "limit": page, "offset": offset,
                }).json()
                rows.extend(batch)
                if len(batch) < page:
                    return rows
                offset += len(batch)
        try:
            with self._connect() as con:
                result = []
                for rid, payload in con.execute(
                        f"SELECT id, payload FROM {table} ORDER BY id"):
                    item = json.loads(payload)
                    item["id"] = rid
                    result.append(item)
                return result
        except sqlite3.Error:
            raise StorageError("Could not read the local test database.") from None

    def update(self, table: str, row_id: int, fields: dict) -> None:
        """Change fields of one row (used for moderation)."""
        self._check_table(table)
        if not self.writable:
            raise StorageError(self.problem or "Database is not available.")
        row_id = int(row_id)
        if self.cloud:
            response = self._request("PATCH", table, json=fields,
                                     params={"id": f"eq.{row_id}"},
                                     headers=self._headers("return=representation"))
            if len(response.json()) != 1:
                raise StorageError(f"Row {row_id} was not updated.")
            return
        with self._connect() as con:
            found = con.execute(f"SELECT payload FROM {table} WHERE id=?", (row_id,)).fetchone()
            if not found:
                raise StorageError(f"Row {row_id} was not found.")
            payload = json.loads(found[0])
            payload.update(fields)
            con.execute(f"UPDATE {table} SET payload=? WHERE id=?",
                        (json.dumps(payload, default=str), row_id))

    def health(self) -> tuple[bool, str]:
        """Quick connection test used by the admin dashboard."""
        try:
            if self.cloud:
                for table in TABLES:
                    self._request("GET", table, headers=self._headers(),
                                  params={"select": "id", "limit": 1})
                return True, "Connected to Supabase (permanent online storage)."
            if self.mode == "local":
                self.select(TABLES[0])
                return True, f"Local SQLite test database: {self.local_path.name}"
            return False, self.problem
        except StorageError as exc:
            return False, str(exc)


def env_flag_production() -> bool:
    return os.getenv("CAMPUSFLOW_ENV", "").strip().lower() == "production"
