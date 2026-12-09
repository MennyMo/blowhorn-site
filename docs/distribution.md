# Distributing Blowhorn

This repository is the public distribution point for Blowhorn builds. Product
source and build pipelines stay in the private product repository; only finished,
signed artifacts are published here.

## Where binaries live

**GitHub Releases on `blowhorn-ai/blowhorn-site`.** Disk images are never committed
to git (`*.dmg` is in `.gitignore`), and they are not served from GitHub Pages.
Pages hosts only the marketing site and small static files.

| What | Where |
|------|-------|
| Marketing site | GitHub Pages, built by Hugo from this repo, at <https://blowhorn.ai> (see [deploy.md](deploy.md)) |
| macOS DMG | Release asset on this repo |
| Windows preview installer | Release asset on the same `vX.Y.Z` release, when it was published with a verified `build-windows.yml` run ([Publishing the Windows preview with the release](#publishing-the-windows-preview-with-the-release)) |
| Checksums | `SHA256SUMS.txt` attached to each release (the DMGs); the Windows installer carries its own `.sha256` |
| Update manifest (later) | Release asset next to the DMG (for example `latest-mac.yml` for electron-updater, or a Sparkle `appcast.xml`) |

## Release conventions

- **Tag:** `vMAJOR.MINOR.PATCH`, for example `v1.0.0`. A hyphenated suffix
  (`v1.1.0-beta.1`) makes it a GitHub prerelease, which is never marked "latest".
- **Assets per release:**
  - `Blowhorn-<version>-mac-<arch>.dmg`, where `<arch>` is `universal`, `arm64`, or `x64`
  - `Blowhorn-mac.dmg`, a copy of the same file under a fixed name (not linked from the site)
  - `SHA256SUMS.txt`
  - Optional, together or not at all: `Blowhorn-<version>-x64-setup.exe` (the Windows
    preview installer), `Blowhorn-<version>-x64-setup.exe.sha256` and
    `Blowhorn-Preview.cer` (the preview certificate's public half). The release notes'
    Download section says which: the Windows lines, or "Windows: no preview build in
    this release."
- **Download URL** (used by the site): the versioned disk image of the current
  desktop release,

  ```
  https://github.com/blowhorn-ai/blowhorn-site/releases/download/v<version>/Blowhorn-<version>-mac-universal.dmg
  ```

  A browser saves the file under the last segment of the URL, so linking the
  versioned asset puts the version in the name of the file a visitor downloads
  from blowhorn.ai. The site never links `Blowhorn-mac.dmg`
  (`check_download_links.py` fails the build if it does); the alias stays on
  every release for the app's update check and for scripts that want a fixed name.

  The version is pinned in `data/download.json`. `publish-dmg.yml` bumps it
  on master and redeploys the site after every public release (its `pin`
  job, `make dmg-pin-download`). A draft published by hand later needs the
  same `make dmg-pin-download` run, or a one-line PR. If the `pin` job pushes
  the version and fails to start `site.yml`, use **Re-run failed jobs** on the
  original **Publish DMG release** run. With the version already pinned, the
  job checks `site.yml` runs for the current master commit and dispatches a
  deployment if none has succeeded or is still pending.

  Never build a download link on `/releases/latest`: this repository also
  publishes blowhorn-axi releases (`axi-vX.Y.Z`). GitHub resolves `latest`
  to whichever stable release was created most recently, and the always-latest
  URL 404s whenever one of those is the newest. `/download/` is built from the
  pinned version: its version, file names, release notes and `SHA256SUMS.txt`
  links need no script. `assets/js/download.js` reads the release list from
  GitHub's API in the visitor's browser and adds only what the build cannot
  know: the disk image's size and publish date, from the pinned release
  (`v<version>`, published and carrying `Blowhorn-mac.dmg`; a newer desktop
  release that is not pinned yet is ignored, so the page never describes a
  file its Download does not fetch), and blowhorn-axi's version and release
  page, from the newest published release tagged exactly `axi-vX.Y.Z`. An
  outage or rate limit only leaves those details out, never a dead link.

  The Windows card on `/download/` links
  `https://github.com/blowhorn-ai/blowhorn-site/releases/download/v<version>/Blowhorn-<version>-x64-setup.exe`
  only when `data/download.json` has its optional `windows` field (`sha256` and
  `size`, `schemas/download.schema.json`); so does the hero's first setup step,
  which offers that installer to a Windows visitor. The `pin` job writes that field from the
  published release itself, only when it carries the installer with a digest and
  its `.sha256`; otherwise the field is absent, the card shows "coming soon" and
  the hero keeps the Mac step.
  `check_download_links.py` fails a built page that links any other installer URL.
  A hand pin of a release that carries the installer must copy the asset's digest
  (without `sha256:`) and size into that field, or leave it out.
- **Versioned URL:**
  `https://github.com/blowhorn-ai/blowhorn-site/releases/download/v1.0.0/Blowhorn-1.0.0-mac-universal.dmg`
- Releases are never overwritten. Ship a new patch version instead.

## Building the desktop DMG

The signed disk image is built on this repository's free `macos-26` runner
by `.github/workflows/build-dmg.yml`, not on a maintainer's Mac. The image is
pinned, not `macos-latest`, so a label migration cannot change the OS or its
Xcodes under a release. `.github/actions/build-dmg-mac` sets `DEVELOPER_DIR`
to `/Applications/Xcode_26.3.app`: actool compiles the app's Icon Composer icon
during packaging, and the image's default Xcode 26.6 (like 26.4.1 and 26.5)
fails on it with "Could not open Icon.icon", while 26.0.1 through 26.3 and
27.0 through 27.2 compile it (27 so far runs only on the preview `xcode-27`
image). If an image update drops Xcode 26.3, the step fails naming the setting
to change; move it to another Xcode from that list.

**Preferred entry:** publish a public GitHub release on this repository whose
tag is `vX.Y.Z` (optional prerelease suffix, schema:
`.github/schemas/desktop-release-published.schema.json`). That fires
`release-desktop.yml`, which only validates the tag and the publisher, then
dispatches `cut-desktop-release.yml` with `--ref master`. The master run
bumps and tags `desktop-vX.Y.Z` in the private product repository, calls
`build-dmg.yml` for Linux gates and the signed DMG, and attaches the image
to both the private `desktop-vX.Y.Z` release and this public `vX.Y.Z`
release. `axi-v*` and `windows-v*` publishes are skipped; any other tag is rejected.

The created-release run's `github.ref` is the tag, not `master`, so
`release-desktop.yml` does not run the signed job and does not see
`BLOWHORN_RELEASE_TOKEN` or the signing secrets. Those stay on the
master-pinned `cut-desktop-release.yml` run, which is what
`macos-dmg-signing`'s master-only policy applies to.
`BLOWHORN_RELEASE_TOKEN` is a blowhorn-ai organization secret, selected
for the `blowhorn` and `blowhorn-site` repositories, and is passed only
to the steps that push to the private product repository (the product
checkout and the private release attach).

`make release` in the product repository can still bump, tag and dispatch
`build-dmg.yml` from a laptop (the previous default). `make release LOCAL_SIGN=1`
remains the local sign and notarize fallback. `make release-request VERSION=X.Y.Z`
creates a draft public `vX.Y.Z` release, which is enough to start
the preferred path. The cut attaches the signed DMG and the CLI tarball
to that draft, publishes it, and stamps the Homebrew cask. The release
must be created as a draft: a published release is immutable.

**Triggers for `build-dmg.yml`:** `workflow_dispatch`, `repository_dispatch`
with event type `build-dmg`, and `workflow_call` from
`cut-desktop-release.yml`. The workflow does not run on `pull_request` or
`push`. Linux gates (`product-ci.yml`) run first on `ubuntu-latest`, then
the Mac job builds the image.

**Modes:** `adhoc` is an unsigned timing build. `developer-id` signs, notarizes
and staples. A signed run is allowed only when the product commit is the one
named by `desktop-vVERSION` or `refs/releases/desktop-vVERSION`.

**Environment:** signed jobs use the `macos-dmg-signing` environment, which is
restricted to this repository's `master` branch (a custom policy, because
`master` is not a protected branch). Pull requests, forks and other branches
cannot reach it. There are no required reviewers: a signed run on `master`
proceeds without an approval. That is Yi Nuo's call: any team member listed
in the Firstmate roster can initiate a release on their own recognizance.
Signing secret values are blowhorn-ai organization secrets, selected for
the `blowhorn` and `blowhorn-site` repositories: `DEVELOPER_ID_P12`,
`DEVELOPER_ID_P12_PASSPHRASE`, `APPLE_API_KEY`, `APPLE_TEAM_ID`,
`APPLE_API_KEY_ID`, and `APPLE_API_ISSUER`. They resolve in the
`macos-dmg-signing` environment job even though that environment has no
environment-scoped secrets. The workflow does not load keys from the
private product repository. The #2759 rotation was canceled; the existing
keys were moved unrotated to those org secrets.
`BLOWHORN_DIAGNOSTICS_KEY` is a `blowhorn-site` repository secret. The
signed job passes it only to the staging step (not as job-level env, not
as an input to `build-dmg-mac`, and never on the adhoc job or on pull
requests). That step writes the key under `RUNNER_TEMP`; the packaging
step loads the file so rustup, setup-node and pnpm do not inherit it.
A signed release fails if the key is missing, because the app could not
send support cases or failure reports.

**Artifacts:** the only uploads are the DMG and its sha256 manifest, retained for
1 day, and, when a Linux gate or a Mac job fails, that job's log as `age`
ciphertext (below), retained for 3 days. When a signed build fails after the DMG was built (for example the
quiet-run focus gate, which runs after notarization), the DMG on disk is also uploaded as `age` ciphertext, as the
artifact `build-dmg-signed-failed-dmg-attempt<N>`, retained for 3 days. It is never named `blowhorn-desktop-dmg`, so
no workflow publishes it, and the public log line says whether its stapled ticket validates. A key holder fetches it
with `gh run download <run id> -R blowhorn-ai/blowhorn-site -n build-dmg-signed-failed-dmg-attempt<N> -D <dir>` and
`age -d -i ~/.config/blowhorn/ci-log.agekey -o <name>.dmg <dir>/<name>.dmg.age`, then verifies it locally before
anything is published. The Mac build's full log stays under
`RUNNER_TEMP` and is never printed, cached or uploaded as plaintext. The public log shows only
fixed phase labels with UTC start and end times (keychain import is limited
to 5 minutes, the build to 100 minutes, inside the 120-minute job), release
phase names, and the notarization submission id and status. Private source
is checked out sparsely, with internal paths excluded. The Mac job caches
the Cargo registry and git sources, keyed on `Cargo.lock` and the exact
`rustc` version, and does not cache `engine/rust/target`.

### Verify DMG (verify only)

`verify-dmg.yml` runs only the DMG verification (the static gates, the packaged smoke, the upgrade smoke, the
onboarding walk and the quiet-run focus sentinel) against a DMG that is already built, on a GitHub-hosted macOS
runner of this public repository, so it costs no GitHub spend. It does not build, sign, notarize, release or
publish, and holds no signing secret; its one secret is the read-only product source token. Dispatch-only:
`gh workflow run verify-dmg.yml -R blowhorn-ai/blowhorn-site -f ref=<product commit> -f version=<X.Y.Z> -f dmg_url=<a .dmg under this repository's release downloads> -f dmg_sha256=<sha256>`.
The DMG's version must be the product commit's version. The output stays in a private log; the run prints only the
focus sentinel's lines and the verify's timing marks, and a failed run uploads the whole log as `age` ciphertext
(`build-dmg-adhoc-log-attempt<N>`, `make build-dmg-log RUN=<run id> JOB=adhoc`).

### Product CI on the product tip

A developer-id cut skips its own Linux gates (about 40 minutes) when a green
Product CI run already names the cut's parent commit. `product-ci-tip.yml`
makes that run exist before anyone cuts: every 15 minutes it reads the product
master tip with the read-only source token and dispatches `product-ci.yml` for
it, when the tip is at least 10 minutes old, has no Product CI run yet (a red
run is never retried; a cancelled one is), and fewer than 2 Product CI runs
are active. It runs on a hosted runner in this public repository. The source
token reaches one step and nothing private is printed. A cut from a tip that
is green skips the gates and goes from about 80 minutes to about 40.

### Release effort on the GitHub-hosted job

The release script's effort level reaches the GitHub-hosted job as an optional `effort` (0, 1 or 2) in the `build-dmg`
dispatch payload, or as the `effort` input of a manual dispatch (default 2). 2 runs the Linux gates (or reuses a
green run), the DMG verification, the packaged smoke, the upgrade smoke and the onboarding walk. 1 (the older
`skip_all_checks`) skips the Linux gates and the app launches and keeps the DMG verification. 0 also skips the DMG
verification (`--effort 0`). Signing, notarization and stapling run at every level. Levels 3 and 4 are source checks
run where the release starts, never here. An absent effort is 2, which is what the job always ran before.

### Reading a failed Product CI log

The Linux gates (`product-ci.yml`, run on its own or by `build-dmg.yml`) print
only step results, counts and failing test ids, because this repository's logs
are public. When a suite fails, `.github/scripts/product-ci/run.py` encrypts
its full log with [age](https://age-encryption.org) to the public recipient
`LOG_RECIPIENT` in `.github/scripts/encrypted-log/encrypted_log.py`, and the job uploads only the ciphertext as the
artifact `product-ci-<suite>-log-attempt<n>`, kept 3 days. The public log says
so in one line (`Encrypted log: available as artifact ...`). A passing suite
uploads nothing, and a runner without `age` says so and uploads nothing.

The private key is never in a repository, a secret or a runner; it is kept in the
team Secrets spreadsheet (row "ci-log age key"). A maintainer who holds it reads
a log with:

```bash
make product-ci-log RUN=<run id> SUITE=rust     # KEY=<identity file>, default ~/.config/blowhorn/ci-log.agekey
```

Logs written before the recipient changed on 2026-11-30 were encrypted to the
previous recipient and cannot be read with the current key.

The target downloads the artifact (the latest attempt, or `ATTEMPT=<n>`) with
`gh run download` into a new temporary directory outside the repository,
decrypts it there, deletes the ciphertext and prints the plaintext file's path,
never its contents. The log holds private product code: read it locally, never
paste it into an issue, pull request or chat, and delete the directory when done.

### Reading a failed Build DMG log

The Mac jobs (`Mac signed build`, `Mac adhoc build`) print only fixed phase
labels and the failed sub-step's public name, such as `build: failed step:
electron-builder (exit 1)`. Each phase that runs product code writes its whole
output to a private log under `RUNNER_TEMP/build-dmg/`: `install.log` (the
desktop package install), `import.log` (the signing keychain import, signed
job only) and `build.log` (preflight, the build, packaging, signing,
notarization and the DMG verify). When any step of the job fails,
`make build-dmg-encrypt-log` (`.github/scripts/build-dmg/encrypt_logs.py`)
joins the logs that exist, each under a `===== <name> =====` header, and
encrypts them to the same `LOG_RECIPIENT`. The job uploads only that ciphertext
as `build-dmg-<signed|adhoc>-log-attempt<n>`, kept 3 days. A passing job
uploads nothing, and without `age` (installed with Homebrew at the start of
each Mac job, optional) or when encryption fails, the job prints
`Encrypted log: none (<reason>).` and uploads nothing.

What the log can contain: the product's build output (source paths, test
names and failures, compiler, pnpm, electron-builder, codesign, notarytool and
`hdiutil` output), the commands the build runs with their arguments, file
paths under `RUNNER_TEMP`, and Apple's public identifiers (team id, App Store
Connect key id and issuer), which signed binaries and notarization logs carry
anyway. It never holds key material. The build does not print any: the
keychain import passes the p12 passphrase only as an argument to `security`,
`release-mac.mjs` logs the notarytool command with the `.p8` key's path, never
its contents, and the diagnostics key hook says only that it wrote the key. As
a second guard, before encrypting, every line holding the value of a secret the
signed job staged (the p12 passphrase, the `.p8` key, the temporary keychain's
password, the diagnostics key, and the p12 in its base64 forms) is replaced
with a fixed marker, and the public log says how many lines were removed. A
staged secret shorter than 8 characters cannot be matched safely, so the job
uploads nothing rather than guess, with one exception. The p12 passphrase is
read only by the keychain import, and the job deletes it as soon as the import
succeeds, so the build, package and verify phases can never read it. When it
is shorter than 8 characters (or already deleted), the two logs written while
it was staged, the desktop install's and the keychain import's, are withheld
whole and the build's log is still encrypted, with every other secret
redacted as above. A failed signed build stays readable without matching a
short value by guess.

A key holder reads it the same way:

```bash
make build-dmg-log RUN=<run id> JOB=adhoc   # or JOB=signed; KEY=<identity file>, ATTEMPT=<n>
```

## Building the Windows preview installer

`build-windows.yml` builds an early-tester Windows installer (per-user, x64, Rust engine only) on the free `windows-latest` runner. It is manual only:

```sh
gh workflow run build-windows.yml -f ref=<product commit sha> -f version=<X.Y.Z>
```

- It runs no Linux gates (they left the workflow on December 4): the payload check runs inside the Windows job. That job runs unattended under the `windows-preview-signing` environment, which is restricted to this repository's `master` branch (a custom branch policy) and has no required reviewers: a run dispatched on `master` starts without an approval, and a run from any other branch cannot reach the signing secrets. It checks the private product out sparsely with the read-only `DMG_SOURCE_TOKEN`, as the DMG build does.
- The installer is signed with one self-signed development certificate. Its private key and password are the `WINDOWS_PREVIEW_CERT_PFX_BASE64` and `WINDOWS_PREVIEW_CERT_PASSWORD` secrets of the `windows-preview-signing` environment, passed to the build step alone. Only the public `.cer` is ever published. Testers see SmartScreen once and choose "More info", then "Run anyway".
- Build output goes to a log under `RUNNER_TEMP` that is never printed, uploaded or cached. The build job's only artifact is `blowhorn-windows-preview`, the installer and its `.sha256`, kept 1 day; the smoke job keeps an app screenshot for 3 days.
- A second job, `smoke-windows`, downloads that artifact on a fresh Windows runner and runs `.github/scripts/build-windows/smoke.py`: a silent install into a throwaway folder, the packaged engine answering `--version`, `config show` and `platforms capabilities --json` with every user folder pointed at throwaway ones, and the uninstaller. It also runs a real signed-out `schedule tick` in the throwaway folders, which must exit with its named cause and leave its heartbeat, and a `report --no-open` with no data, which must write its page, and a real pass against a loopback stand-in Cloud (`tick_stub.py`, 127.0.0.1 only, made-up ids, the contract suite's `{now_minus_...}` time placeholders filled as the suite fills them) with one due `report` row, which must claim it, run it as the engine's own child and release it, and the resident `service run` against the same stand-in, which must run that pass and write its state, and the sign-in task through install, `service stop` (which disables it, so it stays stopped), a status that reads stopped, and uninstall. It prints a label and ok or failed per check and never the product's output. It holds no secret. The Chrome lab (`chrome_lab.py`) is its own step on its own install and runs whatever the smoke said (`if: ${{ !cancelled() }}`), so each reports and the job fails if either does; it drives a throwaway Google Chrome over the DevTools pipe and also checks the engine's `chrome status`, `chrome profiles` and `chrome map` against it: status must read Chrome installed, versioned, running and its profiles readable, `profiles` and `map` run against a loopback stand-in Cloud (`ProfilesCloud`, `GET /api/profiles` only, one made-up profile), the pairing page `map` hands off must appear as a `chrome-extension://` target (never printed, it carries a token), and once Chrome stops, status must read it not running. Labels and ok or failed only.
- The installer ships on the desktop `vX.Y.Z` release itself, next to the DMG, through `publish-dmg.yml`'s `windows_run_id` ([below](#publishing-the-windows-preview-with-the-release)). Both repositories enforce immutable releases, so it has to be on the draft before that release is published; `gh release upload` to a published release is refused. Through 3.0.4 each installer shipped instead as its own pre-release, tagged `windows-vX.Y.Z` and named "Blowhorn for Windows (preview)" (for example <https://github.com/blowhorn-ai/blowhorn-site/releases/tag/windows-v3.0.4>); those stay as they are, and a new version gets no `windows-v*` release.
- Never tag a Windows build `vX.Y.Z` or `vX.Y.Z-<suffix>` on its own: any created release whose tag matches the desktop schema starts `release-desktop.yml`, which dispatches a real desktop cut (the old `v0.0.1-preview.N` pre-releases each did). `release-desktop.yml` skips `windows-v*`, as it skips `axi-v*`.

### Publishing the Windows preview with the release

`publish-dmg.yml` takes an optional `windows_run_id`. With it, the public `vX.Y.Z`
release carries the Windows preview installer from that `build-windows.yml` run.
Without it, the release carries the Mac build only, exactly as before, and its notes
say "Windows: no preview build in this release."

**Order.** The Windows build needs the product tag, and the release is immutable once
published, so the release script runs these steps in this order:

1. Push `desktop-vX.Y.Z` (as today).
2. Dispatch `build-windows.yml` on `master` with `ref` = the commit `desktop-vX.Y.Z`
   points at (`gh api repos/blowhorn-ai/blowhorn/commits/desktop-vX.Y.Z --jq .sha`),
   `version` = `X.Y.Z` and `target` = `nsis`. Its run is named
   "Build Windows preview X.Y.Z <sha>"; take its id from
   `gh run list --repo blowhorn-ai/blowhorn-site --workflow build-windows.yml`.
3. Nothing to approve: the build job runs unattended under the
   `windows-preview-signing` environment, restricted to `master` with no required
   reviewers. Signing stays on that GitHub-hosted job; nothing in the publish signs
   or sees a signing secret.
4. Wait for the run to complete. Both `Windows build` and `Windows smoke` must
   conclude `success` (a skipped smoke is not a verified installer).
5. Within 1 day of that run (the artifact's retention), send the `publish-dmg`
   dispatch below with `windows_run_id` set. If the Windows build failed, is still
   running, or is not wanted, send it without `windows_run_id`: the Mac release never
   waits for Windows unless the release script chooses to.

**Dispatch payload** (`repository_dispatch`, `event_type` `publish-dmg`; the manual
run's inputs have the same names):

| Field | Required | Value |
|---|---|---|
| `version` | yes | Release tag, `vX.Y.Z` or `vX.Y.Z-<suffix>` (a hyphen makes a prerelease) |
| `dmg_url` | yes | HTTPS URL of the signed, notarized DMG |
| `arch` | no | `universal` (default), `arm64` or `x64` |
| `draft` | no | `false` publishes; anything else (and absent) leaves a draft |
| `notes` | no | Markdown put above the generated Download and SHA-256 sections |
| `windows_run_id` | no | Id of the `build-windows.yml` run from step 2, as a string or a number. Absent or empty: Mac only |

```bash
gh api repos/blowhorn-ai/blowhorn-site/dispatches \
  -f event_type=publish-dmg \
  -F 'client_payload[version]=v3.0.5' \
  -F 'client_payload[dmg_url]=https://api.github.com/repos/blowhorn-ai/blowhorn/releases/assets/<id>' \
  -F 'client_payload[arch]=universal' \
  -F 'client_payload[draft]=false' \
  -f 'client_payload[windows_run_id]=<build-windows run id>'
```

**What the publish checks** (`make dmg-windows`, `.github/scripts/publish-dmg/windows.py`,
in the `fetch` job before the DMG is downloaded and before any release exists). Any
failure fails the run with nothing created:

- the run is this repository's `build-windows.yml`, a `workflow_dispatch` on `master`,
  completed with `success`;
- its latest attempt's `Windows build` and `Windows smoke` jobs both succeeded;
- its run name names this release's version and the product commit that
  `desktop-vX.Y.Z` (or `refs/releases/desktop-vX.Y.Z`) points at, resolved with the
  read-only `DMG_SOURCE_TOKEN` on api.github.com, the rule a signed DMG build follows;
- its `blowhorn-windows-preview` artifact (downloaded with `github.token`, `actions: read`)
  holds exactly `Blowhorn-X.Y.Z-x64-setup.exe` and its `.sha256`, and the `.sha256`
  names the installer and matches it;
- the installer's Authenticode certificate table carries `Blowhorn-Preview.cer`, the
  public certificate kept at `.github/scripts/publish-dmg/Blowhorn-Preview.cer`
  (`CN=Blowhorn Preview`, valid to 2029-11-23), whose sha256, which is also its
  fingerprint, `a553318cecc2b1953887af99afc0009bdb87973337cba9fa8bff63facb75b0a9`, is
  pinned in the script. A new signing certificate means replacing that file and the pin
  in the same pull request.

**Then** `make dmg-release` creates the draft with the DMG, `SHA256SUMS.txt`, the
installer, its `.sha256` and `Blowhorn-Preview.cer` in one `gh release create`, reads
the three Windows assets back, and requires each digest to be `sha256:<the staged
file's sum>` and each size to match, before it waits for the CLI tarball (a stable
release) and publishes. A mismatch leaves the release a draft: delete that draft
(`gh release delete vX.Y.Z --repo blowhorn-ai/blowhorn-site`; a draft has no tag yet)
before dispatching again, because the publish refuses an existing release. The release
notes add the installer, its download URL, the install guide
(<https://blowhorn.ai/docs/how-to/set-up/install-on-windows-preview/>) and the
installer's and certificate's SHA-256 lines.

**After publishing**, the `pin` job (stable releases) records the installer in
`data/download.json`'s `windows` field from the published release, which lists it on
`/download/`, and the `docs` job starts the docs sync, both as before.

## Publishing a DMG

The DMG must already be built, signed with a Developer ID certificate, notarized,
and stapled before it is published (see [Building the desktop DMG](#building-the-desktop-dmg)).
Those checks run when the image is built, on the Mac that signs it. This
publish workflow does not re-verify the signature on a GitHub-hosted Mac.

### Option A: manual run here

1. Put the DMG at an HTTPS URL the runner can download (for example a release
   asset or a presigned object-storage URL).
2. Actions > **Publish DMG release** > **Run workflow**, then fill in `version`
   and `dmg_url`. Leave `draft` checked to review before publishing.
3. Review the draft release and publish it.

If `dmg_url` needs a bearer token (for example a GitHub API asset URL on a
private repo, with `Accept: application/octet-stream`), store it as the
`DMG_SOURCE_TOKEN` repository secret. The token is attached only when
`dmg_url` begins with `https://api.github.com/`, `https://github.com/`,
`https://objects.githubusercontent.com/` or
`https://release-assets.githubusercontent.com/`: a literal prefix, so the host
must be followed directly by the path. Any other HTTPS URL is downloaded
without credentials, so a `dmg_url` pointing at an unexpected host cannot
exfiltrate the secret. The download and every redirect must stay on HTTPS;
`curl` is told to refuse anything else.

Runs are serialised (`concurrency: publish-dmg`): a second dispatch waits for
the running one to finish rather than cancelling it.

### Option B: triggered from product CI

After it signs and notarizes, the product pipeline sends a `repository_dispatch`
event to this repo (payload and order:
[Publishing the Windows preview with the release](#publishing-the-windows-preview-with-the-release)). This needs a token that can write to `blowhorn-ai/blowhorn-site`
(a GitHub App installation token or a fine-grained token with Contents: write),
stored as a secret in the product repo:

```bash
gh api repos/blowhorn-ai/blowhorn-site/dispatches \
  -f event_type=publish-dmg \
  -F 'client_payload[version]=v1.0.0' \
  -F 'client_payload[dmg_url]=https://example.com/Blowhorn-1.0.0.dmg' \
  -F 'client_payload[arch]=universal' \
  -F 'client_payload[draft]=true'
```

The same `publish-dmg.yml` workflow runs, so validation, naming, and checksums
are identical for both paths.

### Option C: direct upload from product CI

The product pipeline can also run `gh release create` against this repo with
the same token. It must follow the asset naming above (including the
`Blowhorn-mac.dmg` alias and `SHA256SUMS.txt`) so the pinned download URLs keep
working, pass `--latest`, and bump `data/download.json` in the same pass.
Prefer Option B so the naming rules live in one place.

## Chrome extension

The Blowhorn Chrome extension is published to the Chrome Web Store, not
distributed from this repo. CI publishes it with a
[Chrome Web Store service account](https://developer.chrome.com/docs/webstore/service-accounts).
That plan is tracked with the product repo's productization work.

## Local checks

```bash
make site-check                        # production build into public/ (the Pages artifact), then its checks
make site                              # http://localhost:1313 with live reload
make workflow-check                    # actionlint on this repo's workflows
make dmg-check DMG=path/to/file.dmg    # UDIF sanity check before publishing
```

Each step of `publish-dmg.yml` that runs repository logic is a make target backed
by a script in `.github/scripts/publish-dmg/`, and the workflow calls the target.
The targets read their inputs from the environment, exactly as the workflow sets
them, so a step can be rehearsed locally:

| Target | Inputs | Does |
|---|---|---|
| `dmg-resolve` | `IN_VERSION`, `IN_URL`, `IN_ARCH`, `IN_DRAFT`, optional `IN_NOTES`, optional `IN_WINDOWS_RUN_ID`, `GITHUB_OUTPUT` | validates the inputs and writes `notes.md` |
| `dmg-windows` | optional `WINDOWS_RUN_ID`, `VERSION`, `GH_TOKEN` (`actions: read`), `GH_REPO`, `PRODUCT_TOKEN` (read-only product token), optional `GITHUB_OUTPUT` | without a run id, nothing; with one, verifies the `build-windows.yml` run and stages its installer, `.sha256` and `Blowhorn-Preview.cer` in `dist/windows/` |
| `dmg-download` | `DMG_URL`, optional `DMG_SOURCE_TOKEN` | downloads to `dist/source.dmg` over HTTPS only; the token goes only to GitHub hosts |
| `dmg-package` | `VERSION`, `ARCH`, and the `notes.md` that `dmg-resolve` wrote | runs `check-dmg.sh`, names the versioned and `Blowhorn-mac.dmg` assets, writes `SHA256SUMS.txt`, moves `notes.md` into `dist/` |
| `dmg-verify` | (macOS only, optional, not a publish-dmg.yml step) | `hdiutil verify`, `codesign`, `spctl` and `stapler validate` on each DMG in `dist/` |
| `dmg-release` | `GH_TOKEN`, `GH_REPO`, `VERSION`, `PRERELEASE`, `DRAFT`, `GITHUB_SHA`, optional `GITHUB_STEP_SUMMARY`, optional `CLI_TARBALL_WAIT`, optional `CLI_TARBALL_POLL` | creates a draft with the DMG and SHA256SUMS, plus `dist/windows/` when staged, whose digests it reads back; when not staying a draft, a stable release waits for the CLI tarball and its .sha256, then publishes; refuses an existing tag |
| `dmg-pin-download` | `VERSION`, `DRAFT`, `PRERELEASE`, `GH_TOKEN`, a master checkout that can push | after a public stable release, pushes `data/download.json` (with `windows` when the release carries the installer) and starts `site.yml`. On retry, starts `site.yml` for an existing pin if master has no successful or pending run |
| `dmg-sync-docs` | `VERSION`, `DRAFT`, `GH_TOKEN` | after a public release, starts `sync-docs.yml` at `desktop-VERSION` |

```bash
GITHUB_OUTPUT=/tmp/out IN_VERSION=v1.2.3 IN_URL=https://example.com/Blowhorn.dmg \
  IN_DRAFT=true make dmg-resolve   # rehearse input validation
```

`dmg-resolve` needs bash 4 or newer (macOS ships 3.2; `brew install bash`).

`publish-blowhorn-axi.yml`, which publishes blowhorn-axi to npm, works the same
way (blowhorn-mcp publishes from its own repository,
https://github.com/blowhorn-ai/blowhorn-mcp, with that repository's
`publish.yml`): its steps are `npm-fetch`, `npm-verify`,
`npm-publish` and `npm-confirm`, backed by `.github/scripts/publish-npm/`.
