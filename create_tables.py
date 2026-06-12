import psycopg2
from dotenv import load_dotenv
import os

load_dotenv()

conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD")
)

cursor = conn.cursor()

# ── Table 1: JOLTS Layoffs ─────────────────────────────────────
cursor.execute("""
    CREATE TABLE IF NOT EXISTS jolts_layoffs (
        id          SERIAL PRIMARY KEY,
        period      DATE UNIQUE NOT NULL,
        value       NUMERIC(10, 2) NOT NULL,
        series_id   TEXT NOT NULL,
        fetch_date  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
""")

# ── Table 2: Unemployment ──────────────────────────────────────
cursor.execute("""
    CREATE TABLE IF NOT EXISTS unemployment (
        id          SERIAL PRIMARY KEY,
        period      DATE NOT NULL,
        series_id   TEXT NOT NULL,
        label       TEXT NOT NULL,
        value       NUMERIC(5, 2) NOT NULL,
        fetch_date  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(period, series_id)
    );
""")

# ── Table 3: Daily Brief ───────────────────────────────────────
cursor.execute("""
    CREATE TABLE IF NOT EXISTS daily_brief (
        id          SERIAL PRIMARY KEY,
        brief_date  DATE UNIQUE NOT NULL,
        summary     TEXT NOT NULL,
        model_used  TEXT NOT NULL,
        fetch_date  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
""")

conn.commit()
print("All 3 tables created successfully!")

cursor.close()
conn.close()
print("Done.")