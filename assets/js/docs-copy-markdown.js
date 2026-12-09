/* Copy Hugo's rendered Markdown, with source links and accessible copy feedback.
   Pages without a Markdown output use the inline source. */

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

    let body = String(raw || "").trim();
    if (!options.rendered) body = stripHugoShortcodes(body);
    body = resolveRelativeLinks(body, pageUrl);

    const heading = body.match(/^#[\t ]+\S[^\n]*/);
    if (heading) body = body.slice(heading[0].length).trimStart();
    const metaLines = [];
    if (pageUrl) metaLines.push("> Source: " + pageUrl);
    if (llmsUrl) metaLines.push("> LLM docs index: " + llmsUrl);

    const parts = [];
    if (heading) parts.push(heading[0].trimEnd());
    else if (title) parts.push("# " + title);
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

  async function loadMarkdown(url) {
    const response = await fetch(url, { mode: "same-origin" });
    if (!response.ok || /^text\/html\b/i.test(response.headers.get("Content-Type") || "")) {
      throw new Error("Could not load the Markdown output");
    }
    const text = await response.text();
    if (!text.trim()) throw new Error("The Markdown output is empty");
    return text;
  }

  async function copyRenderedMarkdown(markdown) {
    if (typeof ClipboardItem === "function" && navigator.clipboard?.write) {
      // Start the write inside the click so browsers that require user activation
      // can accept the content once the Markdown request finishes.
      const data = markdown.then(text => new Blob([text], { type: "text/plain" }));
      try {
        await Promise.all([data, navigator.clipboard.write([new ClipboardItem({ "text/plain": data })])]);
        return;
      } catch (_) {
        await data;
      }
    }
    return copyText(await markdown);
  }

  function initCopyMarkdown() {
    if (typeof document === "undefined") return;
    const btn = document.querySelector("[data-copy-markdown]");
    if (!btn) return;
    const sourceUrl = btn.getAttribute("data-md-source");
    const sourceEl = document.querySelector("[data-copy-markdown-source]");
    if (!sourceUrl && !sourceEl) return;

    const labelEl = btn.querySelector("[data-copy-markdown-label]");
    const statusEl = document.querySelector("[data-copy-markdown-status]");
    const defaultLabel = labelEl ? labelEl.textContent : "Copy as Markdown";
    let resetTimer = null;
    let copying = false;
    let cachedMarkdown;

    btn.addEventListener("click", async function () {
      if (copying) return;
      copying = true;
      if (resetTimer) clearTimeout(resetTimer);
      btn.removeAttribute("data-state");
      if (labelEl) labelEl.textContent = "Copying...";
      if (statusEl) statusEl.textContent = "";
      const options = {
        title: btn.getAttribute("data-md-title") || "",
        pageUrl: btn.getAttribute("data-md-url") || window.location.href,
        llmsUrl: btn.getAttribute("data-llms-url") || "",
        rendered: Boolean(sourceUrl)
      };
      try {
        if (cachedMarkdown) {
          await copyText(cachedMarkdown);
        } else if (sourceUrl) {
          const markdown = loadMarkdown(sourceUrl).then(function (text) {
            cachedMarkdown = cleanMarkdown(text, options);
            return cachedMarkdown;
          });
          await copyRenderedMarkdown(markdown);
        } else {
          await copyText(cleanMarkdown(JSON.parse(sourceEl.textContent), options));
        }
        btn.setAttribute("data-state", "copied");
        if (labelEl) labelEl.textContent = "Copied!";
        if (statusEl) statusEl.textContent = "Copied page as Markdown.";
      } catch (_) {
        btn.setAttribute("data-state", "error");
        if (labelEl) labelEl.textContent = "Copy failed";
        if (statusEl) statusEl.textContent = "Could not load or copy the Markdown.";
      } finally {
        copying = false;
        resetTimer = setTimeout(function () {
          btn.removeAttribute("data-state");
          if (labelEl) labelEl.textContent = defaultLabel;
          if (statusEl) statusEl.textContent = "";
        }, 2000);
      }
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
