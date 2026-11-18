"""SQLite 存储 + API Key 加密。数据目录可通过环境变量 JOBHELPER_DATA 指定（Electron 会传入 userData 路径）。"""
import json
import os
import sqlite3
from pathlib import Path

from cryptography.fernet import Fernet

DATA_DIR = Path(os.environ.get("JOBHELPER_DATA", Path.home() / ".job-assistant"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
RESUME_DIR = DATA_DIR / "resumes"
RESUME_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "app.db"
KEY_PATH = DATA_DIR / "secret.key"

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  data_json TEXT NOT NULL DEFAULT '{}',
  resume_text TEXT NOT NULL DEFAULT '',
  resume_path TEXT NOT NULL DEFAULT '',
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS jobs (
  job_id TEXT PRIMARY KEY,
  source TEXT, title TEXT, company TEXT, city TEXT,
  salary_text TEXT, salary_min REAL, salary_max REAL,
  address TEXT, url TEXT, description TEXT, fetched_at TEXT,
  post_date TEXT, experience TEXT, degree TEXT, lon REAL, lat REAL,
  term TEXT, active_label TEXT, work_year_require TEXT, company_size TEXT,
  star INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS analyses (
  job_id TEXT, profile_hash TEXT, model_id INTEGER,
  result_json TEXT, created_at TEXT,
  PRIMARY KEY (job_id, profile_hash, model_id)
);
CREATE TABLE IF NOT EXISTS llm_models (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL, provider TEXT NOT NULL DEFAULT 'openai',
  base_url TEXT NOT NULL, model TEXT NOT NULL,
  api_key_enc TEXT NOT NULL, is_active INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
"""


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as c:
        c.executescript(SCHEMA)
        # 为已存在的本地数据库补齐职位字段与收藏标记。
        columns = {row["name"] for row in c.execute("PRAGMA table_info(jobs)")}
        new_columns = {
            "post_date": "TEXT",
            "experience": "TEXT",
            "degree": "TEXT",
            "lon": "REAL",
            "lat": "REAL",
            "term": "TEXT",
            "active_label": "TEXT",
            "work_year_require": "TEXT",
            "company_size": "TEXT",
            "star": "INTEGER NOT NULL DEFAULT 0",
        }
        had_star = "star" in columns
        for name, column_type in new_columns.items():
            if name not in columns:
                c.execute(f"ALTER TABLE jobs ADD COLUMN {name} {column_type}")
        # 从上一版收藏标记迁移状态；职位记录本身全部保留。
        if not had_star and "is_favorite" in columns:
            c.execute("UPDATE jobs SET star=COALESCE(is_favorite, 0)")
        c.execute("INSERT OR IGNORE INTO profile (id) VALUES (1)")


def _fernet() -> Fernet:
    if not KEY_PATH.exists():
        KEY_PATH.write_bytes(Fernet.generate_key())
        try:
            KEY_PATH.chmod(0o600)
        except OSError:
            pass
    return Fernet(KEY_PATH.read_bytes())


def encrypt(s: str) -> str:
    return _fernet().encrypt(s.encode()).decode()


def decrypt(s: str) -> str:
    return _fernet().decrypt(s.encode()).decode()


def get_setting(key: str, default: str = "") -> str:
    with get_conn() as c:
        row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row and row["value"] is not None else default


def set_setting(key: str, value: str) -> None:
    with get_conn() as c:
        c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def load_profile() -> dict:
    with get_conn() as c:
        row = c.execute("SELECT * FROM profile WHERE id=1").fetchone()
    data = json.loads(row["data_json"] or "{}")
    return {"data": data, "resume_text": row["resume_text"], "resume_path": row["resume_path"]}
