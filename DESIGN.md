# Blowhorn site design rules

The brand-wide design language (principles, colour, type, liquid glass, platform logos, the mascot) lives in `internal/DESIGN.md` in the product repository (private, so it is named rather than linked). This file is the one written source for the site's own rules below; the product page links here and does not repeat them.

## Whitespace and rhythm

Whitespace separates ideas. A title never touches its content, and sections never run together. On the site these rules live in one token block at the end of `assets/css/site.css` ("Whitespace and rhythm"), with the current values set in `assets/css/calm.css`; shared classes (`.section`, `.agent-section`, `.compare-section`, `.brand-section`, `.section-head`, `.page-head`, `.section-body`, `.grid`, `.card`) read the tokens, so spacing is structural, never a per-page patch.

| Token | Mobile | Desktop (>= 900px) | Use |
|---|---|---|---|
| `--head-gap` | 40px | 56px | Section head (or bare h2) to its content, minimum; also the gap between stacked sections |
| `--eyebrow-gap` | 12px | 12px | Label to heading |
| `--intro-gap` | 16px | 16px | Heading to its intro paragraph |
| `--grid-gap` | 24px | 32px | Card grid gutters |
| `--stack-gap` | 16px | 16px | Stacked items (FAQ, lists) |
| `--card-pad` | 28px | 36px | Card padding |
| `--text-measure` | 64ch | 64ch | Paragraph line length (running text only; see Tables and wide content) |

Rules:

- Never let a title touch its content: heading-to-content is at least `--head-gap` (40px mobile, 56px desktop). Wrap the title and intro in `.section-head`; whatever follows gets the gap automatically.
- Sections have no block padding (`.section`, `.agent-section`, `.compare-section`, `.brand-section`, `.pricing-section`, `.pp-section`). A section that follows other content gets one `--head-gap` of top margin instead, so stacked sections sit one head gap apart on every page and never touch (20 Nov 2026, section padding left too much whitespace). Hero blocks carry no bottom margin; the section after them supplies the gap. There is no `--section-y` token.
- Separate sections with whitespace only; no hairline divider between neighboring sections (calm refresh, 19 Nov 2026). Glass panels that are their own section keep their inner padding and take the same one head gap of air. Use background shifts only where a section is a distinct moment (CTA, the Major); a tinted band pads its own content by `--head-gap`.
- In-page anchors land at the section top: html `scroll-padding-top` clears the sticky header, so sections need no `scroll-margin-top`.
- Keep paragraphs at or under `--text-measure` (about 60-68 characters). Section heads max out at 44rem.
- Cards get `--card-pad` on every side and `--grid-gap` between them. Don't shrink either to fit more in; cut copy instead.
- Never hard-code a margin or padding in px on a page template. Add or reuse a token.
- Check 1280, 390 and 320 widths, light and dark, before merging.

## Tables and wide content

The measure bounds running text, not the column. Source: "Data tables" and "Line length" in `assets/css/site.css`, `layouts/_markup/render-table.html`.

- **Docs frame.** Docs pages (`body.docs`) frame the header, the docs shell and the footer in `--measure-docs` (1440px) instead of `--measure` (1120px): the shell is three columns (sidebar, content, contents rail), so at 1440px the content column is about 850px, not 530px. Header, sidebar and footer share one left edge.
- **Fluid prose.** A docs column is `.prose.prose-fluid`: it takes its whole grid track. Paragraphs, lists, quotes, headings and the section index keep `--text-measure`; tables, code cards, figures and card grids use the full column. Use `.prose-fluid` for any other column that mixes prose with wide content; never cap a whole column at the paragraph measure.
- **Data tables.** Every Markdown table renders inside `.table-scroll` (a keyboard-focusable group) with one look: 14/20 type, semibold header in `--ink-wordmark`, a hairline under each row, first column flush with the text. Docs tables span the column. In a three-plus-column docs table each description column (one after the key whose cells average 40 characters or more, else the one with the most text; tagged `table-desc` by the render hook, wherever it sits) keeps a 12rem floor (about 26 characters a line; two of them still fit beside a tool name at 1440px), so a table that must scroll never collapses it to a word a line.
- **The key column fits its content.** A docs table's first column (the tool, flag or field each row is about) is as wide as its widest cell and no wider; the table's spare width goes to the columns after it. A prose key wraps at `--table-key-cap` (14rem), so it cannot dominate a narrow screen; an identifier never wraps, so a key column is never narrower than its longest identifier, and an identifier key is never cut or spilled to meet the cap (below 640px the whole table scrolls, key included). Column headers are short labels and stay on one line; a description header may wrap. The render hook puts each key in a `.table-key` block (as wide as its content, capped, never under its longest unbreakable run).
- **Identifiers never split.** Code in a docs table cell does not wrap; a table too wide for its column scrolls inside its wrapper. Code in other tables (the field manual's commands) breaks only at its spaces. Inline code and running text use `overflow-wrap: break-word`, never `anywhere`: they break inside a token only when it cannot fit on a line of its own, and they never shrink a table or flex column's minimum width.
- **Scroll affordance.** While a table has more to one side, that edge fades out (a mask driven by the wrapper's scroll position, so it reads on light, dark and the dark glow). A table that fits shows no fade, and a focused table drops it so the focus ring shows whole. From 640px a docs table's first column is sticky: it takes the page surface and a neutral column rule only once the table has scrolled. On a phone the whole table scrolls. Browsers without scroll-driven animations get the same scrolling table without the fade or sticky column.
- `make check-docs-layout` (in `make check`) measures every docs page in headless Chrome at real screen sizes (1440x900, 1024x768, 768x1024, 375x812, 320x568) and fails a sideways page scroll, a wrapped identifier in a table, a table narrower than its column, a key column wider than its widest cell (a prose key counted at 14rem, an identifier in full) or a key spilling over its column, a paragraph without a measure, or a 1440px column under 800px or out of line with the header.

## Docs navigation on narrow screens

A reader who lands on a docs page sees the page first. Source: "Docs menu" and "On this page, inline" in `assets/scss/_styles_project.scss`, `layouts/_partials/sidebar-tree.html`, `layouts/_partials/docs-toc-inline.html`, `assets/js/docs-toggle.js`.

- **One breakpoint.** The docs shell stacks into one column below 992px, and the section nav follows that same breakpoint (Docsy's own is 768px, which put about forty links above the article at 768 to 991px).
- **Docs menu.** Below 992px the sidebar is one row: the search field, always visible, and an outline "Docs menu" button with a chevron. The button's visible text is its name; it carries `aria-expanded` and `aria-controls`. Opened, the nav is a bounded panel (at most 70vh) under the row that scrolls on its own, with the current page scrolled into view; Escape closes it and returns focus to the button. From 992px the nav is always in the sidebar and the button is gone.
- **On this page.** The contents rail shows from 1280px. Below that, the same list is a closed `<details>` disclosure under the page title and lead (a list, not a second nav landmark); following a link closes it. Article pages carry it; the docs landing, a hub of cards, does not.
- Controls use the page's tokens: 40px minimum height, `--line-strong` edge, `--radius-md`, `--surface`, the focus ring (`--focus-ring`), the docs sidebar's 14/20 text size at weight 600, and the one docs chevron (the `docs-chevron` mixin, shared with the sidebar's section folds).
- `make check-docs-layout` fails when the article title starts below the top half of the first screen at any width, when the nav is open on load or the button is missing or off the search row below 992px (or the reverse from 992px), when the inline contents are missing below 1280px or show beside the rail, and when, below 992px, the opened menu is taller than 80% of the screen, marks or shows no current page, or does not close on Escape with focus back on its button. It measures every docs page at real screen sizes (1440x900, 1024x768, 768x1024, 375x812, 320x568).

## Cards

**Calm look (Lee, 19 Nov 2026).** `assets/css/calm.css` renders every dealt card (`.card`, `.proof-card`, `.machines-card` with a variant class) in one quiet look: the raised surface, a hairline edge, a 24px radius, more padding, and on hover a stronger edge and the soft glass shadow. The variant classes are still dealt by the rules below, so the deal and its checks keep working, but the art, icon and headline carry the emphasis, not the fill. The light page has no ambient gradient field; dark mode keeps one slow teal glow. The rules below describe the variant system calm.css sits on.

Two rules, from the owner's order of 2 Nov 2026:

1. **No stripe on one edge.** A card, callout, quote, table row or panel never carries a coloured stripe on one side: no `border-left` or `border-right` (or inline start or end) in a colour, no inset shadow down one side, no `::before` bar, and no hard offset shadow (an outer shadow with no blur pushed off one or two edges, the retired `shadow-pop` sticker that the Download button and the Major card wore; Lee, 2 Nov 2026). Depth is the soft `--glass-shadow`. A card keeps an even border on all sides, or none. Emphasis comes from the eyebrow label, the type and the fill. Neutral 1px column rules, the selected-tab mark and checkmarks are structure, not stripes.
2. **No single generic card.** Pick the variant by what the content is. No two cards in the same row share a variant, and no card shares one with the card directly above it, at any width the grid is shown at: a 3-column grid that drops to 2 columns on a tablet and 1 on a phone has to hold at all three.

The variants live once, in `assets/css/cards.css`. The same file is published unminified at `/assets/brand/cards.css` for tells.blowhorn.ai. `.card` (padding, radius, gaps) stays the structural base in `site.css`; a variant only sets the look.

How a grid gets its variants:

- **A loop** calls `layouts/_partials/card-variant.html` with the card's index, the grid (`"grid" "grid-3"`, or `"cols"` with every column count it shows), the number of cards (`"n"`, required) and, if the default does not fit the content, the variants in order of preference. `card-deal.html` deals them card by card: each card takes the first variant that no card in its row and not the card above it holds, at any of those widths, and the build fails when the variants run out. A grid that shows 3 or 4 across needs four variants once it has a second row.
- **A grid class** that holds cards lists its column counts in `card-deal.html`, so keep that map in step with the CSS. Card grids use fixed breakpoints, not `auto-fill`, so the counts are known.
- **A filter** that hides cards (`resources.js`, `action-filter.js`) hands the variants out again: the grid prints its deal as `data-card-deal`, and `assets/js/card-deal.js` gives its first k entries to the k visible cards after each change (the deal for fewer cards is always the start of the deal for more). Load the filter through `layouts/_partials/filter-script.html`.
- **Docs cards** come from the synced Markdown without a variant; `layouts/_partials/docs-content.html` deals each grid of them for the columns its container shows. Two grids are dealt by content instead: the start list (Install on paper, the featured item; platforms on dispatch) and the quadrants (Reference on dispatch, Explanation on stamp). `card-deal.html` still checks an explicit deal: one variant per card, a known variant, and the neighbour rule at every width, or the build fails.
- **A hand-written grid** names each card's variant; or, better, calls the helper with literal indexes; check it at every width the grid shows. Count only the cards drawn: collect a filtered list first, then range over it.

Paper and Dispatch keep one palette in both themes, so they also set `--ink`, `--ink-muted`, `--link`, `--line` and `--surface-tint` for everything inside them. A component rule that reads those tokens stays legible inside either card without a per-variant override. A card link's round arrow chip fills with `--card-chip`, which defaults to `--surface-tint`; Field, whose own fill is that tint, sets it to `--surface` so the chip still shows.

| Class | Name | Use for | Fill | Edge | Text (light / dark) | Contrast |
|---|---|---|---|---|---|---|
| `card-paper` | Field order | Major's voice, testimonials, the one featured item in a section | cream in both themes | 1.5px near-black, no shadow | near-black ink, charcoal muted | ink 15.2:1, muted 8.6:1 in both themes |
| `card-dispatch` | Dispatch | developer notes, API and JSON facts, commands | near-black in both themes | 1px dashed teal-shade (#008F80) | cream ink, mint muted, teal-bright mono `>` label | ink 15.2:1, muted 12.1:1, label 8.5:1 |
| `card-stamp` | Stamp | facts, stats, guarantees, proof points, compliance | none (the page shows through) | 2px ink (1px border plus a 1px inset ring, so the box matches the other variants); label boxed in mono caps | ink, ink-muted | 16.3:1 and 5.6 / 7.2:1 for muted; edge 16.3:1 |
| `card-field` | Field | feature and explanation grids, the common case | surface-tint | none; the hover edge is line-strong | ink, ink-muted | 14.2 / 12.4:1 ink; 4.9 / 5.5:1 muted |
| `card-plain` | Plain | secondary lists, link lists, low emphasis | none | 1px line-strong on all sides | ink, ink-muted | 16.3 / 16.3:1 ink; 5.6 / 7.2:1 muted; edge 3.7 / 4.4:1 |
| `card-glass` | Glass | one floating surface over content: a menu, the header, a hero. Also the `.glass` panel class. Never on a grid | liquid glass (sheen, blur, rim) | rim highlight, no solid edge | ink, ink-muted | 16.0 / 15.0:1 ink; 5.5 / 6.6:1 muted |

Ratios are WCAG 2.1 for the pair named, computed for light and dark. Two edges are deliberate:

- **Paper in dark mode** keeps a near-black outline on a near-black page, so the edge you see is the cream fill against the page (15.2:1).
- **Plain uses line-strong, not `--line`.** `--line` is 1.4:1 on white, under the 3:1 a UI boundary needs.

Do:

- Pick the variant by content, then check every card in its row and the card above it at 390, 820 and 1440px.
- Give every card link the same hover: a 2px lift and a stronger edge, no glow. Nothing moves under reduced motion.
- Let a featured item be paper, and let one stat row be stamps.
- Let a featured item stand out by fill and type, never by a stripe.

Don't:

- Draw a stripe on one edge, on a card, a quote, a table row or a callout.
- Give a button, card or tile a hard offset shadow (`4px 4px 0 0`); a primary button stands out by its teal fill and gloss.
- Put the same variant on two cards in a row or on a card and the one above it, or make a whole grid one variant.
- Put glass on a grid of cards, or on anything that is not a floating surface.
- Hard-code a card's colours in a template: add a variant, or use an existing one.

Live specimen: /brand/#cards.

## Install call to action

- Every install link says "Download" and comes from `layouts/_partials/download-button.html` (kind primary, secondary or text). The header's is always secondary.
- A view has one teal primary (`.button-primary`) in its main content. A free check is a text link; a second action is an outline button.
- `make check-install-cta` (in `make check`) fails a second primary or an old label. Docs are skipped; the home page is pending its rebuild (#418).
- `/download/`: the extension's "Add to browser" (setup step 2) is the only primary. Every Download (step 1, the Mac and Windows cards, the Windows pointers ZIP in `static/downloads/`), the CLI and blowhorn-axi links and the bookmarklet are outline buttons. The Windows app card follows `data/download.json`: with its `windows` field it lists the preview (a boxed "Preview" badge, an outline Download straight to the installer with its name and size, links to the install guide and the `.sha256`, then the outline "Notify me of the full release"); without it, it is the muted coming-soon card with only the notify button. Either way the waitlist form's submit is a form button, not a page call to action. See "Download page" below.

## Download page

`/download/` (`layouts/download.html`) reads top to bottom as: get it, then everything else.

1. **The hero** is the title, one line, and the two setup steps on one glass panel: step 1 the app, step 2 the browser extension (the page's one primary). Side by side from 820px, divided by a neutral column rule; stacked below that, with the icon above each step on a phone.
2. **Step 1 is picked for the visitor's computer.** It shows the Mac (and does with no script); `download.js` shows the Windows preview instead to a Windows visitor, only when the page has one. Under the panel one line points to every platform, or, before the preview, to the Windows waitlist. Never guess a download the page does not carry.
3. **Every platform** is one card per platform. A card is a head (icon, title, facts), one sentence, and a file row: the requirement and the file's facts on the left, its outline Download on the right, between two hairlines. Links (release notes, checksums, install guide) close the card, at its foot.
4. **Tools** are the Blowhorn CLI and blowhorn-axi side by side, each with its eyebrow, its facts, one terminal card and its requirement, button and links at the foot. The bookmarklet and the Windows pointers each span a row below, in two halves: the copy, then the video or the file row.
5. **What you need** closes the page with the exact requirement sentence.

Facts (version, size, date) are one muted caption line joined by middle dots; a wrapped line ends on a dot, never starts with one, and a fact the script has not filled yet takes no space. Statuses such as "Preview" are a boxed mono badge, never a pill. Every card states its own minimum (`.download-req`). The page has no section navigation; the line under the hero is the only jump. `make check-download-page` checks the built structure.

## Concision

Say less, more clearly. Turn the verbosity dial down a notch from your first draft.

- One idea per sentence. Cut a sentence before you add one.
- Section intros are 2 sentences or fewer. Card bodies are about 30 words or fewer.
- Cut redundant clauses, filler ("that is what lets you", "as many as you need"), and doubled examples. One example beats three.
- Keep facts, guardrail wording and SEO terms; cut the padding around them. Don't shorten legal text substantively.
- No em dashes. No period at the end of a section title.

## PR checklist: whitespace, cards and concision

- [ ] Every heading has at least `--head-gap` before its content; nothing touches
- [ ] New sections use the shared section and `.section-head` classes, not page-specific spacing
- [ ] Sections are clearly separated (whitespace, then divider or background shift if needed)
- [ ] Paragraphs stay within `--text-measure`; cards use `--card-pad` and `--grid-gap`
- [ ] Tables, code and figures use the full column (`.prose-fluid`); no identifier in a table wraps; wide tables scroll inside `.table-scroll`
- [ ] Docs pages: the article title is on the first screen at 320 to 1440px; the Docs menu and On this page disclosures work by keyboard
- [ ] No coloured stripe on one edge of a card, callout, quote, table row or panel, and no hard offset shadow; no two cards in a row, and no card and the one above it, share a card variant, at any width the grid shows
- [ ] Checked at 1280, 390 and 320 px, light and dark
- [ ] One teal primary per view; install links come from `download-button.html` and say "Download"
- [ ] Intros <= 2 sentences, card bodies <= ~30 words, one idea per sentence
- [ ] No em dashes; no trailing periods on section titles

## Code and commands

Rule (Lee, 12 Oct 2026): **anywhere the site shows a command a reader might run, it can be copied in one click.** Source: `layouts/_partials/code-card.html`, `layouts/_markup/render-codeblock.html`, `assets/js/code-card.js` and the "Terminal code card" section of `assets/css/site.css`.

1. **Every code block is a terminal code card:** title bar with three dots, a file or `terminal` label, a language pill and a Copy button, in a window that is light in light mode and near-black in dark mode (a window, not a card variant; see Cards). Docs fences get it through the render hook; layouts call the partial.
2. **Declare the language.** Each card names the language of its actual content (`bash`, `markdown`, `json`, `toml`, `yaml`...) so Chroma highlights it with the brand token colours. Markdown front matter is highlighted as YAML.
3. **Prompts and output are never copied.** Shell cards draw a `$` before each command line (not before comments, blank lines or continuation lines) as an unselectable element that copy drops. Untyped or `text` fences are sample output: labelled `output`, muted, no copy button.
4. **Inline commands in prose** (`blowhorn ...` in backticks) get a small copy button after them. A layout marks any other inline command with `data-copy` (`<code data-copy>npx blowhorn-axi</code>`), since the script cannot tell it from a name. Commands with placeholders such as `<url>` are not copyable; show them in a card with the placeholder explained instead.
5. **Accessible:** the copy button is a real button with an `aria-label`, reachable by keyboard, and "Copied" is announced through an `aria-live` region. Code scrolls horizontally rather than wrapping; it must work at 320px.
6. **No third-party scripts** for highlighting or copy: Hugo's built-in Chroma with class output, and a small local script.

## Interface art

The miniature product UI in the Product menu and the homepage "Ways in" section is one partial, `layouts/_partials/interface-art.html` (styles under "Interface art" in `assets/css/site.css`). It is drawn from the real surfaces, never invented:

- **Desktop app** copies the console: lights at the top of the left rail (hidden-inset title bar, no URL bar), the Crowhorn and wordmark, "+ New activity", the five places (Dashboard, Activity, Profiles, Performance, Posture) and the "on watch" status line, beside Activity's Upcoming list. Sources in the product repository: `desktop/src/renderer/console/ConsoleRail.tsx`, `places.ts` and `desktop/src/ui/PlatformIcon.tsx`. When the app's rail or vocabulary changes, update the art.
- **Web app** and **Chrome extension** share a Chrome-on-Mac frame (`interface-art-browser.html`): lights at the far left of the tab strip, back/forward/reload, the omnibox, a bookmarks bar; the extension adds the pinned Blowhorn icon.
- Platform marks are the app's monoline marks (`interface-art-mark.html`), not filled brand logos. App labels say "activity", never "post".
- The menu's narrow rows draw the art at 92px; a container query in the same CSS keeps each piece legible there. Check both widths, light and dark.

## Home scroll reveals

On the Signal home page, each `section.section` below the hero settles in once as it scrolls into view. `assets/js/home-reveal.js` (Motion, bundled the same way as `assets/js/ai-cards.js`) fades the eyebrow, the headline and the lede in a short stagger, about 0.08s apart, then the body a beat later. Each piece moves from opacity 0 and a 20px rise to rest in about 0.65s, ease `0.2, 0.7, 0.2, 1`. Transform and opacity only. The script does not animate `.iface-art`; `ai-cards.js` owns that.

The hidden start is set by the script, never by CSS. With JavaScript off, or with `prefers-reduced-motion: reduce`, every section is fully visible and nothing moves. Anything already in the viewport when the script runs stays visible, so the hero and the first screen do not flash. A hash target (`#platforms`, `#how`, `#trust`, `#download`, or any other id in a section) or focus inside a hidden section shows that section at once, with no animation. Content stays in the accessibility tree.

## Mascot consistency

Mascot art comes from the product repository's locked style (`marketing/cast/major-blowhorn/STYLE-LOCKED.md` and `consistency.md` there: one locked prompt, reference images, no text in the art). The oil-painting process that used to be described here is historical; never start a new scene from it. On the site:

- Use the official art in `static/assets/brand/mascot/`; one character per page, and only Major and the General speak, in a speech bubble below.
- Lore art for /major/ lives in `static/assets/brand/mascot/lore/` as WebP with alt text.

## Speech bubbles

Every bubble uses `layouts/_partials/bubble.html`; styles are under "Speech bubble" in `assets/css/site.css`. The body and tail are one silhouette with one continuous outline. Never draw a tail as its own stroked shape. Tails: `left`, `right`, `top`, `bottom`, or `auto` (bottom on narrow screens, left from 720px). The live specimen is on /brand/#bubbles.

| Variant | Use for | Fill | Outline | Text | Contrast |
|---|---|---|---|---|---|
| default (neutral) | quotes, lists of lines | surface | near-black, cream in dark | ink-wordmark | 9.3:1 light, 16.3:1 dark |
| `paper` | Major speaking | cream | yellow-shade | charcoal | 8.6:1 |
| `mint` | what a person says to an agent | mint | teal-deep | charcoal | 6.9:1 |
| `command` | Major's orders, calls to action | teal-deep | none | white | 5.6:1 |

Paper, mint and command keep their colours in dark mode so a voice looks the same in both themes; neutral follows the theme. All pass WCAG AA for body text.

- Do pick the variant by who is talking, and use the same variant for the same voice on every page.
- Do keep command to one per section.
- Don't mix variants within one list, put links or buttons inside a bubble, or use teal (#00B39F) as a fill under white text (2.6:1).
- Current assignments: Major's intros and asides (/major/ hero, the home Major card, /brand/, the 404) are `paper`; the home "Fall in, profiles" rally and the army demo's yells are `command`; the agent pages' Try saying prompts are `mint`; the /major/ Greatest hits list is neutral.
- The storybook variant is retired: its only page, the /home-alt/ preview, was deleted with the flat storybook art.

