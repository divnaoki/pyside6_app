from PySide6.QtWidgets import QPushButton, QStyledItemDelegate, QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, QStyleOptionViewItem, QStyle
from PySide6.QtCore import Qt, QAbstractListModel, QSize, QModelIndex, QRect, QPoint
from PySide6.QtGui import QPixmap, QPainter, QPen, QMouseEvent, QImage
import os

class HoverButton(QPushButton):
    """マウスホバー時にカーソルをクリック可能なアイコンにするボタン"""
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)

THUMBNAIL_IMAGE_PATH = os.path.join(os.path.dirname(__file__), 'playbutton.png')

class VideoListModel(QAbstractListModel):
    def __init__(self, videos=None):
        super().__init__()
        self.videos = videos or []
    
    def rowCount(self, parent=None):
        return len(self.videos)
    
    def data(self, index, role):
        if not index.isValid():
            return None
        
        video_id, video_name, video_path, video_sub = self.videos[index.row()]
        
        if role == Qt.DisplayRole:
            return video_name
        elif role == Qt.DecorationRole:
            if video_sub:
                # サムネイルがある場合はそれを使用
                pixmap = QPixmap()
                pixmap.loadFromData(video_sub)
                return pixmap.scaled(200, 200, Qt.KeepAspectRatio)
            else:
                # サムネイルがない場合はデフォルトのプレイボタン画像を使用
                pixmap = QPixmap(THUMBNAIL_IMAGE_PATH)
                if pixmap.isNull():
                    print(f"Error loading pixmap from {THUMBNAIL_IMAGE_PATH}")
                    return None
                return pixmap.scaled(200, 200, Qt.KeepAspectRatio)

class ImageListModel(QAbstractListModel):
    def __init__(self, images=None):
        super().__init__()
        self.images = images or []
        self.sizes = {}  # サイズ情報を保存
    
    def rowCount(self, parent=None):
        return len(self.images)
    
    def data(self, index, role):
        if not index.isValid():
            return None
        
        image_id, image_name, image_data = self.images[index.row()]
        
        if role == Qt.DisplayRole:
            return image_data  # 画像データを返す
        elif role == Qt.UserRole:
            return image_name  # 画像名を返す
        elif role == Qt.SizeHintRole:
            return self.sizes.get(index.row(), QSize(200, 200))
        
        return None

    def setData(self, index, value, role):
        if role == Qt.SizeHintRole:
            self.sizes[index.row()] = value
            self.dataChanged.emit(index, index)
            return True
        return False
    
    def get_image_id(self, index):
        if not index.isValid():
            return None
        return self.images[index.row()][0]

## 画像リサイズ
class ImageDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.dragging = False
        self.start_pos = None
        self.current_item = None
        self.start_size = None

    def createEditor(self, parent, option, index):
        return None  # 編集不可

    def paint(self, painter, option, index):
        # 画像データを取得
        image_data = index.data(Qt.DisplayRole)
        if not image_data:
            return

        # QImageに変換
        image = QImage()
        image.loadFromData(image_data)
        pixmap = QPixmap.fromImage(image)

        # アイテムの領域を取得
        rect = option.rect

        # 選択状態の描画
        if option.state & QStyle.State_Selected:
            painter.fillRect(rect, option.palette.highlight())

        # 画像を中央に配置
        scaled_pixmap = pixmap.scaled(
            rect.size() * 0.8,  # 余白を持たせるため0.8倍
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        image_rect = QRect(
            rect.center().x() - scaled_pixmap.width() // 2,
            rect.center().y() - scaled_pixmap.height() // 2,
            scaled_pixmap.width(),
            scaled_pixmap.height()
        )
        
        painter.drawPixmap(image_rect, scaled_pixmap)

        # リサイズハンドルの描画
        if option.state & QStyle.State_Selected:
            pen = QPen(Qt.white, 2, Qt.SolidLine)
            painter.setPen(pen)
            painter.drawRect(image_rect)
            
            # 四隅にリサイズハンドルを描画
            handle_size = 8
            handles = [
                QRect(image_rect.topLeft().x() - handle_size//2, 
                      image_rect.topLeft().y() - handle_size//2, 
                      handle_size, handle_size),
                QRect(image_rect.topRight().x() - handle_size//2, 
                      image_rect.topRight().y() - handle_size//2, 
                      handle_size, handle_size),
                QRect(image_rect.bottomLeft().x() - handle_size//2, 
                      image_rect.bottomLeft().y() - handle_size//2, 
                      handle_size, handle_size),
                QRect(image_rect.bottomRight().x() - handle_size//2, 
                      image_rect.bottomRight().y() - handle_size//2, 
                      handle_size, handle_size)
            ]
            
            for handle in handles:
                painter.fillRect(handle, Qt.white)

    def editorEvent(self, event, model, option, index):
        if not index.isValid():
            return False

        if event.type() == QMouseEvent.MouseButtonPress:
            self.dragging = True
            self.start_pos = event.pos()
            self.current_item = index
            self.start_size = index.data(Qt.SizeHintRole)
            return True

        elif event.type() == QMouseEvent.MouseMove and self.dragging:
            if self.current_item == index and self.start_pos:
                # マウスの移動量を計算
                delta = event.pos() - self.start_pos
                
                # 新しいサイズを計算
                new_size = QSize(
                    max(100, min(400, self.start_size.width() + delta.x())),
                    max(100, min(400, self.start_size.height() + delta.y()))
                )
                
                # モデルのデータを更新
                model.setData(index, new_size, Qt.SizeHintRole)
                return True

        elif event.type() == QMouseEvent.MouseButtonRelease:
            self.dragging = False
            self.start_pos = None
            self.current_item = None
            self.start_size = None
            return True

        return super().editorEvent(event, model, option, index)

    def sizeHint(self, option, index):
        # カスタムサイズがある場合はそれを使用
        custom_size = index.data(Qt.SizeHintRole)
        if custom_size:
            return custom_size
        return QSize(200, 200)  # デフォルトサイズ

class VideoDelegate(QStyledItemDelegate):
    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex):
        if not index.isValid():
            return

        # 背景を描画
        if option.state & QStyle.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
        else:
            painter.fillRect(option.rect, option.palette.base())

        # サムネイル画像を取得
        pixmap = index.data(Qt.DecorationRole)
        if pixmap:
            # サムネイルを中央に配置
            image_rect = QRect(
                option.rect.x() + (option.rect.width() - pixmap.width()) // 2,
                option.rect.y() + (option.rect.height() - pixmap.height() - 20) // 2,
                pixmap.width(),
                pixmap.height()
            )
            painter.drawPixmap(image_rect, pixmap)

        # 動画名を描画
        video_name = index.data(Qt.DisplayRole)
        if video_name:
            text_rect = QRect(
                option.rect.x(),
                option.rect.bottom() - 20,
                option.rect.width(),
                20
            )
            painter.setPen(Qt.white)
            painter.drawText(text_rect, Qt.AlignCenter, video_name)