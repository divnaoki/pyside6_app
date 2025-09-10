from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QScrollArea, QFrame, QFileDialog,
    QMessageBox, QGridLayout, QListView, QMenuBar, QMenu,
    QStyle, QStyledItemDelegate, QSlider, QGraphicsView, 
    QGraphicsScene, QGraphicsRectItem, QGraphicsProxyWidget,
    QGraphicsPixmapItem, QGraphicsItem
)
from PySide6.QtCore import Qt, QSize, QRect, QLocale, QUrl, QAbstractListModel, QTimer, QPointF
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QAction, QPen, QBrush
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtTextToSpeech import QTextToSpeech
import sqlite3
import os
import cv2
import numpy as np
from PIL import Image
import io
from canvas_form import ImageUploader

class VideoPlayerWindow(QWidget):
    def __init__(self, video_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("動画再生")
        self.setWindowState(Qt.WindowMaximized)
        
        # メディアプレーヤーの設定
        self.media_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.media_player.setAudioOutput(self.audio_output)
        
        # ビデオウィジェットの設定
        self.video_widget = QVideoWidget()
        self.media_player.setVideoOutput(self.video_widget)
        
        # シークバーの設定
        self.seek_slider = QSlider(Qt.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.sliderMoved.connect(self.set_position)
        
        # レイアウトの設定
        layout = QVBoxLayout()
        layout.addWidget(self.video_widget)
        layout.addWidget(self.seek_slider)
        self.setLayout(layout)
        
        # シグナルの接続
        self.media_player.positionChanged.connect(self.position_changed)
        self.media_player.durationChanged.connect(self.duration_changed)
        self.media_player.playbackStateChanged.connect(self.state_changed)
        
        # 動画の読み込みと再生
        self.media_player.setSource(QUrl.fromLocalFile(video_path))
        self.media_player.play()
    
    def set_position(self, position):
        self.media_player.setPosition(position)
    
    def position_changed(self, position):
        self.seek_slider.setValue(position)
    
    def duration_changed(self, duration):
        self.seek_slider.setRange(0, duration)
    
    def state_changed(self, state):
        if state == QMediaPlayer.StoppedState:
            self.close()
    
    def closeEvent(self, event):
        self.media_player.stop()
        super().closeEvent(event)

class ImageViewerWindow(QWidget):
    def __init__(self, image_data, image_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle("画像詳細")
        self.setFixedSize(500, 400)
        
        # テキスト読み上げエンジンの初期化
        self.speech = QTextToSpeech()
        self.speech.setLocale(QLocale(QLocale.Japanese))
        
        # メインレイアウト
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # 画像表示用のラベル
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("""
            QLabel {
                background-color: #f0f0f0;
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        
        # 画像データをQPixmapに変換して表示
        if image_data:
            pixmap = QPixmap()
            if pixmap.loadFromData(image_data):
                # 画像を適切なサイズにスケール
                scaled_pixmap = pixmap.scaled(400, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.image_label.setPixmap(scaled_pixmap)
            else:
                self.image_label.setText("画像の読み込みに失敗しました")
        else:
            self.image_label.setText("画像データがありません")
        
        layout.addWidget(self.image_label)
        
        # 画像名表示
        name_label = QLabel(f"{image_name}")
        name_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                color: #333;
                padding: 10px;
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 5px;
            }
        """)
        name_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(name_label)
        
        # 閉じるボタン
        close_button = QPushButton("閉じる")
        close_button.setFixedSize(100, 40)
        close_button.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        close_button.clicked.connect(self.close)
        
        # ボタンレイアウト
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # ウィンドウ全体のスタイル
        self.setStyleSheet("""
            QWidget {
                background-color: white;
                color: #333;
            }
        """)
        
        # 画像名を読み上げる
        self.speech.say(image_name)
        # 読み上げ完了後に3秒で自動で閉じる
        QTimer.singleShot(3000, self.close)

class CanvasDetailWidget(QWidget):
    def __init__(self, canvas_id, parent=None):
        super().__init__(parent)
        self.canvas_id = canvas_id
        self.setWindowTitle("キャンバス詳細")
        self.resize(1200, 800)
        
        # テキスト読み上げエンジンの初期化
        self.speech = QTextToSpeech()
        self.speech.setLocale(QLocale(QLocale.Japanese))
        
        # メインレイアウト
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # メニューバーの作成
        self.create_menu_bar()
        main_layout.addWidget(self.menu_bar)
        
        # コンテンツ用のウィジェットとレイアウト
        content_widget = QWidget()
        self.content_layout = QHBoxLayout(content_widget)
        self.content_layout.setContentsMargins(20, 20, 20, 20)
        self.content_layout.setSpacing(20)
        
        # サイドバー（左側メニュー）
        self.sidebar_widget = QWidget()
        sidebar = QVBoxLayout(self.sidebar_widget)
        sidebar.setSpacing(10)
        sidebar.setContentsMargins(10, 10, 10, 10)
        
        # キャンバスのタイプを取得
        self.canvas_type = self.get_canvas_type()
        
        # 画像キャンバスの場合のみ画像アップロードボタンを表示
        if self.canvas_type == 'image':
            self.upload_image_button = QPushButton("画像アップロード")
            self.upload_image_button.setFixedSize(150, 40)
            self.upload_image_button.setStyleSheet("""
                QPushButton {
                    background-color: #FF9800;
                    color: white;
                    border: none;
                    border-radius: 5px;
                    margin: 5px;
                }
                QPushButton:hover {
                    background-color: #F57C00;
                }
            """)
            self.upload_image_button.clicked.connect(self.upload_image)
            sidebar.addWidget(self.upload_image_button)
        
        # 動画キャンバスの場合のみ動画アップロードボタンを表示
        if self.canvas_type == 'video':
            self.upload_video_button = QPushButton("動画アップロード")
            self.upload_video_button.setFixedSize(150, 40)
            self.upload_video_button.setStyleSheet("""
                QPushButton {
                    background-color: #FF4500;
                    color: white;
                    border: none;
                    border-radius: 5px;
                    margin: 5px;
                }
                QPushButton:hover {
                    background-color: #D84315;
                }
            """)
            self.upload_video_button.clicked.connect(self.upload_video)
            sidebar.addWidget(self.upload_video_button)
        
        sidebar.addStretch()
        
        # ボーダーライン
        self.separator = QFrame()
        self.separator.setFrameShape(QFrame.VLine)
        self.separator.setStyleSheet("""
            QFrame {
                background-color: #3E3E3E;
                margin: 10px 0;
            }
        """)
        
        # メインコンテンツエリア
        self.main_content_layout = QVBoxLayout()
        self.main_content_layout.setContentsMargins(10, 0, 0, 0)  # 左側に余白を追加
        
        # キャンバス名
        header_layout = QHBoxLayout()
        self.canvas_name = self.get_canvas_name()
        title_label = QLabel(self.canvas_name)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: white;
            }
        """)
        header_layout.addWidget(title_label)
        self.main_content_layout.addLayout(header_layout)
        
        # 画像キャンバスの場合はグリッドビューを表示
        if self.canvas_type == 'image':
            self.grid_manager = GridImageManager(self.canvas_id)
            self.main_content_layout.addWidget(self.grid_manager)
        else:
            # 動画キャンバスの場合は従来のリストビューを表示
            scroll_area = QScrollArea()
            scroll_area.setWidgetResizable(True)
            scroll_area.setStyleSheet("""
                QScrollArea {
                    border: none;
                    background-color: #2E2E2E;
                }
            """)
            
            # アイテムリスト用のビュー
            self.list_view = QListView()
            self.list_view.setViewMode(QListView.IconMode)
            self.list_view.setSpacing(10)  # アイテム間の間隔を縮小
            self.list_view.setResizeMode(QListView.Adjust)
            self.list_view.setFlow(QListView.LeftToRight)
            self.list_view.setWrapping(True)
            self.list_view.setStyleSheet("""
                QListView {
                    background-color: #2E2E2E;
                    border: none;
                }
            """)
            # クリックイベントの接続
            self.list_view.clicked.connect(self.on_item_clicked)
            
            scroll_area.setWidget(self.list_view)
            self.main_content_layout.addWidget(scroll_area)
        
        # レイアウトを組み立て
        self.content_layout.addWidget(self.sidebar_widget, 1)
        self.content_layout.addWidget(self.separator)
        self.content_layout.addLayout(self.main_content_layout, 4)
        
        main_layout.addWidget(content_widget)
        self.setLayout(main_layout)
        
        # スタイルシートの適用
        self.setStyleSheet("""
            QWidget {
                background-color: #2E2E2E;
                color: white;
                font-size: 16px;
            }
            QMenuBar {
                background-color: #2E2E2E;
                color: white;
            }
            QMenuBar::item {
                background-color: transparent;
                padding: 4px 10px;
            }
            QMenuBar::item:selected {
                background-color: #3E3E3E;
            }
            QMenu {
                background-color: #2E2E2E;
                color: white;
                border: 1px solid #3E3E3E;
            }
            QMenu::item:selected {
                background-color: #3E3E3E;
            }
        """)
        
        # アイテム一覧の読み込み（画像キャンバスの場合はグリッドマネージャーが自動で読み込む）
        if self.canvas_type != 'image':
            self.load_items()
    
    def create_menu_bar(self):
        """メニューバーを作成"""
        self.menu_bar = QMenuBar()
        
        # 表示メニュー
        view_menu = self.menu_bar.addMenu("表示")
        
        # サイドバー表示/非表示アクション
        self.toggle_sidebar_action = QAction("サイドバーを隠す", self)
        self.toggle_sidebar_action.triggered.connect(self.toggle_sidebar)
        view_menu.addAction(self.toggle_sidebar_action)
    
    def toggle_sidebar(self):
        """サイドバーの表示/非表示を切り替え"""
        if self.sidebar_widget.isVisible():
            self.sidebar_widget.hide()
            self.separator.hide()
            self.toggle_sidebar_action.setText("サイドバーを表示")
        else:
            self.sidebar_widget.show()
            self.separator.show()
            self.toggle_sidebar_action.setText("サイドバーを隠す")
    
    def get_canvas_name(self):
        """キャンバス名を取得"""
        try:
            conn = sqlite3.connect("pyside.db")
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM canvases WHERE id = ?", (self.canvas_id,))
            name = cursor.fetchone()[0]
            conn.close()
            return name
        except sqlite3.Error as e:
            QMessageBox.critical(self, "エラー", f"データベースエラー: {str(e)}")
            return "Unknown Canvas"
    
    def get_canvas_type(self):
        """キャンバスのタイプを取得"""
        try:
            conn = sqlite3.connect("pyside.db")
            cursor = conn.cursor()
            cursor.execute("SELECT type FROM canvases WHERE id = ?", (self.canvas_id,))
            canvas_type = cursor.fetchone()[0]
            conn.close()
            return canvas_type
        except sqlite3.Error as e:
            QMessageBox.critical(self, "エラー", f"データベースエラー: {str(e)}")
            return "image" # デフォルトは画像キャンバスとして扱う
    
    def load_items(self):
        """アイテム一覧を読み込む"""
        try:
            conn = sqlite3.connect("pyside.db")
            cursor = conn.cursor()
            
            all_items = []
            
            # 画像キャンバスの場合のみ画像を取得
            if self.canvas_type == 'image':
                cursor.execute("""
                    SELECT id, name, image FROM images 
                    WHERE canvas_id = ?
                    ORDER BY id DESC
                """, (self.canvas_id,))
                images = cursor.fetchall()
                print(f"画像データ: {len(images)}件取得")
                all_items.extend([(id, name, data, 'image') for id, name, data in images])
            
            # 動画キャンバスの場合のみ動画を取得
            if self.canvas_type == 'video':
                cursor.execute("""
                    SELECT id, name, thumbnail FROM videos 
                    WHERE canvas_id = ?
                    ORDER BY id DESC
                """, (self.canvas_id,))
                videos = cursor.fetchall()
                print(f"動画データ: {len(videos)}件取得")
                all_items.extend([(id, name, data, 'video') for id, name, data in videos])
            
            conn.close()
            
            print(f"総アイテム数: {len(all_items)}")
            print(f"キャンバスタイプ: {self.canvas_type}")
            
            # アイテムモデルを更新
            self.item_model = ItemListModel(all_items)
            self.list_view.setModel(self.item_model)
            self.list_view.setItemDelegate(ItemDelegate())
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "エラー", f"データベースエラー: {str(e)}")
            print(f"データベースエラー: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"予期しないエラー: {str(e)}")
            print(f"予期しないエラー: {str(e)}")
    
    def upload_image(self):
        """画像アップロードフォームを表示"""
        self.upload_form = ImageUploader(self.canvas_id)  # 親ウィジェットを指定しない
        self.upload_form.setWindowFlags(Qt.Window)  # 独立したウィンドウとして設定
        self.upload_form.closed.connect(self.refresh_content)
        self.upload_form.show()
    
    def refresh_content(self):
        """コンテンツを更新"""
        if self.canvas_type == 'image' and hasattr(self, 'grid_manager'):
            self.grid_manager.load_images()
        else:
            self.load_items()
    
    def upload_video(self):
        """動画をアップロード"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "動画を選択",
            "",
            "動画ファイル (*.mp4 *.avi *.mov *.mkv)"
        )
        
        if file_path:
            try:
                # カテゴリ名（キャンバス名）を取得
                canvas_name = self.get_canvas_name()
                
                # 保存先ディレクトリの作成
                save_dir = os.path.join("video", canvas_name)
                os.makedirs(save_dir, exist_ok=True)
                
                # ファイル名を取得し、保存先パスを生成
                file_name = os.path.basename(file_path)
                save_path = os.path.join(save_dir, file_name)
                
                # 動画ファイルをコピー
                import shutil
                shutil.copy2(file_path, save_path)
                
                # 動画からサムネイルを作成
                cap = cv2.VideoCapture(file_path)
                cap.set(cv2.CAP_PROP_POS_MSEC, 1000)  # 1秒目のフレームを取得
                ret, frame = cap.read()
                cap.release()
                
                if ret:
                    # フレームをリサイズ
                    frame = cv2.resize(frame, (200, 200))
                    
                    # BGRからRGBに変換
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    
                    # PIL Imageに変換
                    image = Image.fromarray(frame)
                    
                    # サムネイルをバイトデータに変換
                    thumbnail_data = io.BytesIO()
                    image.save(thumbnail_data, format='PNG')
                    thumbnail_data = thumbnail_data.getvalue()
                    
                    # データベースに保存
                    conn = sqlite3.connect("pyside.db")
                    cursor = conn.cursor()
                    
                    cursor.execute("""
                        INSERT INTO videos (canvas_id, name, file_path, thumbnail)
                        VALUES (?, ?, ?, ?)
                    """, (self.canvas_id, file_name, save_path, thumbnail_data))
                    
                    conn.commit()
                    conn.close()
                    
                    # 一覧を更新
                    self.refresh_content()
                
            except Exception as e:
                QMessageBox.critical(self, "エラー", f"動画のアップロードに失敗しました: {str(e)}")
    
    def on_item_clicked(self, index):
        """アイテムがクリックされたときの処理"""
        if not index.isValid():
            return
            
        item_id, name, data, item_type = self.item_model.items[index.row()]
        
        if item_type == 'video':
            # 動画のパスを取得
            conn = sqlite3.connect("pyside.db")
            cursor = conn.cursor()
            cursor.execute("SELECT file_path FROM videos WHERE id = ?", (item_id,))
            video_path = cursor.fetchone()[0]
            conn.close()
            
            # 動画プレーヤーを表示
            self.video_player = VideoPlayerWindow(video_path)
            self.video_player.show()
        elif item_type == 'image':
            # 画像ビューアーを表示
            self.image_viewer = ImageViewerWindow(data, name)
            self.image_viewer.show()
        else:
            # 画像の場合はタイトルを読み上げる
            self.speech.say(name)

# アイテムリスト用のモデルクラス
class ItemListModel(QAbstractListModel):
    def __init__(self, items):
        super().__init__()
        self.items = items
    
    def rowCount(self, parent):
        return len(self.items)
    
    def data(self, index, role):
        if not index.isValid():
            return None
        
        if role == Qt.DisplayRole:
            return self.items[index.row()][1]  # name
        
        return None

# アイテムリスト用のデリゲートクラス
class ItemDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        if not index.isValid():
            return
        
        painter.save()
        
        try:
            # より安全な方法でモデルにアクセス
            model = index.model()
            if not model:
                return
                
            item_id, name, data, item_type = model.items[index.row()]
            
            # アイテムの枠を描画（白い枠なし、背景色のみ）
            frame_rect = option.rect.adjusted(5, 5, -5, -5)
            
            # ホバー効果（背景色の変更のみ）
            if option.state & QStyle.State_MouseOver:
                painter.fillRect(frame_rect, QColor("#3E3E3E"))
            else:
                painter.fillRect(frame_rect, QColor("#2E2E2E"))
            
            # サムネイル領域を計算（より大きく表示）
            thumb_x = frame_rect.x() + (frame_rect.width() - 220) // 2
            thumb_y = frame_rect.y() + 5
            thumb_rect = QRect(thumb_x, thumb_y, 220, 220)
            
            # サムネイルの背景を描画
            painter.fillRect(thumb_rect, QColor("#1E1E1E"))
            
            # サムネイルを描画
            if data:
                pixmap = QPixmap()
                if pixmap.loadFromData(data):
                    scaled_pixmap = pixmap.scaled(220, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    # サムネイルを中央に配置
                    x = thumb_x + (220 - scaled_pixmap.width()) // 2
                    y = thumb_y + (220 - scaled_pixmap.height()) // 2
                    painter.drawPixmap(x, y, scaled_pixmap)
                else:
                    # 画像の読み込みに失敗した場合のデフォルトアイコン
                    painter.setPen(QColor("white"))
                    painter.setFont(QFont("Arial", 48))
                    default_icon = "🎥" if item_type == "video" else "🖼️"
                    painter.drawText(thumb_rect, Qt.AlignCenter, default_icon)
            else:
                # データがない場合のデフォルトアイコン
                painter.setPen(QColor("white"))
                painter.setFont(QFont("Arial", 48))
                default_icon = "🎥" if item_type == "video" else "🖼️"
                painter.drawText(thumb_rect, Qt.AlignCenter, default_icon)
            
            # 名前を描画（サムネイルの下、より見やすく）
            painter.setPen(QColor("white"))
            painter.setFont(QFont("Arial", 12))
            text_rect = QRect(frame_rect.x(), thumb_y + 225,
                              frame_rect.width(), 25)
            painter.drawText(text_rect, Qt.AlignCenter, name)
            
        except Exception as e:
            # エラーが発生した場合のフォールバック表示
            painter.setPen(QColor("white"))
            painter.setFont(QFont("Arial", 12))
            painter.drawText(option.rect, Qt.AlignCenter, f"エラー: {str(e)}")
        finally:
            painter.restore()
    
    def sizeHint(self, option, index):
        return QSize(250, 270)  # サイズを調整してより多くのアイテムを表示

# グリッドセル用のカスタムアイテムクラス
class GridCellItem(QGraphicsRectItem):
    def __init__(self, row, col, cell_size=200):
        super().__init__(0, 0, cell_size, cell_size)
        self.row = row
        self.col = col
        self.cell_size = cell_size
        self.image_item = None
        self.register_button = None
        self.is_empty = True
        self.is_highlighted = False
        
        # セルのスタイル設定
        self.setPen(QPen(QColor("#666666"), 2))
        self.setBrush(QBrush(QColor("#2E2E2E")))
        self.setFlag(QGraphicsItem.ItemIsMovable, False)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        
        # 登録ボタンを作成
        self.create_register_button()
    
    def create_register_button(self):
        """登録ボタンを作成"""
        if self.register_button:
            self.scene().removeItem(self.register_button)
        
        button = QPushButton("登録")
        button.setFixedSize(80, 30)
        button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        
        # ボタンをシーンに追加
        self.register_button = QGraphicsProxyWidget()
        self.register_button.setWidget(button)
        self.register_button.setPos(self.cell_size // 2 - 40, self.cell_size // 2 - 15)
        
        # ボタンクリックイベントを接続
        button.clicked.connect(self.on_register_clicked)
    
    def on_register_clicked(self):
        """登録ボタンがクリックされた時の処理"""
        if hasattr(self, 'register_callback'):
            self.register_callback(self.row, self.col)
    
    def set_image(self, image_data, image_name):
        """セルに画像を設定"""
        if self.image_item:
            self.scene().removeItem(self.image_item)
        
        if image_data:
            pixmap = QPixmap()
            if pixmap.loadFromData(image_data):
                # 画像をセルサイズに合わせてスケール
                scaled_pixmap = pixmap.scaled(
                    self.cell_size - 20, self.cell_size - 20, 
                    Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                
                self.image_item = QGraphicsPixmapItem(scaled_pixmap)
                self.image_item.setPos(10, 10)  # セル内の余白
                self.scene().addItem(self.image_item)
                
                # 登録ボタンを非表示
                if self.register_button:
                    self.register_button.hide()
                
                self.is_empty = False
                self.image_name = image_name
                self.image_data = image_data
            else:
                self.clear_image()
        else:
            self.clear_image()
    
    def clear_image(self):
        """セルから画像を削除"""
        if self.image_item:
            self.scene().removeItem(self.image_item)
            self.image_item = None
        
        # 登録ボタンを再表示
        if self.register_button:
            self.register_button.show()
        
        self.is_empty = True
        self.image_name = None
        self.image_data = None
    
    def set_highlight(self, highlighted):
        """ハイライト状態を設定"""
        self.is_highlighted = highlighted
        if highlighted:
            self.setBrush(QBrush(QColor("#4CAF50")))
        else:
            self.setBrush(QBrush(QColor("#2E2E2E")))
        self.update()
    
    def mousePressEvent(self, event):
        """マウスプレスイベント"""
        if hasattr(self, 'move_mode') and self.move_mode and not self.is_empty:
            # 移動モードで画像があるセルの場合、ドラッグ開始
            self.setFlag(QGraphicsItem.ItemIsMovable, True)
            super().mousePressEvent(event)
        else:
            super().mousePressEvent(event)
    
    def mouseReleaseEvent(self, event):
        """マウスリリースイベント"""
        self.setFlag(QGraphicsItem.ItemIsMovable, False)
        super().mouseReleaseEvent(event)
        
        # ドロップ先のセルを検出
        if hasattr(self, 'drop_callback'):
            self.drop_callback(self, event.scenePos())

# グリッドベースの画像管理UI
class GridImageManager(QWidget):
    def __init__(self, canvas_id, parent=None):
        super().__init__(parent)
        self.canvas_id = canvas_id
        self.cells = []
        self.move_mode = False
        self.dragged_item = None
        
        self.setup_ui()
        self.load_images()
    
    def setup_ui(self):
        """UIをセットアップ"""
        layout = QVBoxLayout()
        
        # コントロールボタン
        control_layout = QHBoxLayout()
        
        self.move_mode_button = QPushButton("移動モード切替")
        self.move_mode_button.setFixedSize(150, 40)
        self.move_mode_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        self.move_mode_button.clicked.connect(self.toggle_move_mode)
        control_layout.addWidget(self.move_mode_button)
        
        control_layout.addStretch()
        layout.addLayout(control_layout)
        
        # グリッドビュー
        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setFixedSize(650, 650)  # 3x3のグリッド用
        self.view.setStyleSheet("""
            QGraphicsView {
                background-color: #1E1E1E;
                border: 2px solid #666666;
                border-radius: 10px;
            }
        """)
        
        layout.addWidget(self.view)
        self.setLayout(layout)
        
        # 3x3のグリッドを作成
        self.create_grid()
    
    def create_grid(self):
        """3x3のグリッドを作成"""
        cell_size = 200
        spacing = 10
        start_x = 25
        start_y = 25
        
        for row in range(3):
            self.cells.append([])
            for col in range(3):
                cell = GridCellItem(row, col, cell_size)
                cell.setPos(start_x + col * (cell_size + spacing), 
                           start_y + row * (cell_size + spacing))
                
                # コールバック関数を設定
                cell.register_callback = self.register_image
                cell.drop_callback = self.handle_drop
                
                self.scene.addItem(cell)
                self.cells[row].append(cell)
    
    def register_image(self, row, col):
        """画像を登録"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "画像を選択",
            "",
            "画像ファイル (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        
        if file_path:
            try:
                # 画像を読み込み
                with open(file_path, 'rb') as f:
                    image_data = f.read()
                
                # ファイル名を取得
                image_name = os.path.basename(file_path)
                
                # データベースに保存
                conn = sqlite3.connect("pyside.db")
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO images (canvas_id, name, image)
                    VALUES (?, ?, ?)
                """, (self.canvas_id, image_name, image_data))
                
                conn.commit()
                conn.close()
                
                # セルに画像を設定
                self.cells[row][col].set_image(image_data, image_name)
                
            except Exception as e:
                QMessageBox.critical(self, "エラー", f"画像の登録に失敗しました: {str(e)}")
    
    def toggle_move_mode(self):
        """移動モードを切り替え"""
        self.move_mode = not self.move_mode
        
        if self.move_mode:
            self.move_mode_button.setText("移動モード終了")
            self.move_mode_button.setStyleSheet("""
                QPushButton {
                    background-color: #f44336;
                    color: white;
                    border: none;
                    border-radius: 5px;
                    font-size: 14px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #d32f2f;
                }
            """)
            
            # 空きセルをハイライト
            for row in self.cells:
                for cell in row:
                    if cell.is_empty:
                        cell.set_highlight(True)
                    cell.move_mode = True
        else:
            self.move_mode_button.setText("移動モード切替")
            self.move_mode_button.setStyleSheet("""
                QPushButton {
                    background-color: #2196F3;
                    color: white;
                    border: none;
                    border-radius: 5px;
                    font-size: 14px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #1976D2;
                }
            """)
            
            # ハイライトを解除
            for row in self.cells:
                for cell in row:
                    cell.set_highlight(False)
                    cell.move_mode = False
    
    def handle_drop(self, dragged_cell, drop_pos):
        """ドロップ処理"""
        if not self.move_mode:
            return
        
        # ドロップ先のセルを検出
        drop_cell = None
        for row in self.cells:
            for cell in row:
                # セルの境界内かどうかをチェック
                cell_rect = cell.boundingRect()
                cell_scene_rect = cell.mapRectToScene(cell_rect)
                if cell_scene_rect.contains(drop_pos):
                    drop_cell = cell
                    break
            if drop_cell:
                break
        
        if drop_cell and drop_cell.is_empty and not dragged_cell.is_empty:
            # 画像を移動
            image_data = dragged_cell.image_data
            image_name = dragged_cell.image_name
            
            # 元のセルをクリア
            dragged_cell.clear_image()
            
            # 新しいセルに画像を設定
            drop_cell.set_image(image_data, image_name)
            
            # データベースを更新
            self.update_database(dragged_cell, drop_cell, image_data, image_name)
    
    def update_database(self, from_cell, to_cell, image_data, image_name):
        """データベースを更新"""
        try:
            conn = sqlite3.connect("pyside.db")
            cursor = conn.cursor()
            
            # 元の位置の画像を削除
            cursor.execute("""
                DELETE FROM images 
                WHERE canvas_id = ? AND name = ?
            """, (self.canvas_id, image_name))
            
            # 新しい位置に画像を追加
            cursor.execute("""
                INSERT INTO images (canvas_id, name, image)
                VALUES (?, ?, ?)
            """, (self.canvas_id, image_name, image_data))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"データベースの更新に失敗しました: {str(e)}")
    
    def load_images(self):
        """既存の画像を読み込み"""
        try:
            conn = sqlite3.connect("pyside.db")
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT name, image FROM images 
                WHERE canvas_id = ?
                ORDER BY id DESC
                LIMIT 9
            """, (self.canvas_id,))
            
            images = cursor.fetchall()
            conn.close()
            
            # 画像をグリッドに配置
            for i, (name, data) in enumerate(images):
                if i < 9:  # 3x3の最大9個
                    row = i // 3
                    col = i % 3
                    self.cells[row][col].set_image(data, name)
                    
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"画像の読み込みに失敗しました: {str(e)}") 