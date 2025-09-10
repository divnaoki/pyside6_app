from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QPushButton, QMessageBox, QFileDialog,
    QComboBox
)
from PySide6.QtCore import Qt, Signal
import sqlite3
from PIL import Image
import io

class CanvasFormWidget(QWidget):
    # シグナルの定義
    canvas_created = Signal()  # キャンバス作成完了時に発信
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("キャンバス新規作成")
        self.setFixedSize(400, 250)
        
        # メインレイアウト
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # フォーム部分
        form_layout = QVBoxLayout()
        form_layout.setSpacing(10)
        
        # キャンバスタイプ選択
        type_label = QLabel("キャンバスタイプ")
        type_label.setStyleSheet("font-size: 14px; color: #333;")
        self.type_combo = QComboBox()
        self.type_combo.addItems(["画像", "動画"])
        self.type_combo.setStyleSheet("""
            QComboBox {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 5px;
                background-color: white;
                color: #333;
            }
        """)
        form_layout.addWidget(type_label)
        form_layout.addWidget(self.type_combo)
        
        # キャンバス名入力
        name_label = QLabel("キャンバス名")
        name_label.setStyleSheet("font-size: 14px; color: #333;")
        self.name_input = QLineEdit()
        self.name_input.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 5px;
                background-color: white;
                color: #333;
            }
        """)
        form_layout.addWidget(name_label)
        form_layout.addWidget(self.name_input)
        
        main_layout.addLayout(form_layout)
        
        # ボタン部分
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        
        # キャンセルボタン
        cancel_button = QPushButton("キャンセル")
        cancel_button.setFixedSize(100, 40)
        cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
        """)
        cancel_button.clicked.connect(self.close)
        
        # 保存ボタン
        save_button = QPushButton("保存")
        save_button.setFixedSize(100, 40)
        save_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        save_button.clicked.connect(self.save_canvas)
        
        button_layout.addWidget(cancel_button)
        button_layout.addWidget(save_button)
        main_layout.addLayout(button_layout)
        
        self.setLayout(main_layout)
        
        # スタイルシートの適用
        self.setStyleSheet("""
            QWidget {
                background-color: #1C1C1C;
                color: white;
                font-size: 16px;
            }
            QLabel {
                color: white;
            }
            QLineEdit, QComboBox {
                background-color: #2E2E2E;
                color: white;
                border: 1px solid #3E3E3E;
                border-radius: 5px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #4CAF50;
            }
        """)
    
    def save_canvas(self):
        """キャンバスを保存"""
        name = self.name_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "エラー", "キャンバス名を入力してください。")
            return
        
        # 選択されたタイプを取得
        selected_type = self.type_combo.currentText()
        if selected_type == "画像":
            canvas_type = "image"
        else:
            canvas_type = "video"
        
        try:
            # データベースに接続
            conn = sqlite3.connect("pyside.db")
            cursor = conn.cursor()
            
            # キャンバスを保存
            cursor.execute("""
                INSERT INTO canvases (name, type) VALUES (?, ?)
            """, (name, canvas_type))
            
            # 変更をコミット
            conn.commit()
            conn.close()
            
            # 成功メッセージを表示
            QMessageBox.information(self, "成功", f"{selected_type}キャンバスを作成しました。")
            
            # シグナルを発信
            self.canvas_created.emit()
            
            # フォームを閉じる
            self.close()
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "エラー", f"データベースエラー: {str(e)}")

class ImageUploader(QWidget):
    # アップロード完了時のシグナル
    closed = Signal()
    
    def __init__(self, canvas_id, parent=None):
        super().__init__(parent)
        self.canvas_id = canvas_id
        self.image_data = None
        
        self.setWindowTitle("画像アップロード")
        self.setFixedSize(400, 200)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 画像名入力
        name_layout = QHBoxLayout()
        name_label = QLabel("画像名:")
        name_label.setStyleSheet("color: #333; font-size: 14px; font-weight: bold;")
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("画像名を入力してください")
        self.name_input.setStyleSheet("""
            QLineEdit {
                color: #333;
                background-color: white;
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 1px solid #2196F3;
            }
        """)
        name_layout.addWidget(name_label)
        name_layout.addWidget(self.name_input)
        layout.addLayout(name_layout)
        
        # ファイル選択ボタン
        self.file_button = QPushButton("ファイルを選択")
        self.file_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 10px 16px;
                border-radius: 4px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        self.file_button.clicked.connect(self.select_file)
        layout.addWidget(self.file_button)
        
        # 選択されたファイル名表示
        self.file_label = QLabel()
        self.file_label.setStyleSheet("color: #666; font-size: 12px; padding: 5px;")
        layout.addWidget(self.file_label)
        
        # ボタンレイアウト
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        
        # アップロードボタン
        upload_button = QPushButton("アップロード")
        upload_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 10px 16px;
                border-radius: 4px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        upload_button.clicked.connect(self.upload_image)
        
        # キャンセルボタン
        cancel_button = QPushButton("キャンセル")
        cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 10px 16px;
                border-radius: 4px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        cancel_button.clicked.connect(self.close)
        
        button_layout.addWidget(upload_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # ウィジェット全体のスタイル
        self.setStyleSheet("""
            QWidget {
                background-color: white;
                color: #333;
            }
            QLabel {
                color: #333;
                font-size: 14px;
            }
            QLineEdit {
                color: #333;
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 8px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 1px solid #2196F3;
            }
            QPushButton {
                font-size: 14px;
                font-weight: bold;
            }
        """)
    
    def select_file(self):
        """ファイル選択ダイアログを表示"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "画像を選択",
            "",
            "画像ファイル (*.png *.jpg *.jpeg *.gif *.bmp)"
        )
        
        if file_path:
            self.file_label.setText(f"選択されたファイル: {file_path}")
            
            try:
                # 画像を読み込んでバイナリデータに変換
                with Image.open(file_path) as img:
                    # 画像をRGBモードに変換（透過画像対応）
                    if img.mode in ('RGBA', 'LA'):
                        background = Image.new('RGB', img.size, (255, 255, 255))
                        background.paste(img, mask=img.split()[-1])
                        img = background
                    elif img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    # サムネイルを作成
                    img.thumbnail((200, 200))
                    
                    # 画像をバイナリデータに変換
                    img_byte_arr = io.BytesIO()
                    img.save(img_byte_arr, format='JPEG')
                    self.image_data = img_byte_arr.getvalue()
            
            except Exception as e:
                QMessageBox.critical(self, "エラー", f"画像の読み込みに失敗しました: {str(e)}")
                self.file_label.setText("")
                self.image_data = None
    
    def upload_image(self):
        """画像をアップロード"""
        # 入力チェック
        image_name = self.name_input.text().strip()
        if not image_name:
            QMessageBox.warning(self, "エラー", "画像名を入力してください。")
            return
        
        if not self.image_data:
            QMessageBox.warning(self, "エラー", "画像ファイルを選択してください。")
            return
        
        try:
            # データベースに保存
            conn = sqlite3.connect("pyside.db")
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO images (canvas_id, name, image) VALUES (?, ?, ?)",
                (self.canvas_id, image_name, self.image_data)
            )
            conn.commit()
            conn.close()
            
            QMessageBox.information(self, "成功", "画像がアップロードされました。")
            
            # 完了シグナルを発行してウィンドウを閉じる
            self.closed.emit()
            self.close()
            
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"画像のアップロードに失敗しました: {str(e)}")
    
    def closeEvent(self, event):
        """ウィンドウが閉じられるときに呼ばれる"""
        self.closed.emit()
        super().closeEvent(event) 