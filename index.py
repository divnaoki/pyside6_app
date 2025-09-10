import sqlite3
import subprocess
import sys
import os
import pygame
import time
import datetime
import threading
from gtts import gTTS
import tempfile
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QListView, QLabel, QMenuBar, QMenu, QMessageBox, QHBoxLayout, QComboBox, QPushButton, QFileDialog, QSlider, QFrame, QSizePolicy, QScrollArea, QGridLayout
from PySide6.QtGui import QAction, QPixmap, QIcon
from PySide6.QtCore import Qt, QSize, QByteArray, QAbstractListModel, QModelIndex, QMetaObject, Slot, Signal
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtCore import QUrl
from custom import HoverButton, ImageListModel, VideoListModel, ImageDelegate, VideoDelegate
from add_video import VideoUploader
from add_image import ImageUploader
from edit import EditWindow
import createdb
from canvas_form import CanvasFormWidget
from canvas_detail import CanvasDetailWidget


# DB_NAME = "pyside.db"
# エラーログ設定
def setup_logging():
    log_dir = os.path.join(os.path.dirname(sys.argv[0]), "log")
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    log_file = os.path.join(log_dir, datetime.datetime.now().strftime("%Y_%m_%d_error.log"))
    sys.stdout = open(log_file, "a", encoding="utf-8")
    sys.stderr = sys.stdout

setup_logging()

# 初期データベース作成
createdb.init_db()

# アプリ配下のvideosディレクトリ設定
def get_videos_dir():
    base_dir = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else sys.argv[0])
    videos_dir = os.path.join(base_dir, "videos")
    if not os.path.exists(videos_dir):
        os.makedirs(videos_dir)
    return videos_dir

# 画像情報取得
def get_images():
    conn = sqlite3.connect("pyside.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, image FROM images")
    images = cursor.fetchall()
    conn.close()
    return images

# 動画情報取得
def get_videos():
    conn = sqlite3.connect("pyside.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, path, sub FROM videos")
    videos = cursor.fetchall()
    conn.close()
    return videos

# 画像削除
def delete_image(image_id):
    conn = sqlite3.connect("pyside.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM images WHERE id = ?", (image_id,))
    conn.commit()
    conn.close()

# 動画削除
def delete_videos(video_id):
    conn = sqlite3.connect("pyside.db")
    cursor = conn.cursor()
    cursor.execute("SELECT path FROM videos WHERE id = ?", (video_id,))
    video_path = cursor.fetchone()
    
    if video_path:
        video_path = os.path.abspath(video_path[0])
        print(f"[INFO] 削除対象の動画ファイル: {video_path}")
        
        if os.path.exists(video_path):
            try:
                os.remove(video_path)
                print(f"[INFO] {video_path} を削除しました。")
            except Exception as e:
                print(f"[ERROR] {video_path} の削除に失敗しました。")
        else:
            print(f"[WARNING] ファイルが見つかりません: {video_path}")
        cursor.execute("DELETE FROM videos WHERE id = ?", (video_id,))
        conn.commit()
    conn.close()

class VideoPlayer(QWidget):
    def __init__(self, video_path, parent=None):
        super().__init__(None)
        self.setWindowTitle("動画再生")
        
        # ウィンドウを最大化
        self.showMaximized()
        
        # レイアウトの設定
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # メディアプレイヤーの設定
        self.media_player = QMediaPlayer()
        self.video_widget = QVideoWidget()
        
        # オーディオ出力の設定
        self.audio_output = QAudioOutput()
        self.media_player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(1.0)  # 音量を最大に設定
        
        # エラーハンドリングの追加
        self.media_player.errorOccurred.connect(self.handle_error)
        
        # エラー表示用ラベル
        self.error_label = QLabel()
        self.error_label.setStyleSheet("color: red; background-color: rgba(0, 0, 0, 0.7); padding: 10px;")
        self.error_label.setAlignment(Qt.AlignCenter)
        self.error_label.hide()
        
        # ビデオウィジェットをウィンドウサイズに合わせる
        self.video_widget.setAspectRatioMode(Qt.KeepAspectRatio)
        self.video_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        self.media_player.setVideoOutput(self.video_widget)
        
        # コントロールバーの作成
        control_container = QFrame()
        control_container.setStyleSheet("""
            QFrame {
                background-color: rgba(0, 0, 0, 0.7);
                border-radius: 5px;
            }
        """)
        
        control_layout = QVBoxLayout(control_container)
        control_layout.setContentsMargins(10, 5, 10, 5)
        
        # 再生/一時停止ボタン
        self.play_pause_button = QPushButton()
        self.play_pause_button.setFixedSize(50, 50)
        self.play_pause_button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 25px;
                color: white;
                font-size: 24px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.1);
            }
        """)
        
        # 再生/一時停止のテキストシンボルを設定
        self.play_symbol = "▶"  # 再生シンボル
        self.pause_symbol = "⏸"  # 一時停止シンボル
        
        self.play_pause_button.setText(self.pause_symbol)
        self.play_pause_button.clicked.connect(self.toggle_play_pause)
        
        # コントロール要素を配置
        control_layout.addWidget(self.play_pause_button)
        
        layout.addWidget(self.video_widget)
        layout.addWidget(self.error_label)
        layout.addWidget(control_container)
        
        self.setLayout(layout)
        
        # 動画の読み込みと再生
        try:
            if not os.path.exists(video_path):
                raise FileNotFoundError(f"ビデオファイルが見つかりません: {video_path}")
            
            video_url = QUrl.fromLocalFile(os.path.abspath(video_path))
            if not video_url.isValid():
                raise ValueError("無効なビデオパスです")
            
            print(f"[INFO] 動画を読み込み中: {video_path}")
            self.media_player.setSource(video_url)
            self.media_player.play()
            
        except Exception as e:
            self.show_error(f"動画の読み込みに失敗しました: {str(e)}")
            print(f"[ERROR] 動画の読み込みエラー: {str(e)}")
        
        # メディアプレイヤーのシグナルを接続
        self.media_player.mediaStatusChanged.connect(self.handle_media_status_changed)
        
        self.parent_widget = parent
        self.setFocusPolicy(Qt.StrongFocus)
    
    def handle_error(self, error):
        """メディアプレイヤーのエラーを処理"""
        error_messages = {
            QMediaPlayer.Error.NoError: "エラーはありません",
            QMediaPlayer.Error.ResourceError: "メディアリソースを開けません",
            QMediaPlayer.Error.FormatError: "フォーマットがサポートされていません",
            QMediaPlayer.Error.NetworkError: "ネットワークエラーが発生しました",
            QMediaPlayer.Error.AccessDeniedError: "アクセスが拒否されました"
        }
        error_text = error_messages.get(error, "不明なエラーが発生しました")
        self.show_error(f"再生エラー: {error_text}")
        print(f"[ERROR] メディアプレイヤーエラー: {error_text}")
    
    def show_error(self, message):
        """エラーメッセージを表示"""
        self.error_label.setText(message)
        self.error_label.show()
    
    def toggle_play_pause(self):
        if self.media_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.media_player.pause()
            self.play_pause_button.setText(self.play_symbol)
        else:
            self.media_player.play()
            self.play_pause_button.setText(self.pause_symbol)
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space:
            self.toggle_play_pause()
        else:
            super().keyPressEvent(event)
    
    def handle_media_status_changed(self, status):
        """メディアステータスの変更を処理"""
        if status == QMediaPlayer.MediaStatus.LoadedMedia:
            print("[INFO] メディアの読み込みが完了しました")
        elif status == QMediaPlayer.MediaStatus.InvalidMedia:
            self.show_error("無効なメディアファイルです")
        elif status == QMediaPlayer.MediaStatus.EndOfMedia:
            print("[INFO] 動画の再生が終了しました")
            self.cleanup_and_close()
    
    def cleanup_and_close(self):
        """リソースをクリーンアップしてウィンドウを閉じる"""
        # メディアプレーヤーを停止
        self.media_player.stop()
        # オーディオ出力をミュート
        self.audio_output.setMuted(True)
        # メディアプレーヤーのリソースを解放
        self.media_player.setSource(QUrl())  # 空のQUrlを設定
        # ビデオプレーヤーウィンドウを閉じる
        self.hide()
        # メインウィンドウを表示して動画一覧を更新
        if self.parent_widget:
            self.parent_widget.show()
            self.parent_widget.show_video_list()
        # ビデオプレーヤーを破棄
        self.deleteLater()
    
    def closeEvent(self, event):
        """ウィンドウが閉じられる際の処理"""
        self.cleanup_and_close()
        event.accept()

class ImagePopupWindow(QWidget):
    def __init__(self, image_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle("画像表示")
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint)
        self.setFixedSize(1200, 1000)  # ウィンドウサイズを固定
        
        # レイアウトの設定
        layout = QVBoxLayout()
        
        # 画像表示用ラベル
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        
        # 画像データをQPixmapに変換
        pixmap = QPixmap()
        pixmap.loadFromData(image_data)
        
        # 画像を1200x1000にリサイズ
        scaled_pixmap = pixmap.scaled(
            1200, 1000,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        self.image_label.setPixmap(scaled_pixmap)
        
        layout.addWidget(self.image_label)
        self.setLayout(layout)
        
        # ウィンドウを中央に配置
        self.center_window()
    
    def center_window(self):
        """ウィンドウを画面中央に配置"""
        screen = QApplication.primaryScreen().geometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)
    
    def resizeEvent(self, event):
        """ウィンドウサイズ変更時に画像をリサイズ"""
        super().resizeEvent(event)
        if hasattr(self, 'image_label') and self.image_label.pixmap():
            scaled_pixmap = self.image_label.pixmap().scaled(
                self.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.image_label.setPixmap(scaled_pixmap)

class ListViewer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("メディア一覧")
        self.resize(1000, 1000)
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        except pygame.error as e:
            print(f"[ERROR] pygame.mixer.init() に失敗しました: {e}")
            pygame.mixer = None  # pygame.mixer を無効化
        
        # メニューバーの作成
        self.create_menu_bar()
        
        # メインレイアウト
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)  # マージンを0に設定
        
        # メニューバーをメインレイアウトに追加
        main_layout.addWidget(self.menu_bar)
        
        # コンテンツ用のウィジェットとレイアウト
        content_widget = QWidget()
        self.content_layout = QHBoxLayout(content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        
        # サイドバー（左側メニュー）
        self.sidebar_widget = QWidget()
        sidebar = QVBoxLayout(self.sidebar_widget)
        sidebar.setSpacing(10)
        sidebar.setContentsMargins(10, 10, 10, 10)
        
        self.image_button = HoverButton("画像一覧")
        self.image_button.clicked.connect(self.show_image_list)
        self.image_button.setStyleSheet("background-color: #4CAF50; color: white; padding: 10px; border-radius: 5px;")
        
        self.video_button = HoverButton("動画一覧")
        self.video_button.clicked.connect(self.show_video_list)
        self.video_button.setStyleSheet("background-color: #1E90FF; color: white; padding: 10px; border-radius: 5px;")
        
        self.upload_image_button = HoverButton("画像アップロード")
        self.upload_image_button.clicked.connect(self.open_add_image)
        self.upload_image_button.setStyleSheet("background-color: #FF9800; color: white; padding: 10px; border-radius: 5px;")
        
        self.upload_video_button = HoverButton("動画アップロード")
        self.upload_video_button.clicked.connect(self.open_add_video)
        self.upload_video_button.setStyleSheet("background-color: #FF4500; color: white; padding: 10px; border-radius: 5px;")
        
        sidebar.addWidget(self.image_button)
        sidebar.addWidget(self.video_button)
        sidebar.addWidget(self.upload_image_button)
        sidebar.addWidget(self.upload_video_button)
        sidebar.addStretch()
        
        # メディアリストエリア（右側）
        self.media_layout = QVBoxLayout()
        self.list_view = QListView()
        self.media_layout.addWidget(self.list_view)
        
        # ボーダーライン追加
        self.separator = QFrame()
        self.separator.setFrameShape(QFrame.VLine)
        self.separator.setStyleSheet("background-color: #2E2E2E; width: 2px;")
        
        # サイドバーとメディアリストを横並びに配置
        self.content_layout.addWidget(self.sidebar_widget, 1)
        self.content_layout.addWidget(self.separator)
        self.content_layout.addLayout(self.media_layout, 4)
        
        # コンテンツウィジェットをメインレイアウトに追加
        main_layout.addWidget(content_widget)
        
        # ダークテーマ適用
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
            QListView {
                background-color: #2E2E2E;
                color: white;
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
            QFrame {
                background-color: #2E2E2E;
                border: 1px solid #3E3E3E;
            }
            QScrollArea {
                background-color: #2E2E2E;
                border: none;
            }
            QMessageBox {
                background-color: #2E2E2E;
                color: white;
            }
            QMessageBox QLabel {
                color: white;
            }
            QMessageBox QPushButton {
                background-color: #2E2E2E;
                color: white;
                border: 1px solid #3E3E3E;
                padding: 5px 10px;
                border-radius: 3px;
            }
            QMessageBox QPushButton:hover {
                background-color: #3E3E3E;
            }
        """)
        
        self.current_mode = "image"
        
        # 初期表示（画像一覧）
        self.show_image_list()
    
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
    
    def show_context_menu(self, position):
        """ 右クリックメニューを表示 """
        index = self.list_view.indexAt(position)
        if not index.isValid():
            return
        
        menu = QMenu(self)
        edit_action = menu.addAction("編集")
        delete_action = menu.addAction("削除")
        
        action = menu.exec(self.list_view.viewport().mapToGlobal(position))
        
        if action == delete_action:
            self.delete_item(index)
        elif action == edit_action:
            self.edit_item(index)
    
    def show_image_list(self):
        """ 画像一覧を表示 """
        self.current_mode = "image"
        image_data = get_images()
        self.image_model = ImageListModel(image_data)
        self.list_view.setModel(self.image_model)
        self.list_view.setItemDelegate(None)  # デリゲートをクリア
        self.list_view.setItemDelegate(ImageDelegate(self.list_view))
        self.list_view.setViewMode(QListView.IconMode)
        self.list_view.setSpacing(100)
        self.list_view.setResizeMode(QListView.Adjust)
        self.list_view.setFlow(QListView.LeftToRight)
        self.list_view.setWrapping(True)
        try:
            self.list_view.clicked.disconnect()
        except TypeError:
            pass # 解除済みの場合はスルーする

        self.list_view.clicked.connect(self.speak_name)
    
    def show_video_list(self):
        self.current_mode = "video"
        video_data = get_videos()
        self.video_model = VideoListModel(video_data)
        self.list_view.setModel(self.video_model)
        self.list_view.setItemDelegate(None)  # デリゲートをクリア
        self.list_view.setItemDelegate(VideoDelegate(self.list_view))
        self.list_view.setViewMode(QListView.IconMode)
        self.list_view.setSpacing(10)
        self.list_view.setResizeMode(QListView.Adjust)
        self.list_view.setFlow(QListView.LeftToRight)
        self.list_view.setWrapping(True)
        self.list_view.setStyleSheet("background-color: #2E2E2E;")  # グレーの枠を設定
        # self.video_list = QListView()
        try:
            self.list_view.clicked.disconnect()
        except TypeError:
            pass # 解除済みの場合はスルーする
        self.list_view.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_view.customContextMenuRequested.connect(self.show_context_menu)
        self.list_view.clicked.connect(self.play_video)
        self.list_view.setItemDelegate(VideoDelegate(self.list_view))  # 動画の名前を表示するためのデリゲートを設定
        # self.media_layout.addWidget(self.video_list)
    
    def delete_item(self, index):
        reply = QMessageBox.question(
            self, "削除確認", "削除しますか？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.current_mode == "image":
                image_id = self.image_model.images[index.row()][0]
                delete_image(image_id)
                self.show_image_list()
            elif self.current_mode == "video":
                video_id = self.video_model.videos[index.row()][0]
                delete_videos(video_id)
                self.show_video_list()

    def edit_item(self, index):
        image_id, image_name, image_data = self.image_model.images[index.row()]
        self.edit_window = EditWindow(image_id, image_name, image_data)
        self.edit_window.show()
        self.edit_window.closed.connect(self.show_image_list)

    def play_video(self, index: QModelIndex):
        """ アプリケーション内で動画を再生 """
        if not index.isValid():
            return
        video_id, video_name, video_path, video_sub = self.video_model.videos[index.row()]
        
        # 動画プレイヤーウィンドウを作成して表示
        self.video_player = VideoPlayer(video_path, self)
        self.video_player.show()

    def speak_name(self, index: QModelIndex):
        """ 画像名を読み上げる（非同期実行） """
        if not index.isValid():
            return

        image_data = self.image_model.images[index.row()]
        image_name = image_data[1]
        image_content = image_data[2]
        
        # ポップアップウィンドウを表示
        self.popup_window = ImagePopupWindow(image_content, self)
        self.popup_window.show()
        
        # ポップアップウィンドウが表示された後に読み上げを開始
        QApplication.processEvents()  # イベントループを処理してポップアップを確実に表示
        time.sleep(0.5)  # ポップアップ表示を待つ
        
        # 読み上げ処理を非同期で実行
        threading.Thread(target=self._speak_name, args=(image_name,), daemon=True).start()
    
    def _speak_name(self, image_name: str):
        """ 画像の名前を読み上げる """
        tts = gTTS(text=image_name, lang='ja')
        
        temp_dir = tempfile.gettempdir()
        temp_file_path = os.path.join(temp_dir, "speech.wav")
        
        tts.save(temp_file_path)
        
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        except pygame.error as e:
            print(f"[ERROR] pygame.mixer.init() に失敗しました: {e}")
            return
        
        try:
            sound = pygame.mixer.Sound(temp_file_path)
            sound.play()
            pygame.time.delay(int(sound.get_length() * 1000))
        except pygame.error as e:
            print(f"[ERROR] pygame.mixer.Sound()に失敗しました。{e}")
        
        # 2秒待機
        time.sleep(2)
        
        # リソースのクリーンアップ
        pygame.mixer.quit()
        os.remove(temp_file_path)
        
        # ポップアップウィンドウを閉じる（メインスレッドで実行）
        if hasattr(self, 'popup_window'):
            QMetaObject.invokeMethod(self, 'close_popup', Qt.QueuedConnection)
    
    @Slot()
    def close_popup(self):
        """ポップアップウィンドウを閉じる（メインスレッドで実行）"""
        if hasattr(self, 'popup_window'):
            self.popup_window.close()
            self.popup_window.deleteLater()
            delattr(self, 'popup_window')

    def open_add_image(self):
        self.add_window = ImageUploader()
        self.add_window.closed.connect(self.show_image_list)
        self.add_window.show()

    def open_add_video(self):
        videos_dir = get_videos_dir()
        self.add_window = VideoUploader(videos_dir)
        self.add_window.closed.connect(self.show_video_list)
        self.add_window.show()

class CanvasListWidget(QWidget):
    canvas_created = Signal()
    
    def __init__(self):
        super().__init__()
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
        title_label.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: white;
            }
        """)
        header_layout.addWidget(title_label)
        
        # ボタングループ
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        
        # 新規作成ボタン
        new_button = QPushButton("新規作成")
        new_button.setFixedSize(150, 40)
        new_button.setStyleSheet("""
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
        new_button.clicked.connect(self.show_canvas_form)
        
        button_layout.addWidget(new_button)
        header_layout.addLayout(button_layout)
        
        main_layout.addLayout(header_layout)
        
        # スクロールエリア
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #f5f5f5;
            }
        """)
        
        # キャンバスグリッド用のコンテナ
        self.canvases_container = QWidget()
        self.canvases_layout = QGridLayout(self.canvases_container)
        self.canvases_layout.setSpacing(20)
        self.canvases_layout.setContentsMargins(10, 10, 10, 10)
        
        self.scroll_area.setWidget(self.canvases_container)
        main_layout.addWidget(self.scroll_area)
        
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
            QListView {
                background-color: #2E2E2E;
                color: white;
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
            QFrame {
                background-color: #2E2E2E;
                border: 1px solid #3E3E3E;
            }
            QScrollArea {
                background-color: #2E2E2E;
                border: none;
            }
            QMessageBox {
                background-color: #2E2E2E;
                color: white;
            }
            QMessageBox QLabel {
                color: white;
            }
            QMessageBox QPushButton {
                background-color: #2E2E2E;
                color: white;
                border: 1px solid #3E3E3E;
                padding: 5px 10px;
                border-radius: 3px;
            }
            QMessageBox QPushButton:hover {
                background-color: #3E3E3E;
            }
        """)
        
        # キャンバス一覧の読み込み
        self.load_canvases()
    
    def show_canvas_form(self):
        """キャンバス登録フォームを表示"""
        canvas_form = CanvasFormWidget(self)  # parentを設定
        canvas_form.setWindowModality(Qt.ApplicationModal)  # モーダルダイアログとして設定
        canvas_form.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint)  # 最前面に表示
        canvas_form.canvas_created.connect(self.load_canvases)
        canvas_form.show()
    
    def load_canvases(self):
        """キャンバス一覧を読み込む"""
        try:
            conn = sqlite3.connect("pyside.db")
            cursor = conn.cursor()
            
            # キャンバスを取得
            cursor.execute("""
                SELECT id, name FROM canvases 
                ORDER BY id DESC
            """)
            canvases = cursor.fetchall()
            
            conn.close()
            
            # 既存のキャンバスをクリア
            while self.canvases_layout.count():
                item = self.canvases_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            if not canvases:
                # キャンバスが存在しない場合のメッセージ
                message_label = QLabel("キャンバスが存在しません。\n新規作成ボタンから登録してください。")
                message_label.setStyleSheet("""
                    QLabel {
                        color: #666;
                        font-size: 16px;
                        text-align: center;
                    }
                """)
                message_label.setAlignment(Qt.AlignCenter)
                self.canvases_layout.addWidget(message_label, 0, 0)
                return
            
            # グリッドレイアウトの設定
            self.canvases_layout.setSpacing(20)
            self.canvases_layout.setContentsMargins(20, 20, 20, 20)
            self.canvases_layout.setAlignment(Qt.AlignLeft | Qt.AlignTop)  # 左上揃えに設定
            
            # キャンバスを表示
            row = 0
            col = 0
            max_cols = 4  # 1行あたりの最大キャンバス数
            
            for canvas_id, name in canvases:
                canvas_widget = self.create_canvas_widget(canvas_id, name)
                self.canvases_layout.addWidget(canvas_widget, row, col)
                col = (col + 1) % max_cols
                if col == 0:
                    row += 1
            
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
                border-radius: 10px;
                padding: 20px;
            }
            QFrame:hover {
                border: 1px solid #4CAF50;
                background-color: #f9f9f9;
            }
        """)
        
        layout = QVBoxLayout(canvas_frame)
        layout.setSpacing(10)
        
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
        
        # クリックイベントを設定
        name_label.mousePressEvent = lambda event: self.show_canvas_detail(canvas_id)
        
        layout.addWidget(name_label)
        
        return canvas_frame
    
    def show_canvas_detail(self, canvas_id):
        """キャンバス詳細ページを表示"""
        self.canvas_detail = CanvasDetailWidget(canvas_id)
        self.canvas_detail.setWindowFlags(Qt.Window)
        self.canvas_detail.show()

if __name__ == "__main__":
    app = QApplication([])
    window = CanvasListWidget()
    window.show()
    app.exec()
