import sqlite3
from storage.base import PlayStorage

class SQLiteStore(PlayStorage):
    def __init__(self, db_path="plays.db"):
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS plays (
                track_id TEXT NOT NULL,
                track TEXT NOT NULL,
                artist TEXT NOT NULL,
                played_at TEXT NOT NULL,
                duration_ms INTEGER,
                PRIMARY KEY (track_id, played_at)
            )
        """)
        self.conn.commit()

    def save_play(self, track_id, track, artist, played_at, duration_ms):
        self.cursor.execute(
            "INSERT OR IGNORE INTO plays (track_id, track, artist, played_at, duration_ms) VALUES (?, ?, ?, ?, ?)",
            (track_id, track, artist, played_at, duration_ms)
        )
        self.conn.commit()
        
    def get_plays(self, start, end):
        self.cursor.execute(
            "SELECT track_id, track, artist, played_at, duration_ms FROM plays WHERE played_at >= ? AND played_at <= ?",
            (start, end)
        )
        return self.cursor.fetchall()
    
    def search_plays(self, track_name=None, artist_name=None):
        if track_name and artist_name:
            self.cursor.execute(
                "SELECT track_id, track, artist, played_at, duration_ms FROM plays WHERE track = ? AND artist = ?",
                (track_name, artist_name)
            )
        elif track_name:
            self.cursor.execute(
                "SELECT track_id, track, artist, played_at, duration_ms FROM plays WHERE track = ?",
                (track_name,)
            )
        elif artist_name:
            self.cursor.execute(
                "SELECT track_id, track, artist, played_at, duration_ms FROM plays WHERE artist = ?",
                (artist_name,)
            )
        else:
            return []   # neither given — nothing meaningful to search for

        return self.cursor.fetchall()

store = SQLiteStore()