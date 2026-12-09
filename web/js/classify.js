// フォルダ整理ルールに基づく自動分類（classify.py 相当の処理をブラウザ内で行う）
//
// 分類ルールはハードコードせず、利用者が用意した JSON（classify_rules.md のスキーマ）を
// 読み込んで渡す。組織固有のキーワードがソースコードに含まれないようにするための設計。

const DEFAULT_RULES = {
  base: "",
  photoExtensions: ["jpg", "jpeg", "png", "heic", "mov", "avi", "mp4", "wav", "bmp", "gif"],
  systemExtensions: ["dll", "exe", "ini", "lnk", "$td", "gpt", "tmp", "bak", "db", "sys", "msi"],
  personalKeywords: [],
  deletePathKeywords: [],
  folderRules: [],
  seriesKeywords: ["日報", "日誌", "月報", "点検", "記録", "分析", "警報", "報告", "運転"],
  unmatchedTarget: "99_一時保管・保管庫/01_受入未整理",
  preferredPathHint: "",
};

function kbValue(row) {
  return Number(String(row["ファイルサイズ(KB)"]).replace(/,/g, ""));
}

function relativePath(row, base) {
  const p = row["親フォルダパス"] || "";
  if (!base) return p.replace(/^\\/, "");
  const idx = p.indexOf(base);
  if (idx < 0) return p.replace(/^\\/, "");
  return p.slice(idx + base.length).replace(/^\\/, "");
}

function matchFolderRule(rel, name, folderRules) {
  const s = (rel + "\\" + name).toLowerCase();
  for (const rule of folderRules) {
    for (const kw of rule.keywords) {
      if (s.includes(kw.toLowerCase())) return { target: rule.target, keyword: kw };
    }
  }
  return null;
}

function findDuplicateIndexes(rows, preferredPathHint) {
  const priority = (r) => {
    const p = r["親フォルダパス"] || "";
    const preferred = preferredPathHint && p.includes(preferredPathHint) ? 0 : 1;
    return [preferred, p.length, p, r["ファイル名"]];
  };
  const order = rows
    .map((_, i) => i)
    .sort((a, b) => {
      const pa = priority(rows[a]);
      const pb = priority(rows[b]);
      for (let i = 0; i < pa.length; i++) {
        if (pa[i] < pb[i]) return -1;
        if (pa[i] > pb[i]) return 1;
      }
      return 0;
    });
  const seen = new Map();
  const dupe = new Set();
  for (const i of order) {
    const r = rows[i];
    const key = `${r["ファイル名"]}|${r["ファイルサイズ(KB)"]}|${r["最終更新日時"]}`;
    if (seen.has(key)) dupe.add(i);
    else seen.set(key, i);
  }
  return dupe;
}

/**
 * classify.py と同じ優先順位でファイルを分類する
 * @param {Array<object>} rows fileScan.js の scanFiles() が返す行
 * @param {object} userRules DEFAULT_RULES と同じスキーマの利用者ルール
 * @returns {Array<{index:number, category:string, target:string, reason:string}>}
 */
function classifyRows(rows, userRules) {
  const rules = { ...DEFAULT_RULES, ...userRules };
  const dupe = findDuplicateIndexes(rows, rules.preferredPathHint);
  const results = [];

  rows.forEach((row, i) => {
    const name = row["ファイル名"];
    const ext = (row["拡張子"] || "").toLowerCase();
    const sizeKb = kbValue(row);
    const rel = relativePath(row, rules.base);
    const low = (rel + "\\" + name).toLowerCase();

    // C: 削除推奨
    let reason = null;
    if (
      name.startsWith("~$") ||
      ["thumbs.db", "desktop.ini", ".ds_store"].includes(name.toLowerCase()) ||
      ["tmp", "bak"].includes(ext)
    ) {
      reason = "一時・システムファイル";
    } else if (rules.systemExtensions.includes(ext)) {
      reason = `システム/アプリ関連ファイル(.${ext})`;
    } else if (rules.deletePathKeywords.some((d) => low.includes(d.toLowerCase()))) {
      reason = "処分用/ソフト・Webコード一式フォルダ";
    } else if (sizeKb === 0) {
      reason = "0KBの空ファイル";
    } else if (dupe.has(i)) {
      reason = "重複(同名・同サイズ・同更新日時のファイルが他にもある)";
    }
    if (reason) {
      results.push({ index: i, category: "C_削除推奨", target: "-", reason });
      return;
    }

    // B: 個人OneDrive対象
    const personalHit = rules.personalKeywords.find((k) => low.includes(k.toLowerCase()));
    if (personalHit) {
      results.push({
        index: i,
        category: "B_個人OneDrive",
        target: "個人OneDrive/" + rel.split("\\")[0],
        reason: `個人・人事関連(${personalHit})`,
      });
      return;
    }

    // A2: 写真・動画(管理対象外)
    if (rules.photoExtensions.includes(ext)) {
      results.push({
        index: i,
        category: "A2_管理対象外",
        target: "写真・動画(台帳登録なし)",
        reason: "写真・動画は管理対象外",
      });
      return;
    }

    const matched = matchFolderRule(rel, name, rules.folderRules);
    const target = matched ? matched.target : rules.unmatchedTarget;

    if (!matched) {
      results.push({ index: i, category: "A3_要確認", target, reason: "該当ルールなし" });
      return;
    }
    if (matched.target.startsWith("14")) {
      results.push({
        index: i,
        category: "A2_管理対象外",
        target,
        reason: "ひな形・様式は管理対象外(台帳登録なし)",
      });
      return;
    }

    const isSeries = rules.seriesKeywords.some((k) => low.includes(k.toLowerCase()));
    results.push({
      index: i,
      category: "A1_ルール分類可",
      target,
      reason: `${isSeries ? "シリーズ管理" : "単発/参考"} キーワード:${matched.keyword}`,
    });
  });

  return results;
}

function destinationPath(row, result, rules) {
  const base = rules.base || "";
  const root = base ? (row["親フォルダパス"].split(base)[0] + base) : "";
  const rel = relativePath(row, base);
  const parts = rel ? rel.split("\\") : [];

  if (result.category === "A2_管理対象外" && result.target.startsWith("写真")) {
    return row["親フォルダパス"] + "\\" + row["ファイル名"] + "  (移動なし・現在地のまま)";
  }
  if (result.category === "B_個人OneDrive") {
    const sub = parts.length > 1 ? parts.slice(1) : parts;
    return "【個人OneDrive】\\" + sub.join("\\") + "\\" + row["ファイル名"];
  }
  if (result.category === "C_削除推奨") {
    return root + "\\99_一時保管・保管庫\\05_廃棄予定\\" + row["ファイル名"];
  }
  const top = result.target.replace(/\//g, "\\");
  const sub = parts.length > 1 ? parts.slice(1) : [];
  return root + "\\" + top + (sub.length ? "\\" + sub.join("\\") : "") + "\\" + row["ファイル名"];
}

function summarizeClassification(rows, results) {
  const total = rows.length;
  const byCategory = new Map();
  for (const r of results) byCategory.set(r.category, (byCategory.get(r.category) || 0) + 1);
  const label = {
    A1_ルール分類可: "A1 ルールで分類できる管理文書",
    A2_管理対象外: "A2 管理対象外(写真・動画・ひな形/様式)",
    A3_要確認: "A3 要確認(受入未整理)",
    B_個人OneDrive: "B 個人OneDriveに保存",
    C_削除推奨: "C 削除したほうがよい",
  };
  return Object.keys(label).map((key) => ({
    key,
    label: label[key],
    count: byCategory.get(key) || 0,
    ratio: total ? ((byCategory.get(key) || 0) / total) * 100 : 0,
  }));
}

window.FolderOrganizer = window.FolderOrganizer || {};
Object.assign(window.FolderOrganizer, {
  DEFAULT_RULES,
  classifyRows,
  destinationPath,
  summarizeClassification,
});
