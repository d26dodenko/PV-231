(function () {
  function qs(sel, root) { return (root || document).querySelector(sel); }
  function qsa(sel, root) { return Array.from((root || document).querySelectorAll(sel)); }

  function openModal(modal) {
    if (!modal) return;
    modal.classList.add("is-open");
    modal.setAttribute("aria-hidden", "false");
    document.documentElement.classList.add("modal-open");
  }

  function closeModal(modal) {
    if (!modal) return;
    modal.classList.remove("is-open");
    modal.setAttribute("aria-hidden", "true");
    const anyOpen = qsa(".modal.is-open").length > 0;
    if (!anyOpen) document.documentElement.classList.remove("modal-open");
  }

  function closestModal(el) {
    return el && el.closest ? el.closest(".modal") : null;
  }

  document.addEventListener("click", function (e) {
    const openBtn = e.target.closest("[data-open-modal]");
    if (openBtn) {
      const id = openBtn.getAttribute("data-open-modal");
      openModal(qs("#" + id));
      return;
    }

    const closeBtn = e.target.closest("[data-close-modal]");
    if (closeBtn) {
      closeModal(closestModal(closeBtn));
      return;
    }
  });

  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    qsa(".modal.is-open").forEach(closeModal);
  });
})();