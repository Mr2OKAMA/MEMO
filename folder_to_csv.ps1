<#
.SYNOPSIS
    フォルダ内（サブフォルダ含む）の全ファイル情報をCSVに出力するスクリプト。

.DESCRIPTION
    フォルダ選択ダイアログで対象フォルダを選び、配下の全ファイル
    （ファイルNO, ファイル名, 拡張子, 親フォルダパス, 最終更新日, ファイルサイズ(KB)）
    をCSVとして保存します。
    Windows標準搭載のPowerShellのみで動作し、追加インストールは不要です。

.USAGE
    PowerShellを開いて以下を実行:
        powershell -ExecutionPolicy Bypass -File .\folder_to_csv.ps1
#>

Add-Type -AssemblyName System.Windows.Forms

# --- フォルダ選択ダイアログ ---
$folderDialog = New-Object System.Windows.Forms.FolderBrowserDialog
$folderDialog.Description = "CSV化するフォルダを選択してください"
if ($folderDialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) {
    [System.Windows.Forms.MessageBox]::Show("フォルダが選択されなかったため処理を中止します。", "中止") | Out-Null
    exit
}
$targetDir = $folderDialog.SelectedPath

# --- 保存先ファイル選択ダイアログ ---
$saveDialog = New-Object System.Windows.Forms.SaveFileDialog
$saveDialog.Title = "CSVの保存先を指定してください"
$saveDialog.Filter = "CSV files (*.csv)|*.csv"
$saveDialog.FileName = (Split-Path $targetDir -Leaf) + "_一覧.csv"
if ($saveDialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) {
    [System.Windows.Forms.MessageBox]::Show("保存先が指定されなかったため処理を中止します。", "中止") | Out-Null
    exit
}
$csvPath = $saveDialog.FileName

# --- ファイル情報収集 ---
$records = @()
$fileNo = 1

Get-ChildItem -LiteralPath $targetDir -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object {
    $records += [PSCustomObject]@{
        "ファイルNO"            = $fileNo
        "ファイル名"            = $_.BaseName
        "拡張子"                = $_.Extension.TrimStart(".")
        "親フォルダパス"        = $_.DirectoryName
        "最終更新日"            = $_.LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
        "ファイルサイズ（KB）"  = [Math]::Round($_.Length / 1KB, 2)
    }
    $fileNo++
}

# --- CSV出力（Excelでの文字化け防止のためUTF-8 BOM付き） ---
$records | Export-Csv -LiteralPath $csvPath -NoTypeInformation -Encoding UTF8

[System.Windows.Forms.MessageBox]::Show(
    "$($records.Count) 件のファイル情報を出力しました。`n保存先: $csvPath",
    "完了"
) | Out-Null
