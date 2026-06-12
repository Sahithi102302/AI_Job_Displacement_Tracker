import psycopg2
from dotenv import load_dotenv
import os

# Load the .env file so Python can read our secrets
load_dotenv()

# Connect to PostgreSQL
conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD")
)

print("Connected to PostgreSQL successfully!")

cursor = conn.cursor()
cursor.execute("SELECT version();")
result = cursor.fetchone()
print("Database version:", result[0])

cursor.close()
conn.close()
print("Connection closed.")