import sqlite3
import sys
import os
import cv2
import numpy as np
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QFileDialog, QLabel
from PySide6.QtCore import Signal
from custom import HoverButton

def get_video_thumbnail(video_path):
    """動画の開始1秒時点のフレームをサムネイルとして取得"""
    try:
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        # 1秒時点のフレーム番号を計算
        frame_number = int(fps)
        
        # 指定フレームに移動
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        
        # フレームを読み込む
        ret, frame = cap.read()
        
        if ret:
            # フレームをJPEGとしてエンコード
            _, buffer = cv2.imencode('.jpg', frame)
            # バイナリデータに変換
            binary_image = buffer.tobytes()
            cap.release()
            return binary_image
        
        cap.release()
        return None
    except Exception as e:
        print(f"サムネイル作成エラー: {str(e)}")
        return None

# SQLite に動画のパスを登録する関数
def insert_video(name, video_path):
    conn = sqlite3.connect("pyside.db")
    cursor = conn.cursor()
    
    # サムネイルを取得
    thumbnail = get_video_thumbnail(video_path)
    
    # SQLite に挿入
    cursor.execute("INSERT INTO videos (name, path, sub) VALUES (?, ?, ?)", 
                  (name, video_path, thumbnail))
    conn.commit()
    conn.close()
    print(f"動画 '{name}' をデータベースに登録しました。")

# PySide6 UI を作成
class VideoUploader(QWidget):
    closed = Signal()

    def __init__(self, videos_dir):
        super().__init__()
        self.videos_dir = videos_dir
        self.setWindowTitle("動画登録")
        self.resize(400, 200)

        self.layout = QVBoxLayout()
        
        self.upload_button = HoverButton("動画を選択して登録", self)
        self.upload_button.clicked.connect(self.select_and_upload)
        self.layout.addWidget(self.upload_button)

        self.setLayout(self.layout)
        
    def select_and_upload(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "動画を選択", "", "Videos (*.mp4 *.avi *.mov *.mkv)")
        if file_path:
            file_name = os.path.basename(file_path)
            save_path = os.path.join(self.videos_dir, file_name)
            
            # ファイルをコピーして保存
            with open(file_path, "rb") as src_file, open(save_path, "wb") as dst_file:
                dst_file.write(src_file.read())
                
            insert_video(file_name, save_path)
            self.close()

    def closeEvent(self, event):
        """ ウィンドウを閉じるときにシグナルを送る """
        self.closed.emit()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    videos_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "videos")
    os.makedirs(videos_dir, exist_ok=True)
    window = VideoUploader(videos_dir)
    window.show()
    sys.exit(app.exec())
