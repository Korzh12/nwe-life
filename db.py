import os, sqlite3, json
from datetime import date
from pathlib import Path

DB_PATH = os.getenv("DATABASE_PATH", "./ihor_boost.sqlite3")

def connect():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS events (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          event_date TEXT NOT NULL,
          kind TEXT NOT NULL,
          payload TEXT NOT NULL,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS daily_snapshots (
          event_date TEXT PRIMARY KEY,
          sleep_score REAL,
          nutrition_score REAL,
          workout_score REAL,
          skills_score REAL,
          cns_score REAL,
          overall_score REAL,
          payload TEXT DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS skills (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL,
          cadence TEXT NOT NULL DEFAULT 'daily',
          score REAL NOT NULL DEFAULT 50,
          active INTEGER NOT NULL DEFAULT 1,
          last_checkin TEXT
        );
        """)

def add_event(event_date, kind, payload):
    with connect() as con:
        con.execute("INSERT INTO events(event_date,kind,payload) VALUES(?,?,?)",
                    (event_date, kind, json.dumps(payload, ensure_ascii=False)))

def events_for(event_date):
    with connect() as con:
        rows = con.execute("SELECT * FROM events WHERE event_date=? ORDER BY id", (event_date,)).fetchall()
    return [dict(r) | {"payload": json.loads(r["payload"])} for r in rows]

def get_skills():
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM skills WHERE active=1 ORDER BY id").fetchall()]

def create_skill(name, cadence):
    with connect() as con:
        cur = con.execute("INSERT INTO skills(name,cadence,score) VALUES(?,?,50)", (name, cadence))
        return cur.lastrowid

def skill_checkin(skill_id, event_date, completed):
    with connect() as con:
        row = con.execute("SELECT score FROM skills WHERE id=? AND active=1", (skill_id,)).fetchone()
        if not row: return None
        score = max(0, min(100, float(row["score"]) + (10 if completed else -10)))
        con.execute("UPDATE skills SET score=?, last_checkin=? WHERE id=?", (score, event_date, skill_id))
        con.execute("INSERT INTO events(event_date,kind,payload) VALUES(?,?,?)",
                    (event_date, "skill_checkin", json.dumps({"skill_id":skill_id,"completed":completed})))
        return score

def save_snapshot(event_date, values):
    with connect() as con:
        con.execute("""INSERT INTO daily_snapshots(event_date,sleep_score,nutrition_score,workout_score,
        skills_score,cns_score,overall_score,payload) VALUES(?,?,?,?,?,?,?,?)
        ON CONFLICT(event_date) DO UPDATE SET sleep_score=excluded.sleep_score,
        nutrition_score=excluded.nutrition_score,workout_score=excluded.workout_score,
        skills_score=excluded.skills_score,cns_score=excluded.cns_score,
        overall_score=excluded.overall_score,payload=excluded.payload""",
        (event_date, values.get("sleep"), values.get("nutrition"), values.get("workout"),
         values.get("skills"), values.get("cns"), values.get("overall"),
         json.dumps(values, ensure_ascii=False)))


def workout_lifetime_score():
    with connect() as con:
        rows = con.execute("SELECT payload FROM events WHERE kind='workout_status' ORDER BY id").fetchall()
    if not rows:
        return None
    score = 50
    for row in rows:
        status = json.loads(row["payload"]).get("status")
        score += 10 if status == "done" else (-10 if status == "skip" else 0)
    return max(0, min(100, score))
