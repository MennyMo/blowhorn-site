// The download page (layouts/download.html). Three parts, each on its own:
// the step for this computer's system, the release details, and the Windows
// waitlist form. Without this file the page still works: the Mac step shows,
// every Download goes to the pinned build, and the form posts on its own.

// Step 1 of the hero for this computer's system. Each [data-os-switch] holds
// one child per system ([data-os="mac"], [data-os="windows"]); the Mac child
// shows by default. On Windows the switch shows its Windows child and hides
// the rest. A switch with no child for the detected system is left alone, so
// before the Windows preview ships a Windows visitor keeps the Mac step. Any
// other system (Linux, a phone) keeps the default.
(function () {
  "use strict";

  function detectOs(nav) {
    var platform = (nav.userAgentData && nav.userAgentData.platform) || nav.platform || "";
    var agent = nav.userAgent || "";
    if (/^win/i.test(platform) || /Windows NT/.test(agent)) {
      return "windows";
    }
    if (/^mac/i.test(platform) || /Macintosh/.test(agent)) {
      return "mac";
    }
    return null;
  }

  var os = detectOs(window.navigator || {});
  if (!os || !document.querySelectorAll) {
    return;
  }
  document.querySelectorAll("[data-os-switch]").forEach(function (group) {
    var options = Array.prototype.filter.call(group.children, function (child) {
      return child.hasAttribute("data-os");
    });
    var match = options.some(function (child) {
      return child.getAttribute("data-os") === os;
    });
    if (!match) {
      return;
    }
    options.forEach(function (child) {
      child.hidden = child.getAttribute("data-os") !== os;
    });
  });
})();

// Release details from blowhorn-ai/blowhorn-site's release list on GitHub's
// API (the newest 100 releases, never /releases/latest: this repository
// publishes desktop releases, tags vX.Y.Z, and blowhorn-axi releases, tags
// axi-vX.Y.Z, and "latest" is whichever stable one was created most
// recently).
//
// - The Mac disk image: the release tagged v<version>, the version pinned in
//   data/download.json (#download-status data-version), which is the build
//   every Download on the page fetches. It must be published, not a
//   prerelease, and carry the fixed-name alias (data-asset). Its size fills
//   [data-release="mac-size"] and its date [data-release="mac-date"]. A
//   newer desktop release that is not pinned yet is ignored, so the page
//   never describes a file it does not download.
// - blowhorn-axi: the newest published, non-prerelease release tagged
//   exactly axi-vX.Y.Z (not axi-v1.2.3-tarball). Its version fills
//   [data-release="axi-version"] and its page [data-release="axi-notes"].
//
// Each filled element starts hidden (or with a static fallback, "On npm"),
// so a failed lookup (rate limit, outage, offline) leaves the page as built:
// the static parts already download the pinned build. Never claim "no
// build" on an error.
(function () {
  "use strict";

  var card = document.getElementById("download-status");
  if (!card || !window.fetch) {
    return;
  }
  var repo = card.getAttribute("data-repo");
  var alias = card.getAttribute("data-asset");
  var version = card.getAttribute("data-version");
  var AXI_TAG = /^axi-v(\d+\.\d+\.\d+)$/;
  var RELEASE_PAGE = /^https:\/\/github\.com\//;

  function megabytes(bytes) {
    return Math.max(1, Math.round(bytes / 1048576)) + " MB";
  }

  function publishedOn(iso) {
    var date = new Date(iso);
    if (isNaN(date.getTime())) {
      return null;
    }
    return date.toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });
  }

  function each(name, fn) {
    document.querySelectorAll('[data-release="' + name + '"]').forEach(fn);
  }

  function fill(name, text) {
    each(name, function (node) {
      node.textContent = text;
      node.hidden = false;
    });
  }

  function link(name, href) {
    each(name, function (node) {
      var anchor = node.tagName === "A" ? node : node.querySelector("a");
      if (anchor) {
        anchor.setAttribute("href", href);
      }
      node.hidden = false;
    });
  }

  function assetsOf(release) {
    return Array.isArray(release.assets) ? release.assets : [];
  }

  function showDesktop(release) {
    var assets = assetsOf(release);
    // The file a visitor saves is named after the URL, so the page sizes the
    // versioned disk image (same bytes as the alias) and falls back to the alias.
    var file = assets.find(function (a) {
      return a.name === "Blowhorn-" + version + "-mac-universal.dmg";
    }) || assets.find(function (a) { return a.name === alias; });
    if (file && file.size > 0) {
      fill("mac-size", megabytes(file.size));
    }
    var date = release.published_at ? publishedOn(release.published_at) : null;
    if (date) {
      // No-break spaces keep the date on one line when the facts wrap.
      fill("mac-date", "Published " + date.replace(/ /g, "\u00a0"));
    }
  }

  function showAxi(release) {
    fill("axi-version", "Version " + AXI_TAG.exec(release.tag_name)[1]);
    if (RELEASE_PAGE.test(release.html_url || "")) {
      link("axi-notes", release.html_url);
    }
  }

  fetch("https://api.github.com/repos/" + repo + "/releases?per_page=100", {
    headers: { Accept: "application/vnd.github+json" },
  })
    .then(function (res) {
      if (!res.ok) {
        throw new Error("GitHub answered " + res.status);
      }
      return res.json();
    })
    .then(function (releases) {
      if (!Array.isArray(releases)) {
        throw new Error("GitHub answered with something other than a release list");
      }
      var published = releases.filter(function (r) {
        return r && !r.draft && !r.prerelease && typeof r.tag_name === "string";
      });
      var desktop = published.find(function (r) {
        return r.tag_name === "v" + version &&
          assetsOf(r).some(function (a) { return a.name === alias; });
      });
      var axi = published.find(function (r) { return AXI_TAG.test(r.tag_name); });
      if (desktop) {
        showDesktop(desktop);
      }
      if (axi) {
        showAxi(axi);
      }
    })
    .catch(function () {
      // The static page already downloads the pinned build, so a failed
      // lookup only means no size, date or blowhorn-axi version.
    });
})();

// Windows notify signup on the Windows card, in both of its states (the
// preview listed, or coming soon; layouts/_partials/windows-notify.html):
// the button gives way to the waitlist form (topic "windows", stored
// separately from the newsletter list), and submitting it posts JSON to the
// signup service and shows an inline result, mirroring assets/js/signup.js.
// After a successful signup only the confirmation stays, worded by the
// form's data-done for the card's state. Without JavaScript, or without fetch, the
// toggle stays hidden and the form stays visible: it posts to the service,
// which redirects to a thanks page. An invalid address is caught by the
// browser's own validation, and a failed submission leaves the form and
// the entered address in place.
(function () {
  "use strict";

  var toggle = document.getElementById("windows-notify-toggle");
  var form = document.getElementById("windows-notify-form");
  if (!toggle || !form || !window.fetch) {
    return;
  }
  var status = document.getElementById("windows-notify-status");
  var email = document.getElementById("windows-notify-email");
  var submit = form.querySelector("[type=submit]");
  var done = form.getAttribute("data-done") || "You are on the list!";
  toggle.hidden = false;
  form.hidden = true;
  toggle.addEventListener("click", function () {
    toggle.hidden = true;
    form.hidden = false;
    if (email) {
      email.focus();
    }
  });
  function showError(message) {
    status.textContent = message;
    if (submit) {
      submit.disabled = false;
    }
  }
  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    if (submit) {
      submit.disabled = true;
    }
    var data = {};
    new FormData(form).forEach(function (value, key) {
      data[key] = value;
    });
    fetch(form.action, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(data),
    })
      .then(function (res) {
        return res.json().then(function (body) {
          return { res: res, body: body };
        });
      })
      .then(function (pair) {
        if (pair.res.ok && pair.body.ok) {
          form.reset();
          // The field is gone, so focus moves to the confirmation.
          form.querySelectorAll(".newsletter-row, .caption").forEach(function (node) {
            node.hidden = true;
          });
          status.textContent = done;
          status.focus();
        } else {
          showError((pair.body && pair.body.error) || "Something went wrong. Please try again.");
        }
      })
      .catch(function () {
        showError("Something went wrong. Please try again.");
      });
  });
})();
