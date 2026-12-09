(function () {
  var modal = null;
  var container = null;
  var loaded = false;
  var loading = false;

  function ensureRefs() {
    if (!modal) modal = document.getElementById('pagefind-search-modal');
    if (!container) container = document.getElementById('pagefind-search-container');
    return Boolean(modal && container);
  }

  function focusInput() {
    if (!container) return;
    var input = container.querySelector('input[type="text"], input[type="search"]');
    if (input) {
      input.focus();
      input.select();
    }
  }

  function loadPagefind(callback) {
    if (loaded) {
      callback();
      return;
    }
    if (loading) return;
    loading = true;

    var link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = '/pagefind/pagefind-ui.css';
    document.head.appendChild(link);

    var script = document.createElement('script');
    script.src = '/pagefind/pagefind-ui.js';
    script.onload = function () {
      loaded = true;
      loading = false;
      if (typeof window.PagefindUI === 'function') {
        new window.PagefindUI({
          element: '#pagefind-search-container',
          showSubResults: true,
          resetStyles: false
        });
      }
      callback();
    };
    script.onerror = function () {
      loading = false;
      if (container) {
        container.innerHTML = '<p class="pagefind-modal__error">Search index is not available yet. Run the site build with Pagefind to generate it.</p>';
      }
    };
    document.head.appendChild(script);
  }

  function openModal() {
    if (!ensureRefs()) return;
    modal.hidden = false;
    document.body.style.overflow = 'hidden';
    loadPagefind(function () {
      setTimeout(focusInput, 20);
    });
  }

  function closeModal() {
    if (!ensureRefs() || modal.hidden) return;
    modal.hidden = true;
    document.body.style.overflow = '';
  }

  document.addEventListener('keydown', function (e) {
    if ((e.metaKey || e.ctrlKey) && (e.key === 'k' || e.key === 'K')) {
      e.preventDefault();
      if (ensureRefs() && !modal.hidden) {
        closeModal();
      } else {
        openModal();
      }
      return;
    }
    if (e.key === 'Escape' && ensureRefs() && !modal.hidden) {
      e.preventDefault();
      closeModal();
    }
  });

  document.addEventListener('click', function (e) {
    if (!ensureRefs() || modal.hidden) return;
    if (e.target.closest('[data-pagefind-close]')) {
      closeModal();
    } else if (e.target.closest('[data-pagefind-open]')) {
      e.preventDefault();
      openModal();
    }
  });
})();
