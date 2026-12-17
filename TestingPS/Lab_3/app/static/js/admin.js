(function () {
  function qs(sel, root) { return (root || document).querySelector(sel); }
  function qsa(sel, root) { return Array.from((root || document).querySelectorAll(sel)); }
  function setText(el, v) { if (el) el.textContent = v == null ? "—" : String(v); }

  function parseMoney(s) {
    if (s == null) return 0;
    const x = String(s).replace(/[^0-9,.-]/g, "").replace(",", ".");
    const v = parseFloat(x);
    return Number.isFinite(v) ? v : 0;
  }

  async function fetchReport(url) {
    const r = await fetch(url, { headers: { "Accept": "application/json" } });
    const j = await r.json().catch(() => null);
    if (!r.ok || !j || !j.rows || !j.columns) return null;
    return j;
  }

  function renderTable(table, columns, rows, limit) {
    const thead = table.querySelector("thead");
    const tbody = table.querySelector("tbody");
    thead.innerHTML = "";
    tbody.innerHTML = "";

    const trh = document.createElement("tr");
    columns.forEach((c) => {
      const th = document.createElement("th");
      th.textContent = c;
      trh.appendChild(th);
    });
    thead.appendChild(trh);

    (rows || []).slice(0, limit || rows.length).forEach((row) => {
      const tr = document.createElement("tr");
      row.forEach((cell) => {
        const td = document.createElement("td");
        td.textContent = cell;
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });

    if (!rows || rows.length === 0) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = columns.length;
      td.className = "muted";
      td.textContent = "No rows";
      tr.appendChild(td);
      tbody.appendChild(tr);
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    const root = qs("[data-admin-root]");
    if (!root) return;

    const urlPlayers = root.getAttribute("data-url-players");
    const urlTx = root.getAttribute("data-url-transactions");

    const elUsers = qs("#admUsers", root);
    const elTotalBalance = qs("#admTotalBalance", root);
    const elDeposits = qs("#admDeposits", root);
    const elWithdrawals = qs("#admWithdrawals", root);
    const elNet = qs("#admNet", root);

    const tblPlayers = qs("#admPlayersTable", root);
    const tblTx = qs("#admTxTable", root);

    const repPlayers = urlPlayers ? await fetchReport(urlPlayers) : null;
    if (repPlayers) {
      const rows = repPlayers.rows || [];
      setText(elUsers, rows.length);

      const idxBalance = repPlayers.columns.indexOf("Balance");
      const idxDep = repPlayers.columns.indexOf("Deposits");
      const idxWdr = repPlayers.columns.indexOf("Withdrawals");
      const idxNet = repPlayers.columns.indexOf("Game Net");

      const totalBalance = rows.reduce((a, r) => a + parseMoney(r[idxBalance]), 0);
      const totalDep = rows.reduce((a, r) => a + parseMoney(r[idxDep]), 0);
      const totalWdr = rows.reduce((a, r) => a + parseMoney(r[idxWdr]), 0);
      const totalNet = rows.reduce((a, r) => a + parseMoney(r[idxNet]), 0);

      setText(elTotalBalance, totalBalance.toFixed(2));
      setText(elDeposits, totalDep.toFixed(2));
      setText(elWithdrawals, totalWdr.toFixed(2));
      setText(elNet, totalNet.toFixed(2));

      if (tblPlayers) renderTable(tblPlayers, repPlayers.columns, rows, 50);
    }

    const repTx = urlTx ? await fetchReport(urlTx) : null;
    if (repTx && tblTx) {
      renderTable(tblTx, repTx.columns, repTx.rows, 50);
    }
  });
})();