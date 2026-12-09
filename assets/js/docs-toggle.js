// Docs menu for /docs/ pages (DESIGN.md, "Docs navigation on narrow
// screens"). Bootstrap's collapse plugin is not shipped (its bundle names
// documentation hosts, which the privacy page forbids), so the "Docs menu"
// disclosure button is wired here: one class, no dependency. Below the
// docs shell breakpoint the skin shows #td-section-nav only while it
// carries .show; from 992px it is always shown and the button is hidden.
// Opening scrolls the current page into view inside the bounded panel;
// Escape closes it and returns focus to the button; widening past the
// breakpoint resets it to closed.
(function () {
  'use strict';

  function ready(fn) {
    if (document.readyState !== 'loading') {
      fn();
    } else {
      document.addEventListener('DOMContentLoaded', fn);
    }
  }

  ready(function () {
    var button = document.querySelector('.td-sidebar__toggle');
    var nav = document.getElementById('td-section-nav');
    if (!button || !nav) {
      return;
    }
    function revealCurrent() {
      var current = nav.querySelector('a.td-sidebar-link.active, a[aria-current="page"]');
      if (!current) {
        return;
      }
      // Scroll the panel only, never the page: offsets are measured against
      // the panel, which the skin positions while it is open.
      var top = current.getBoundingClientRect().top - nav.getBoundingClientRect().top + nav.scrollTop;
      nav.scrollTop = Math.max(0, top - nav.clientHeight / 3);
    }
    function setOpen(open) {
      nav.classList.toggle('show', open);
      button.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open) {
        revealCurrent();
      }
    }
    button.addEventListener('click', function () {
      setOpen(!nav.classList.contains('show'));
    });
    function closeOnEscape(event) {
      if (event.key !== 'Escape' || !nav.classList.contains('show')) {
        return;
      }
      event.preventDefault();
      setOpen(false);
      button.focus();
    }
    button.addEventListener('keydown', closeOnEscape);
    nav.addEventListener('keydown', closeOnEscape);
    // From the shell breakpoint up the nav is always shown and the button is
    // gone: drop the open state so a window widened with the menu open does
    // not keep a stale aria-expanded, and narrows again to a closed menu.
    if (window.matchMedia) {
      var wide = window.matchMedia('(min-width: 992px)');
      var onWide = function () {
        if (wide.matches) {
          setOpen(false);
        }
      };
      if (wide.addEventListener) {
        wide.addEventListener('change', onWide);
      } else if (wide.addListener) {
        wide.addListener(onWide);
      }
    }
  });

  // On this page, inline (layouts/_partials/docs-toc-inline.html): following
  // a link closes the disclosure, so the reader lands on the section, not on
  // an open list.
  ready(function () {
    var inline = document.querySelector('.docs-toc-inline');
    if (!inline) {
      return;
    }
    inline.addEventListener('click', function (event) {
      var target = event.target;
      if (target && target.closest && target.closest('a[href^="#"]')) {
        inline.open = false;
      }
    });
  });

  // Table of contents collapse (layouts/_partials/toc.html): the toggle
  // in the TOC header collapses the whole TOC column to a rail so the
  // content takes the width; the choice persists across docs pages.
  ready(function () {
    var wrap = document.querySelector('.docs-wrap');
    var btn = document.querySelector('[data-toc-toggle]');
    if (!wrap || !btn) {
      return;
    }
    var label = btn.querySelector('.td-toc-toggle__label');
    var collapsed = false;
    try {
      collapsed = window.localStorage.getItem('blowhorn-toc-collapsed') === '1';
    } catch (e) { /* private mode: session-only state is fine */ }
    function apply(state) {
      wrap.classList.toggle('toc-collapsed', state);
      btn.setAttribute('aria-expanded', state ? 'false' : 'true');
      if (label) {
        label.textContent = state ? 'Show table of contents' : 'Hide table of contents';
      }
    }
    apply(collapsed);
    btn.addEventListener('click', function () {
      collapsed = !collapsed;
      try {
        window.localStorage.setItem('blowhorn-toc-collapsed', collapsed ? '1' : '0');
      } catch (e) { /* the toggle still works for this page */ }
      apply(collapsed);
    });
  });

  // Collapsible sections in the sidebar tree (layouts/_partials/sidebar-tree.html):
  // each chevron button shows or hides the list it controls.
  ready(function () {
    var folds = document.querySelectorAll('.td-sidebar-fold');
    Array.prototype.forEach.call(folds, function (fold) {
      fold.addEventListener('click', function () {
        var list = document.getElementById(fold.getAttribute('aria-controls'));
        if (!list) {
          return;
        }
        var open = fold.getAttribute('aria-expanded') !== 'true';
        fold.setAttribute('aria-expanded', open ? 'true' : 'false');
        list.hidden = !open;
      });
    });
  });

  // Table of contents scroll awareness:
  // When at the top of the page (y = 0), the "Top of page" link remains hidden
  // even on hover. Once scrolled down, .is-scrolled is added to .docs-toc so
  // the link appears on hover.
  ready(function () {
    var toc = document.querySelector('.docs-toc');
    var topLink = document.querySelector('.td-toc-title__link');
    if (!toc) {
      return;
    }
    var threshold = 100;
    var ticking = false;
    function updateScroll() {
      var scrolled = window.pageYOffset > threshold;
      toc.classList.toggle('is-scrolled', scrolled);
      ticking = false;
    }
    window.addEventListener('scroll', function () {
      if (!ticking) {
        window.requestAnimationFrame(updateScroll);
        ticking = true;
      }
    }, { passive: true });
    updateScroll();

    if (topLink) {
      topLink.addEventListener('click', function (e) {
        e.preventDefault();
        var reduce = false;
        try {
          reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        } catch (err) {}
        window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
        if (window.history && window.history.replaceState) {
          window.history.replaceState(null, '', window.location.pathname + window.location.search);
        }
      });
    }
  });
})();
