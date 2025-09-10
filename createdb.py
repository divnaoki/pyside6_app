import sqlite3
import os

def init_db(db_name="pyside.db"):
    """ SQLite3 データベースを作成し、必要なテーブルを初期化 """
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    # キャンバステーブルの作成
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS canvases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        type TEXT NOT NULL CHECK (type IN ('image', 'video')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # `images` テーブルを作成
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS images (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        image BLOB NOT NULL,
        canvas_id INTEGER,
        FOREIGN KEY (canvas_id) REFERENCES canvases(id) ON DELETE SET NULL
    )
    """)

    # `videos` テーブルを作成
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS videos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        canvas_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        file_path TEXT NOT NULL,
        thumbnail BLOB,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (canvas_id) REFERENCES canvases(id)
    )
    """)

    conn.commit()
    conn.close()
    print(f"データベース '{db_name}' のテーブル 'canvases', 'images', 'videos' を作成しました。")

# スクリプトとして実行された場合のみ実行
if __name__ == "__main__":
    init_db() 
