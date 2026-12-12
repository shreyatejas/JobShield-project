"""Central configuration. Override anything with environment variables (see .env.example)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    # --- Database -----------------------------------------------------------
    # "sqlite" works out of the box (no server needed). Set DB_BACKEND=mysql to use MySQL.
    DB_BACKEND = os.getenv("DB_BACKEND", "sqlite").lower()
    SQLITE_PATH = os.getenv("SQLITE_PATH", str(BASE_DIR / "database" / "scam_jobs.db"))

    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "scam_job_analysis")

    # --- Paths --------------------------------------------------------------
    DATA_DIR = BASE_DIR / "data"
    MODEL_DIR = BASE_DIR / "models"
    SEED_CASES_CSV = DATA_DIR / "scam_cases.csv"
    TRAINING_CSV = DATA_DIR / "fake_job_postings.csv"

    # --- Flask --------------------------------------------------------------
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "8")) * 1024 * 1024
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))
    DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"

    # --- Public-site protection (per visitor IP) -----------------------------
    RATE_ANALYZE_PER_MIN = int(os.getenv("RATE_ANALYZE_PER_MIN", "30"))
    RATE_CASES_PER_HOUR = int(os.getenv("RATE_CASES_PER_HOUR", "10"))

    # --- Scoring ------------------------------------------------------------
    # Final risk = ML_WEIGHT * model probability + (1 - ML_WEIGHT) * rule-engine score
    ML_WEIGHT = float(os.getenv("ML_WEIGHT", "0.5"))
