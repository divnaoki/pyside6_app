from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QLabel, QFrame, QScrollArea, QMessageBox
)
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QPixmap, QIcon
import sqlite3
from canvas_form import CanvasFormWidget
from canvas_detail import CanvasDetailWidget

class CanvasListWidget(QWidget):
    # シグナルの定義
    canvas_selected = Signal(int)  # キャンバスIDを送信
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("キャンバス一覧")
        self.resize(1200, 800)
        
        # メインレイアウト
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # ヘッダー部分
        header_layout = QHBoxLayout()
        
        # タイトル
        title_label = QLabel("キャンバス一覧")
        title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #333;")
        header_layout.addWidget(title_label)
        
        # 新規作成ボタン
        self.add_button = QPushButton("新規作成")
        self.add_button.setFixedSize(100, 40)
        self.add_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.add_button.clicked.connect(self.show_canvas_form)
        header_layout.addWidget(self.add_button)
        
        main_layout.addLayout(header_layout)
        
        # スクロールエリア
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #f5f5f5;
            }
        """)
        
        # キャンバスグリッド用のコンテナ
        self.canvas_container = QWidget()
        self.canvas_layout = QVBoxLayout(self.canvas_container)
        self.canvas_layout.setSpacing(20)
        
        scroll_area.setWidget(self.canvas_container)
        main_layout.addWidget(scroll_area)
        
        self.setLayout(main_layout)
        
        # スタイルシートの適用
        self.setStyleSheet("""
            QWidget {
                background-color: #2E2E2E;
                color: white;
                font-size: 16px;
            }
            QLabel {
                color: white;
            }
            QPushButton {
                background-color: #2E2E2E;
                color: white;
                border: 1px solid #3E3E3E;
                padding: 5px 10px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #3E3E3E;
            }
            QScrollArea {
                background-color: #2E2E2E;
                border: none;
            }
            QFrame {
                background-color: #2E2E2E;
                border: 1px solid #3E3E3E;
                border-radius: 3px;
            }
            QLineEdit {
                background-color: #2E2E2E;
                color: white;
                border: 1px solid #3E3E3E;
                padding: 5px;
                border-radius: 3px;
            }
        """)
        
        # キャンバス一覧の読み込み
        self.load_canvases()
    
    def show_canvas_form(self):
        """キャンバス新規作成フォームを表示"""
        form = CanvasFormWidget(self)
        form.canvas_created.connect(self.load_canvases)  # キャンバス作成後に一覧を更新
        form.show()
    
    def load_canvases(self):
        """データベースからキャンバス一覧を読み込む"""
        try:
            conn = sqlite3.connect("pyside.db")
            cursor = conn.cursor()
            
            # キャンバスとアイテム数を取得
            cursor.execute("""
                SELECT 
                    c.id, 
                    c.name, 
                    (
                        SELECT COUNT(*) FROM images WHERE canvas_id = c.id
                    ) + (
                        SELECT COUNT(*) FROM videos WHERE canvas_id = c.id
                    ) as item_count
                FROM canvases c
                ORDER BY c.created_at DESC
            """)
            
            canvases = cursor.fetchall()
            
            # 既存のキャンバスウィジェットをクリア
            while self.canvas_layout.count():
                item = self.canvas_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            # キャンバスを表示
            for canvas_id, name, count in canvases:
                canvas_widget = self.create_canvas_widget(canvas_id, name)
                self.canvas_layout.addWidget(canvas_widget)
            
            conn.close()
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "エラー", f"データベースエラー: {str(e)}")
    
    def create_canvas_widget(self, canvas_id, name):
        """キャンバス表示用のウィジェットを作成"""
        canvas_frame = QFrame()
        canvas_frame.setFixedSize(250, 150)  # キャンバスのサイズを固定
        canvas_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 5px;
                margin: 0;
            }
            QFrame:hover {
                border: 1px solid #4CAF50;
                background-color: #f9f9f9;
            }
        """)
        
        layout = QVBoxLayout(canvas_frame)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(0)
        
        # キャンバス名
        name_label = QLabel(name)
        name_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                color: #333;
                font-weight: bold;
            }
        """)
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setWordWrap(True)
        
        layout.addWidget(name_label)
        
        # クリックイベントを設定
        canvas_frame.mousePressEvent = lambda e: self.show_canvas_detail(canvas_id)
        
        return canvas_frame
    
    def show_canvas_detail(self, canvas_id):
        """キャンバス詳細ページを表示"""
        detail = CanvasDetailWidget(canvas_id)
        detail.show()
    
    def edit_canvas(self, canvas_id):
        """キャンバスの編集"""
        # TODO: キャンバス編集フォームを実装
        pass
    
    def delete_canvas(self, canvas_id):
        """キャンバスの削除"""
        reply = QMessageBox.question(
            self,
            "確認",
            "このキャンバスを削除してもよろしいですか？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                conn = sqlite3.connect("pyside.db")
                cursor = conn.cursor()
                
                # キャンバスを削除
                cursor.execute("DELETE FROM canvases WHERE id = ?", (canvas_id,))
                
                conn.commit()
                conn.close()
                
                # 一覧を更新
                self.load_canvases()
                
            except sqlite3.Error as e:
                QMessageBox.critical(self, "エラー", f"データベースエラー: {str(e)}")

if __name__ == "__main__":
    app = QApplication([])
    window = CanvasListWidget()
    window.show()
    app.exec() 