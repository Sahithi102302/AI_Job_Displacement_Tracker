import psycopg2
import os
from groq import Groq
from dotenv import load_dotenv
from datetime import date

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

# ── Read latest JOLTS data (last 6 months) ─────────────────────
cursor.execute("""
    SELECT period, value
    FROM jolts_layoffs
    ORDER BY period DESC
    LIMIT 6
""")
jolts_rows = cursor.fetchall()

# ── Read latest unemployment data (last 6 months, both series) ─
cursor.execute("""
    SELECT period, label, value
    FROM unemployment
    ORDER BY period DESC
    LIMIT 12
""")
unemp_rows = cursor.fetchall()

# ── Format data for the prompt ─────────────────────────────────
jolts_text = "\n".join([
    f"  {str(row[0])[:7]}: {row[1]}k layoffs"
    for row in jolts_rows
])

unemp_text = "\n".join([
    f"  {str(row[0])[:7]} {row[1]}: {row[2]}%"
    for row in unemp_rows
])

print("Data being sent to Groq:")
print("JOLTS:\n", jolts_text)
print("Unemployment:\n", unemp_text)

# ── Build the prompt ───────────────────────────────────────────
prompt = f"""You are an economic analyst writing a daily intelligence brief about the US job market.
Today's date is {date.today()}.

Here is the latest data:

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

# ── Call Groq API ──────────────────────────────────────────────
print("\nCalling Groq...")
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[
        {"role": "user", "content": prompt}
    ],
    max_tokens=400,
    temperature=0.3
)

brief_text = response.choices[0].message.content.strip()

print("\n" + "="*50)
print("DAILY BRIEF:")
print("="*50)
print(brief_text)
print("="*50)

# ── Store in daily_brief table ─────────────────────────────────
today = date.today()

cursor.execute("""
    INSERT INTO daily_brief (brief_date, summary, model_used)
    VALUES (%s, %s, %s)
    ON CONFLICT (brief_date) DO NOTHING
""", (today, brief_text, "llama3-70b-8192"))

if cursor.rowcount == 1:
    print(f"\nBrief saved to database for {today}")
else:
    print(f"\nBrief for {today} already exists — skipped")

conn.commit()
cursor.close()
conn.close()
print("Done.")