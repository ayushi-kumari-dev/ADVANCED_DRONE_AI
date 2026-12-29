
import sqlite3

def get_db():
    conn = sqlite3.connect("drone.db")
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS drones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            model TEXT,
            battery INTEGER,
            status TEXT
        )
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    create_tables()
    print("Drone Database Created Successfully!")
