(function () {
  function getCookie(name) {
    const v = document.cookie.match('(^|;)\s*' + name + '\s*=\s*([^;]+)');
    return v ? v.pop() : '';
  }

  window.Casino = {
    csrf: function () { return getCookie('csrftoken'); }
  };

  document.addEventListener('error', function (e) {
    const t = e.target;
    if (t && t.tagName === 'IMG') {
      const wrap = t.closest('.imgwrap');
      if (wrap) wrap.classList.add('missing');
      const cwrap = t.closest('.bj-card');
      if (cwrap) cwrap.classList.add('missing');
    }
  }, true);
})();