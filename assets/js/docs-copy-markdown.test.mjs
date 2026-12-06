import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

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
