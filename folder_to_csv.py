# -*- coding: utf-8 -*-
"""
フォルダ内（サブフォルダ含む）の全ファイル情報をCSVに出力するプログラム。

記録項目:
    ファイルNO, ファイル名, 拡張子, 親フォルダパス, 最終更新日, ファイルサイズ(KB)

使い方:
    python folder_to_csv.py
    -> フォルダ選択ダイアログが開くので対象フォルダを選択する。
    -> 続けて保存先のCSVファイル名を指定するダイアログが開く。
"""

import csv
import os
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox


def collect_file_info(target_dir):
    """target_dir配下（サブフォルダ含む）の全ファイル情報をリストで返す"""
    records = []
    file_no = 1

    for root, _dirs, files in os.walk(target_dir):
        for name in files:
            file_path = os.path.join(root, name)
            try:
                stat = os.stat(file_path)
            except OSError:
                # アクセス不可のファイルはスキップ
                continue

            file_name, ext = os.path.splitext(name)
            ext = ext.lstrip(".")  # 拡張子の先頭の「.」を除去
            last_modified = datetime.fromtimestamp(stat.st_mtime).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            size_kb = round(stat.st_size / 1024, 2)

            records.append(
                {
                    "ファイルNO": file_no,
                    "ファイル名": file_name,
                    "拡張子": ext,
                    "親フォルダパス": root,
                    "最終更新日": last_modified,
                    "ファイルサイズ（KB）": size_kb,
                }
            )
            file_no += 1

    return records


def write_csv(records, csv_path):
    fieldnames = [
        "ファイルNO",
        "ファイル名",
        "拡張子",
        "親フォルダパス",
        "最終更新日",
        "ファイルサイズ（KB）",
    ]
    # Excelでの文字化けを避けるため utf-8-sig を使用
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def main():
    root_win = tk.Tk()
    root_win.withdraw()  # メインウィンドウは表示しない

    target_dir = filedialog.askdirectory(title="CSV化するフォルダを選択してください")
    if not target_dir:
        messagebox.showinfo("中止", "フォルダが選択されなかったため処理を中止します。")
        return

    default_name = os.path.basename(os.path.normpath(target_dir)) + "_一覧.csv"
    csv_path = filedialog.asksaveasfilename(
        title="CSVの保存先を指定してください",
        defaultextension=".csv",
        initialfile=default_name,
        filetypes=[("CSV files", "*.csv")],
    )
    if not csv_path:
        messagebox.showinfo("中止", "保存先が指定されなかったため処理を中止します。")
        return

    records = collect_file_info(target_dir)
    write_csv(records, csv_path)

    messagebox.showinfo(
        "完了", f"{len(records)} 件のファイル情報を出力しました。\n保存先: {csv_path}"
    )


if __name__ == "__main__":
    main()
