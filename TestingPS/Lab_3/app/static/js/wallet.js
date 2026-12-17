(function () {
  const { openModal, closeModal, toast } = window.CASINO || {};

  const depModal = document.getElementById('depositModal');
  const wdrModal = document.getElementById('withdrawModal');

  const openDep = document.getElementById('openDeposit');
  const openWdr = document.getElementById('openWithdraw');
  const closeDep = document.getElementById('closeDeposit');
  const closeWdr = document.getElementById('closeWithdraw');

  const depForm = document.getElementById('depositForm');
  const depSubmit = document.getElementById('depositSubmit');
  const wdrForm = document.getElementById('withdrawForm');

  function bindOverlayClose(modal) {
    if (!modal) return;
    modal.addEventListener('click', (e) => {
      if (e.target === modal) closeModal && closeModal(modal);
    });
  }

  bindOverlayClose(depModal);
  bindOverlayClose(wdrModal);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      depModal && closeModal && closeModal(depModal);
      wdrModal && closeModal && closeModal(wdrModal);
    }
  });

  if (openDep && depModal) openDep.addEventListener('click', () => openModal && openModal(depModal));
  if (openWdr && wdrModal) openWdr.addEventListener('click', () => openModal && openModal(wdrModal));
  if (closeDep && depModal) closeDep.addEventListener('click', () => closeModal && closeModal(depModal));
  if (closeWdr && wdrModal) closeWdr.addEventListener('click', () => closeModal && closeModal(wdrModal));

  function normalizeDecimalInput(el) {
    if (!el) return;
    el.addEventListener('input', () => {
      el.value = el.value.replace(',', '.').replace(/[^0-9.]/g, '');
    });
  }

  function updateDepositButton() {
    if (!depForm || !depSubmit) return;
    const checked = depForm.querySelector('input[name="method"]:checked');
    depSubmit.disabled = !checked;
  }

  if (depForm) {
    normalizeDecimalInput(depForm.querySelector('input[name="amount"]'));
    depForm.addEventListener('change', updateDepositButton);
    updateDepositButton();

    depForm.addEventListener('submit', (e) => {
      const amount = (depForm.querySelector('input[name="amount"]')?.value || '').trim();
      const method = depForm.querySelector('input[name="method"]:checked')?.value;
      if (!amount || Number(amount) <= 0 || !method) {
        e.preventDefault();
        toast && toast('Проверьте сумму и способ оплаты', 'warning');
      }
    });
  }

  if (wdrForm) {
    normalizeDecimalInput(wdrForm.querySelector('input[name="amount"]'));

    wdrForm.addEventListener('submit', (e) => {
      const amount = (wdrForm.querySelector('input[name="amount"]')?.value || '').trim();
      if (!amount || Number(amount) <= 0) {
        e.preventDefault();
        toast && toast('Некорректная сумма вывода', 'warning');
      }
    });
  }
})();
