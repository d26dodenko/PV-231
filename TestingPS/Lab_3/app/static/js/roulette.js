(function () {
  function qs(sel, root) { return (root || document).querySelector(sel); }
  function setText(el, v) { if (el) el.textContent = v == null ? "—" : String(v); }

  function getCookie(name) {
    const m = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
    return m ? m.pop() : "";
  }

  function betOnLabel(v) {
    if (v === "RED") return "Красное";
    if (v === "BLACK") return "Чёрное";
    if (v === "ZERO") return "Зеро";
    return v || "—";
  }

  function colorLabel(v) {
    if (v === "RED") return "Красное";
    if (v === "BLACK") return "Чёрное";
    if (v === "GREEN") return "Зелёное";
    return v || "—";
  }

  async function spinOnce(url, csrf) {
    const r = await fetch(url, {
      method: "POST",
      headers: {
        "X-CSRFToken": csrf,
        "Accept": "application/json"
      }
    });

    const j = await r.json().catch(() => null);
    if (!r.ok || !j || !j.ok) {
      return { ok: false, error: (j && (j.error || j.detail)) || "spin_failed" };
    }
    return { ok: true, result: j.result };
  }

  function formatDetail(res) {
    if (!res) return "";
    const parts = [];
    if (res.bet != null) parts.push("Ставка: " + res.bet);
    if (res.bet_on) parts.push("На: " + betOnLabel(res.bet_on));
    if (res.multiplier) parts.push("x" + res.multiplier);
    return parts.join(" • ");
  }

  function statusLabel(v) {
    if (v === "waiting") return "ожидание";
    if (v === "spinning") return "крутится";
    if (v === "result") return "результат";
    if (v === "error") return "ошибка";
    return v || "—";
  }

  document.addEventListener("DOMContentLoaded", () => {
    const root = qs("[data-roulette-root]");
    if (!root) return;

    const urlSpin = root.getAttribute("data-url-spin") || "";
    const csrf = getCookie("csrftoken");

    const elStatus = qs("#rlStatus", root);
    const elCountdown = qs("#rlCountdown", root);
    const elNumber = qs("#rlNumber", root);
    const elColor = qs("#rlColor", root);
    const elWin = qs("#rlWin", root);
    const elBalance = qs("#rlBalance", root);
    const elDetail = qs("#rlDetail", root);

    let t = 5;
    let inflight = false;

    function setStatus(v) { setText(elStatus, statusLabel(v)); }
    function setCountdown(v) { if (elCountdown) elCountdown.textContent = String(v); }

    async function doSpin() {
      if (!urlSpin || inflight) return;
      inflight = true;
      setStatus("spinning");
      try {
        const { ok, result, error } = await spinOnce(urlSpin, csrf);
        if (!ok) {
          setStatus(error || "error");
          return;
        }
        setText(elNumber, result.number);
        setText(elColor, colorLabel(result.color));
        setText(elWin, result.win_amount);
        setText(elBalance, result.balance);
        if (elDetail) elDetail.textContent = formatDetail(result);
        setStatus("result");
      } finally {
        inflight = false;
      }
    }

    async function tick() {
      if (inflight) return;
      t -= 1;
      if (t <= 0) {
        t = 5;
        setCountdown(t);
        await doSpin();
        return;
      }
      setCountdown(t);
      if (!elStatus || elStatus.textContent === "—" || !elStatus.textContent) {
        setStatus("waiting");
      }
    }

    setCountdown(t);
    setStatus("waiting");
    window.setInterval(tick, 1000);
  });
})();
