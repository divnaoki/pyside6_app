import sqlite3
import sys
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QFileDialog, QLineEdit, QLabel
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, Signal
from custom import HoverButton

# SQLite に画像を更新
def update_image(image_id, new_name, new_image_data):
    conn = sqlite3.connect("pyside.db")
    cursor = conn.cursor()

    # 名前と画像を更新（変更がなくても常に更新）
    cursor.execute("UPDATE images SET name = ?, image = ? WHERE id = ?", (new_name, new_image_data, image_id))

    conn.commit()
    conn.close()
    print(f"[DEBUG] 画像 ID {image_id} を更新しました。")

# 画像編集ウィンドウ
class EditWindow(QWidget):
    closed = Signal()  # 閉じたことを通知するシグナル

    def __init__(self, image_id, name, image_data):
        super().__init__()
        self.image_id = image_id
        self.image_data = image_data  #  画像データを保持
        self.setWindowTitle("画像編集")
        self.resize(400, 400)

        self.layout = QVBoxLayout()

        # 名前入力
        self.name_input = QLineEdit(self)
        self.name_input.setText(name)  #  修正前の名前を表示
        self.layout.addWidget(self.name_input)

        # 画像表示
        self.image_label = QLabel(self)
        self.pixmap = QPixmap()
        self.pixmap.loadFromData(image_data)  #  修正前の画像を表示
        self.image_label.setPixmap(self.pixmap.scaled(200, 200, Qt.KeepAspectRatio))
        self.layout.addWidget(self.image_label)

        # 画像選択ボタン
        self.upload_button = HoverButton("画像を変更する")
        self.upload_button.clicked.connect(self.select_new_image)
        self.layout.addWidget(self.upload_button)

        # 更新ボタン
        self.update_button = HoverButton("更新")
        self.update_button.clicked.connect(self.update_data)  #  更新処理
        self.layout.addWidget(self.update_button)

        self.setLayout(self.layout)

    def select_new_image(self):
        """ 画像を選択して変更 """
        file_path, _ = QFileDialog.getOpenFileName(self, "画像を選択", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            with open(file_path, "rb") as file:
                self.image_data = file.read()  #  画像データを更新
            
            self.pixmap.loadFromData(self.image_data)
            self.image_label.setPixmap(self.pixmap.scaled(200, 200, Qt.KeepAspectRatio))
            print("[DEBUG] 画像が変更されました")

    def update_data(self):
        """ 名前と画像を更新（常に更新処理を実行） """
        new_name = self.name_input.text().strip()
        update_image(self.image_id, new_name, self.image_data)  #  変更がなくても更新
        self.close()  #  更新後に閉じる

    def closeEvent(self, event):
        """ウィンドウを閉じるときにシグナルを送る"""
        self.closed.emit()  #  `index.py` に通知して再読み込み
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = EditWindow(1, "サンプル画像", b"")
    window.show()
    sys.exit(app.exec())