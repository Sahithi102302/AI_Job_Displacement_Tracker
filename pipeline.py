import psycopg2
import requests
from groq import Groq
from dotenv import load_dotenv
import os
from datetime import date
import logging

# ── Setup logging ───────────────────────────────────────────────
logging.basicConfig(
    filename="logs/pipeline.log",
    level=logging.INFO,
    format="%(asctime)s %(message)s"
)

load_dotenv()

# ── Connect to PostgreSQL ──────────────────────────────────────
conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD")
)
cursor = conn.cursor()

logging.info("Pipeline started")

# ── STEP 1: Fetch FRED data ─────────────────────────────────────
api_key = os.getenv("FRED_API_KEY")

series_to_fetch = [
    ("JTSLDL",  "JOLTS Layoffs"),
    ("UNRATE",  "U-3 Official"),
    ("U6RATE",  "U-6 Real"),
]

for series_id, label in series_to_fetch:
    url = (
        f"https://api.stlouisfed.org/fred/series/observations"
        f"?series_id={series_id}"
        f"&api_key={api_key}"
        f"&file_type=json"
        f"&observation_start=2020-01-01"
        f"&sort_order=desc"
        f"&limit=60"
    )

    try:
        response = requests.get(url, timeout=15)
        data = response.json()

        if response.status_code != 200:
            logging.error(f"{series_id} fetch failed: {data}")
            continue

        inserted = 0
        for obs in data["observations"]:
            if obs["value"] == ".":
                continue

            period = obs["date"]
            value = float(obs["value"])

            if series_id == "JTSLDL":
                cursor.execute("""
                    INSERT INTO jolts_layoffs (period, value, series_id)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (period) DO NOTHING
                """, (period, value, series_id))
            else:
                cursor.execute("""
                    INSERT INTO unemployment (period, series_id, label, value)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (period, series_id) DO NOTHING
                """, (period, series_id, label, value))

            if cursor.rowcount == 1:
                inserted += 1

        conn.commit()
        logging.info(f"{label} ({series_id}): {inserted} new rows inserted")

    except Exception as e:
        logging.error(f"{series_id} failed: {e}")

# ── STEP 2: Generate Groq daily brief ───────────────────────────
try:
    cursor.execute("""
        SELECT period, value FROM jolts_layoffs
        ORDER BY period DESC LIMIT 6
    """)
    jolts_rows = cursor.fetchall()

    cursor.execute("""
        SELECT period, label, value FROM unemployment
        ORDER BY period DESC LIMIT 12
    """)
    unemp_rows = cursor.fetchall()

    jolts_text = "\n".join([
        f"  {str(row[0])[:7]}: {row[1]}k layoffs" for row in jolts_rows
    ])
    unemp_text = "\n".join([
        f"  {str(row[0])[:7]} {row[1]}: {row[2]}%" for row in unemp_rows
    ])

    prompt = f"""You are an economic analyst writing a daily intelligence brief about the US job market.
Today's date is {date.today()}.

JOLTS LAYOFFS (thousands of workers laid off per month):
{jolts_text}

UNEMPLOYMENT RATES:
{unemp_text}

Write a brief with exactly these 3 sections:

KEY STATS:
- 3 bullet points with the most important numbers from the data above

WHAT CHANGED:
- 2-3 sentences on the most significant trend you see

HARSH REALITY:
- 2-3 sentences on what this means for workers and job seekers. Be direct and honest, no sugarcoating.

Keep the total response under 250 words. Use only the data provided above."""

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=400,
        temperature=0.3
    )

    brief_text = response.choices[0].message.content.strip()
    today = date.today()

    cursor.execute("""
        INSERT INTO daily_brief (brief_date, summary, model_used)
        VALUES (%s, %s, %s)
        ON CONFLICT (brief_date) DO NOTHING
    """, (today, brief_text, "llama-3.3-70b-versatile"))

    conn.commit()
    logging.info(f"Daily brief generated for {today}")

except Exception as e:
    logging.error(f"Brief generation failed: {e}")

cursor.close()
conn.close()
logging.info("Pipeline completed")
print("Pipeline completed. Check logs/pipeline.log for details.")