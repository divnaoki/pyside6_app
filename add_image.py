import sqlite3
import sys
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QFileDialog, QLineEdit, QLabel
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Signal

from custom import HoverButton, ImageListModel
# 画像をバイナリデータに変換する関数
def convert_image_to_binary(file_path):
    with open(file_path, "rb") as file:
        return file.read()

# SQLite に画像を登録する関数
def insert_image(name, image_path):
    conn = sqlite3.connect("pyside.db")
    cursor = conn.cursor()
    
    # 画像をバイナリデータに変換
    binary_image = convert_image_to_binary(image_path)

    # SQLite に挿入
    cursor.execute("INSERT INTO images (name, image) VALUES (?, ?)", (name, binary_image))
    conn.commit()
    conn.close()
    print(f"画像 '{name}' をデータベースに登録しました。")

# PySide6 UI を作成
class ImageUploader(QWidget):
    closed = Signal()

        
    def __init__(self):
        super().__init__()
        self.setWindowTitle("画像登録")
        self.resize(400, 200)

        self.layout = QVBoxLayout()
        
        self.name_input = QLineEdit(self)
        self.name_input.setPlaceholderText("画像の名前を入力")
        self.layout.addWidget(self.name_input)

        self.upload_button = HoverButton("画像を選択して登録", self)
        self.upload_button.clicked.connect(self.select_and_upload)
        self.layout.addWidget(self.upload_button)

        self.setLayout(self.layout)
        

    def select_and_upload(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "画像を選択", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            name = self.name_input.text()
            if name:
                insert_image(name, file_path)
                self.close()
            else:
                print("画像の名前を入力してください。")

    def closeEvent(self, event):
        """ ウィンドウを閉じるときにシグナルを送る """
        self.closed.emit()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ImageUploader()
    window.show()
    sys.exit(app.exec())
