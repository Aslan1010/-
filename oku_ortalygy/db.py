import os
import streamlit as st
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    url = os.getenv("DATABASE_URL")
    if not url:
        url = (
            f"host={os.getenv('DB_HOST','localhost')} "
            f"port={os.getenv('DB_PORT','5432')} "
            f"dbname={os.getenv('DB_NAME','training_center')} "
            f"user={os.getenv('DB_USER','postgres')} "
            f"password={os.getenv('DB_PASSWORD','postgres')}"
        )
    return psycopg.connect(url, row_factory=dict_row)

def query(sql, params=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            rows = cur.fetchall()
            return __import__("pandas").DataFrame(rows)

def execute(sql, params=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
        conn.commit()

def scalar(sql, params=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            row = cur.fetchone()
            return next(iter(row.values())) if row else None
