// /open/<route>/ (layouts/open.html): hands the page's own Open link
// (#open-app, built from data/app_links.json) to the browser once, so the
// installed desktop app opens on that screen. Nothing is read from the
// address. When the app does not take the link, the page is still in front
// two seconds later (the window did not blur and the page is not hidden),
// and the fallback line says so; it is on the page without JavaScript too.
(function () {
  "use strict";

  var link = document.getElementById("open-app");
  var note = document.getElementById("open-fallback");
  if (!link || link.href.indexOf("blowhorn://") !== 0) {
    return;
  }
  var nav = window.performance && performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
  if (nav && nav.type === "back_forward") {
    return;
  }
  var left = false;
  function gone() {
    left = true;
  }
  window.addEventListener("blur", gone);
  document.addEventListener("visibilitychange", gone);
  window.setTimeout(function () {
    window.removeEventListener("blur", gone);
    document.removeEventListener("visibilitychange", gone);
    if (left || document.visibilityState === "hidden" || (document.hasFocus && !document.hasFocus())) {
      return;
    }
    if (note) {
      note.textContent = "Blowhorn did not open. Install the Blowhorn desktop app, then open this link again.";
    }
  }, 2000);
  window.location.href = link.href;
})();
