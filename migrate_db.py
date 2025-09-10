import sqlite3
import os

def migrate_db():
    """データベースの構造を更新"""
    # 一時的なデータベースファイル名
    temp_db = "pyside_temp.db"
    
    # 既存のデータベースに接続
    conn = sqlite3.connect("pyside.db")
    cursor = conn.cursor()
    
    # 既存のデータを取得
    cursor.execute("SELECT * FROM videos")
    videos = cursor.fetchall()
    
    # 新しいデータベースを作成
    new_conn = sqlite3.connect(temp_db)
    new_cursor = new_conn.cursor()
    
    # 新しいテーブル構造でテーブルを作成
    new_cursor.execute("""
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
    
    # データを移行
    for video in videos:
        new_cursor.execute("""
        INSERT INTO videos (id, canvas_id, name, file_path, thumbnail, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (video[0], video[1], video[2], video[3], video[4], video[5]))
    
    new_conn.commit()
    new_conn.close()
    conn.close()
    
    # 古いデータベースを削除し、新しいデータベースに名前を変更
    os.remove("pyside.db")
    os.rename(temp_db, "pyside.db")
    
    print("データベースの移行が完了しました。")

if __name__ == "__main__":
    migrate_db() 