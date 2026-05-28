from flask import Flask, render_template, request, jsonify
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)

DB_PATH = "database/parking.db"


def init_db():
    os.makedirs("database", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS parking_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slot TEXT,
        status TEXT,
        distance REAL,
        time TEXT
    )
    """)
    conn.commit()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/update", methods=["POST"])
def update():
    data = request.json
    slot = data.get("slot")
    status = data.get("status")
    distance = data.get("distance")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO parking_logs (slot, status, distance, time) VALUES (?, ?, ?, ?)",
        (slot, status, distance, now)
    )
    conn.commit()
    conn.close()

    return jsonify({"message": "success"})


@app.route("/status")
def status():
    """回傳每個車位最新狀態"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT slot, status, distance, time
        FROM parking_logs
        WHERE id IN (
            SELECT MAX(id) FROM parking_logs GROUP BY slot
        )
    """)
    rows = cursor.fetchall()
    conn.close()

    data = {}
    for row in rows:
        data[row[0]] = {
            "status": row[1],
            "distance": row[2],
            "time": row[3]
        }
    return jsonify(data)


@app.route("/logs")
def logs():
    """回傳最近 20 筆紀錄"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM parking_logs ORDER BY id DESC LIMIT 20")
    rows = cursor.fetchall()
    conn.close()
    return jsonify(rows)


@app.route("/analytics")
def analytics():
    """
    回傳過去 24 小時每小時的占用率，供前端折線圖使用。
    格式：[{ "hour": "14:00", "A": 75.0, "B": 50.0 }, ...]
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            strftime('%H:00', time) AS hour,
            slot,
            ROUND(
                100.0 * SUM(CASE WHEN status='occupied' THEN 1 ELSE 0 END) / COUNT(*),
                1
            ) AS rate
        FROM parking_logs
        WHERE time >= datetime('now', '-24 hours')
        GROUP BY hour, slot
        ORDER BY hour
    """)
    rows = cursor.fetchall()
    conn.close()

    # 整理成前端好用的格式
    hours = {}
    for hour, slot, rate in rows:
        if hour not in hours:
            hours[hour] = {"hour": hour}
        hours[hour][slot] = rate

    return jsonify(list(hours.values()))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)