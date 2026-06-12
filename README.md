# AI Job Displacement Tracker

A living intelligence dashboard tracking US labor market data, automatically
updated daily with AI-generated analysis.

## What it does

- Fetches monthly JOLTS layoff data and U-3/U-6 unemployment rates from the FRED API
- Stores all data in a PostgreSQL database with full historical tracking
- Uses Groq's LLM (llama-3.3-70b) to generate a daily intelligence brief
- Visualizes everything in a live Power BI dashboard via DirectQuery
- Runs automatically every morning at 7AM via Windows Task Scheduler

## Tech Stack

- **Python** - pipeline orchestration, API calls, data processing
- **PostgreSQL** - persistent data storage with deduplication
- **FRED API** - Federal Reserve Economic Data (JOLTS, UNRATE, U6RATE)
- **Groq API** - LLM-powered daily brief generation
- **Power BI** - DirectQuery dashboard, live connection to PostgreSQL
- **Windows Task Scheduler** - daily automation

## Architecture

```mermaid
graph TD
    A[FRED API] --> C[pipeline.py]
    D[Task Scheduler<br/>Daily 7AM] --> C
    C --> E[(PostgreSQL<br/>job_tracker)]
    C --> F[Groq LLM API]
    F --> E
    E --> G[Power BI<br/>DirectQuery]

    style A fill:#1a5fa5,color:#fff
    style D fill:#854f0b,color:#fff
    style C fill:#3c3489,color:#fff
    style F fill:#0f6e56,color:#fff
    style E fill:#993c1d,color:#fff
    style G fill:#27500a,color:#fff
```

## Database Schema

- `jolts_layoffs` - monthly layoff/discharge totals (thousands)
- `unemployment` - U-3 (official) and U-6 (real) unemployment rates
- `daily_brief` - AI-generated daily analysis

## Dashboard Pages

1. **The Real Picture** - KPI cards (U-3, U-6, hidden gap) + dual line chart
   showing official vs real unemployment + JOLTS layoff trend
2. **Daily Brief** - AI-generated intelligence brief, regenerated daily

## Setup

1. Install PostgreSQL 17, create `job_tracker` database
2. Run `create_tables.py` to set up schema
3. Add API keys to `.env` (FRED, Groq)
4. Run `pipeline.py` to fetch data and generate brief
5. Connect Power BI to PostgreSQL via DirectQuery

## Key Insight

The dashboard surfaces the gap between official unemployment (U-3) and real
unemployment (U-6) - the number that includes discouraged workers and those
stuck in part-time work. As of mid-2026, this gap sits at ~3.8 percentage points.