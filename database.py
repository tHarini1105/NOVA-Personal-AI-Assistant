import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).with_name("nova.db")

@contextmanager
def connect():
    db = sqlite3.connect(DB_PATH, timeout=10)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def init_db():
    with connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS conversations(id INTEGER PRIMARY KEY, title TEXT NOT NULL, updated TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE, role TEXT NOT NULL, content TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, title TEXT NOT NULL, due TEXT, priority TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS study_progress(id INTEGER PRIMARY KEY, topic TEXT NOT NULL, status TEXT NOT NULL, created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS quiz_attempts(id INTEGER PRIMARY KEY, topic TEXT NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL, created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS quiz_question_history(id INTEGER PRIMARY KEY, topic TEXT NOT NULL, question TEXT NOT NULL, created TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_quiz_question_history_topic_created ON quiz_question_history(topic, created DESC);
        CREATE TABLE IF NOT EXISTS job_applications(id INTEGER PRIMARY KEY, company TEXT, role TEXT, applied TEXT, status TEXT, notes TEXT);
        CREATE TABLE IF NOT EXISTS preferences(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        ''')

def query(sql, params=()):
    with connect() as db: return db.execute(sql,params).fetchall()

def execute(sql, params=()):
    with connect() as db: db.execute(sql,params)

def execute_batch(statements):
    """Run related statements as one transaction."""
    with connect() as db:
        for sql, params in statements:
            db.execute(sql, params)
