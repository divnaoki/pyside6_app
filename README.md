# pyside6-app

PySide6を使用したメディア管理アプリケーションです。画像と動画の管理、キャンバス機能を提供します。

## 環境構築とEXE化手順

### 1. 仮想環境の作成とアクティベート

```powershell
# 仮想環境を作成
python -m venv venv

# 仮想環境をアクティベート（Windows）
.\venv\Scripts\activate
```

### 2. 依存関係のインストール

```powershell
# 必要なパッケージをインストール
pip install -r requirements.txt

# PyInstallerをインストール
pip install pyinstaller
```

### 3. PyInstallerによるEXE化

以下のコマンドを使用して、PyInstallerでEXEファイルを作成します。

```powershell
pyinstaller --onedir --windowed --icon=playbutton.png --hidden-import=gtts --hidden-import=pygame --hidden-import=custom --hidden-import=cv2 --hidden-import=numpy --hidden-import=sqlite3 --hidden-import=threading --hidden-import=tempfile --hidden-import=datetime --hidden-import=subprocess --add-data "playbutton.png;." --add-data "pyside.db;." --add-data "videos;videos" index.py
```

### 4. コマンドオプションの説明

- `--onefile`: 単一のEXEファイルを作成します
- `--windowed`: コンソールウィンドウを表示しません
- `--icon=playbutton.png`: アイコンファイルを指定します
- `--hidden-import=モジュール名`: 必要なモジュールを隠しインポートします
- `--add-data "ファイルパス;."`: データファイルを追加します

### 5. 生成されるファイル

- `dist/index/index.exe`: メインの実行ファイル
- `dist/playbutton.png`: アイコンファイル
- `dist/pyside.db`: データベースファイル
- `dist/videos/`: 動画ファイル格納ディレクトリ

### 6. トラブルシューティング

#### パスに日本語が含まれる場合のエラー
パスに日本語が含まれている場合、最後のタイムスタンプ設定でエラーが発生する場合がありますが、実行ファイル自体は正常に生成されます。

#### 仮想環境を使用する理由
- システムのPython環境を汚染しない
- 依存関係の競合を避ける
- 再現可能なビルド環境を提供

### 7. 実行方法

```powershell
# 仮想環境をアクティベート
.\venv\Scripts\activate

# アプリケーションを実行
python index.py

# または、生成されたEXEファイルを実行
.\dist\index\index.exe
```