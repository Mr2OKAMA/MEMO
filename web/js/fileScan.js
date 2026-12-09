// フォルダ内ファイルの棚卸し（folder_to_csv.py 相当の処理をブラウザ内で行う）
//
// <input type="file" webkitdirectory multiple> で選択された FileList を
// folder_to_csv.py が出力するCSVと同じ列構成のレコード配列に変換する。
// ファイルの中身は一切読み込まず、ブラウザが持つメタデータ（名前・サイズ・更新日時・パス）のみを扱う。

/**
 * @param {FileList|File[]} fileList input[webkitdirectory] で取得した FileList
 * @returns {Array<object>} rows（キーはCSV版と同じ日本語列名）
 */
function scanFiles(fileList) {
  const rows = [];
  let fileNo = 1;

  for (const file of fileList) {
    // webkitRelativePath 例: "選択フォルダ名/サブフォルダ/ファイル名.ext"
    const relPath = file.webkitRelativePath || file.name;
    const parts = relPath.split("/");
    const fullName = parts[parts.length - 1];
    const parentPath = parts.slice(0, -1).join("\\") || "."; // Windows版CSVに合わせて円記号区切り

    const dotIndex = fullName.lastIndexOf(".");
    const name = dotIndex > 0 ? fullName.slice(0, dotIndex) : fullName;
    const ext = dotIndex > 0 ? fullName.slice(dotIndex + 1) : "";

    const lastModified = new Date(file.lastModified);

    rows.push({
      ファイルNO: fileNo++,
      ファイル名: name,
      拡張子: ext,
      親フォルダパス: parentPath,
      最終更新日時: formatDateTime(lastModified),
      "ファイルサイズ(KB)": Math.round((file.size / 1024) * 100) / 100,
    });
  }

  return rows;
}

function formatDateTime(date) {
  const pad = (n) => String(n).padStart(2, "0");
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ` +
    `${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
  );
}

/**
 * rows を Python版と同じ列順のCSV文字列に変換する（Excelでの文字化け防止のためBOM付きで利用側が保存する）
 */
function rowsToCsv(rows) {
  const header = [
    "ファイルNO",
    "ファイル名",
    "拡張子",
    "親フォルダパス",
    "最終更新日時",
    "ファイルサイズ(KB)",
  ];
  const escape = (v) => {
    const s = String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const lines = [header.join(",")];
  for (const r of rows) {
    lines.push(header.map((h) => escape(r[h])).join(","));
  }
  return lines.join("\r\n");
}

window.FolderOrganizer = window.FolderOrganizer || {};
window.FolderOrganizer.scanFiles = scanFiles;
window.FolderOrganizer.rowsToCsv = rowsToCsv;
