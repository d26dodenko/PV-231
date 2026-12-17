(function () {
  function qs(sel, root) { return (root || document).querySelector(sel); }
  function setText(el, v) { if (el) el.textContent = v == null ? "" : String(v); }

  function getCookie(name) {
    const v = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
    return v ? v.pop() : '';
  }

  function normalizeCard(code) {
    if (!code) return null;
    const s = String(code).trim();
    if (s === "??") return "BACK";
    return s;
  }

  function outcomeLabel(o) {
    if (o === "WIN") return "Победа";
    if (o === "LOSE") return "Проигрыш";
    if (o === "PUSH") return "Ничья";
    if (o === "BUST") return "Перебор";
    if (o === "BLACKJACK") return "Блэкджек";
    return o || "";
  }

  function renderHand(container, assetsBase, cards) {
    container.innerHTML = "";
    (cards || []).forEach((c) => {
      const cc = normalizeCard(c);
      const wrap = document.createElement("div");
      wrap.className = "bj-card";
      const img = document.createElement("img");
      img.src = assetsBase + "cards/" + cc + ".png";
      img.alt = cc;
      const lbl = document.createElement("div");
      lbl.className = "bj-card__label";
      lbl.textContent = cc;
      wrap.appendChild(img);
      wrap.appendChild(lbl);
      container.appendChild(wrap);
    });
  }

  function renderSeat(container, assetsBase, seat) {
    const card = document.createElement("div");
    card.className = "card";
    const title = document.createElement("div");
    title.className = "card__title";
    title.textContent = "Место " + seat.seat_no + (seat.username ? (" • " + seat.username) : "");

    const meta = document.createElement("div");
    meta.className = "muted";
    const metaParts = [];
    if (seat.is_bot) metaParts.push("БОТ");
    if (seat.status) metaParts.push(seat.status);
    meta.textContent = metaParts.join(" • ");

    const hand = document.createElement("div");
    hand.className = "bj__hand";
    renderHand(hand, assetsBase, seat.hand || []);

    const value = document.createElement("div");
    value.className = "muted";
    value.style.marginTop = "8px";
    value.textContent = seat.value == null ? "" : ("Очки: " + seat.value);

    card.appendChild(title);
    if (meta.textContent.trim()) card.appendChild(meta);
    card.appendChild(hand);
    if (value.textContent) card.appendChild(value);

    if (seat.result && seat.result.outcome) {
      const r = document.createElement("div");
      r.className = "status";
      const out = outcomeLabel(seat.result.outcome);
      const pay = seat.result.payout != null ? (" • выплата " + seat.result.payout) : "";
      r.textContent = out + pay;
      card.appendChild(r);
    }

    container.appendChild(card);
  }

  async function postAction(url, action) {
    const r = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCookie("csrftoken")
      },
      body: JSON.stringify({ action: action })
    });
    const j = await r.json().catch(() => null);
    return { ok: r.ok, data: j };
  }

  async function getState(url) {
    const r = await fetch(url, { headers: { "Accept": "application/json" } });
    const j = await r.json().catch(() => null);
    return { ok: r.ok, data: j };
  }

  document.addEventListener("DOMContentLoaded", () => {
    const root = qs("[data-bj-root]");
    if (!root) return;

    const urlState = root.getAttribute("data-url-state");
    const urlAction = root.getAttribute("data-url-action");
    const assetsBase = root.getAttribute("data-assets-base") || "/static/resourses/";

    const elRound = qs("#bjRound", root);
    const elPhase = qs("#bjPhase", root);
    const elTurn = qs("#bjTurn", root);
    const elTimer = qs("#bjTimer", root);

    const elDealerHand = qs("#bjDealerHand", root);
    const elDealerValue = qs("#bjDealerValue", root);
    const elSeats = qs("#bjSeats", root);

    const btnHit = qs("[data-bj-hit]", root);
    const btnStand = qs("[data-bj-stand]", root);
    const elBet = qs("#bjBet", root);

    function phaseLabel(p) {
      if (p === "IDLE") return "ожидание";
      if (p === "PLAYER") return "ход игроков";
      if (p === "DEALER") return "ход дилера";
      if (p === "PAYOUT") return "выплата";
      return p || "—";
    }

    function apply(state) {
      setText(elRound, state.round_no);
      setText(elPhase, phaseLabel(state.phase));
      setText(elTurn, state.current_seat_no || "-");
      setText(elTimer, state.deadline_left == null ? "-" : state.deadline_left);

      renderHand(elDealerHand, assetsBase, state.dealer_hand || []);
      setText(elDealerValue, state.dealer_value == null ? "" : ("Очки: " + state.dealer_value));

      elSeats.innerHTML = "";
      (state.seats || []).forEach((s) => renderSeat(elSeats, assetsBase, s));

      const mySeat = state.my_seat_no;
      const isMyTurn = (state.phase === "PLAYER" && mySeat && state.current_seat_no === mySeat);
      if (btnHit) btnHit.disabled = !isMyTurn;
      if (btnStand) btnStand.disabled = !isMyTurn;
    }

    async function refresh() {
      if (!urlState) return;
      const { ok, data } = await getState(urlState);
      if (!ok || !data || !data.ok) return;
      apply(data.state);
    }

    async function act(a) {
      if (!urlAction) return;
      const { ok, data } = await postAction(urlAction, a);
      if (!ok || !data || !data.ok) return;
      apply(data.state);
    }

    if (btnHit) btnHit.addEventListener("click", () => act("HIT"));
    if (btnStand) btnStand.addEventListener("click", () => act("STAND"));
    if (elBet) {
      const saved = window.localStorage.getItem("bj.bet");
      if (saved) elBet.value = saved;
      elBet.addEventListener("change", () => {
        window.localStorage.setItem("bj.bet", String(elBet.value || ""));
      });
    }

    refresh();
    window.setInterval(refresh, 1000);
  });
})();
