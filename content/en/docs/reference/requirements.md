---
title: "System requirements"
description: "What your computer needs to run Blowhorn: macOS, Google Chrome, the compatibility matrix, and a Blowhorn account."
weight: 210
---


What your computer needs before you install Blowhorn. Requires macOS 13
or newer and Google Chrome 142 or newer.

| Need | Requirement | Checked by |
|---|---|---|
| macOS | 13 or newer, Apple silicon or Intel (one universal build) | The desktop build declares the floor (`minimumSystemVersion` 13.0). Guided setup does not check the macOS version |
| Google Chrome | 142 or newer, the real Google Chrome (not Chromium, not Chrome for Testing), installed, opened once, and signed in | Guided setup, before the welcome; `blowhorn chrome status` |
| Engine | Bundled in the app; nothing to install | Setup, "Blowhorn folder" and "helper tools" rows |
| Account | A Blowhorn account your profile belongs to | Setup, "organization connection" row; `blowhorn store` |
| Background runs | The background service, registered from the app | Setup, "this computer on duty" row |

macOS 13 is the floor the desktop build declares
(`minimumSystemVersion: 13.0`), and every release is one universal DMG
(`Blowhorn-<version>-universal.dmg`) for Apple silicon and Intel Macs.
The engine underneath also runs on Linux; the desktop app needs a Mac.
The supported desktop is the Mac app. Windows is a preview for 64-bit
Windows 10 or 11, described in the matrix below.

## Compatibility matrix

Floors, recorded Chrome versions, per-feature Chrome minimums, the DevTools
protocol pin, the Windows preview, and what each command needs.

### Floors

| Floor | Requirement |
|---|---|
| macOS | 13 or newer, Apple silicon or Intel, one universal DMG. Declared as `minimumSystemVersion` 13.0 |
| Google Chrome | 142 or newer. Real branded Google Chrome only: not Chromium, not Chrome for Testing |

Chrome 142 is the product floor, not an extra feature row. Trusted input
into a Blowhorn tab that is not selected needs
`Emulation.setFocusEmulationEnabled`. From Chrome 142 the page reports
visible and focused. The floor was measured on 2026-10-21 on signed Google
Chrome 142.0.7444.176, and the same day on signed Google Chrome
145.0.7632.160. Chrome for Testing builds used below the floor are not
product quality evidence. One check failed on every build in that
measurement, including installed Chrome 155: the dedicated attach Chrome's
`webdriver` reading. The same check failed in the Chrome 158 run below.

### Tested Chrome

The quality lane is pinned to Google Chrome 155. Recorded branded Google
Chrome quality runs cover 155 through 158, most recently 158.0.8127.36 for
the combined quality suite. They do not cover every release from 155
through 158.

| Chrome | When | Blowhorn | What ran |
|---|---|---|---|
| 155.0.8059.80 | 2026-10-17 to 2026-10-18, macOS | 1.22.0, 1.23.1 | live suites |
| 155.0.8059.84 | 2026-10-30 to 2026-10-31, Linux | 1.64.0 | smaller suites |
| 156.0.8078.48 | 2026-10-28 | 1.41.0, 1.42.0 | narrow live suites |
| 156.0.8078.74 | 2026-11-02 | 1.85.0, 1.87.0 | pair-tab-close |
| 157.0.8103.52 | 2026-11-23 | 2.13.0, 2.14.0, 2.14.1 | attach-chrome |
| 158.0.8127.36 | 2026-11-20 | 2.11.0 | combined quality suite: 34 passed, 1 failed |

The Chrome 158 row is the most recent combined quality suite. Its one
failure is the dedicated attach Chrome's `webdriver` reading, the same
check that failed on every build in the 2026-10-21 floor measurement,
including installed Chrome 155. The Chrome 157 row is a later, narrower
attach-chrome run. No newer quality record than these rows is in this set.

### Per-feature Chrome minimums

Only Chrome minimums Blowhorn enforces or relies on, above the 142 floor.

| Feature | Chrome | What it means |
|---|---|---|
| Split view (`split_view`, `--window split-view`) | 155 | Uses `chrome.tabs.create` with `splitWithTabId`. On older Chrome, or when the split cannot be made, Blowhorn uses its own window (`own_window`) |
| `Target.createTarget` parameter `focus` | 146 | Chromium added this experimental parameter at commit position r1573508 (2026-01-23). It shipped in Chrome 146, stable on 2026-03-10. Blowhorn sends `focus: false` with `background: false` so a foreground tab can open without raising the Chrome window. Product code does not gate on Chrome 146. Chrome 142 to 145 lack the parameter. An unknown parameter may be ignored by older Chrome. That has not been confirmed on a live Chrome 142 to 145 |

`Extensions.loadUnpacked` needs Chrome 137 or newer, already below the
floor, so it is not a row here. No other command Blowhorn sends has a
Chrome minimum above 142.

### DevTools protocol pin

The Chrome DevTools protocol vocabulary is pinned to
[ChromeDevTools/devtools-protocol](https://github.com/ChromeDevTools/devtools-protocol)
revision r1756183 (commit `ce722882bee61612660eb40f513fca67585890da`),
protocol version 1.3, from `browser_protocol.json` and `js_protocol.json`,
read 2026-11-27.

That revision is Chromium trunk, around Chrome 160, not a shipped Chrome
release. On 2026-11-27 trunk builds were about 160.0.8188 (r17563xx) and
Chrome stable was 158 (revision r1727472). The product minimum stays
Google Chrome 142.

### Windows preview

The supported desktop is the Mac app. A Windows preview exists for 64-bit
Windows 10 or 11. It is a test build for a few people. Install steps are
in [Install the Windows preview](/docs/how-to/set-up/install-on-windows-preview/).
The engine also runs on Linux. The desktop app needs a Mac.

Install the real Google Chrome the normal way and sign in before you map
anything; how Blowhorn finds Chrome is in the
[Chrome reference](/docs/reference/chrome/#requirements). Tested versions and the
protocol pin are in the matrix above.

The app carries its engine, so your computer needs no git, no Python and no
Rust. A contributor running the engine from a checkout instead needs
Python 3.14, the floor `tools/install.sh` enforces and the only supported
version, and the Rust toolchain the checkout pins (through
[rustup](https://rustup.rs)), which `tools/install.sh` uses to build the
`blowhorn` command. Either way the Setup screen checks the engine, so a broken engine
or interpreter shows up there first, not mid-run.

Network access to your account is required for the content queue, the schedule, profiles, and run history. Your account keeps those in sync; your computer holds the app, the engine, and your Chrome sessions.
Offline behavior is a plans question, not a requirements one: see
[Plans and limits](/docs/reference/plans/).

### Commands

What each public command needs, and which engine answers it:
- **Google Chrome and Extension:** the command drives a browser, so it needs real branded Google Chrome at the floor above and the Blowhorn extension at its floor.
- **macOS facilities:** the command uses the Keychain, launchd or another macOS service.
- **Store:** the command reads or writes your Blowhorn account.
- **Network** and **Platform API:** the command reaches the network or a platform's own API.
- **Engine:** `rust` answers in the Rust engine; `rust, part` answers some lines in Rust and the rest in the Python engine.
- **MCP:** how the command is offered to agents: `ro` (read-only), `write`, `destructive`, or `hidden` (not offered).

- **Windows preview:** the Windows build has no Python engine, so `yes` means the native engine answers the command there, `part` that it answers some of the command's lines and refuses the rest plainly, and `no` that the preview refuses it, changing nothing.

<!-- BEGIN commands (generated by cargo xtask compatibility-matrix; do not edit) -->

| Command | Google Chrome | Extension | macOS facilities | Store | Network | Platform API | Engine | Windows preview | MCP | Schedulable | `--json` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `accept` | >=142, branded | >=1.23.1 | yes | yes | yes | - | rust, part | no | write | yes | yes |
| `analytics` | >=142, branded | >=1.23.1 | yes | yes | yes | yes | rust, part | no | write | yes | yes |
| `analytics activities` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `analytics activity` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `analytics history` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `analytics import-exports` | - | - | - | yes | yes | - | rust | no | destructive | - | yes |
| `analytics operations` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `analytics pages` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `auth anonymous-usage-stats` | - | - | - | - | yes | - | rust | yes | destructive | - | yes |
| `auth login` | - | - | - | - | yes | - | rust | yes | destructive | - | yes |
| `auth logout` | - | - | - | - | yes | - | rust | yes | hidden | - | yes |
| `auth share-activity-publicly` | - | - | - | - | yes | - | rust | yes | destructive | - | yes |
| `auth sign-up` | - | - | - | - | yes | - | rust | no | hidden | - | yes |
| `auth status` | - | - | - | - | yes | - | rust | yes | ro | - | yes |
| `auth switch-organization` | - | - | - | - | yes | - | rust | yes | destructive | - | yes |
| `chrome active-tab` | - | - | - | - | yes | - | rust | no | ro | - | yes |
| `chrome attach-chrome` | - | - | - | - | - | - | rust | no | destructive | - | yes |
| `chrome confirm` | - | - | yes | yes | yes | - | rust | no | destructive | - | yes |
| `chrome create-profile` | - | - | yes | - | - | - | rust | no | write | - | yes |
| `chrome discover` | - | - | - | yes | yes | - | rust | no | destructive | - | yes |
| `chrome extension-enable` | - | - | yes | - | - | - | rust | no | write | - | yes |
| `chrome extension-install` | - | - | yes | - | yes | - | rust | yes | destructive | - | yes |
| `chrome extension-mode` | - | - | - | - | yes | - | rust | yes | destructive | - | yes |
| `chrome extension-status` | - | - | - | - | yes | - | rust | no | ro | - | yes |
| `chrome map` | - | - | yes | - | - | - | rust | yes | destructive | - | yes |
| `chrome open` | - | - | yes | - | - | - | rust | yes | write | - | yes |
| `chrome open-profile` | - | - | yes | - | - | - | rust | no | write | - | yes |
| `chrome profiles` | - | - | - | - | - | - | rust | yes | ro | - | yes |
| `chrome remember` | - | - | - | - | - | - | rust | yes | write | - | yes |
| `chrome spaces-setup` | - | - | yes | - | - | - | rust | no | write | - | yes |
| `chrome status` | - | - | - | - | - | - | rust | yes | ro | - | yes |
| `chrome suggest` | - | - | - | - | - | - | rust | yes | ro | - | yes |
| `chrome unmap` | - | - | - | - | - | - | rust | yes | destructive | - | yes |
| `classify-url` | - | - | - | - | - | - | rust | yes | ro | - | yes |
| `comment` | >=142, branded | >=1.23.1 | yes | yes | yes | yes | rust, part | no | write | yes | - |
| `config get` | - | - | - | - | - | - | rust | yes | ro | - | yes |
| `config path` | - | - | - | - | - | - | rust | yes | ro | - | yes |
| `config set` | - | - | - | - | - | - | rust | yes | destructive | - | yes |
| `config show` | - | - | - | - | - | - | rust | yes | ro | - | yes |
| `content approve` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `content delete` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `content get` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `content list` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `content posts` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `content upsert` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `desktop activity-kinds` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `desktop build` | - | - | - | - | - | - | rust | no | hidden | - | yes |
| `desktop install` | - | - | - | - | - | - | rust | no | hidden | - | yes |
| `desktop start` | - | - | - | - | - | - | rust | no | destructive | - | yes |
| `desktop status` | - | - | - | - | - | - | rust | no | ro | - | yes |
| `desktop update-channel` | - | - | - | - | - | - | rust | yes | write | - | yes |
| `diagnostics bundle` | - | - | - | - | - | - | rust | yes | write | - | yes |
| `diagnostics bundle-preview` | - | - | - | - | - | - | rust | yes | ro | - | yes |
| `diagnostics case-prepare` | - | - | - | - | yes | - | rust | yes | write | - | yes |
| `diagnostics case-send` | - | - | - | - | yes | - | rust | yes | write | - | yes |
| `find` | - | - | - | yes | yes | yes | rust | no | write | - | - |
| `follow` | >=142, branded | >=1.23.1 | yes | yes | yes | yes | rust, part | no | write | yes | - |
| `github squatters` | - | - | - | - | yes | yes | rust | no | destructive | - | - |
| `invite` | >=142, branded | >=1.23.1 | yes | yes | yes | - | rust, part | no | write | yes | yes |
| `org members` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `platforms capabilities` | - | - | - | - | - | - | rust | yes | ro | - | yes |
| `post` | >=142, branded | >=1.23.1 | yes | yes | yes | yes | rust, part | no | write | yes | yes |
| `profile accounts` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `profile auth` | >=142, branded | >=1.23.1 | yes | yes | yes | yes | rust, part | no | destructive | - | yes |
| `profile create` | - | - | - | yes | yes | - | rust | yes | write | - | yes |
| `profile current` | - | - | - | - | - | - | rust | yes | ro | - | yes |
| `profile delete` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `profile get` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `profile list` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `profile set` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `profile status` | >=142, branded | >=1.23.1 | - | yes | yes | - | rust, part | part | destructive | - | yes |
| `profile switch` | - | - | - | - | - | - | rust | yes | destructive | - | yes |
| `profile update` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `profile verify` | - | - | - | - | yes | - | rust | yes | hidden | - | yes |
| `python -m blowhorn.axi` | - | - | - | - | - | - | rust | no | hidden | - | - |
| `python -m blowhorn.cloud.preferences` | - | - | - | - | yes | - | rust | no | hidden | - | - |
| `report` | - | - | - | yes | yes | - | rust | yes | ro | yes | yes |
| `risk grid` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `risk set` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `risk show` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `schedule bootstrap` | - | - | yes | yes | yes | - | rust | yes | destructive | - | yes |
| `schedule delete` | - | - | yes | yes | yes | - | rust | yes | destructive | - | yes |
| `schedule destinations` | - | - | yes | yes | yes | - | rust | yes | ro | - | yes |
| `schedule duty` | - | - | yes | yes | yes | - | rust | yes | ro | - | yes |
| `schedule fleet` | - | - | yes | yes | yes | - | rust | yes | ro | - | yes |
| `schedule get` | - | - | yes | yes | yes | - | rust | yes | ro | - | yes |
| `schedule list` | - | - | yes | yes | yes | - | rust | yes | ro | - | yes |
| `schedule pause` | - | - | yes | yes | yes | - | rust | yes | destructive | - | yes |
| `schedule resume` | - | - | yes | yes | yes | - | rust | yes | destructive | - | yes |
| `schedule status` | - | - | yes | yes | yes | - | rust | yes | ro | - | yes |
| `schedule tick` | - | - | yes | yes | yes | - | rust, part | part | destructive | - | yes |
| `schedule trigger-now` | - | - | yes | yes | yes | - | rust, part | part | destructive | - | yes |
| `schedule upsert` | - | - | yes | yes | yes | - | rust | yes | destructive | - | yes |
| `schedule validate` | - | - | yes | yes | yes | - | rust | yes | ro | - | yes |
| `schedule why` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `service adopt` | - | - | yes | yes | yes | - | rust | no | hidden | - | yes |
| `service cancel` | - | - | yes | yes | yes | - | rust | no | destructive | - | yes |
| `service install` | - | - | yes | yes | yes | - | rust | yes | destructive | - | yes |
| `service restart` | - | - | yes | yes | yes | - | rust | yes | destructive | - | yes |
| `service run` | - | - | yes | yes | yes | - | rust | yes | destructive | - | yes |
| `service start` | - | - | yes | yes | yes | - | rust | yes | destructive | - | yes |
| `service status` | - | - | yes | yes | yes | - | rust | yes | ro | - | yes |
| `service stop` | - | - | yes | yes | yes | - | rust | yes | destructive | - | yes |
| `service test` | - | - | yes | yes | yes | - | rust | no | ro | - | yes |
| `service uninstall` | - | - | yes | yes | yes | - | rust | yes | hidden | - | yes |
| `service update` | - | - | yes | yes | yes | - | rust | no | destructive | - | yes |
| `setup` | - | - | - | - | - | - | rust | no | destructive | - | yes |
| `slack delete` | - | - | - | yes | yes | yes | rust | no | destructive | - | yes |
| `slack edit` | - | - | - | yes | yes | yes | rust | no | destructive | - | yes |
| `slack profiles` | - | - | - | yes | yes | yes | rust | no | ro | - | yes |
| `slack react` | - | - | - | yes | yes | yes | rust | no | write | - | yes |
| `slack send` | - | - | - | yes | yes | yes | rust | no | write | - | yes |
| `slack whoami` | - | - | - | yes | yes | yes | rust | no | ro | - | yes |
| `source` | >=142, branded | >=1.23.1 | yes | yes | yes | yes | rust, part | no | destructive | - | - |
| `star` | - | - | - | yes | yes | yes | rust | no | write | - | - |
| `stop` | - | - | yes | yes | yes | - | rust | no | destructive | - | yes |
| `storage connect` | - | - | - | yes | yes | - | rust | yes | write | - | yes |
| `storage disconnect` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `storage list` | - | - | - | yes | yes | - | rust | yes | ro | - | yes |
| `storage rename` | - | - | - | yes | yes | - | rust | yes | destructive | - | yes |
| `store` | - | - | - | - | yes | - | rust | yes | ro | - | yes |
| `unfollow` | - | - | - | yes | yes | yes | rust | no | destructive | - | - |
| `uninstall` | - | - | yes | yes | yes | - | rust | no | hidden | - | yes |
| `upgrade` | - | - | - | - | - | - | rust | yes | destructive | - | yes |
| `withdraw` | >=142, branded | >=1.23.1 | yes | yes | yes | - | rust | no | destructive | yes | yes |

<!-- END commands -->

## Related

- [The Blowhorn app, screen by screen](/docs/reference/use-the-desktop-app/) - what the Setup screen checks.
- [Plans and limits](/docs/reference/plans/) - what "free during early access" covers.
- [How Blowhorn works](/docs/explanation/how-it-works/) - why your account and the app are separate.
- [Install the Windows preview](/docs/how-to/set-up/install-on-windows-preview/) - the test build for 64-bit Windows 10 or 11.
- [Chrome reference](/docs/reference/chrome/) - how Blowhorn finds Google Chrome.
