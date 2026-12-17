import sqlite3

DB_NAME = "quiz.db"


def init_db():
    """Створює таблицю результатів, якщо її ще немає."""
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()


def save_result(user_id: int, username: str, score: int, total: int):
    """Зберігає результат проходження вікторини."""
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO results (user_id, username, score, total) VALUES (?, ?, ?, ?)",
            (user_id, username, score, total),
        )
        conn.commit()


def get_leaderboard(limit: int = 10):
    """Повертає топ результатів серед усіх користувачів."""
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT username, MAX(score) as best_score, total
            FROM results
            GROUP BY user_id
            ORDER BY best_score DESC
            LIMIT ?
            """,
            (limit,),
        )
        return cursor.fetchall()
