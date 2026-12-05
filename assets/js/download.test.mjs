import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

// download.js is a classic script, so each test runs it in a fake page. The
// Windows waitlist tests below use a page with only the Windows card: without
// #download-status the release lookup does nothing, and without a navigator
// the system switch does nothing. The step switch and release lookup tests at
// the end use a page with only those parts. The markup itself is checked on
// the built page by .github/scripts/check_download_page.py (make
// check-download-page).
const source = readFileSync(new URL("./download.js", import.meta.url), "utf8");

const CONFIRMATION = "You are on the list! We will email you when the full Windows release is ready.";
const GENERIC_ERROR = "Something went wrong. Please try again.";

function loadPage({ respond, withFetch = true, done = CONFIRMATION } = {}) {
  const page = { focused: null, posts: [] };

  function node(id, props = {}) {
    const listeners = {};
    return {
      id,
      hidden: false,
      textContent: "",
      addEventListener(type, fn) {
        listeners[type] = fn;
      },
      fire(type, ev = {}) {
        return listeners[type](ev);
      },
      focus() {
        page.focused = this;
      },
      setAttribute(name, value) {
        this[name] = value;
      },
      ...props,
    };
  }

  const toggle = node("windows-notify-toggle", { hidden: true });
  const email = node("windows-notify-email", { value: "major@example.com" });
  const row = node("row");
  const note = node("note");
  const status = node("windows-notify-status");
  const submit = node("submit", { disabled: false });
  const form = node("windows-notify-form", {
    action: "https://api.blowhorn.ai/api/waitlist",
    fields: { email: "major@example.com", topic: "windows", source_page: "/download/", website: "" },
    attributes: done === null ? {} : { "data-done": done },
    resets: 0,
    getAttribute(name) {
      return name in this.attributes ? this.attributes[name] : null;
    },
    reset() {
      this.resets += 1;
    },
    querySelector(selector) {
      assert.equal(selector, "[type=submit]");
      return submit;
    },
    querySelectorAll(selector) {
      assert.equal(selector, ".newsletter-row, .caption");
      return [row, note];
    },
  });
  const byId = { [toggle.id]: toggle, [form.id]: form, [email.id]: email, [status.id]: status };

  class FormData {
    constructor(f) {
      this.entries = Object.entries(f.fields);
    }
    forEach(fn) {
      this.entries.forEach(([key, value]) => fn(value, key));
    }
  }

  function fetch(url, init) {
    page.posts.push({ url, init });
    return respond();
  }

  const window = withFetch ? { fetch } : {};
  const context = vm.createContext({
    window,
    fetch,
    FormData,
    document: { getElementById: (id) => byId[id] || null },
  });
  vm.runInContext(source, context);
  return { page, toggle, form, email, row, note, status, submit };
}

function reply(ok, body) {
  return () => Promise.resolve({ ok, json: () => Promise.resolve(body) });
}

const settle = () => new Promise((resolve) => setImmediate(resolve));

test("with JavaScript the button shows and the form waits behind it", () => {
  const { toggle, form } = loadPage({ respond: reply(true, { ok: true }) });
  assert.equal(toggle.hidden, false);
  assert.equal(form.hidden, true);
});

test("the button gives way to the form and focus moves to the field", () => {
  const { page, toggle, form, email } = loadPage({ respond: reply(true, { ok: true }) });
  toggle.fire("click");
  assert.equal(toggle.hidden, true);
  assert.equal(form.hidden, false);
  assert.equal(page.focused, email);
});

test("a successful signup leaves only the confirmation and focuses it", async () => {
  const { page, toggle, form, row, note, status, submit } = loadPage({ respond: reply(true, { ok: true }) });
  toggle.fire("click");
  let prevented = false;
  form.fire("submit", { preventDefault: () => (prevented = true) });
  await settle();

  assert.equal(prevented, true);
  assert.equal(page.posts.length, 1);
  assert.equal(page.posts[0].url, form.action);
  assert.deepEqual(JSON.parse(page.posts[0].init.body), form.fields);
  assert.equal(form.resets, 1);
  assert.equal(row.hidden, true);
  assert.equal(note.hidden, true);
  assert.equal(form.hidden, false, "the status line lives in the form, so the form stays");
  assert.equal(status.textContent, CONFIRMATION);
  assert.equal(page.focused, status);
  assert.equal(submit.disabled, true);
});

test("the confirmation is the card state's own wording, with a plain fallback", async () => {
  const soon = "You are on the list! We will email you when Blowhorn for Windows is ready.";
  for (const [done, expected] of [[soon, soon], [null, "You are on the list!"]]) {
    const { toggle, form, status } = loadPage({ respond: reply(true, { ok: true }), done });
    toggle.fire("click");
    form.fire("submit", { preventDefault() {} });
    await settle();
    assert.equal(status.textContent, expected);
  }
});

test("the submit button is disabled while the signup is in flight", () => {
  const { toggle, form, submit } = loadPage({ respond: () => new Promise(() => {}) });
  toggle.fire("click");
  form.fire("submit", { preventDefault() {} });
  assert.equal(submit.disabled, true);
});

test("a rejected signup keeps the field and shows the service's error", async () => {
  const { page, toggle, form, email, row, note, status, submit } = loadPage({
    respond: reply(false, { ok: false, error: "Enter a valid email address." }),
  });
  toggle.fire("click");
  form.fire("submit", { preventDefault() {} });
  await settle();

  assert.equal(status.textContent, "Enter a valid email address.");
  assert.equal(row.hidden, false);
  assert.equal(note.hidden, false);
  assert.equal(form.resets, 0, "the entered address stays for a retry");
  assert.equal(page.focused, email);
  assert.equal(submit.disabled, false);
});

test("a network failure keeps the field and shows the generic error", async () => {
  const { toggle, form, row, status, submit } = loadPage({ respond: () => Promise.reject(new Error("offline")) });
  toggle.fire("click");
  form.fire("submit", { preventDefault() {} });
  await settle();

  assert.equal(status.textContent, GENERIC_ERROR);
  assert.equal(row.hidden, false);
  assert.equal(form.resets, 0);
  assert.equal(submit.disabled, false);
});

test("without fetch the button stays hidden and the form stays visible", () => {
  const { toggle, form } = loadPage({ withFetch: false });
  assert.equal(toggle.hidden, true);
  assert.equal(form.hidden, false);
});

// The step switch and the release lookup, in a fake page holding only their
// parts: two [data-os-switch] groups and the [data-release] slots.
function element(attrs = {}, props = {}) {
  return {
    attrs: { ...attrs },
    hidden: "hidden" in attrs,
    textContent: "",
    tagName: "LI",
    hasAttribute(name) {
      return name in this.attrs;
    },
    getAttribute(name) {
      return name in this.attrs ? this.attrs[name] : null;
    },
    setAttribute(name, value) {
      this.attrs[name] = value;
    },
    querySelector() {
      return null;
    },
    ...props,
  };
}

function loadStepsPage({ nav = {}, windowsStep = true, respond, version = "3.0.4" } = {}) {
  const option = (os) => element(os === "mac" ? { "data-os": os } : { "data-os": os, hidden: "" });
  const step = { children: windowsStep ? [option("mac"), option("windows")] : [option("mac")] };
  const line = { children: [option("mac"), option("windows")] };
  const anchor = element({ href: "https://github.com/blowhorn-ai/blowhorn-site/releases" }, { tagName: "A" });
  const slots = {
    "mac-size": element({ "data-release": "mac-size", hidden: "" }),
    "mac-date": element({ "data-release": "mac-date", hidden: "" }),
    "axi-version": element({ "data-release": "axi-version" }),
    "axi-notes": element({ "data-release": "axi-notes", hidden: "" }, { tagName: "SPAN", querySelector: () => anchor }),
  };
  slots["axi-version"].textContent = "On npm";
  const card = element({ "data-repo": "blowhorn-ai/blowhorn-site", "data-asset": "Blowhorn-mac.dmg", "data-version": version });
  const requests = [];
  function fetch(url, init) {
    requests.push({ url, init });
    return respond ? respond() : new Promise(() => {});
  }
  const document = {
    getElementById: (id) => (id === "download-status" ? card : null),
    querySelectorAll(selector) {
      if (selector === "[data-os-switch]") {
        return [step, line];
      }
      const name = /^\[data-release="([a-z-]+)"\]$/.exec(selector);
      assert.ok(name, `unexpected selector ${selector}`);
      return slots[name[1]] ? [slots[name[1]]] : [];
    },
  };
  vm.runInContext(source, vm.createContext({ window: { fetch, navigator: nav }, fetch, document }));
  const shown = (group) => group.children.filter((c) => !c.hidden).map((c) => c.getAttribute("data-os"));
  return { step, line, slots, anchor, requests, shown };
}

const WINDOWS_CHROME = { userAgentData: { platform: "Windows" }, platform: "Win32", userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" };
const MAC_SAFARI = { platform: "MacIntel", userAgent: "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0)" };

test("a Windows visitor sees the Windows step and the Windows line", () => {
  const { step, line, shown } = loadStepsPage({ nav: WINDOWS_CHROME });
  assert.deepEqual(shown(step), ["windows"]);
  assert.deepEqual(shown(line), ["windows"]);
});

test("Windows is found without client hints, from the platform or the user agent", () => {
  for (const nav of [{ platform: "Win32", userAgent: "" }, { platform: "", userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" }]) {
    const { step, shown } = loadStepsPage({ nav });
    assert.deepEqual(shown(step), ["windows"]);
  }
});

test("before the Windows preview a Windows visitor keeps the Mac step", () => {
  const { step, line, shown } = loadStepsPage({ nav: WINDOWS_CHROME, windowsStep: false });
  assert.deepEqual(shown(step), ["mac"], "the step has no Windows option, so nothing changes");
  assert.deepEqual(shown(line), ["windows"], "the line under the panel points to the waitlist");
});

test("a Mac visitor, and any other system, keep the default Mac step", () => {
  for (const nav of [MAC_SAFARI, { platform: "Linux x86_64", userAgent: "Mozilla/5.0 (X11; Linux x86_64)" }, { platform: "iPhone", userAgent: "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)" }, {}]) {
    const { step, line, shown } = loadStepsPage({ nav });
    assert.deepEqual(shown(step), ["mac"]);
    assert.deepEqual(shown(line), ["mac"]);
  }
});

const MiB = 1048576;
function desktop(tag, extra = {}) {
  const version = tag.replace(/^v/, "");
  return {
    tag_name: tag,
    draft: false,
    prerelease: false,
    published_at: "2026-12-05T09:00:00Z",
    html_url: `https://github.com/blowhorn-ai/blowhorn-site/releases/tag/${tag}`,
    assets: [
      { name: "Blowhorn-mac.dmg", size: 274 * MiB },
      { name: `Blowhorn-${version}-mac-universal.dmg`, size: 262 * MiB },
      { name: "SHA256SUMS.txt", size: 200 },
    ],
    ...extra,
  };
}
function axi(tag, extra = {}) {
  return { tag_name: tag, draft: false, prerelease: false, html_url: `https://github.com/blowhorn-ai/blowhorn-site/releases/tag/${tag}`, assets: [], ...extra };
}
const list = (releases) => () => Promise.resolve({ ok: true, json: () => Promise.resolve(releases) });

test("the lookup reads the release list, never /releases/latest", () => {
  const { requests } = loadStepsPage();
  assert.equal(requests.length, 1);
  assert.equal(requests[0].url, "https://api.github.com/repos/blowhorn-ai/blowhorn-site/releases?per_page=100");
});

test("the pinned desktop release fills the size and date, and the newest axi release its version", async () => {
  const { slots, anchor } = loadStepsPage({
    respond: list([
      axi("axi-v1.32.0", { draft: true }),
      axi("axi-v1.31.9", { prerelease: true }),
      axi("axi-v1.31.9-tarball"),
      desktop("v3.0.5"),
      { tag_name: "windows-v3.0.4", draft: false, prerelease: false, assets: [] },
      desktop("v3.0.4"),
      axi("axi-v1.31.8"),
      axi("axi-v1.31.7"),
    ]),
  });
  await settle();
  assert.equal(slots["mac-size"].textContent, "262 MB", "the versioned disk image of v3.0.4, not v3.0.5's");
  assert.equal(slots["mac-size"].hidden, false);
  assert.match(slots["mac-date"].textContent, /^Published [^ ]+$/, "no plain space inside the date, so it never breaks");
  assert.equal(slots["mac-date"].hidden, false);
  assert.equal(slots["axi-version"].textContent, "Version 1.31.8");
  assert.equal(slots["axi-notes"].hidden, false);
  assert.equal(anchor.getAttribute("href"), "https://github.com/blowhorn-ai/blowhorn-site/releases/tag/axi-v1.31.8");
});

test("a newer desktop release that is not pinned yet is never described", async () => {
  const { slots } = loadStepsPage({ respond: list([desktop("v3.0.5")]) });
  await settle();
  assert.equal(slots["mac-size"].hidden, true);
  assert.equal(slots["mac-date"].hidden, true);
});

test("the pinned release without the disk image alias is not described", async () => {
  const { slots } = loadStepsPage({ respond: list([desktop("v3.0.4", { assets: [{ name: "Blowhorn-3.0.4-mac-universal.dmg", size: MiB }] })]) });
  await settle();
  assert.equal(slots["mac-size"].hidden, true);
});

test("an axi release page off GitHub is not linked, but its version still shows", async () => {
  const { slots, anchor } = loadStepsPage({ respond: list([axi("axi-v1.31.8", { html_url: "javascript:alert(1)" })]) });
  await settle();
  assert.equal(slots["axi-version"].textContent, "Version 1.31.8");
  assert.equal(slots["axi-notes"].hidden, true);
  assert.equal(anchor.getAttribute("href"), "https://github.com/blowhorn-ai/blowhorn-site/releases");
});

test("a failed lookup leaves the page as built", async () => {
  for (const respond of [
    () => Promise.reject(new Error("offline")),
    () => Promise.resolve({ ok: false, status: 403, json: () => Promise.resolve({}) }),
    list({ message: "not a list" }),
  ]) {
    const { slots } = loadStepsPage({ respond });
    await settle();
    assert.equal(slots["mac-size"].hidden, true);
    assert.equal(slots["mac-date"].hidden, true);
    assert.equal(slots["axi-version"].textContent, "On npm");
    assert.equal(slots["axi-notes"].hidden, true);
  }
});
