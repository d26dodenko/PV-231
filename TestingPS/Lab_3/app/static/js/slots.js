(function () {
  function qs(sel, root) { return (root || document).querySelector(sel); }
  function qsa(sel, root) { return Array.from((root || document).querySelectorAll(sel)); }

  const FRUITS_LABEL_TO_KEY = {
    "Вишня": "CHERRY",
    "Лимон": "LEMON",
    "Апельсин": "ORANGE",
    "Слива": "PLUM",
    "Арбуз": "WATERMELON",
    "BAR": "BAR",
    "7": "SEVEN"
  };

  const BONUS_LABEL_TO_KEY = {
    "LOW1": "LOW1",
    "LOW2": "LOW2",
    "MID1": "MID1",
    "MID2": "MID2",
    "MID3": "MID3",
    "HIGH1": "HIGH1",
    "HIGH2": "HIGH2",
    "HIGH3": "HIGH3",
    "WILD": "WILD",
    "FS": "SCATTER",
    "SCATTER": "SCATTER"
  };

  function symbolKey(kind, label) {
    if (!label) return null;
    if (kind === "fruits") return FRUITS_LABEL_TO_KEY[label] || null;
    if (kind === "bonus") return BONUS_LABEL_TO_KEY[label] || null;
    return null;
  }

  function applySymbolImages(root) {
    const kind = root.getAttribute("data-slot-kind") || "";
    const base = root.getAttribute("data-assets-base") || "/static/resourses/";
    qsa("[data-symbol-label]", root).forEach((el) => {
      const label = el.getAttribute("data-symbol-label") || "";
      const key = symbolKey(kind, label) || "";
      const img = el.querySelector("img");
      if (!img) return;
      img.src = base + "slots/" + kind + "/" + key + ".png";
      img.alt = label;
    });
  }

  function addSpinAnim(root) {
    qsa(".reel", root).forEach((el) => {
      el.classList.add("spin");
      window.setTimeout(() => el.classList.remove("spin"), 520);
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    const root = qs("[data-slot-root]");
    if (!root) return;
    applySymbolImages(root);

    const form = qs("form[data-spin-form]", root);
    if (form) {
      form.addEventListener("submit", () => addSpinAnim(root));
    }
    const hasResult = root.getAttribute("data-has-result") === "1";
    if (hasResult) addSpinAnim(root);
  });
})();