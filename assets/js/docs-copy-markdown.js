/* Copy docs page as clean Markdown for AI agents and developer workflows.
   Handles Hugo shortcodes, resolves relative links to absolute URLs,
   integrates llms.txt source metadata, and provides accessible copy feedback. */

(function (root) {
  function resolveRelativeLinks(md, pageUrl) {
    if (!pageUrl) return md;
    let base;
    try {
      base = new URL(pageUrl);
    } catch (_) {
      return md;
    }

    const lines = md.split("\n");
    let inFence = false;
    let fenceChar = "";

    return lines
      .map(function (line) {
        const fenceMatch = line.match(/^\s*(`{3,}|~{3,})/);
        if (fenceMatch) {
          const ch = fenceMatch[1][0];
          if (!inFence) {
            inFence = true;
            fenceChar = ch;
          } else if (ch === fenceChar) {
            inFence = false;
            fenceChar = "";
          }
          return line;
        }
        if (inFence) return line;

        return line.replace(/(!?\[[^\]]*\]\()([^)\s]+)([^)]*\))/g, function (match, prefix, href, suffix) {
          if (/^(?:[a-z][a-z0-9+.-]*:|#|\/\/)/i.test(href)) {
            return match;
          }
          try {
            const resolved = new URL(href, base).toString();
            return prefix + resolved + suffix;
          } catch (_) {
            return match;
          }
        });
      })
      .join("\n");
  }

  function stripHugoShortcodes(md) {
    let out = md;
    // Remove Hugo template comments: {{/* ... */}}
    out = out.replace(/\{\{\/\*[\s\S]*?\*\/\}\}/g, "");
    // Unwrap paired shortcodes keeping inner content: {{< name ... >}}...{{< /name >}}
    out = out.replace(/\{\{[<%]\s*([a-zA-Z0-9_-]+)(?:\s[^%>]*)?[%>]\}\}([\s\S]*?)\{\{[<%]\s*\/\1\s*[%>]\}\}/g, function (_, _name, inner) {
      return inner.trim();
    });
    // Remove standalone shortcodes: {{< name ... >}} or {{% name ... %}}
    out = out.replace(/\{\{[<%][\s\S]*?[%>]\}\}/g, "");
    // Collapse excess blank lines created by stripped shortcodes
    out = out.replace(/\n{3,}/g, "\n\n");
    return out.trim();
  }

  function cleanMarkdown(raw, opts) {
    const options = opts || {};
    const title = (options.title || "").trim();
    const pageUrl = (options.pageUrl || "").trim();
    const llmsUrl = (options.llmsUrl || "").trim();

    let body = stripHugoShortcodes(String(raw || ""));
    body = resolveRelativeLinks(body, pageUrl);

    const hasLeadingH1 = /^#\s+\S/.test(body);
    const headerLines = [];
    if (title && !hasLeadingH1) {
      headerLines.push("# " + title);
    }
    const metaLines = [];
    if (pageUrl) metaLines.push("> Source: " + pageUrl);
    if (llmsUrl) metaLines.push("> LLM docs index: " + llmsUrl);

    const parts = [];
    if (headerLines.length) parts.push(headerLines.join("\n"));
    if (metaLines.length) parts.push(metaLines.join("\n"));
    if (body) parts.push(body);
    return parts.join("\n\n") + "\n";
  }

  function fallbackCopy(text) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    ta.style.pointerEvents = "none";
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try {
      ok = document.execCommand("copy");
    } catch (_) {
      ok = false;
    }
    document.body.removeChild(ta);
    return ok ? Promise.resolve() : Promise.reject(new Error("copy failed"));
  }

  function copyText(text) {
    if (typeof navigator !== "undefined" && navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).catch(function () {
        return fallbackCopy(text);
      });
    }
    return fallbackCopy(text);
  }

  function initCopyMarkdown() {
    if (typeof document === "undefined") return;
    const btn = document.querySelector("[data-copy-markdown]");
    const sourceEl = document.querySelector("[data-copy-markdown-source]");
    if (!btn || !sourceEl) return;

    const labelEl = btn.querySelector("[data-copy-markdown-label]");
    const statusEl = document.querySelector("[data-copy-markdown-status]");
    const defaultLabel = labelEl ? labelEl.textContent : "Copy as Markdown";
    let resetTimer = null;

    btn.addEventListener("click", function () {
      let raw = "";
      try {
        raw = JSON.parse(sourceEl.textContent || '""');
      } catch (_) {
        raw = sourceEl.textContent || "";
      }

      const md = cleanMarkdown(raw, {
        title: btn.getAttribute("data-md-title") || "",
        pageUrl: btn.getAttribute("data-md-url") || window.location.href,
        llmsUrl: btn.getAttribute("data-llms-url") || ""
      });

      if (resetTimer) clearTimeout(resetTimer);
      copyText(md)
        .then(function () {
          btn.setAttribute("data-state", "copied");
          if (labelEl) labelEl.textContent = "Copied!";
          if (statusEl) statusEl.textContent = "Copied page as Markdown.";
          resetTimer = setTimeout(function () {
            btn.removeAttribute("data-state");
            if (labelEl) labelEl.textContent = defaultLabel;
            if (statusEl) statusEl.textContent = "";
          }, 2000);
        })
        .catch(function () {
          btn.setAttribute("data-state", "error");
          if (labelEl) labelEl.textContent = "Copy failed";
          if (statusEl) statusEl.textContent = "Could not copy Markdown to clipboard.";
          resetTimer = setTimeout(function () {
            btn.removeAttribute("data-state");
            if (labelEl) labelEl.textContent = defaultLabel;
            if (statusEl) statusEl.textContent = "";
          }, 2000);
        });
    });
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { cleanMarkdown, stripHugoShortcodes, resolveRelativeLinks };
  }
  if (root) {
    root.__blowhornCopyMarkdown = { cleanMarkdown, stripHugoShortcodes, resolveRelativeLinks };
  }
  if (typeof document !== "undefined") {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", initCopyMarkdown);
    } else {
      initCopyMarkdown();
    }
  }
})(typeof globalThis !== "undefined" ? globalThis : this);
