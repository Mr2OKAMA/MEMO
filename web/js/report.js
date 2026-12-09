// 容量・内訳の集計レポート作成（report.py 相当の処理をブラウザ内で行う）

const GB = 1048576; // KB単位のデータをGB表示するための係数（1GB = 1024*1024 KB）

function kb(row) {
  return Number(String(row["ファイルサイズ(KB)"]).replace(/,/g, ""));
}

const DEFAULT_CATEGORY_MAP = {
  "写真・動画": ["jpg", "jpeg", "png", "heic", "mov", "avi", "mp4", "wav"],
  Office文書: ["xls", "xlsx", "xlsm", "doc", "docx", "pptx", "ppt"],
  PDF: ["pdf"],
  "図面・CAD": ["dwg", "dxf", "tif", "sfc", "dds"],
  計測データ: ["gds", "csv", "71vr", "dad", "fdt", "dat", "xml"],
  テキスト: ["txt"],
};

function buildCounterTable(rows, keyFn) {
  const count = new Map();
  const size = new Map();
  for (const r of rows) {
    const k = keyFn(r);
    count.set(k, (count.get(k) || 0) + 1);
    size.set(k, (size.get(k) || 0) + kb(r));
  }
  const entries = [...size.entries()].sort((a, b) => b[1] - a[1]);
  return entries.map(([key, sizeKb]) => ({
    key,
    count: count.get(key),
    sizeGb: sizeKb / GB,
  }));
}

function extKey(r) {
  const e = (r["拡張子"] || "").toLowerCase();
  return e || "(拡張子なし)";
}

function categoryKey(r, categoryMap = DEFAULT_CATEGORY_MAP) {
  const e = (r["拡張子"] || "").toLowerCase();
  for (const [cat, exts] of Object.entries(categoryMap)) {
    if (exts.includes(e)) return cat;
  }
  return "その他";
}

function folderLevel(r, baseName, depth) {
  const path = r["親フォルダパス"] || "";
  const idx = baseName ? path.indexOf(baseName) : -1;
  const rel = idx >= 0 ? path.slice(idx + baseName.length) : path;
  const parts = rel.replace(/^\\/, "").split("\\").filter(Boolean);
  return parts.length ? parts.slice(0, depth).join("\\") : "(直下)";
}

function sizeBand(r) {
  const k = kb(r);
  if (k < 1024) return "1) 1MB未満";
  if (k < 10240) return "2) 1〜10MB";
  if (k < 102400) return "3) 10〜100MB";
  return "4) 100MB以上";
}

function findDuplicates(rows) {
  const groups = new Map();
  rows.forEach((r, i) => {
    const key = `${r["ファイル名"]}|${r["ファイルサイズ(KB)"]}|${r["最終更新日時"]}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(i);
  });
  let extraCount = 0;
  let extraSizeKb = 0;
  for (const idxs of groups.values()) {
    if (idxs.length > 1) {
      extraCount += idxs.length - 1;
      extraSizeKb += kb(rows[idxs[0]]) * (idxs.length - 1);
    }
  }
  return { extraCount, extraSizeGb: extraSizeKb / GB };
}

/**
 * report.py と同じ内容の集計を行い、画面表示・テキスト出力の両方に使える構造化データを返す
 * @param {Array<object>} rows
 * @param {{baseName?: string, title?: string, categoryMap?: object}} options
 */
function buildReport(rows, options = {}) {
  const baseName = options.baseName || "";
  const title = options.title || "容量レポート";
  const categoryMap = options.categoryMap || DEFAULT_CATEGORY_MAP;

  const totalKb = rows.reduce((s, r) => s + kb(r), 0);
  const totalGb = totalKb / GB;
  const n = rows.length;

  const byExt = buildCounterTable(rows, extKey);
  const byCategory = buildCounterTable(rows, (r) => categoryKey(r, categoryMap));
  const byFolder2 = buildCounterTable(rows, (r) => folderLevel(r, baseName, 2));
  const byFolder3 = buildCounterTable(rows, (r) => folderLevel(r, baseName, 3));
  const byYear = buildCounterTable(rows, (r) => (r["最終更新日時"] || "").slice(0, 4));
  const bySizeBand = buildCounterTable(rows, sizeBand);

  const top30 = [...rows]
    .sort((a, b) => kb(b) - kb(a))
    .slice(0, 30)
    .map((r) => ({
      mb: kb(r) / 1024,
      name: r["ファイル名"],
      folder: baseName
        ? (r["親フォルダパス"] || "").split(baseName)[1] || r["親フォルダパス"]
        : r["親フォルダパス"],
    }));

  const duplicates = findDuplicates(rows);

  return {
    title,
    totalCount: n,
    totalGb,
    tables: [
      { title: "拡張子別(容量の大きい順)", rows: byExt },
      { title: "種類別", rows: byCategory },
      { title: "フォルダ別(第2階層・容量順)", rows: byFolder2 },
      { title: "フォルダ別(第3階層・容量順)", rows: byFolder3 },
      { title: "更新年別", rows: byYear },
      { title: "ファイルサイズ帯別", rows: bySizeBand },
    ],
    top30,
    duplicates,
  };
}

function reportToText(report) {
  const L = [report.title, "=".repeat(60), `総ファイル数: ${report.totalCount.toLocaleString()} 件 / 総容量: ${report.totalGb.toFixed(1)} GB`, ""];
  for (const t of report.tables) {
    L.push("■ " + t.title);
    L.push("  " + pad("項目", 44) + pad("件数", 9, true) + pad("容量(GB)", 10, true) + pad("割合", 6, true));
    for (const row of t.rows) {
      const ratio = report.totalGb ? (row.sizeGb / report.totalGb) * 100 : 0;
      L.push(
        "  " +
          pad(String(row.key).slice(0, 44), 44) +
          pad(row.count.toLocaleString(), 9, true) +
          pad(row.sizeGb.toFixed(2), 10, true) +
          pad(ratio.toFixed(1) + "%", 6, true)
      );
    }
    L.push("");
  }
  L.push("■ 大容量ファイル TOP30");
  for (const r of report.top30) {
    L.push(`  ${r.mb.toFixed(1).padStart(8)} MB  ${r.name.slice(0, 50)}  [${r.folder.slice(0, 60)}]`);
  }
  L.push("");
  L.push("■ 重複(同名・同サイズ・同更新日時)");
  L.push(`  余分なファイル数: ${report.duplicates.extraCount.toLocaleString()} 件 / 削減できる容量: ${report.duplicates.extraSizeGb.toFixed(1)} GB`);
  return L.join("\n");
}

function pad(s, width, right = false) {
  s = String(s);
  if (s.length >= width) return s;
  const fill = " ".repeat(width - s.length);
  return right ? fill + s : s + fill;
}

window.FolderOrganizer = window.FolderOrganizer || {};
Object.assign(window.FolderOrganizer, {
  buildReport,
  reportToText,
  DEFAULT_CATEGORY_MAP,
});
