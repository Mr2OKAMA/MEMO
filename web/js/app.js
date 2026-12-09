// 画面のイベントをつなぎ、fileScan.js / report.js / classify.js を呼び出すUI制御コード
(function () {
  const FO = window.FolderOrganizer;

  let rows = [];
  let report = null;
  let classifyResults = null;
  let rules = null;

  const $ = (id) => document.getElementById(id);

  const folderInput = $("folderInput");
  const scanStatus = $("scanStatus");
  const downloadCsvBtn = $("downloadCsvBtn");

  const reportSummary = $("reportSummary");
  const reportTables = $("reportTables");
  const downloadReportBtn = $("downloadReportBtn");

  const loadExampleRulesBtn = $("loadExampleRulesBtn");
  const rulesFileInput = $("rulesFileInput");
  const rulesTextarea = $("rulesTextarea");
  const rulesStatus = $("rulesStatus");

  const runClassifyBtn = $("runClassifyBtn");
  const classifySummary = $("classifySummary");
  const classifyDownloads = $("classifyDownloads");

  const openPreviewBtn = $("openPreviewBtn");
  const printArea = $("printArea");

  function downloadText(filename, content, withBom = false) {
    const blob = new Blob([withBom ? "\ufeff" + content : content], {
      type: "text/plain;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  folderInput.addEventListener("change", (e) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    rows = FO.scanFiles(files);
    scanStatus.textContent = `${rows.length.toLocaleString()} 件のファイルを読み取りました。`;
    downloadCsvBtn.disabled = false;

    report = FO.buildReport(rows, { title: "容量レポート" });
    renderReport(report);
    downloadReportBtn.disabled = false;

    runClassifyBtn.disabled = !rules;
  });

  downloadCsvBtn.addEventListener("click", () => {
    const csv = FO.rowsToCsv(rows);
    downloadText("ファイル一覧.csv", csv, true);
  });

  function renderReport(rep) {
    reportSummary.textContent = `総ファイル数: ${rep.totalCount.toLocaleString()} 件 / 総容量: ${rep.totalGb.toFixed(1)} GB`;
    reportTables.innerHTML = "";
    for (const t of rep.tables) {
      reportTables.appendChild(buildTable(t.title, t.rows, rep.totalGb));
    }
  }

  function buildTable(title, entries, totalGb) {
    const table = document.createElement("table");
    const caption = document.createElement("caption");
    caption.textContent = title;
    table.appendChild(caption);
    const thead = document.createElement("thead");
    thead.innerHTML = "<tr><th>項目</th><th>件数</th><th>容量(GB)</th><th>割合</th></tr>";
    table.appendChild(thead);
    const tbody = document.createElement("tbody");
    for (const row of entries.slice(0, 15)) {
      const tr = document.createElement("tr");
      const ratio = totalGb ? (row.sizeGb / totalGb) * 100 : 0;
      tr.innerHTML = `<td>${escapeHtml(String(row.key))}</td><td>${row.count.toLocaleString()}</td><td>${row.sizeGb.toFixed(2)}</td><td>${ratio.toFixed(1)}%</td>`;
      tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    return table;
  }

  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  downloadReportBtn.addEventListener("click", () => {
    downloadText("容量レポート.txt", FO.reportToText(report), true);
  });

  loadExampleRulesBtn.addEventListener("click", async () => {
    const res = await fetch("rules/example-rules.json");
    const text = await res.text();
    rulesTextarea.value = text;
    applyRulesFromTextarea();
  });

  rulesFileInput.addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    rulesTextarea.value = await file.text();
    applyRulesFromTextarea();
  });

  rulesTextarea.addEventListener("change", applyRulesFromTextarea);

  function applyRulesFromTextarea() {
    try {
      rules = JSON.parse(rulesTextarea.value);
      rulesStatus.textContent = "ルールを読み込みました。";
      runClassifyBtn.disabled = rows.length === 0;
    } catch (err) {
      rules = null;
      rulesStatus.textContent = "JSONの形式が正しくありません: " + err.message;
      runClassifyBtn.disabled = true;
    }
  }

  runClassifyBtn.addEventListener("click", () => {
    classifyResults = FO.classifyRows(rows, rules);
    renderClassifySummary();
    openPreviewBtn.disabled = false;
  });

  function renderClassifySummary() {
    const summary = FO.summarizeClassification(rows, classifyResults);
    classifySummary.innerHTML = summary
      .map((s) => `${s.label}: ${s.count.toLocaleString()} 件 (${s.ratio.toFixed(1)}%)`)
      .join("<br>");

    classifyDownloads.innerHTML = "";
    for (const key of ["A1_ルール分類可", "A2_管理対象外", "A3_要確認", "B_個人OneDrive", "C_削除推奨"]) {
      const btn = document.createElement("button");
      btn.textContent = `詳細_${key}.txt をダウンロード`;
      btn.addEventListener("click", () => downloadDetail(key));
      classifyDownloads.appendChild(btn);
    }
  }

  function downloadDetail(category) {
    const header = ["No", "振分先", "理由", "ファイル名", "移動先フルパス", "元のフルパス", "更新日時", "サイズKB"];
    const lines = [header.join("\t")];
    for (const r of classifyResults) {
      if (r.category !== category) continue;
      const row = rows[r.index];
      const dest = FO.destinationPath(row, r, rules);
      lines.push(
        [
          row["ファイルNO"],
          r.target,
          r.reason,
          row["ファイル名"],
          dest,
          row["親フォルダパス"] + "\\" + row["ファイル名"],
          row["最終更新日時"],
          row["ファイルサイズ(KB)"],
        ].join("\t")
      );
    }
    downloadText(`詳細_${category}.txt`, lines.join("\n"), true);
  }

  openPreviewBtn.addEventListener("click", () => {
    printArea.innerHTML = buildPrintHtml();
    window.print();
  });

  function buildPrintHtml() {
    const summary = FO.summarizeClassification(rows, classifyResults);
    const today = new Date().toLocaleDateString("ja-JP");
    let html = `
      <h1>フォルダ整理 現状確認報告書</h1>
      <p>作成日: ${today} ／ 対象ファイル数: ${report.totalCount.toLocaleString()} 件 ／ 総容量: ${report.totalGb.toFixed(1)} GB</p>
      <h2>分類結果サマリー</h2>
      <table border="1" cellpadding="4" style="border-collapse:collapse;width:100%">
        <tr><th>区分</th><th>件数</th><th>割合</th></tr>
        ${summary.map((s) => `<tr><td>${s.label}</td><td>${s.count.toLocaleString()}</td><td>${s.ratio.toFixed(1)}%</td></tr>`).join("")}
      </table>
      <h2>集計レポート</h2>
    `;
    for (const t of report.tables) {
      html += `<h3>${t.title}</h3><table border="1" cellpadding="4" style="border-collapse:collapse;width:100%"><tr><th>項目</th><th>件数</th><th>容量(GB)</th><th>割合</th></tr>`;
      for (const row of t.rows.slice(0, 15)) {
        const ratio = report.totalGb ? (row.sizeGb / report.totalGb) * 100 : 0;
        html += `<tr><td>${escapeHtml(String(row.key))}</td><td>${row.count.toLocaleString()}</td><td>${row.sizeGb.toFixed(2)}</td><td>${ratio.toFixed(1)}%</td></tr>`;
      }
      html += "</table>";
    }
    html += `
      <h2>重複ファイル</h2>
      <p>余分なファイル数: ${report.duplicates.extraCount.toLocaleString()} 件 ／ 削減できる容量: ${report.duplicates.extraSizeGb.toFixed(1)} GB</p>
      <p style="font-size:0.8rem;color:#555">※本書はブラウザ内のキーワード判定による自動集計です。削除・移動前に必ず目視確認してください。</p>
    `;
    return html;
  }
})();
