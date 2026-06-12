import psycopg2
import requests
from dotenv import load_dotenv
import os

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

api_key = os.getenv("FRED_API_KEY")

# ── Three series to fetch ──────────────────────────────────────
# Each is a tuple of (series_id, label)
series_to_fetch = [
    ("JTSLDL",  "JOLTS Layoffs"),
    ("UNRATE",  "U-3 Official"),
    ("U6RATE",  "U-6 Real"),
]

# ── Loop through each series ───────────────────────────────────
for series_id, label in series_to_fetch:

    print(f"\nFetching {label} ({series_id})...")

    url = (
        f"https://api.stlouisfed.org/fred/series/observations"
        f"?series_id={series_id}"
        f"&api_key={api_key}"
        f"&file_type=json"
        f"&observation_start=2020-01-01"
        f"&sort_order=desc"
        f"&limit=60"
    )

    response = requests.get(url, timeout=15)
    data = response.json()

    if response.status_code != 200:
        print(f"  ERROR: {data}")
        continue

    observations = data["observations"]
    print(f"  Got {len(observations)} observations")

    inserted = 0
    skipped = 0

    for obs in observations:

        # Skip missing values
        if obs["value"] == ".":
            skipped += 1
            continue

        period = obs["date"]
        value  = float(obs["value"])

        # JOLTS goes into jolts_layoffs table
        # U-3 and U-6 go into unemployment table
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
        else:
            skipped += 1

    print(f"  Inserted: {inserted} | Skipped: {skipped}")

conn.commit()
print("\nAll done. Database updated.")

cursor.close()
conn.close()