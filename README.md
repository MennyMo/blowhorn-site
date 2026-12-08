<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="static/assets/brand/logo/blowhorn-lockup-horizontal-on-dark.svg">
    <img alt="Blowhorn" src="static/assets/brand/logo/blowhorn-lockup-horizontal.svg" width="360">
  </picture>
</p>

# Blowhorn site and downloads

This repository is two things for **Blowhorn**:

1. **The marketing site** at [blowhorn.ai](https://blowhorn.ai). It is a [Hugo](https://gohugo.io) site with [Docsy](https://www.docsy.dev) as a Hugo module, built like [docs.layer5.io](https://github.com/layer5io/docs) and deployed to GitHub Pages by [`site.yml`](.github/workflows/site.yml). The Pages custom domain is already blowhorn.ai, so the project URL <https://blowhorn-ai.github.io/blowhorn-site/> only redirects there; the site is reachable once the domain's DNS points at Pages, as [`docs/deploy.md`](docs/deploy.md) describes.
2. **Public downloads.** macOS disk images and their checksums are published as [GitHub Releases](https://github.com/blowhorn-ai/blowhorn-site/releases) on this repository. No release binary is committed here.

Blowhorn is a social media console that takes one message and broadcasts, reposts and amplifies it across every profile and platform your community runs, on autopilot. Not a bot. It's you.

## Download

Download the current universal macOS build from [blowhorn.ai/download](https://blowhorn.ai/download/). (This repository also publishes blowhorn-axi releases, so GitHub's `latest` is not reliably the desktop release and no always-latest asset link is offered here.)

Every release carries a `SHA256SUMS.txt`. Check the image before you open it:

```bash
shasum -a 256 -c SHA256SUMS.txt
```

The Chrome extension ships through the Chrome Web Store, not from this repository.

## Where things live

| | |
|---|---|
| Site configuration | [`hugo.toml`](hugo.toml); the pinned toolchain is [`go.mod`](go.mod) (Docsy as a Hugo module), [`package.json`](package.json) (Hugo extended, postcss) and [`.nvmrc`](.nvmrc) (Node.js) |
| Pages | [`content/en/`](content/en/): the home page's front matter, the Trust Center and its privacy and terms pages ([`legal/`](content/en/legal/)), the onboarding pages and short redirect paths at the root (`welcome.md`, `signup.md`, ...), and the [`docs/`](content/en/docs/) section scaffold (landing, quadrant, group, and CLI indexes) in Markdown |
| Templates | [`layouts/`](layouts/): the home page ([`home.html`](layouts/home.html)), the shared shell ([`baseof.html`](layouts/baseof.html)), the Trust Center hub ([`trust-center.html`](layouts/trust-center.html)), the legal pages ([`legal.html`](layouts/legal.html)), the onboarding pages ([`onboarding.html`](layouts/onboarding.html)), the redirect pages ([`redirect.html`](layouts/redirect.html)), the 404 page, the header, footer and icon sprite partials, the `llms.txt` and Markdown outputs, and the Docsy-based docs shell ([`layouts/docs/`](layouts/docs/)) |
| Styles and script | [`assets/css/site.css`](assets/css/site.css) and [`assets/js/download.js`](assets/js/download.js) (the /download/ page); Hugo minifies and fingerprints both. The docs section's Blowhorn skin over Docsy is [`assets/scss/`](assets/scss/), with its sidebar toggle and offline search in [`assets/js/`](assets/js/) |
| Brand assets | [`static/assets/brand/`](static/assets/brand/), served at `/assets/brand/`: version 1 of the brand kit (logo system, Major Blowhorn, marketing art, `tokens.json`) and the three self-hosted fonts; attribution in [`LICENSES.md`](static/assets/brand/LICENSES.md) |
| How the site deploys and how the domain is wired | [`docs/deploy.md`](docs/deploy.md) |
| How releases are published | [`docs/distribution.md`](docs/distribution.md) |
| Release binaries | [Releases](https://github.com/blowhorn-ai/blowhorn-site/releases) on this repository |
| Product source and build pipeline | Private: [`blowhorn`](https://github.com/blowhorn-ai/blowhorn) |

**Reporting problems.** The product repository is private, so use [this repository's issues](https://github.com/blowhorn-ai/blowhorn-site/issues) for everything public: site content, a download that will not open, a wrong checksum, or a bug in the app. Maintainers triage app bugs into the product repository. The [Layer5 Slack](https://slack.layer5.io) works too.

## Working on the site

You need Go (Hugo modules), Node.js and npm (the pinned Hugo extended and postcss come from `package.json`), Python 3 with PyYAML (the check scripts' tests in `make check` parse YAML), and `make`. `make setup` installs only the npm side; add PyYAML once with `python3 -m pip install --user pyyaml`, or on Homebrew's Python, which refuses a plain install, `python3 -m pip install --user --break-system-packages pyyaml`. The build targets mirror the blowhorn repository's website targets; the [layer5io/docs](https://github.com/layer5io/docs/blob/master/Makefile) names (`build-production`, `build-internal`, `preview-internal`) are kept as aliases. `make help` lists every target.

```bash
make setup             # npm install: the pinned Hugo extended and postcss
make site              # serve at http://localhost:1313 with live reload
make serve             # serve once, without live reload
make build             # local build with draft, future and expired content
make site-build        # public production build into public/, what CI deploys
make site-internal-build # internal build into public-internal/ (needs ../blowhorn)
make check             # every check, against a fresh production build
make ci                # what site.yml and workflow-checks.yml run, starting with npm ci
```

Every CI step that runs repository logic is a make target, and the workflow calls that target, so one `make` command reproduces any CI step:

| Target | What it runs | Run by |
|---|---|---|
| `setup-ci` | `npm ci` (the locked dependencies) | `site.yml` |
| `site-preview-metadata` | Save PR action, number and head SHA in the preview build artifact | `build-site-preview.yml` |
| `site-preview-validate` | Validate artifact provenance and skip closed or superseded PR heads | `deploy-site-preview.yml` |
| `site-preview-prune` | Keep six most recently updated previews, retrying concurrent branch pushes | `deploy-site-preview.yml` |
| `workflow-check` | actionlint on every `.github/workflows/*.yml` and `*.yaml` file | `workflow-checks.yml` |
| `test-activity-feed` | `node --test` for the hero activity card (`assets/js/activity-feed.test.mjs`) | `test-scripts` |
| `test-support` | Worker intake/forwarding tests and progressive contact-field tests | `test-scripts` |
| `test-download` | `node --test` for the download page's script (`assets/js/download.test.mjs`): the Windows waitlist form in both Windows card states, the setup step picked for the visitor's system, and the release lookup (the pinned desktop release's size and date, the newest `axi-vX.Y.Z` version) | `test-scripts` |
| `test-asset-catalog` | `node --test` for the asset catalog search and grid paging (`assets/js/asset-catalog.test.mjs`) | `test-scripts` |
| `test-image-lightbox` | `node --test` for the internal site's image lightbox: an image inside a link to a page or download follows the link (`assets/js/image-lightbox.test.mjs`) | `test-scripts` |
| `test-scripts` | unit tests for the check scripts in `.github/scripts/`, plus the activity-feed, download, asset-catalog, image-lightbox, platforms-clip and support tests | `site.yml` and `workflow-checks.yml` (`test-scripts-site`, `test-scripts-workflows`) |
| `site-check` | one production build, then the checks below | `site.yml` |
| `check-schemas` | `data/hero.json`, `data/machines.json`, `data/home_ai.json`, `data/tells.json`, `data/roles.json`, `data/use_cases.json`, `data/solutions.json`, `data/themes.json`, `data/integrations.json`, `data/hero_demo.json`, `data/actions.json`, `data/action_examples.json`, `data/docs_events.json`, `data/activity_feed.examples.json` (against `schemas/activity_feed.examples.schema.json`, whose items `$ref` the EventFeedItem projection in `schemas/event_feed_page.schema.json`, ajv `-r`), `data/bookmarklet.json` and `data/platform_pages.json` validate against `schemas/`; role, use-case and solution schemas `$ref` shared `line`/`text`/`card` types in `schemas/defs/cast-page.schema.json`, and the docs events schema its payload types in `schemas/defs/docs-event.schema.json` (ajv `-r`, [docs/docs-attribution.md](docs/docs-attribution.md)) ([docs/hero-variants.md](docs/hero-variants.md)). The download page's bookmarklet must equal the code block in the content worksheet guide (`check_bookmarklet.py`). Every supported YAML action must have an example ([docs/action-examples.md](docs/action-examples.md)). Every action group in `data/actions.json` exists and holds an action (`check_action_matrix.py --source`). Every platform page record names a supported platform, actions its YAML lists and declared types, quotes each sourced fact and setup verbatim from its public page, has its noindex preview page, its local stage's scenes join the YAML's own text, its cutouts carry alpha, and its script makes no request (`check_platform_pages.py --source`, [docs/platform-pages.md](docs/platform-pages.md)) | `site-check` |
| `check-theme` | `/` uses `data/themes.json` default plus `content/en/_index.md` front matter (Signal). `/home-reveille/` keeps today's look. Counts in `data-count-*` spans match supported YAML actions. `?theme=` swaps tokens only, not layout. Fails a new theme-specific content file outside the approved `content/en/home-reveille.md`, a platform-availability "Coming soon" label on a platform page, and any sentence of site copy (`content/en/` outside the synced docs, `data/`) that calls a listed platform coming soon, or a data or front matter record (a compare row, an FAQ entry) that names one in one field and says "Coming soon" in another | `site-check` |
| `check-platform-docs` | Every supported platform has a docs page that renders the shared `supported-actions` table from YAML. Fails a missing page, a page that skips the shortcode, or a docs page that still carries a hand-written action list or Action / What it does table | `site-check` |
| `check-action-matrix` | The site action matrix (`/integrations/actions/`) and the docs all-actions table (`/docs/reference/platforms/actions/`, shortcode `all-actions`) hold exactly the cells `data/actions.json` plus `data/platforms/*.yaml` give, in order, with the right link. Status is shown by exception: fails a rendered "supported" label or check mark, or an exception label that drifts from `data/integrations.json` `matrix.exceptions`. Fails a dead page or `#action-<id>` anchor, a hand-written table, or a lost link from `/` or `/integrations/` | `site-check` |
| `check-platform-pages` | each platform page (`/preview/platforms/<id>/`) matches `data/platform_pages.json`: noindex, in no sitemap, llms.txt or search index, linked from no other page, one primary call to action to the extension listing the download page uses with nothing under it, the reviewer note drawn as an annotation, the action matrix visible and drawn from the platform's YAML and `data/action_examples.json`, every source anchor alive, no form or field anywhere in the page. Runs `assets/js/platform-page.js` against the built page (`platform_page_harness.js`): every activity type swaps the page, each local scene shows its own panel, plays once and is announced once, replay plays quietly, the setups rail pages by hand with `aria-disabled` ends, reduced motion never scrolls smoothly ([docs/platform-pages.md](docs/platform-pages.md)) | `site-check` |
| `validate-html` | html-validate on every built page | `site-check` |
| `check-links` | every local link, image, font and `srcset` reference resolves | `site-check` |
| `check-third-party` | no page, or stylesheet or script it loads, requests another host (except the disclosed GitHub release lookup) | `site-check` |
| `check-urls` | every published URL and anchor still exists | `site-check` |
| `check-no-internal` | the public build holds nothing from `/internal/`, and its offline search index exists and lists no `/internal/` page | `site-check` |
| `check-naming` | no page says Layer5 Cloud or Blowhorn Cloud, names Layer5 outside the footer and legal pages, says machines, says Macs in marketing copy, or says networks outside the docs (say platforms); the docs say Chrome profile and Chrome extension | `site-check` |
| `check-download-links` | no page or script links to `/releases/latest/download` | `site-check` |
| `check-download-page` | the built `/download/` page keeps its structure: setup step 1 (Mac, plus the Windows preview only with `windows`), the Mac card's pinned version, the Windows card for the pinned release (preview with `windows`, else coming soon) with its waitlist form intact, separate Blowhorn CLI and blowhorn-axi cards, and the Windows pointers card's ZIP (`check_download_page.py`) | `site-check` |
| `check-install-cta` | no page (docs excepted) has more than one teal primary button in its main content, and no link or button reads an old install label ("Download free", "Get Blowhorn", "Enlist a computer"); the home page is exempt until its rebuild (#418) | `site-check` |
| `check-docs-layout` | every docs page, measured in headless Chrome at real screen sizes (1440x900, 1024x768, 768x1024, 375x812, 320x568): no sideways page scroll, no wrapped code in a table cell, tables span the content column, key columns fit their content, paragraphs keep the measure, and at 1440px a content column of at least 800px in line with the header (DESIGN.md "Tables and wide content"); the article title on the first screen, the docs nav behind a working "Docs menu" disclosure below 992px and an inline "On this page" below 1280px (DESIGN.md "Docs navigation on narrow screens"); needs Google Chrome or Chromium (`CHROME_BIN`) | `site-check` |
| `check-feeds` | the Resources RSS feeds validate | `site-check` |
| `check-brand-kits` | the Brand page links only kit zips the build publishes, at their real sizes | `site-check` |
| `check-tokens` | `static/assets/brand/tokens.json` still matches the product's `marketing/brand/tokens.json`: name, version, colour themes, colour values in product order, type sizes, fonts, families, spacing, radius, shadow and stroke, allowing only the listed site-only colours and the site-only `label` style. `.ui`, `.caption` and `.label` in `assets/css/site.css` still match the token sizes. Passes and checks nothing when no product checkout is present ([docs/brand-tokens.md](docs/brand-tokens.md)) | `site-check` |
| `check-tells` | every Blowhorn Tells placement in `data/tells.json` is still on its page (header, home band, compare, `/ai/`, `/agents/`, thanks, docs, 404), and every tagged Tells link carries the right UTM parameters ([docs/tells.md](docs/tells.md)) | `site-check` |
| `check-api-reference` | once `params.apiReference.spec` is set: the API reference page holds exactly the spec's operations, keeps its "Not an HTTP API" notice and names nothing private. Passes and checks nothing while the param is empty, the shipped state ([docs/api-reference.md](docs/api-reference.md)) | `site-check` |
| `api-reference-export API_SPEC_SRC=...` | write the public API spec (only operations whose `x-internal` lists `public`, filtered and deterministic) from a local OpenAPI file; fetching the product schema is not wired | run by hand |
| `dmg-resolve`, `dmg-windows`, `dmg-download`, `dmg-package`, `dmg-release` | the steps of publishing a desktop release, each reading its inputs from the environment; `dmg-windows` verifies an optional `build-windows.yml` run and stages its installer for the same release ([docs/distribution.md](docs/distribution.md#local-checks)) | `publish-dmg.yml` |
| `dmg-pin-download` | after a public release, pin `data/download.json` on master, with the Windows preview installer when available, and start `site.yml`. Retrying the job can start a missed deployment for an existing pin | `publish-dmg.yml` |
| `dmg-verify` | optional local macOS check of a packaged DMG's signature and staple; not used by the publish workflow | run by hand |
| `dmg-check DMG=...` | sanity-check a disk image before publishing | `dmg-package` runs the same script (`check-dmg.sh`) |
| `dmg-sync-docs` | after a public release, start `sync-docs.yml` at the product tag `desktop-<version>` | `publish-dmg.yml` |
| `npm-fetch`, `npm-verify`, `npm-publish`, `npm-confirm` | the four steps of publishing blowhorn-axi to npm (blowhorn-mcp publishes from [its own repository](https://github.com/blowhorn-ai/blowhorn-mcp)), each reading its inputs from the environment ([docs/distribution.md](docs/distribution.md#local-checks)) | `publish-blowhorn-axi.yml` |
| `docs-cli-reference` | regenerate the CLI reference pages in the product checkout from its CLI schema (Rust xtask, or the Python script at an older ref), before the sync ([docs/deploy.md](docs/deploy.md#product-docs-sync)) | `sync-docs.yml` |
| `docs-sync REF=...` | copy the product docs from a `blowhorn` checkout into `content/en/docs/` ([docs/deploy.md](docs/deploy.md#product-docs-sync)) | `sync-docs.yml` |
| `docs-sync-base` | check out the `docs-sync` branch on the open sync PR's head, or on `master` when none is open ([docs/deploy.md](docs/deploy.md#product-docs-sync)) | `sync-docs.yml` |
| `docs-sync-start-checks` | start `site.yml` on the `docs-sync` branch after a sync ([docs/deploy.md](docs/deploy.md#product-docs-sync)) | `sync-docs.yml` |
| `docs-sync-merge` | merge the sync pull request once its site checks pass, then start the `master` site run that deploys ([docs/deploy.md](docs/deploy.md#product-docs-sync)) | `sync-docs.yml` |
| `site-internal-poll` | decide whether to redeploy internal.blowhorn.ai: always on push or manual run; on schedule, only when blowhorn `master` changed a path the internal build mounts in the last 2 hours ([docs/deploy.md](docs/deploy.md#shipping-an-update)) | `internal-site-auto.yml` |
| `product-ci SUITE=desktop\|rust` | run the private product repo's CI on a checkout of it, printing only step results, pass/fail counts and failing test ids (output stays in a private log; public logs never show product code). When a suite fails, its full log is encrypted with `age` to the recipient in `run.py` and the workflow uploads only that ciphertext, kept 3 days ([docs/distribution.md](docs/distribution.md#reading-a-failed-product-ci-log)) | `product-ci.yml` |
| `product-ci-log RUN=... SUITE=...` | download a failed suite's encrypted log artifact and decrypt it with the private key (`KEY=`, default `~/.config/blowhorn/ci-log.agekey`) into a new temporary directory outside the repo, printing the file's path and never its contents ([docs/distribution.md](docs/distribution.md#reading-a-failed-product-ci-log)) | manual |
| `build-dmg-encrypt-log JOB=signed\|adhoc` | when a Build DMG Mac job fails, join its private logs under `RUNNER_TEMP/build-dmg/`, remove every line holding a staged signing or diagnostics secret, and encrypt the rest with `age` into `RUNNER_TEMP/build-dmg-encrypted/` (ciphertext only; the job uploads it, kept 3 days) ([docs/distribution.md](docs/distribution.md#reading-a-failed-build-dmg-log)) | `build-dmg-mac` action |
| `build-dmg-log RUN=... JOB=signed\|adhoc` | download a failed Mac job's encrypted log artifact and decrypt it with the private key (`KEY=`, default `~/.config/blowhorn/ci-log.agekey`) into a new temporary directory outside the repo, printing the file's path and never its contents ([docs/distribution.md](docs/distribution.md#reading-a-failed-build-dmg-log)) | manual |
| `copilot-pr-handle PR_NUMBER=...` | mark a Copilot coding agent draft PR ready and approve pending workflow runs for its current head; requires `GH_TOKEN` and `GITHUB_REPOSITORY` | manual |

Each check target builds for production first, so it also runs on its own. `labeler.yml`, `label-commenter.yml` and `slack.yml` only call third-party actions and run no repository logic, so they have no target.

The site follows the brand kit exactly: every colour, type style, spacing, radius and shadow in `assets/css/site.css` is a token from `static/assets/brand/tokens.json`. Brand SVGs are used as files and never recoloured. The one-to-many hero illustration and the platform marks are inline SVG drawn in `currentColor`.

### Themes

A theme is presentation: tokens, CSS, and layout partials that read the **same** data and content. Reveille copy is approved. Signal and any future theme do not get their own copy of a page. Do not add `content/en/home-signal.md` or another theme-named content file; `make check-theme` fails those. The one approved exception is [`content/en/home-reveille.md`](content/en/home-reveille.md), which keeps today's homepage at `/home-reveille/` so we can still look at it.

Reveille is the site-wide default (light, dark follows the OS). Signal is a dark token layer on the public home page (`theme: signal` in `content/en/_index.md`). Homepage *layout* still comes from the theme's `home` field in `data/themes.json` (`layouts/_partials/home/signal.html` vs `reveille.html`); those partials consume `data/integrations.json`, `data/actions.json`, `data/platforms/*.yaml` and the same Markdown. `?theme=signal` and `?theme=reveille` swap the token layer on any page; they do not change homepage layout (`/` stays Signal, `/home-reveille/` stays today's look).

Nothing on the site loads from another host except Google Analytics 4: no CDN and no web fonts from elsewhere. The id is in `[services.googleAnalytics]` in `hugo.toml`. `layouts/_partials/analytics.html` loads gtag.js on every production page, enables analytics storage and keeps advertising storage denied. It renders only in production builds. The other request to another host while browsing is the download page's release lookup on GitHub's API (`assets/js/download.js`). The footer newsletter form posts to Blowhorn's own signup service only when submitted. The [privacy page](https://blowhorn.ai/privacy.html) discloses all three. The MCP connection guides send three consent-gated GA4 events through that same tag ([docs/docs-attribution.md](docs/docs-attribution.md)). `make site-check` fails a build that loads anything else from another host. The public URLs (`/`, `/privacy.html`, `/terms.html`, `/assets/brand/...`) and the home page's anchors (`#platforms`, `#how`, `#trust`, `#download`) are linked from outside this repository; the same check fails a build that loses one.

The site also publishes [`/llms.txt`](https://blowhorn.ai/llms.txt), [`/llms-full.txt`](https://blowhorn.ai/llms-full.txt) and a Markdown copy of every page (`/legal/privacy/index.md`), as docs.layer5.io does.

### CI

| Workflow | When | What it does |
|---|---|---|
| [`site.yml`](.github/workflows/site.yml) | Pull requests and pushes to `master` that change what the site build reads (the preview workflow's paths plus the inputs of the site script tests: `internal-worker/`, `signup-worker/` and `tests/`), manual runs | Runs the site-owned script tests (`make test-scripts-site`), builds the site with the pinned Hugo, Go and Node.js, runs `make site-check`. On `master` it publishes the checked build to `gh-pages` with existing previews preserved. |
| [`workflow-checks.yml`](.github/workflows/workflow-checks.yml) | Pull requests and pushes to `master` that change `.github/`, the Makefile, `README.md`, `docs/deploy.md` or `config/internal/`, manual runs | Lints every workflow with actionlint (`make workflow-check`) and runs the tests of the check scripts that read a workflow file (`make test-scripts-workflows`). Needs no Go, Node.js or Hugo. |
| [`build-site-preview.yml`](.github/workflows/build-site-preview.yml) | Public-site changes in PRs to `master` | Builds a noindex preview and uploads it with PR metadata. |
| [`deploy-site-preview.yml`](.github/workflows/deploy-site-preview.yml) | Successful preview build (`workflow_run`) | Validates and publishes `/pr-preview/pr-N/`, comments its URL and keeps the six newest previews. Requires the [one-time Pages source handoff](docs/deploy.md#one-time-handoff-after-merge-repository-administrator). |
| [`build-windows.yml`](.github/workflows/build-windows.yml) | Manual (`-f ref=<product sha> -f version=<X.Y.Z>`) | Builds the Windows preview installer (per-user x64, Rust engine only) on `windows-latest`, signed with the preview development certificate from the `windows-preview-signing` environment (restricted to `master`, no required reviewers, so the job runs unattended); runs no Linux gates, withholds all build output, and keeps one 1-day artifact (the installer and its checksum), which `publish-dmg.yml` attaches to the public `vX.Y.Z` release when given the run's id (`windows_run_id`). A second job downloads it and smokes it (`.github/scripts/build-windows/smoke.py`: silent install into a throwaway folder, the engine answers `--version`, `config show`, `platforms capabilities --json`, uninstall; labels only, no product output). |
| [`product-ci.yml`](.github/workflows/product-ci.yml) | Manual (`-f ref=<product sha>`), or called by `build-dmg.yml` as its Linux gates | Runs the private product repo's desktop and Rust suites at one commit, printing only results and failing test ids; a failed suite's log is uploaded only as `age` ciphertext, kept 3 days (`make product-ci-log` reads it). |
| [`build-dmg.yml`](.github/workflows/build-dmg.yml) | Manual (`-f ref=<product sha> -f version=X.Y.Z -f mode=adhoc\|developer-id`), `repository_dispatch` (`build-dmg`), or called by `cut-desktop-release.yml` | Runs the Linux gates, then builds the desktop DMG on macOS (signed and notarized in `developer-id` mode), printing only phase labels; uploads the DMG for 1 day, and a failed Mac job's log, staged secrets removed, only as `age` ciphertext, kept 3 days (`make build-dmg-log` reads it). |
| [`publish-dmg.yml`](.github/workflows/publish-dmg.yml) | Manual, or `repository_dispatch` (`publish-dmg`) from product CI | Downloads a built, already-signed DMG over HTTPS, checks the image, then creates the release with versioned assets, the `Blowhorn-mac.dmg` alias and checksums. With an optional `windows_run_id` it first verifies that `build-windows.yml` run and puts the Windows preview installer, its `.sha256` and `Blowhorn-Preview.cer` on the same draft, checking their digests before it publishes. Drafts by default; never overwrites. After a public release it pins `data/download.json` and starts the docs sync. Signing, notarization and stapling happen when the DMG is built, not in this workflow. |
| [`sync-docs.yml`](.github/workflows/sync-docs.yml) | Manual, or `repository_dispatch` (`sync-docs`) from product CI | Checks out the product docs at the requested ref, opens or updates the `docs-sync` pull request (`docs: sync from <ref>`), starts the site checks on it itself (`gh workflow run site.yml`), merges it once those checks pass, and starts the `master` run that deploys. |
| [`internal-site.yml`](.github/workflows/internal-site.yml) | Manual (`make site-internal-deploy`), `repository_dispatch` (`deploy-internal-site`) from the product repo, or called by `internal-site-auto.yml` | Builds the internal site from a read-only checkout of the product repo and deploys it to internal.blowhorn.ai behind Cloudflare Access ([docs/deploy.md](docs/deploy.md#internal-site-hosting-internalblowhornai-cloudflare-access)). |
| [`internal-site-auto.yml`](.github/workflows/internal-site-auto.yml) | Pushes to `master` on the internal build's paths, every 15 minutes, manual runs | Calls `internal-site.yml` on a site-side push, or when its poll finds a product-repo change under the internal mounts. |

<div>&nbsp;</div>

## Join the Layer5 community!

<a name="contributing"></a><a name="community"></a>
Our projects are community-built and welcome collaboration. 👍 Be sure to see the <a href="https://layer5.io/community/newcomers">Layer5 Community Welcome Guide</a> for a tour of resources available to you and jump into our <a href="http://slack.layer5.io">Slack</a>!

<p style="clear:both;">
<a href ="https://layer5.io/community/meshmates"><img alt="MeshMates" src=".github/readme/images/layer5-community-sign.png" style="margin-right:10px; margin-bottom:15px;" width="28%" align="left"/></a>
<h3>Find your MeshMate</h3>

<p>MeshMates are experienced Layer5 community members, who will help you learn your way around, discover live projects and expand your community network. 
Become a <b>Meshtee</b> today!</p>

Find out more on the <a href="https://layer5.io/community">Layer5 community</a>. <br />
<br /><br /><br /><br />
</p>

<div>&nbsp;</div>

<a href="https://slack.layer5.io">
  <picture align="right">
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/images//slack-dark-128.png"  width="110px" align="right" style="margin-left:10px;margin-top:10px;">
    <source media="(prefers-color-scheme: light)" srcset=".github/readme/images//slack-128.png" width="110px" align="right" style="margin-left:10px;padding-top:5px;">
    <img alt="Slack logo" src=".github/readme/images//slack-128.png" width="110px" align="right" style="margin-left:10px;padding-top:13px;">
  </picture>
</a>

<a href="https://layer5.io/community"><img alt="Layer5 Community" src=".github/readme/images//community.svg" style="margin-right:8px;padding-top:5px;" width="140px" align="left" /></a>

<p>
✔️ <em><strong>Join</strong></em> any or all of the weekly meetings on <a href="https://calendar.google.com/calendar/b/1?cid=bGF5ZXI1LmlvX2VoMmFhOWRwZjFnNDBlbHZvYzc2MmpucGhzQGdyb3VwLmNhbGVuZGFyLmdvb2dsZS5jb20">community calendar</a>.<br />
✔️ <em><strong>Watch</strong></em> community <a href="https://www.youtube.com/playlist?list=PL3A-A6hPO2IMPPqVjuzgqNU5xwnFFn3n0">meeting recordings</a>.<br />
✔️ <em><strong>Access</strong></em> the <a href="https://drive.google.com/drive/u/4/folders/0ABH8aabN4WAKUk9PVA">Community Drive</a> by completing a community <a href="https://layer5.io/newcomer">Member Form</a>.<br />
✔️ <em><strong>Discuss</strong></em> in the <a href="https://discuss.layer5.io">Community Forum</a>.<br />
✔️<em><strong>Explore more</strong></em> in the <a href="https://layer5.io/community/handbook">Community Handbook</a>.<br />
</p>
<p align="center">
<i>Not sure where to start?</i> Grab an open issue with the <a href="https://github.com/issues?q=is%3Aopen+is%3Aissue+archived%3Afalse+repo%3Ablowhorn-ai%2Fblowhorn-site+label%3A%22help+wanted%22">help-wanted label</a>.</p>
