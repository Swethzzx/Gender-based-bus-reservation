# models.py
import sqlite3
from typing import List, Dict, Any
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "static", "database.db") \
          if os.path.exists(os.path.join(os.path.dirname(__file__), "static")) \
          else os.path.join(os.path.dirname(__file__), "database.db")

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    # seats table: each seat has row, col (for adjacency) and seat_no
    cur.execute("""
    CREATE TABLE IF NOT EXISTS seats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        seat_no TEXT UNIQUE,
        row_num INTEGER,
        col_num INTEGER,
        status TEXT DEFAULT 'free', -- 'free' or 'booked'
        gender TEXT DEFAULT NULL, -- 'Male' or 'Female' or NULL
        passenger_name TEXT,
        phone TEXT,
        booked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        seat_id INTEGER,
        seat_no TEXT,
        passenger_name TEXT,
        phone TEXT,
        age INTEGER,
        gender TEXT,
        route TEXT,
        bus_type TEXT,
        date TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(seat_id) REFERENCES seats(id)
    );
    """)
    conn.commit()
    conn.close()

def get_all_seats() -> List[Dict[str,Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM seats ORDER BY row_num, col_num;")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def get_seat_by_no(seat_no: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM seats WHERE seat_no = ?", (seat_no,))
    r = cur.fetchone()
    conn.close()
    return dict(r) if r else None

def update_seat_booking(seat_no: str, gender: str, passenger_name: str, phone: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        UPDATE seats SET status='booked', gender=?, passenger_name=?, phone=?
        WHERE seat_no = ? AND status='free';
    """, (gender, passenger_name, phone, seat_no))
    changed = cur.rowcount
    conn.commit()
    conn.close()
    return changed == 1

def create_booking_record(seat_no, seat_id, passenger_name, phone, age, gender, route, bus_type, date):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO bookings (seat_id, seat_no, passenger_name, phone, age, gender, route, bus_type, date)
        VALUES (?,?,?,?,?,?,?,?,?);
    """, (seat_id, seat_no, passenger_name, phone, age, gender, route, bus_type, date))
    conn.commit()
    conn.close()
