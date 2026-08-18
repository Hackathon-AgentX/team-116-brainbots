import sqlite3
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "healthguard.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS health_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL UNIQUE,
            sleep_hours REAL DEFAULT 7.0,
            sleep_quality INTEGER DEFAULT 7,
            heart_rate_avg INTEGER DEFAULT 72,
            heart_rate_resting INTEGER DEFAULT 65,
            steps INTEGER DEFAULT 8000,
            water_ml INTEGER DEFAULT 2000,
            calories_burned INTEGER DEFAULT 500,
            calories_consumed INTEGER DEFAULT 2200,
            medication_taken INTEGER DEFAULT 1,
            weight_kg REAL,
            stress_level INTEGER,
            mood INTEGER,
            notes TEXT,
            health_score REAL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            severity TEXT NOT NULL,
            message TEXT NOT NULL,
            metric TEXT,
            value TEXT,
            threshold TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            resolved INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            health_score REAL,
            risk_level TEXT,
            summary TEXT,
            insights TEXT,
            recommendations TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def seed_db():
    """Insert 30 days of realistic demo health data."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM health_metrics")
    count = cursor.fetchone()[0]
    if count > 0:
        conn.close()
        return

    import random
    random.seed(42)

    base_date = datetime.now()
    
    # Realistic health patterns
    sleep_base = [6.5, 7.2, 8.1, 5.8, 7.5, 6.9, 8.0, 7.3, 6.1, 7.8,
                  7.0, 6.4, 8.2, 7.6, 5.5, 7.1, 6.8, 8.3, 7.4, 6.7,
                  7.9, 6.2, 8.0, 7.5, 6.3, 7.7, 8.1, 6.9, 7.2, 7.8]
    
    hr_base = [72, 68, 75, 82, 70, 74, 71, 69, 78, 65,
               73, 77, 66, 70, 85, 72, 68, 74, 71, 76,
               69, 80, 73, 67, 75, 70, 72, 74, 68, 71]
    
    steps_base = [8234, 10521, 6789, 12450, 9876, 7654, 11023, 8901, 5432, 13200,
                  9100, 7800, 10600, 8300, 6100, 9700, 11200, 8500, 7200, 10100,
                  9300, 6700, 11500, 8800, 7500, 10200, 9600, 8100, 7900, 10400]
    
    water_base = [1800, 2200, 2500, 1500, 2100, 1900, 2400, 2000, 1600, 2600,
                  2100, 1800, 2300, 2000, 1700, 2200, 2500, 1900, 2100, 2400,
                  2000, 1700, 2300, 2100, 1800, 2400, 2200, 2000, 1900, 2300]

    for i in range(29, -1, -1):
        record_date = (base_date - timedelta(days=i)).strftime("%Y-%m-%d")
        idx = 29 - i

        sleep = sleep_base[idx] + random.uniform(-0.2, 0.2)
        sleep_quality = max(1, min(10, int(sleep * 1.1) + random.randint(-1, 1)))
        hr_avg = hr_base[idx] + random.randint(-3, 3)
        hr_resting = max(50, hr_avg - random.randint(5, 10))
        steps = steps_base[idx] + random.randint(-200, 200)
        water = water_base[idx] + random.randint(-100, 100)
        cal_burned = int(steps * 0.04) + random.randint(-50, 50)
        cal_consumed = 2000 + random.randint(-300, 400)
        medication = 1 if random.random() > 0.1 else 0
        weight = 75.0 + random.uniform(-0.5, 0.5)
        stress = random.randint(2, 8)
        mood = max(1, min(10, 8 - stress + random.randint(-1, 1)))

        # Calculate health score
        score = calculate_health_score_raw(
            sleep, sleep_quality, hr_avg, hr_resting, steps,
            water, cal_burned, medication, stress
        )

        cursor.execute("""
            INSERT OR IGNORE INTO health_metrics
            (date, sleep_hours, sleep_quality, heart_rate_avg, heart_rate_resting,
             steps, water_ml, calories_burned, calories_consumed, medication_taken,
             weight_kg, stress_level, mood, health_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (record_date, round(sleep, 1), sleep_quality, hr_avg, hr_resting,
              steps, water, cal_burned, cal_consumed, medication,
              round(weight, 1), stress, mood, round(score, 1)))

    # Seed a few alerts
    alerts = [
        ("low_sleep", "medium", "Sleep below 6 hours detected", "sleep_hours", "5.5", "6.0"),
        ("high_heart_rate", "high", "Resting heart rate elevated above 80 bpm", "heart_rate_resting", "85", "80"),
        ("low_water", "low", "Daily water intake below recommended 1500ml", "water_ml", "1500", "2000"),
        ("missed_medication", "high", "Medication dose missed today", "medication_taken", "false", "true"),
    ]
    
    for i, (atype, severity, msg, metric, val, threshold) in enumerate(alerts):
        ts = (base_date - timedelta(days=i*3)).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO alerts (type, severity, message, metric, value, threshold, timestamp, resolved)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (atype, severity, msg, metric, val, threshold, ts, 0 if i < 2 else 1))

    conn.commit()
    conn.close()


def calculate_health_score_raw(sleep, sleep_quality, hr_avg, hr_resting,
                                steps, water, cal_burned, medication, stress=5):
    score = 0.0

    # Sleep score (25 pts)
    if sleep >= 7 and sleep <= 9:
        score += 25
    elif sleep >= 6:
        score += 18
    elif sleep >= 5:
        score += 10
    else:
        score += 5

    # Heart rate score (20 pts)
    if hr_resting >= 60 and hr_resting <= 70:
        score += 20
    elif hr_resting >= 55 and hr_resting <= 75:
        score += 15
    elif hr_resting >= 50 and hr_resting <= 80:
        score += 10
    else:
        score += 5

    # Steps score (20 pts)
    if steps >= 10000:
        score += 20
    elif steps >= 8000:
        score += 15
    elif steps >= 5000:
        score += 10
    else:
        score += 5

    # Hydration score (15 pts)
    if water >= 2500:
        score += 15
    elif water >= 2000:
        score += 12
    elif water >= 1500:
        score += 8
    else:
        score += 3

    # Medication adherence (10 pts)
    score += 10 if medication else 0

    # Stress/sleep quality (10 pts)
    stress_score = max(0, 10 - stress)
    score += stress_score

    return min(100.0, max(0.0, score))


def get_all_metrics(limit: int = 30):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM health_metrics ORDER BY date DESC LIMIT ?", (limit,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_latest_metrics():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM health_metrics ORDER BY date DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_metrics_by_date(date_str: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM health_metrics WHERE date = ?", (date_str,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def insert_metrics(data: dict):
    conn = get_connection()
    cursor = conn.cursor()
    
    score = calculate_health_score_raw(
        data.get("sleep_hours", 7),
        data.get("sleep_quality", 7),
        data.get("heart_rate_avg", 72),
        data.get("heart_rate_resting", 65),
        data.get("steps", 8000),
        data.get("water_ml", 2000),
        data.get("calories_burned", 500),
        data.get("medication_taken", True),
        data.get("stress_level", 5),
    )
    data["health_score"] = round(score, 1)
    
    columns = ", ".join(data.keys())
    placeholders = ", ".join(["?" for _ in data])
    values = list(data.values())
    
    cursor.execute(
        f"INSERT OR REPLACE INTO health_metrics ({columns}) VALUES ({placeholders})",
        values
    )
    conn.commit()
    last_id = cursor.lastrowid
    conn.close()
    return last_id


def get_alerts(resolved: bool = False, limit: int = 20):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM alerts WHERE resolved = ? ORDER BY timestamp DESC LIMIT ?",
        (1 if resolved else 0, limit)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def insert_alert(alert_data: dict):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO alerts (type, severity, message, metric, value, threshold)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        alert_data.get("type"),
        alert_data.get("severity"),
        alert_data.get("message"),
        alert_data.get("metric"),
        str(alert_data.get("value")),
        str(alert_data.get("threshold")),
    ))
    conn.commit()
    conn.close()
