# パスワードのルールに従った新しいパスワードを生成
$password = "ComplexP@ssw0rd123!"

try {
    # 一般ユーザを作成
    New-LocalUser -Name "test_user" -Password (ConvertTo-SecureString $password -AsPlainText -Force) -FullName "Test User" -Description "General user for testing" -UserMayNotChangePassword -PasswordNeverExpires
    Write-Output "一般ユーザ 'test_user' の作成に成功しました。"
} catch {
    Write-Error "一般ユーザ 'test_user' の作成に失敗しました: $_"
}

try {
    # ユーザをUsersグループに追加
    Add-LocalGroupMember -Group "Users" -Member "test_user"
    Write-Output "ユーザ 'test_user' を 'Users' グループに追加しました。"
} catch {
    Write-Error "ユーザ 'test_user' を 'Users' グループに追加するのに失敗しました: $_"
}

try {
    # リモートデスクトップユーザーグループに追加
    Add-LocalGroupMember -Group "Remote Desktop Users" -Member "test_user"
    Write-Output "ユーザ 'test_user' を 'Remote Desktop Users' グループに追加しました。"
} catch {
    Write-Error "ユーザ 'test_user' を 'Remote Desktop Users' グループに追加するのに失敗しました: $_"
}

try {
    # 日本語ロケールの設定
    Set-WinSystemLocale ja-JP
    Set-WinUserLanguageList ja-JP -Force
    Set-WinUILanguageOverride ja-JP
    Write-Output "日本語ロケールの設定に成功しました。"
} catch {
    Write-Error "日本語ロケールの設定に失敗しました: $_"
}

try {
    # タイムゾーンの設定
    Set-TimeZone -Id "Tokyo Standard Time"
    Write-Output "タイムゾーンの設定に成功しました。"
} catch {
    Write-Error "タイムゾーンの設定に失敗しました: $_"
}

# 管理者権限で実行する必要がある設定
if (-not ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator"))
{
    Write-Warning "このスクリプトを実行するには管理者権限が必要です。"
    exit
}

try {
    # Windows Updateの自動更新を無効化
    New-ItemProperty -Path "HKLM:\Software\Policies\Microsoft\Windows\WindowsUpdate\AU" -Name "NoAutoUpdate" -Value 1 -PropertyType DWORD -Force
    Write-Output "Windows Updateの自動更新を無効化しました。"
} catch {
    Write-Error "Windows Updateの自動更新を無効化するのに失敗しました: $_"
}

try {
    # リモートデスクトップの有効化
    Set-ItemProperty -Path "HKLM:\System\CurrentControlSet\Control\Terminal Server" -Name "fDenyTSConnections" -Value 0
    Write-Output "リモートデスクトップを有効化しました。"
} catch {
    Write-Error "リモートデスクトップを有効化するのに失敗しました: $_"
}

try {
    # ファイアウォールの設定変更（リモートデスクトップ用）
    Enable-NetFirewallRule -DisplayGroup "Remote Desktop"
    Write-Output "ファイアウォールの設定変更（リモートデスクトップ用）に成功しました。"
} catch {
    Write-Error "ファイアウォールの設定変更（リモートデスクトップ用）に失敗しました: $_"
}

Write-Output "スクリプトの実行が完了しました。"
