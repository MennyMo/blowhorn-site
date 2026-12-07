import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { runInNewContext } from "node:vm";

const require = createRequire(import.meta.url);
const { cleanMarkdown, stripHugoShortcodes, resolveRelativeLinks } = require("./docs-copy-markdown.js");

test("stripHugoShortcodes removes standalone shortcodes and unwraps paired shortcodes", () => {
  const input = [
    "Intro text.",
    "{{< docs-table >}}",
    "Inside table",
    "{{< /docs-table >}}",
    "{{% note %}}Keep this note{{% /note %}}",
    "{{< standalone-widget foo=\"bar\" >}}",
    "{{/* hidden comment */}}",
    "After."
  ].join("\n");

  const out = stripHugoShortcodes(input);
  assert.doesNotMatch(out, /\{\{[<%\/]/);
  assert.match(out, /Inside table/);
  assert.match(out, /Keep this note/);
  assert.match(out, /Intro text\./);
  assert.match(out, /After\./);
});

test("resolveRelativeLinks converts relative links to absolute URLs outside code fences", () => {
  const input = [
    "See [Config](/docs/reference/configuration/#risk-profile) and [Sibling](./other.md).",
    "Keep [External](https://example.com) and [Anchor](#section) untouched.",
    "```markdown",
    "[InCode](/docs/should-stay-relative)",
    "```"
  ].join("\n");

  const out = resolveRelativeLinks(input, "https://blowhorn.ai/docs/how-to/guide/");
  assert.match(out, /\[Config\]\(https:\/\/blowhorn\.ai\/docs\/reference\/configuration\/#risk-profile\)/);
  assert.match(out, /\[Sibling\]\(https:\/\/blowhorn\.ai\/docs\/how-to\/guide\/other\.md\)/);
  assert.match(out, /\[External\]\(https:\/\/example\.com\)/);
  assert.match(out, /\[Anchor\]\(#section\)/);
  assert.match(out, /\[InCode\]\(\/docs\/should-stay-relative\)/);
});

test("cleanMarkdown prepends title, source URL, and llms.txt metadata without duplicating H1", () => {
  const out = cleanMarkdown("Body with [link](/docs/cli/).", {
    title: "Quickstart",
    pageUrl: "https://blowhorn.ai/docs/quickstart/",
    llmsUrl: "https://blowhorn.ai/llms.txt"
  });

  assert.match(out, /^# Quickstart\n\n> Source: https:\/\/blowhorn\.ai\/docs\/quickstart\/\n> LLM docs index: https:\/\/blowhorn\.ai\/llms\.txt\n\nBody with \[link\]\(https:\/\/blowhorn\.ai\/docs\/cli\/\)\.\n$/);

  const withH1 = cleanMarkdown("# Existing Heading\n\nBody.", {
    title: "Existing Heading",
    pageUrl: "https://blowhorn.ai/docs/quickstart/",
    llmsUrl: "https://blowhorn.ai/llms.txt"
  });
  assert.equal((withH1.match(/^# /gm) || []).length, 1);
});

const script = readFileSync(new URL("./docs-copy-markdown.js", import.meta.url), "utf8");
const pageUrl = "https://blowhorn.ai/docs/reference/platforms/actions/";
const table = [
  "# All actions",
  "",
  "| Action | Platform | What it does |",
  "| --- | --- | --- |",
  "| [Read](/docs/reference/platforms/github/#read) | GitHub | Reads a repository |",
  "| [List](/docs/reference/platforms/github/#list) | GitHub | Lists repositories |"
].join("\n");

function mountButton(browser) {
  const attributes = new Map([
    ["data-md-source", "index.md"],
    ["data-md-title", "All actions"],
    ["data-md-url", pageUrl],
    ["data-llms-url", "https://blowhorn.ai/llms.txt"]
  ]);
  const label = { textContent: "Copy as Markdown" };
  const status = { textContent: "" };
  let click;
  const button = {
    getAttribute: name => attributes.get(name),
    setAttribute: (name, value) => attributes.set(name, value),
    removeAttribute: name => attributes.delete(name),
    querySelector: () => label,
    addEventListener: (event, handler) => { click = handler; }
  };
  runInNewContext(script, {
    document: {
      readyState: "complete",
      querySelector: selector => ({
        "[data-copy-markdown]": button,
        "[data-copy-markdown-status]": status
      })[selector]
    },
    URL,
    Blob,
    setTimeout: () => 1,
    clearTimeout: () => {},
    ...browser
  });
  return { click, attributes, label, status };
}

function markdownResponse(text, contentType = "text/markdown") {
  return {
    ok: true,
    headers: new Headers({ "Content-Type": contentType }),
    text: async () => text
  };
}

test("copy button starts a clipboard write and supplies the complete rendered table when it loads", async () => {
  let respond;
  const response = new Promise(resolve => { respond = resolve; });
  const fetch = test.mock.fn(() => response);
  const write = test.mock.fn(async ([item]) => (await item.data).text());
  const ui = mountButton({
    fetch,
    navigator: { clipboard: { write } },
    ClipboardItem: class {
      constructor(items) {
        this.data = items["text/plain"];
      }
    }
  });
  const copy = ui.click();
  assert.equal(fetch.mock.calls[0].arguments[0], "index.md");
  assert.equal(write.mock.calls.length, 1);
  respond(markdownResponse(table));
  await copy;
  const copied = await write.mock.calls[0].result;
  assert.match(copied, /^# All actions\n\n> Source: https:\/\/blowhorn\.ai/);
  assert.equal((copied.match(/^# /gm) || []).length, 1);
  assert.match(copied, /\[Read\]\(https:\/\/blowhorn\.ai\/docs\/reference\/platforms\/github\/#read\)/);
  assert.match(copied, /\[List\]\(https:\/\/blowhorn\.ai\/docs\/reference\/platforms\/github\/#list\)/);
  assert.equal(copied.split("\n").filter(line => line.startsWith("|")).length, 4);
  assert.equal(ui.attributes.get("data-state"), "copied");
});

test("an unavailable Markdown response reports failure and the next click can retry", async () => {
  const fetch = test.mock.fn(async () => markdownResponse(table));
  fetch.mock.mockImplementationOnce(async () => markdownResponse("<html>Fallback page</html>", "text/html"));
  const writeText = test.mock.fn(async () => {});
  const ui = mountButton({ fetch, navigator: { clipboard: { writeText } } });

  await ui.click();
  assert.equal(ui.attributes.get("data-state"), "error");
  assert.equal(ui.label.textContent, "Copy failed");
  assert.equal(writeText.mock.calls.length, 0);

  await ui.click();
  assert.equal(ui.attributes.get("data-state"), "copied");
  assert.equal(fetch.mock.calls.length, 2);
  assert.match(writeText.mock.calls[0].arguments[0], /^\| \[Read\]/m);
});
