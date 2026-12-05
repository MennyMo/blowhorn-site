---
title: "Chrome reference"
description: "The requirements, the mapping commands, the launch modes, the extension default, and Linux differences."
weight: 224
---


How Blowhorn finds and reaches your Google Chrome. Every browser run
reads the profile mapping first and refuses a profile without one,
before anything opens. This page describes; the steps live in the
how-to guides under Related.

## Requirements

Install the real Google Chrome, 142 or newer, and sign in before you map
anything: not Chromium, not Chrome for Testing, not a headless build. Blowhorn
drives the Chrome profiles you already use, so without Chrome every browser run
refuses before it acts. Tested Chrome versions, per-feature Chrome minimums
and the DevTools protocol pin are in the
[compatibility matrix](/docs/reference/requirements/#compatibility-matrix) on System
requirements.

Blowhorn looks for `/Applications/Google Chrome.app` or
`~/Applications/Google Chrome.app` on macOS, and on Linux for `google-chrome`,
then `google-chrome-stable`, in every `PATH` directory, then
`/opt/google/chrome/chrome` ([Linux](#linux)). A candidate that resolves to
Chromium or Chrome for Testing, such as a `google-chrome` symlink onto
Chromium, is skipped and the search continues; when no branded Chrome remains,
every browser-backed command refuses with one sentence instead of starting a
bundled browser.

The CLI runs on macOS and Linux: the `extension` and `persistent` drivers run on
both, the `cdp` attach driver is macOS only. The desktop app needs macOS 13 or
newer.

## What it reads, and what it never reads

`blowhorn chrome` reads two files under Chrome's data directory,
`Local State` and `DevToolsActivePort`, and nothing else, with one
exception: `blowhorn chrome discover` also reads bsky.app's stored
sign-in (its `BSKY_STORAGE` entry) in memory, to report who is signed in
(see [its section](#blowhorn-chrome-discover)). It never reads cookies,
saved passwords, any other storage, or the keychain. It writes nothing
there and opens no browser, DevTools, or network connection. Whether
Chrome is running is one bounded process lookup, scoped to that data
directory: a Chrome on another tree (the attach-chrome Chrome, say) does
not count. A Chrome started without `--user-data-dir` runs on Chrome's
own default directory, so when `chrome.data_dir` (or
`BLOWHORN_CHROME_DATA_DIR`) points at another tree, your everyday Chrome
does not count as running on it. These commands are the
exceptions. `blowhorn chrome extension-status` also reads each Chrome
profile's `Secure Preferences` and `Preferences` for the extension's
entry alone (see [its section](#blowhorn-chrome-extension-status)).
`blowhorn chrome discover` reads an allowlisted set of identity fields
for setup's confirm step (see [its section](#blowhorn-chrome-discover));
nothing outside that list, and never a saved password or a cookie's
value beyond the one named there.
`blowhorn chrome map` also asks Chrome to open a window on the
extension's pairing page in the mapped Chrome profile, and creates this
computer's pairing key outside Chrome's directory (see [Pairing](#pairing)).
`blowhorn chrome extension-enable` asks Chrome to open a window on the
extension's Chrome Web Store page in each Chrome profile you name (see
[its section](#blowhorn-chrome-extension-enable)).
`blowhorn chrome open` asks Chrome to open its main profile with no page,
so a Chrome that has never been opened can write its local state (see
[its section](#blowhorn-chrome-open)).
`blowhorn chrome open-profile` asks Chrome to open a window in the
Chrome profile a Blowhorn profile is mapped to (see
[its section](#blowhorn-chrome-open-profile)). When no Chrome is
running, any of them starts Chrome to open that window and leaves it
running; none drives anything in it.

## What it never opens, and when it never starts Chrome

Blowhorn never opens a real Chrome profile folder directly. The Chrome
it launches itself runs on Blowhorn's own folders (its automation
folder, or the dedicated attach Chrome's folder); your profiles are
reached through the Blowhorn extension in your own Chrome, or by asking
your running Chrome to open a tab. A launch aimed at a real profile
folder is refused by name, with no fallback.

And Blowhorn never starts Chrome from a session that cannot reach your
login keychain -- an SSH session, a CI runner, or a shell with no
desktop session of yours behind it (on a Mac: nobody signed in at the
desktop, or somebody else signed in there). Chrome keeps its sign-in
keys in the keychain; started without it, Chrome cannot read them and
signs the profile out. A command that would have to start Chrome from
such a session refuses and says why; use Blowhorn from this computer's
desktop session, signed in to your account, instead. Asking a Chrome
that is already running to open a tab or a profile starts nothing and
is not refused. Only a Chrome running on the run's own folder counts:
with `chrome.data_dir` pointing at another folder, your everyday Chrome
being open does not stop the refusal.

A test or check run that points Blowhorn's Chrome folders at a throwaway
folder under the system temp directory (`BLOWHORN_USER_DATA_DIR`,
`BLOWHORN_CHROME_DATA_DIR`, `BLOWHORN_CHROME_AUTOMATION_DATA_DIR` or
`BLOWHORN_ATTACH_CHROME_DATA_DIR`) starts Chrome on that folder with
`--use-mock-keychain` and `--password-store=basic`, so macOS never asks
for a keychain. Your own Chrome, and any folder outside the temp
directory, never gets those switches: its cookies were encrypted with
your keychain's key.

The extension's native host reads one more thing, only to answer the
status in the Blowhorn side panel: it looks for the extension's own random identifier in
the extension's own IndexedDB files,
`<profile>/IndexedDB/chrome-extension_<extension id>_0.indexeddb.leveldb/`
under the data directory of the Chrome that started it (its
`--user-data-dir`, else Chrome's default), to learn which Chrome profile
is asking. When it finds that identifier in more than one profile (a
copied profile carries the extension's files with it), it names none
of them, and the panel asks you to map this profile in Blowhorn rather
than show another profile's mapping. It
reads no other extension's files and nothing else in the profile, and
writes nothing there.

## The mapping

Each Blowhorn profile maps to one real Chrome profile on this computer,
keyed by hostname. The mapping is never applied on another computer, since
Chrome's directory names differ from one computer to the next.

Each change to the mappings (`chrome map`, `chrome unmap`, a real `chrome
confirm`) sends this computer's whole list of mappings to your Blowhorn
account: only the mappings you made, never a Chrome profile Blowhorn found
but you did not map, and an empty list once you unmap the last one. The
sign-ins each mapped Chrome profile holds follow it. A sign-in reads the list
back: a computer whose mapping file is gone gets its own mappings again, and
the newer of the file and your account's list wins. Your other computers list
this one's mappings and sign-ins, read-only, in `blowhorn chrome suggest`. No
cookie, token, path or Chrome profile email is sent. See
[Chrome profile mappings in your account](/docs/reference/chrome-profile-mappings/) and
[Platform sessions in your account](/docs/reference/platform-sessions/).

Mappings are kept separately for each Blowhorn account signed in on this
computer, and within an account for each organization it belongs to, in a
folder of that account's own that only you can open. Another account
signed in here never sees, changes or removes your mappings, even when it
maps the same Chrome profile. When you switch organization
(`blowhorn auth switch-organization`), you see and change only the
mappings of the organization you switched to: a mapping you made in your
other organization stays as it is, is never taken for a deleted profile's
and released, and is there again when you switch back. Mappings made
before Blowhorn kept them this way stay where they were: each organization
reads its own profiles' rows from them until its first change, which
starts its own copy from those rows alone.

`blowhorn chrome profiles` lists every profile Chrome knows, with the
directory name and the display identity. Chrome does not have to be
running. `blowhorn chrome suggest` prints a proposed mapping for every
Blowhorn profile your account knows. `blowhorn chrome map <profile>
<directory>` writes one mapping; it checks the directory exists in
Chrome and refuses a name Chrome no longer has. `blowhorn chrome unmap
<profile>` removes one mapping. A mapping is identity, never
permission: it says where the run acts, not what it may do, and there
is never a fallback to another profile.

### Pairing

The Chrome extension drives whichever Chrome profile it is installed in, so a
mapping alone cannot stop a run from acting in the wrong one. `blowhorn chrome
map` therefore also pairs the profile: it opens the extension's pairing page in
the mapped Chrome profile, and the page keeps a token tied to this computer, the
Blowhorn profile and the Chrome directory. The token is derived from a random
key Blowhorn keeps on this computer (`chrome_pairing.key`, readable only by you);
it carries no account data. The extension keeps it in its own storage (the
`storage` permission, which shows no install warning) and reports it when a run
connects. Blowhorn opens the page behind the app in front. Once the token is
stored the page shows an Open the side panel button, which opens the Blowhorn
side panel in that window (Google Chrome opens a side panel only on a click).
When Blowhorn opens the page itself to repair a lost connection, the page
closes its own tab instead, as long as the Chrome profile has another tab open:
closing the profile's last window would end the extension's connection to the
Blowhorn app.

Before any action, a run checks the token. It refuses with one sentence when
the Chrome profile is not paired, is paired to another Blowhorn profile (the
sentence names both and the Chrome directory to switch to), or is paired to a
mapping this computer no longer has.

The same key also guards the bridge between a run and the extension. Each
Chrome profile has its own bridge socket beside the key (`ext-<key>.sock`,
the key made from the Chrome directory and the profile's folder), so a run
reaches only the profile it is mapped to, and closing one profile leaves
the others' bridges up. Each socket is
readable and writable only by you, and the native host forwards nothing a
run sends until that run's first message proves it knows a secret made
from the key. The secret is per install, not per profile, and the host
keeps it to itself: it is checked and removed before anything reaches the
extension, so a program on this computer that cannot read the key cannot
drive your Chrome through the bridge, however its messages are shaped.

To pair, or to pair again after the
extension was reinstalled, map the profile to the directory it already has:

```bash
blowhorn chrome map ada 'Profile 2'
```

On the desktop app, the Chrome card on a profile has a pair again button that
does the same. An extension older than pairing cannot report a token; the run
says so once on stderr and goes ahead. The check starts once Chrome updates the
extension to a version that pairs and you re-run `blowhorn chrome map` for each
profile.

## Launch modes

How the run reaches Chrome once the mapping holds:

- The extension default: the run drives your signed-in Chrome through
  the Blowhorn extension. No second browser, no Allow dialog in the
  happy path.
- Attach (`cdp`): the run attaches to the Chrome you have open over the
  debugging protocol. Needs a window open and the Allow dialog
  approved; a scheduled pass gets a short Allow window. Attach is never
  the default (the extension driver is). It is also the one mode that
  interrupts once per profile: opening Blowhorn's tab hands the running
  Chrome a new window through `open -na`, which brings Chrome forward
  once per profile, and the refocus afterwards is best effort, because
  since macOS 14 activation is a request the system may refuse. A
  scheduled `cdp` pass pays that interrupt once per profile too.
- Launch (`persistent`): the run launches Blowhorn's own Chrome from
  the automation directory, in a normal window placed off to the side
  (2500,60), never minimized and never hidden, with the previous app
  re-activated so it takes no focus. A minimized or app-hidden window
  puts the page into `visibilityState: 'hidden'` with timers throttled to
  about one second; the visible
  posture is what keeps a flow's waits running at pace.

Chrome is never launched headless and never replaced with bundled
Chromium: a headless run would announce itself to every site.

### The extension default

The extension driver launches no Playwright. It starts Chrome in one
case: when Chrome is closed and the extension's bridge is missing, a run
opens Chrome on its mapped profile and waits for the extension to come
up (see [Opening Chrome when it is closed](#opening-chrome-when-it-is-closed)).
Otherwise it starts nothing. One
mapped profile holds the bridge per run; a second run that wants it
while it is held stops with `another blowhorn run holds the Chrome
extension bridge (pid <pid>)`, naming the run that holds it, and does
nothing. The holding run sends a heartbeat every 5 seconds, and a
holder that sends nothing -- no request, no heartbeat -- for
30 seconds is stale: the native host closes its bridge socket, a
waiting run may take the bridge, and any request the stale run left
unanswered is failed rather than handed to the next run, so a hung
run cannot wedge the runs behind it. A hello that omits the run's
version, or an installed extension older than the run needs, stops as
`extension_outdated` naming both versions. Anything the extension
cannot do is refused by name.

### Opening Chrome when it is closed

When a run needs the extension and finds no bridge for its mapped
profile, Blowhorn opens that profile, with no
address, so the profile's own startup pages and session restore are left
alone. On a Mac it asks macOS to open Chrome in the background (`open -g`), so
Chrome is meant to stay behind the app you are using and a scheduled run
that starts while you type elsewhere should leave your keystrokes where they
were. It says once, on stderr, `Google Chrome was not running; opening
it with profile <name> (blowhorn-engine-1000).` When Chrome is running
on other profiles only, the mapped profile is not open, so Blowhorn opens
that profile's window in the running Chrome, in the background too, and
says `Google Chrome profile '<folder>' for <name> was not open; opening it
in the background.` Either way the run resumes as
soon as the Blowhorn extension reports in: that profile's native host
announces itself the moment its bridge is up, so the run never waits on a
timer.
Blowhorn opens Chrome without asking, and never closes or restarts it.
Before it opens Chrome it reads the extension's entry in that profile's
`Secure Preferences` and `Preferences`, as
[`blowhorn chrome extension-status`](#blowhorn-chrome-extension-status)
does, and nothing else there.

The run stops at once, naming the cause and what to do, when one of the
following happens. Each has its own error code, printed after the
summary line (`accept: error: chrome unavailable (blowhorn-engine-1003)`)
and given as `code` beside `error` in a `--json` answer:

| Code | When |
|---|---|
| `blowhorn-engine-1001` | Google Chrome is not installed. |
| `blowhorn-engine-1002` | Chrome fails to open, or the session cannot reach your login keychain (SSH, CI, no desktop session). |
| `blowhorn-engine-1003` | Chrome quits before the extension connects. |
| `blowhorn-engine-1004` | The Blowhorn extension is turned off or was removed in the mapped Chrome profile. Nothing is opened: turn it on at `chrome://extensions` in that profile, then run again. |
| `blowhorn-engine-1005` | Chrome opened, but the extension did not connect within the last-resort limit. |
| `blowhorn-engine-1006` | The native host's announcement does not validate, or arrives cut short or damaged. |
| `blowhorn-engine-1011` | The person has no Chrome profile mapped on this computer. `chrome open-profile` refuses before it opens anything. |
| `blowhorn-engine-1012` | The Chrome profile mapped to the person is no longer in Chrome. |
| `blowhorn-engine-1013` | The mapped Chrome profile's name or signed-in account changed since it was mapped. |
| `blowhorn-engine-1014` | Chrome's list of profiles could not be read, so the mapping could not be checked. |
| `blowhorn-engine-1017` | The Blowhorn extension in the mapped Chrome profile did not answer. |
| `blowhorn-engine-1018` | Several Chrome profiles are mapped to the person and none is chosen for the site. |

Codes 1011 to 1014 and 1018 come with the same sentence a terminal has always shown
(it names the `blowhorn chrome` command that mends the mapping), and the
desktop app shows its own words instead of that sentence: for 1011 to 1013
and 1018, with a button (**Choose a Chrome profile**, **Use this Chrome profile**
or **Confirm**); for 1014, asking you to open Google Chrome once and try again.
For 1004, 1005 and 1017 the app offers **Add the Blowhorn extension**, which opens the
extension's Chrome Web Store page in that one Chrome profile (or turns it on there). It also
checks before **Do it now**, and before scheduling a new browser activity, and asks you to add
or turn on the extension first when it is missing or off in that profile.

Every run through the extension says which Chrome profile it drives, once, on standard error
(so a `--json` answer is untouched), for example
`Driving Chrome profile Work (Profile 2, you@example.com) for kate.` The app shows the same
name beside the activity's log as **Chrome profile: Work**.

Codes 1015 and 1016 (you are signed out of Blowhorn; Blowhorn cannot reach its
store) are given as `code` beside `error` in the `--json` answer of any command
that needs your Blowhorn account and cannot reach it. For 1015 the desktop app
offers **Sign in**.

The last-resort limit is 90 seconds. It is a safety net for a Chrome
that opens but never brings the extension up, not how the run learns it
is ready. When it ends the wait, Blowhorn tries the extension once more;
if that reaches the extension and fails for another reason, such as an
outdated extension, you see that reason instead. When the mapped profile
had no Blowhorn extension yet, the message asks you to accept Chrome's
install prompt in that profile. A missing launcher keeps its re-install
message, with no code yet: opening Chrome would not fix it.

A scheduled run checks this before it is claimed. While a pairing page
is still connecting the profile, the run waits rather than starting.
The mapped profile counts as connected only when its host answers on
its own socket; a socket file left by a host that crashed does not
count. When the mapped profile is not connected, Blowhorn repairs the
native host if its manifest or launcher is missing or out of date, then
checks for a native host process from before an earlier upgrade still
answering on the mapped profile's behalf - such a host keeps serving the
old shared socket until something ends it - and ends it, by its own
process id, before opening the profile in the background. Only a process
running the native host from the exact path this install's launcher
names, or the retired host program an older release ran, is ever ended:
a process that only shares the host's name, such as another install's
host or a build of it, is left alone. That alone is
usually enough: ending the stale host
drops the extension's connection to it, and the extension connects
again on its own, which starts the host the current launcher names.
When it still does not connect, the run is held, not failed, with one
line saying Blowhorn could not open the profile and that you can
reconnect it, and Blowhorn tries again on its own ten minutes later. If
a superseded host is still answering after that attempt, the one line
instead asks you to restart Google Chrome, since reconnecting would not
help: that is the one action that ends every such host in that Chrome
instance at once. A pass that is cancelled, stopped or paused, and an
activity paused on its own, open nothing.

The opening, the wait and every code above are handled by a compiled
helper, `blowhorn-chrome-start`, that ships with Blowhorn. Only a Chrome
running on the mapped profile's own Chrome folder counts as running: a
Chrome on another folder, such as the one `blowhorn chrome attach-chrome`
starts, does not, so Chrome is started on the mapped profile's folder
as when no Chrome runs at all. When the profile's bridge comes up in the moment between
Blowhorn's check and the helper's, the helper opens nothing and the run
connects to it. On macOS the helper opens Chrome in the background
(`open -g`), so it does not take focus from the app you are using.

The run stops with one sentence, and nothing else opens Chrome in its
place, when:

| Situation | What to do |
|---|---|
| The helper is missing from your copy of Blowhorn | Reinstall Blowhorn. |
| The helper is not built, in a checkout of the source | Run `cargo build --release -p blowhorn-chrome-start` in `engine/rust`. |
| The helper was built from an older checkout, whose codes no longer match | Build it again, as above. |
| `BLOWHORN_CHROME_START` is set to anything but `rust` | Unset it. It chose between two ways of opening Chrome, and only the helper is left. |

Under the extension default, `blowhorn profile auth` is a sign-in by
hand: it opens the platform's sign-in page once in your mapped Chrome
profile, types nothing, and waits a bounded time for you to finish
signing in, then confirms the session once.

## `blowhorn chrome status`

Whether Google Chrome is installed, whether it is running, and whether
its debugging switch is on. On macOS the installed path is
`/Applications/Google Chrome.app`, then `~/Applications/Google Chrome.app`
(the first one there wins); on Linux it is the lookup in
[Requirements](#requirements). A missing Chrome stops the run with
`ChromeNotInstalled` before any driver starts.

## Flags

`--profile` and `--chrome-profile` pin one Chrome profile for one run.
`--chrome-launch` pins the launch mode for one run. `--pace`,
`--headless`, and `--dry-run` behave as they do everywhere.

## Linux

The `extension` and `persistent` drivers run on Linux as on macOS; the
`cdp` attach driver is macOS only. Chrome is found as in
[Requirements](#requirements). Everything else on this page reads
the same.

## A dedicated attach Chrome (no Allow dialog)

`blowhorn chrome attach-chrome` starts a second Chrome on a tree of
its own (`~/.blowhorn/attach-chrome`), open to remote debugging, so
`--chrome-launch cdp` can attach unattended with no Allow dialog.
Chrome 136 and later ignore the debugging switch on the default data
directory, which is why this is never your daily Chrome.

The port is bound to `127.0.0.1` and has no password, and `127.0.0.1`
is shared by every macOS user on this Mac: any program running as you,
or as any other user signed in here, can drive that Chrome and read its
cookies. So the route is off by default: `start` and `install-agent`
refuse unless you pass `--allow-other-users`, and print that warning
when they run. Sign it in only to the accounts Blowhorn posts from. The
desktop app does not offer it. The tree and every folder Blowhorn
creates under `~/.blowhorn` are owner-only (`0700`).

A debugging port, and Playwright's `--remote-debugging-pipe`, each make
Chrome report `navigator.webdriver` as `true`. `start` and launch mode
both pass `--disable-blink-features=AutomationControlled` and
`--test-type`, which keeps the flag `false` and leaves the
unsupported-flag infobar off.

| action | what it does |
| --- | --- |
| `status` (default) | reads the tree's `Local State`, `DevToolsActivePort` and `SingletonLock`; opens nothing |
| `signin` | opens the tree with no debugging switch, for the one-time sign-in; quit it after |
| `start --allow-other-users` | launches Chrome detached with `--remote-debugging-port=0 --remote-debugging-address=127.0.0.1 --disable-blink-features=AutomationControlled --test-type`, then prints the setup steps |
| `stop` | DevTools `Browser.close` (only when the recorded port is proven that Chrome's own loopback port), waits, then `SIGTERM`; signals only a Chrome started on this tree, never `SIGKILL`, and refuses a tree that is a real Chrome's own folder |
| `install-agent --allow-other-users` | writes and loads `~/Library/LaunchAgents/ai.blowhorn.attach-chrome.plist`, which runs `start` at each login and logs to `data/logs/attach-chrome-agent.*.log` (or `--log-dir`) |
| `uninstall-agent` | unloads and removes that LaunchAgent; Chrome keeps running |

Off macOS every action but `status` is refused by name, and nothing is
started, signalled or written.

It writes no configuration: pointing `chrome.data_dir` at the tree,
and `chrome.launch_mode` at `cdp` for scheduled jobs, stay your
explicit steps. A recorded port counts only while a live Chrome holds
the tree, and it is evidence, not proof. Before a `cdp` run attaches
to this tree, it checks with `lsof` that the recorded port is
listened on by the pid holding the tree, on loopback only, and
refuses otherwise. `--json` on `status` adds `holder_pid`,
`stale_port` and `held_without_debugging`.

## `blowhorn chrome extension-install`

Writes the native-messaging host file Chrome launches to reach the
local Blowhorn app. Re-run it after moving the checkout or
reinstalling the app; without a current host file the extension cannot
talk to the engine.

When a run needs the extension and finds it missing, stale, or outdated
in the run's mapped Chrome profile, it ensures it on demand instead of
failing with a manual step: it repairs the native host manifest and
launcher when missing or stale, registers the extension for that
profile's data directory when nothing is there yet, and re-probes hello
once. If the socket is still missing, the run fails naming what was
repaired and the one remaining step, usually to launch or relaunch
Chrome with that profile; when Chrome is closed, the run opens it
instead (see [Opening Chrome when it is closed](#opening-chrome-when-it-is-closed)). A profile already carrying a Chrome Web Store
install is left alone: Chrome's updater owns it, and Blowhorn never
forces a store update. While another run holds the bridge, no ensure
runs. The same ensure runs ahead of a run with
`blowhorn chrome extension-install --profile <name> --ensure`
(or `--chrome-profile <directory>`); `--dry-run` writes nothing and
reports what it would do. The ensure never starts, restarts, or kills
Chrome, never touches an unmapped profile, and runs once per failure,
never in a loop. Note the registration file is per data directory, not
per profile: it offers the extension to every profile in that one data
directory. A missing native host manifest does not stop a run before the
ensure: the run goes straight to the ensure, and only says the manifest
is missing when the ensure could not write it. When the ensure repaired
or registered something and the extension then connects, the run says
so once on stderr, for example `repaired the native host manifest and
registered the extension; the Blowhorn extension (1.36.6) is connected`.

The native host launcher runs Blowhorn's compiled native host,
`blowhorn-host`: the copy the app's engine carries, or in a source
checkout the one `cargo build --release -p blowhorn-host` builds in
`engine/rust`. `--rust-host` names another build instead, and a later
install or ensure keeps it while it still runs. A native host that is
missing or not executable is refused with how to get it back, and
nothing is written. A launcher an earlier version of Blowhorn left
running its older Python native host is moved to `blowhorn-host` by the
next install, setup or ensure, which says so. `--native-host python` is
refused: that host is gone.

### What the side panel says about your sign-in

The extension asks the native host whether you are signed in to your
Blowhorn account each time the side panel opens or comes back into view,
whenever it reconnects to the host, and while the panel is checking. The
host reads the answer from what this computer keeps for your sign-in
(the saved token and the account it belongs to) at that moment, so it
holds whether the Blowhorn app is running or not, and a sign-out shows
as one as soon as `blowhorn auth logout` (or the app's Sign out) has
finished. When a sign-in, sign-out or organization switch happens while
the panel is open, the host tells the extension within a few seconds.

If the host cannot read your sign-in (for example while your keychain is
locked), the panel says "Blowhorn couldn't read your sign-in." and
offers **Check again**; it never says you are signed out when it does
not know. While the host restarts, the panel shows that it is checking
rather than repeating its last answer.

### A host that reads as outdated

Chrome starts the native host when the extension connects, and keeps
that process until the extension disconnects. A host started by an
earlier app can therefore outlive the app's replacement and answer
`host_status` at an older protocol, or refuse the newer app's snapshot,
which reads as "update the app". When `host_status` reads outdated
(protocol below the minimum, 6, or a snapshot the host refused) and no
run is at work - no tab held, and the last run
sent `input_release` (or, for a run that went away without one, the host
sent it for that run) - the extension drops the port and connects again,
so Chrome starts the host the current manifest names. A run in progress
keeps its host; the switch happens after its `input_release`. The first
switch is immediate; each later one waits at least a minute, doubling
per switch up to an hour, and a host that reads current resets the wait.

### The minimum extension version, both ways

The minimum is checked from both sides. A run refuses an extension older
than the oldest version this Blowhorn accepts (`extension_outdated`, or
the version-skew sentence) and ensures it as above. The app also tells
the extension that minimum: the native host's `host_status` answer
carries `min_extension_version` (host protocol 4). An extension older
than that minimum never shows "You're all set". Its side panel says
"This extension doesn't work with your Blowhorn app yet." and offers
**Upgrade** and **Check for update**, and the extension asks Chrome for
an update on its own, at most once every ten minutes. An older host that
sends no minimum sets no floor.

Both buttons use Chrome's own update calls
(`chrome.runtime.requestUpdateCheck`), never `chrome://extensions`, and
the panel says what Chrome answered: an update downloading, up to date,
checked too recently (try again in a few minutes), or the check failed.
Chrome installs a downloaded update only while the extension is idle,
and the extension is rarely idle while the Blowhorn app runs, so the
extension restarts itself into a downloaded update as soon as no run is
at work: never while a run holds a tab or has not yet released its
input, however long it waits on you. When the profile is ready the
panel keeps a quiet **Check for update** (or **Upgrade to** the
downloaded version once Chrome has one), so you can take an update
before you fall behind. A store update still needs the Chrome Web Store
to publish it first: Blowhorn never claims an update Chrome did not
report. An unpacked install gets nothing from the store; the panel says
so, and the ensure plus a Chrome relaunch is the way forward there.

The extension logs every check, every deferred update and every update
it applies (`upgrading from <old> to <new>`), and logs `updated from
<old> to <new>` when Chrome reports the update installed, in its service
worker's console.

### A copied Chrome profile

A copied Chrome profile carries the same storage, so the nonce the
extension keeps in IndexedDB is found in more than one profile
directory. The host never guesses which copy asked: `chrome_profile`
is null when the nonce is in none or several, and from host protocol 5
the `host_status` answer also says why, in `chrome_profile_reason`
(`not_found`, or `found_in_several_profiles`). On the several answer
the extension rotates its nonce, so each copy becomes unique on the
next ask, and the host answers the same nonce from a short cache while
the rotation lands. The side panel explains instead of offering a
mapping link it cannot act on: "This looks like a copy
of another one. Blowhorn is giving it its own identity."

## What a site sees: the user agent by driver

Your own user agent, on every driver. The extension and attach drivers
run inside your installed Chrome, so sites see the same agent string
your ordinary browsing sends. The launch driver starts that same
installed Chrome, never bundled Chromium, which would announce itself
as HeadlessChrome. A `--headless` request becomes the visible
background window for exactly this reason: headless Chrome sends
`HeadlessChrome` in every request while its hints still claim Google
Chrome. Visible, not minimized: a minimized window puts the page into
`visibilityState: 'hidden'` with timers throttled.

The launched window emulates nothing: the page reads the real screen, the real GPU and
your own permission state. A viewport override, a GPU switch or a blanket permission grant
each gave a reading no real Chrome gives, so the launch passes none of them (measured
2026-10-15).

To see it from the site's side, open the free check at
[Blowhorn Tells](https://tells.blowhorn.ai/) in the Chrome profile a run
uses. It lists the user agent, the automation flags and the other signals
a page can read.

## Extension mode: classic or background

With the extension driver, a run uses one of two behaviors:

| | classic | background |
| --- | --- | --- |
| Blowhorn's tab | opens inactive beside the tab you are on, in a Blowhorn group that is collapsed by default, or in its own window, mostly behind yours (see below) | the same |
| focus emulation | from the first action that takes the debugger | from the first action that takes the debugger; every later page of the run loads with it |
| Chrome's debugging bar | from the first action that needs the debugger until the last one, or until the run ends | the same |
| visible screenshot | captured through the debugger, without selecting the tab | captured through the debugger, without selecting the tab |
| input | synthetic unless `BLOWHORN_EXTENSION_INPUT=trusted` | trusted unless `BLOWHORN_EXTENSION_INPUT=synthetic` |
| bringing the tab forward | never. When Blowhorn needs you it turns the Blowhorn group yellow and opens it, posts a notification when "Tell me when something needs me" is on in Posture, and waits for you to click the tab | the same |
| no Chrome window open | that profile stops and you are asked to open a Chrome window. Opening one itself would bring Chrome in front of what you are doing. A post moves on to the next profile; other commands end there, and nothing that did not happen is recorded | the same |

background is the default. classic keeps the input and debugger behavior of
the Chrome Web Store build 1.12.10 (synthetic input, the debugger only while
an action holds it) with the same tab placement as background, and
`BLOWHORN_EXTENSION_ROLLBACK=classic` forces it on a computer.
Where the mode comes from, top wins:

| layer | spelling |
| --- | --- |
| this computer | `BLOWHORN_EXTENSION_ROLLBACK=classic` forces classic |
| one scheduled job | its `Driver Mode`: `extension-classic` or `extension-background` |
| your account | the extension mode on Settings, Chrome extension (saved as `extensionMode` in your Blowhorn preferences, so it follows you to every computer) |
| nothing set | background |

How the Blowhorn tab group sits beside your tabs between steps is one more
account setting: collapsed (the default) or open, saved as `chromeGroup` in
the same Blowhorn preferences, so it follows you to every computer. Set it on
Settings, Chrome extension, or with `blowhorn chrome extension-mode --group
open` (`default` clears it). A run reads it once when it starts.

Where Blowhorn's tab lives is another account setting, saved as `chromeWindow`
the same way:

| setting | Blowhorn's tab |
| --- | --- |
| `side_tab` (the default) | an inactive tab right after the tab you are on, in your window |
| `own_window` | the selected tab of one window of Blowhorn's own, opened without focus in Chrome's normal window state at the size of the window you used last and 56 px to its right, so it sits mostly behind yours with an edge showing. It holds its own Blowhorn tab group, collapsed or open as above. Blowhorn closes it when a run ends, unless you put a tab of your own in it, and makes a new one for the next run. If you close it first, it makes a new one too |
| `split_view` | a tab in a split view beside the tab you are on, in your window, on Chrome 155 or later. Your tab stays selected and the split tab is visible, so the page reads a real size and a real screen position. On an older Chrome, or when the split cannot be made, Blowhorn works in a window of its own instead, as `own_window` above |

Either way nothing takes focus, your selected tab stays selected, and focus
emulation is on as the extension mode says. The window is never minimized,
placed off screen or opened as a popup. On a Mac a background tab reads its
window's outer size as 0 x 0 (a Chrome behavior), which a page can notice;
the selected tab of its own window can read a real size. `side_tab` stays the
default.

In every setting a run's end closes Blowhorn's tab and its tab group, whether the
run finished, failed or was stopped; it waits while you are looking at that tab,
and never closes your own tabs or the profile's last tab (see
[Choose where Blowhorn works in Chrome](/docs/how-to/settings/where-blowhorn-works/)).

**Keep that edge showing.** On a Mac, `own_window` reads a real size only
while part of Blowhorn's window is visible on the current Space. When the window
is fully covered by other windows, minimized, hidden (Command-H) or on another
Space (desktop), macOS occludes it and the page reads like a background tab.
When your Chrome window fills the screen there is no room for the edge, so leave
a little space on the right of your window, or use `side_tab`.

With no Chrome window
open, `own_window` stops the profile just as the side tab does, and `split_view`
has no tab to split with, so it stops too. Set it on
Settings, Chrome extension, or with `blowhorn chrome extension-mode --window
split-view` (`own-window`, `side-tab`, or `default` to clear it); see
[Choose where Blowhorn works in Chrome](/docs/how-to/settings/where-blowhorn-works/).

## Blowhorn's desktop (Spaces)

If Blowhorn's Chrome work lives on its own macOS desktop instead of beside
your tabs, setup finds or makes that desktop for you, so you never have to
open Mission Control and create one yourself. Start it on a Mac from
Settings, in the Blowhorn's desktop card: **Set up Blowhorn's desktop**. The
card shows where the desktop stands, in plain words, once setup has run. The
same setup from a terminal is `blowhorn chrome spaces-setup` (`--create ask`,
`guided` or `never`, `--no-reuse` to make a new desktop, `--json` for the
result the app stores). Off macOS the card says this is a Mac feature and
offers no button. Setup runs only when you start it, never during a run, and
it works in this order:

1. **Reuse.** If a second desktop or display already exists, setup
   offers it. This is a read-only check and asks nothing of you.
2. **One-click create.** With Accessibility granted at that click, the
   helper opens Mission Control, presses its "+" button for the display
   you chose, closes Mission Control, and confirms exactly one new
   desktop. Mission Control is on screen for a moment, and the desktop
   you were on and the app in front stay unchanged. It refuses when
   Mission Control is busy or the display already has 16 desktops.
3. **Guided click.** If Accessibility is declined or the press fails,
   Blowhorn opens Mission Control and points at "+". You click once,
   and Blowhorn detects the new desktop. It gives up quietly after
   60 seconds with no click.
4. **Beside.** Otherwise, the background tab next to your tabs, as
   always.

You can also set setup to guided-only (never touch Accessibility) or to
never (never create, never open Mission Control). If the desktop is
later deleted, runs never recreate it: they fall back to beside and
say setup is needed again. Setup's result is recorded on this computer
in `chrome-spaces-status.json`, under the app's data folder, and never
synced: a desktop belongs to the computer it was made on. A notification
whose click re-runs setup is planned for the run path; until a run reports a
missing desktop, Settings is where setup runs again.

Automatic creation needs one Accessibility grant, which System Settings
lists as Blowhorn (Privacy & Security, Accessibility). Blowhorn asks for
it only when you start setup, never during a run. Without it, the floor
is one click by you in a Mission Control Blowhorn opens for you. A
window on a desktop you are not looking at still reads as hidden to
the page, so a desktop is a place to keep the work, not a way to hide
it from detection.

`BLOWHORN_EXTENSION_ROLLBACK=1` still swaps the driver for Blowhorn's own
Chrome as before; it says nothing about the mode. `0`, `false` and `off` read
as unset; any other value is refused before the run starts. On Settings the
selector is your account setting; the description under it is the mode this
computer runs, and the card says when the variable overrides the account or
holds a refused value. The features a
mode sets are `placement`, `first_page`, `lease_at_goto`, `quiet_screenshot`,
`checkpoint_front` and `trusted_input`. `first_page` is background only: a new
Blowhorn tab first loads a blank page that belongs to the extension, then the
site, so the site is the tab's second page. A site loaded as a tab's first page
reads its window size as zero while it loads; as the second page it often reads
the real size, but not always (about half the time when measured on
2026-10-17). An extension too old for a background feature runs that feature
the classic way, and the run says so once on stderr and carries on, so the
store build 1.12.10 keeps working in background mode. A run whose mode is not
the default names it once on stderr: `extension mode: classic, from the
account setting`.

Typing follows the input row. In background mode each character is sent
through Chrome's debugger as a real key event, one character at a time on the
same shaped cadence as classic typing, and the field is read back after the
last character; a character with no key on a US keyboard (an emoji, an
accented letter) is inserted as text instead, which the page still reads as
real input. That is what lets X posting, threads, replies and X credential
sign-in run under the extension in background mode: X's editor and sign-in
form read their own input handling, which a written field value never
reaches. In classic mode typing writes the field's value or text with no
input event, and those X flows refuse by name there. Clearing a field
before typing stays a page-side clear in both modes.

A single key press (Enter to send a comment, Escape to close a dialog, a
select-all before replacing a post's text) follows the input row too. In
background mode it is a real key through the debugger, so a select-all
really selects and the typing that follows replaces the text. In classic mode
it is the page's own key event, a key down and up carrying the key and code a
US keyboard sends (Space arrives as a space, Control+A holds Control, and on a
Mac as Command), which the site's key handling reads but which does nothing a
real key would do on its own.

Chrome shows its "started debugging this browser" bar, in every Chrome
window, only while a Blowhorn run is acting, and hides it a few seconds after
Blowhorn lets go; setup steps, health checks and session checks never show it.
A run holds the debugger once, as briefly as it can: from right before its
first click, key press or other step that needs the debugger (never while it
only opens and reads a page) until the run ends. An X or Reddit post run lets
go earlier, right after the press that publishes its last post, so the bar is
gone while Blowhorn reads back what happened. It is never attached and
detached between steps, so the bar does not flash. A run that has nothing to do for 90 seconds lets the debugger go, and
its next step that needs it takes it again. The bar also goes away while
Blowhorn's tab is on a site Blowhorn does not support - a redirect, a sign-in
that passes through another site, or you browsing in that tab - and comes back
with the run's next step that needs the debugger once the tab is on a
supported site again (never while you have paused, taken over or stopped the
run): the debugger never stays attached to a page Blowhorn does not act on. If the Blowhorn app's run
stops without ending cleanly (it crashed or was stopped), the app's helper
ends the attachment for it, so the bar does not wait for the next run.

If you press Cancel on the bar while a run is working, the run pauses and the
Blowhorn side panel asks "Keep Blowhorn working?". **Keep working** goes on
where the run was, and the bar comes back with its next step; **Stop** stops
the run, as **Stop** in the side panel does. Until you answer, the run waits,
however long that takes. The panel shows on every tab of that window while it
asks, the Blowhorn tab included. If the side panel is closed, the Blowhorn
button shows **!**; click it to open the panel and answer. A click or key press that was
under way when you pressed Cancel is done again after **Keep working** only
if none of it had reached the page; if some of it may have, Blowhorn does not
repeat it and the run reports `input_paused`, so check the page. Pausing a run
or taking it over in the side panel lets the debugger go as soon as the click
or key press it is on has finished (at most about a second and a half later),
so the bar leaves within a few seconds, and the run takes it again when you
resume or give it back. What Blowhorn had already seen of the page's network
traffic (such as the answer to a post) is kept, and it watches again from when
you resume; it sees nothing while the run is paused.
Opening developer tools on Blowhorn's tab, or closing that tab, takes the
debugger away: for the rest of that run every click, key press or quiet
screenshot that needs it fails as `input_revoked`, and the error names which
happened. Run it again and leave the tab alone.

## `blowhorn chrome extension-mode`

```bash
blowhorn chrome extension-mode              # the mode a run would use, and why
blowhorn chrome extension-mode classic      # save classic to your account
blowhorn chrome extension-mode default      # clear it, so runs use background
blowhorn chrome extension-mode --group open # keep the Blowhorn tab group open
blowhorn chrome extension-mode --window own-window  # work in a window of its own, mostly behind yours
blowhorn chrome extension-mode --window split-view  # work in a tab split beside yours, on Chrome 155 or later
```

With no mode it reads your account setting from Blowhorn and writes
nothing; when it cannot be read it says why (`account_error`) and shows
the cached setting a run would fall back to. With one it saves `extensionMode` to Blowhorn; sign in
first with `blowhorn auth login`. `--group` saves `chromeGroup` and `--window` saves `chromeWindow`
the same way. `--dry-run`, with a mode, `--group` or `--window`, reads that stored account,
reports it with the change on top, and writes nothing; when the account cannot be read it says why
and changes nothing. `--json` prints one object: `mode`,
`source` (`rollback`, `account` or `default`), `account`, `account_error`,
`rollback`, `rollback_error`, `features`, `group` and `group_account`, `window`
(`side_tab`, `own_window` or `split_view`) and `window_account`, and `written`.

## `blowhorn chrome active-tab`

The front Chrome tab's address and title, asked of the extension through the bridge. The menu-bar
popover's New order asks here first: a tab the extension answers needs no Apple Event, so macOS
never prompts for Chrome. It navigates nowhere, reads no page, and contacts no platform. When no
Chrome with the extension answers a front tab, `--json` carries `tab: null` with `connected` saying
whether any bridge socket answered at all and `detail` naming why. It writes nothing but the bridge
lock, the same lock `blowhorn chrome extension-status` writes.

## `blowhorn chrome extension-status`

Whether the extension is installed, which version answers, and whether
it says connected. A version older than the run needs is the
`extension_outdated` refusal above.

It also reads each Chrome profile's `Secure Preferences`, then
`Preferences`, under the Chrome data directory for the extension's entry,
and lists every profile whose entry came from the Chrome Web Store
(`from_webstore`, or location `INTERNAL`) with its version, as
`webstore_profiles` in `--json`. A loaded-unpacked entry is not listed.
For a store install the report never says Load unpacked: a version too
old for this Blowhorn is told to update in `chrome://extensions`, and a
missing native host is told to run `blowhorn chrome extension-install`.
It writes nothing in that directory. A run itself does not stop there:
when it needs the extension it ensures it on demand, as
`blowhorn chrome extension-install` describes.

`--json` also carries `profile_states`: one item per Chrome profile
directory with a `Preferences` file (Chrome's main profile directory,
`Profile N`, and Blowhorn's own `Blowhorn` and `Blowhorn N`), each
`{profile, state, version, outdated}`, read from the same two files.
`outdated` is whether that version is below the one this Blowhorn needs:
true, false, or null when no version was read (unknown never blocks).
`state` is:

- `enabled` - the extension is in that profile and turned on.
- `disabled` - it is in that profile and turned off. The external route
  always adds it this way until you turn it on there.
- `removed` - Chrome added it from the external-extensions file and you
  removed it. Chrome does not add it again by itself; the store page can.
- `absent` - nothing is recorded there yet: Chrome has not opened that
  profile since the file was written, or no install route is on.

## `blowhorn chrome extension-enable`

```bash
blowhorn chrome extension-enable --chrome-profile 'Profile 1'
blowhorn chrome extension-enable --chrome-profile Default --chrome-profile 'Profile 1' --json
```

Asks Chrome to open the extension's Chrome Web Store page in each
Chrome profile you name, so you can turn the extension on there with one
click: **Enable now** where Chrome already added it turned off, **Add to
Chrome** where Chrome has not picked it up yet. Name a profile with
`--chrome-profile`, the directory `blowhorn chrome profiles` prints, more
than once for several. Each directory must be in Chrome's `Local State`,
the one file it reads; a directory Chrome does not have, or a blank one,
is refused before anything opens. It writes nothing, and whether you then turned the extension on
is read by `blowhorn chrome extension-status` (`profile_states`), never
by this command. `--dry-run` opens nothing.

`--json` prints `ok`, `dry_run`, `url` (the store page) and `profiles`,
one `{directory, display_name, opened, detail}` per profile, where
`detail` says why the page did not open (`chrome could not open the Chrome Web Store page: <reason>`). When it opened in no
profile, `ok` is `false` and the command exits 1.

## `blowhorn chrome open`

```bash
blowhorn chrome open
```

Opens Google Chrome itself, on Chrome's main profile and with no page, so
a Chrome that has never been opened can write its local state. Chrome's
own startup pages are left alone. It writes nothing, maps nothing, and
drives nothing in the window. Flags and the JSON shape are on
[blowhorn chrome open](/docs/reference/cli/chrome/#blowhorn-chrome-open).

## `blowhorn chrome open-profile`

```bash
blowhorn chrome open-profile company
blowhorn chrome open-profile company --sign-in linkedin
```

Opens a window in the Chrome profile the named Blowhorn profile is
mapped to on this computer, so you can look at it or sign in to a
platform there yourself. The mapping chooses the Chrome profile by the
same rule a run uses: with `--sign-in <platform>`, the mapping chosen
for that platform; without it, the profile's only mapping or its
default one. The window opens on that platform's sign-in page, or on a
new tab when no platform is named. Chrome shows the profile's own name
and picture in the window, so it cannot be mistaken for another Chrome
profile.

A profile with no mapping here, several mappings with none chosen, a
mapped directory Chrome no longer has, or a name or account that
drifted since the mapping was made is refused by name and nothing
opens: a mapping is identity, never a guess at another profile, and no
other Chrome profile is opened, read, or changed. Blowhorn asks Chrome
to open the window and steps back -- it drives nothing in it, attaches
nothing to it, and never restarts or closes Chrome, so a Chrome already
running just gains the window. It writes nothing. `--dry-run` opens
nothing.

`--json` prints `ok`, `dry_run`, `profile`, `platform` (the `--sign-in`
platform, or null), `url`, `directory`, `display_name`, `account`,
`opened`, and `detail`, which says why the window did not open
(`chrome could not open that chrome profile: <reason>`). When Chrome
could not be asked, `ok` is `false` and the command exits 1.
The Chrome that opens is the same handoff as `extension-enable`'s, so
on a throwaway Chrome folder under the system temp directory it carries
`--use-mock-keychain` and `--password-store=basic`, and on your own
Chrome it never does.

LinkedIn, X and Reddit work through your own Chrome, so `--sign-in`
with one of them is how you connect it: Blowhorn never asks for the
password. After you sign in, `blowhorn chrome discover` (the desktop's
**Discover**) sees the sign-in and records it as the profile's
account in your Blowhorn account.

`--sign-in youtube` (the desktop's **Turn on YouTube**) is also where you
turn YouTube on. The Blowhorn
extension works on YouTube only in a Chrome profile that allowed it
([sites you turn on](/docs/reference/extension-permissions/#sites-you-turn-on)), so the
window opens first on the extension's own page. Choose **Allow YouTube**,
then **Allow** when Chrome asks, and the page goes on to YouTube for you to
sign in. In a profile that already allowed it, the page goes straight on.
`url` in `--json` is that extension page. A YouTube action in a profile that
has not allowed it stops before it opens anything and names this command.

## `blowhorn chrome create-profile`

```bash
blowhorn chrome create-profile
blowhorn chrome create-profile --sign-in linkedin
blowhorn chrome create-profile --json
blowhorn chrome create-profile --profile-directory 'Blowhorn 2'
```

Gives Blowhorn a Google Chrome profile of its own, for a Chrome that has
only its main profile. It asks Google Chrome to open a new window in a
Blowhorn profile directory, with the same handoff as `open-profile`
(`open -na "Google Chrome" --args --profile-directory=Blowhorn
--new-window chrome://newtab/` on macOS). With no directory it opens the
first unused Blowhorn directory in `Local State`: `Blowhorn`, else
`Blowhorn 2`, `Blowhorn 3`, and so on. A directory outside that family
is refused and nothing opens, so the command never touches a profile of
yours. Chrome makes that profile the
first time and opens the same one every time after, so running it again
for the same directory makes no second profile. That held in a live check
on Google Chrome 156,
both with Chrome already running and with Chrome quit. Chrome gives the
new profile a default name, `Person 1` in that check (the number can
differ on your computer), and the desktop shows the profile as
**Blowhorn's profile** (numbered past the first). It maps nothing, reads
no store and drives
nothing in the window: you sign in there to the sites Blowhorn should
use, then `blowhorn chrome discover` (the desktop's **Discover**)
finds the profile and its accounts. Setup's **Set up Blowhorn's
profile** runs it, and setup offers it both when Chrome has only its main
profile and when it has several profiles already. Profiles' **Add a Google
Chrome profile** runs it too, with an optional label that becomes the new
card's Blowhorn profile name when you turn that card on. The label lives
in the app only: Chrome's own files are never written.

After the window opens, it reads `Local State` back until a short bounded
wait (10 seconds) runs out, so the answer says whether Chrome listed the
profile (`confirmed`): a missing directory after the wait is a named
failure, not a silent spinner, though the window was opened. A `Local State`
it cannot read at all - corrupt or unreadable - ends the wait at once
instead of paying it out; a file that is only missing so far keeps waiting,
the same as a readable file that does not list the profile yet. With
`--sign-in <platform>` the window opens on that platform's sign-in page
instead of a new tab, so setup can guide the sign-in in that window, one
platform at a time, without a mapping: the profile is not mapped yet at
that point.

`--sign-in youtube` opens first on the Blowhorn extension's page that
turns YouTube on, as `open-profile` does: choose **Allow YouTube**, then
**Allow** when Chrome asks, and the page goes on to YouTube. A Chrome
profile Chrome has just made has no Blowhorn extension yet, so Chrome
shows that page as blocked. Then add the extension there with
`blowhorn chrome extension-enable --chrome-profile "<directory>"` and run
`blowhorn chrome create-profile --profile-directory "<directory>" --sign-in youtube`
again, which opens the same profile; the command's last line names the
directory. `url` in `--json` is the extension page.

With `--json` it prints `ok`, `dry_run`, `directory` (the directory
opened),
`already_listed` (whether `Local State` listed the directory before this
run; `null` when that file could not be read), `confirmed` (whether
`Local State` listed it after the open), `platform` (the `--sign-in`
platform, or `null`), `url`, `opened`, and `detail`, which says why the
window did not open, or why the profile was not confirmed. No Google
Chrome is refused before anything opens, and a window Chrome could not be
asked to open exits 1.

## `blowhorn chrome discover`

```bash
blowhorn chrome discover
blowhorn chrome discover --json
```

The survey behind setup's Confirm troops step: for every Chrome profile,
who it is and which platform accounts it holds, with nothing applied.
It reads only this allowlist, and nothing else in Chrome's directory:

- `Local State` and each profile's `Preferences`: the profile's
  directory, display name and Google account identity fields (`name`,
  `user_name`, `gaia_name`) - no other `account_info` field. From
  `Local State` alone it also reads which avatar Chrome shows
  (`use_gaia_picture`, `is_using_default_avatar`,
  `gaia_picture_file_name`) and the address Chrome downloaded the
  Google account photo from (`last_downloaded_gaia_picture_url_with_size`);
  it never opens the photo file itself.
- Each profile's `Login Data` (read-only): the saved-login **username**
  for an allowlist of hosts only - LinkedIn, X, Reddit, Hacker News,
  GitHub, Bluesky and Slack. Never the password column, never form data.
- Each profile's `Cookies`: the **value** of GitHub's `dotcom_user`
  cookie alone (the signed-in GitHub account), and for LinkedIn, X,
  Reddit and Slack only whether a session cookie is **present** -
  never its value, and never the encrypted value of anything. Hacker
  News's session cookie is not read at all.
- Each profile's `Cookies`, for the same session cookies: the
  `expires_utc` **timestamp** of the session cookie, reported per
  platform as `session_expires_at` (ISO-8601 UTC, `null` when the
  cookie is a session cookie with no expiry, or when the platform has
  no session cookie in the allowlist - Hacker News, and Bluesky, whose
  expiry comes from its stored sign-in below).
  The timestamp is metadata, never a cookie value: GitHub's expiry
  comes from `user_session`, not from `dotcom_user`.
- Each profile's `Local Storage`: one entry only, the `BSKY_STORAGE`
  value bsky.app keeps there, because bsky.app keeps its sign-in in
  the browser's storage rather than in a cookie. From it discovery keeps
  the account bsky.app is signed in as (Bluesky's `username`), whether
  that sign-in is good (`signed_in`), when it ends
  (`session_expires_at`; a sign-in past that time counts as signed out,
  as bsky.app shows it), whether it was made with the account's own
  password or with an app password (`session_kind`), and the handles of
  any other Bluesky accounts signed in there (`other_handles`). The
  sign-in's tokens are in that entry: discovery reads them only as far
  as their expiry and scope, never prints, logs, stores or returns
  them, and puts no token in `--json`. The storage files are copied
  into memory and read there: Chrome's lock on them is never taken and
  nothing in the folder is written.

No history, no other storage entry, no other profile file. A database
Chrome has locked or that does not parse reads as "not found", never as
an error. A locked SQLite database is waited on for one second at
most. The Local Storage files are never locked and never waited on:
they are copied into memory, and if the storage changes while it is
copied it is read once more, then reads as "not found". Profiles are read a
few at a time, so a computer with many Chrome profiles does not wait
on each in turn.

The text form prints one activity per profile: its identity, its mapping, and
one line per platform (`username`, `signed in`, or `-`). With `--json`
each profile also carries `resolution` - how its Google email resolves
against your account's users, under the same rule as profile creation:
`one` (with the user, and their account's social links for display
only), `several` (with the candidates), `none` (with the refusal's
sentence) or `no-email` - plus `proposed_slug` and `slug_state` (`free`,
`own`, `taken`, `invalid`) for the profile a confirm would create,
and `mapped_to` and `mapped_platforms`, the profile the Chrome profile
is mapped to and the platforms that mapping is chosen for. When Chrome
shows the Google account photo as the profile's avatar, the profile
carries `avatar_url`, that photo's `https` address on
`googleusercontent.com` (any other address is dropped); a profile that
shows one of Chrome's own pictures, or has no photo, has no
`avatar_url`, and the desktop shows its initial instead. On a mapped
Chrome profile, GitHub carries `token_saved` and Bluesky carries
`app_password_saved`: whether that Blowhorn profile already stores what
a run needs there (a token; a handle with its app password) for the
account Chrome shows, the same handle or login in any case. Neither
secret is ever included. Bluesky's cell always carries `session_kind`
and `other_handles`:

| `session_kind` | Meaning |
| --- | --- |
| `full` | bsky.app is signed in with the account's own password. |
| `app_password` | bsky.app is signed in with an app password. |
| `unknown` | bsky.app's stored sign-in could not be read, or its account is deactivated, suspended or taken down; `signed_in` is then `false`. |
| `null` | No Bluesky account is signed in to bsky.app in this Chrome profile, or its sign-in has expired; `signed_in` is then `false`, and for an expired sign-in `session_expires_at` says when it ended. |

`other_handles` lists the other Bluesky accounts bsky.app holds signed
in there, besides the one in `username`; it is reported only, and
nothing is done with them. The document's `mappings` lists every mapping on this computer, each with
its `profile`, `directory`, `platforms`, `identity` and `detail` (the
sentence a run through it would be refused with, or `null`), including
one whose Chrome profile is gone (`identity` `missing`): `profiles`
cannot list that one, but a run still counts it when it picks a Chrome
profile, so the text form prints its refusal too. Under `--local`
`mappings` is empty. Discovery writes nothing to Chrome, and the social links it shows are
never treated as permission to post. The discovery card reads
`session_expires_at` for each signed-in platform: a session whose
expiry is ahead reads "Signed in as `<identifier>`", and a session that
is expired, expiring within 7 days, or whose expiry could not be read
reads "Session found, may be expired." The expiry is not yet stored
in your Blowhorn account: persisting it on the session account is a
follow-up that needs its storage change approved first.

For LinkedIn, X and Reddit the account is the browser sign-in, so
discovery records it in your Blowhorn account. For each Chrome profile
mapped on this computer, in use, whose identity still reads `ok`, and
for each of those platforms that is in use there and that the mapping
picks this Chrome profile for:

- a sign-in registers the profile's account for that platform (a
  connection of that kind, `connected`, with no credential) and maps it
  to the profile, or reuses the one it already maps;
- a sign-in that ended marks that account `disconnected`. Nothing is
  deleted or unmapped;
- an account the profile turned off (`ignored`) is left as it is.

`--json` lists what was recorded in `accounts` (`profile`, `platform`,
`outcome` - `created`, `reconnected`, `disconnected`, `unchanged` or
`none` - and the `account`), and names each refusal in `account_errors`.
`--local` and `--dry-run` record nothing. Without `--local`, `--json`
also lists your organization's Blowhorn profile names (`profile_names`)
and its members (`members`: `id`, `name`, `email`), the same lists
`blowhorn profile list` and `blowhorn org members` give. The desktop
app's setup shows a `--dry-run` survey first, then runs this one to
record the sign-ins. The desktop app's Discover runs this survey, which is how Home's Connect an account step and every
other computer learn the account is connected. `blowhorn profile status
--check-sessions` records its LinkedIn, X and Reddit verdicts the same
way.

## `blowhorn chrome confirm`

```bash
cat assignments.json | blowhorn chrome confirm --payload-stdin [--dry-run] --json
```

Applies a confirmed assignments document - what setup's Confirm troops
step sends. The document is read from stdin (`--payload-stdin` is
required), so a GitHub token or Bluesky app password inside it reaches
neither the command line nor the log:

```json
{"assignments": [{"directory": "Profile 2", "profile": "ada", "create": true,
  "platforms": {"linkedin": {"attach": true, "session": true},
                "github": {"attach": true, "token": "..."}}}]}
```

Per assignment, in order: resolve the target profile (the directory's
existing mapping, an existing profile named by `profileId` or `profile`,
or, with `"create": true`, a new profile in your Blowhorn account representing
the member `userId` names, or nobody for a brand; `email` and `subject`
are refused by name); store the attached platforms' credentials in
your Blowhorn account (usernames; `LI_CHROME_SESSION` / `HN_CHROME_SESSION`
naming the directory when `session` is set; `GH_TOKEN`; `BLUESKY_HANDLE`
with `BLUESKY_APP_PASSWORD`), never in a file on this computer; then write
the mapping with `chrome map`'s own checks; then record each attached
platform's username as the profile's account there; then record the
attached LinkedIn, X and Reddit sign-ins, as `chrome discover` does. Both
land in each result's `accounts`. A LinkedIn sign-in with no saved
username still becomes the account, and `session` alone writes
`LI_CHROME_SESSION` with no `LI_USERNAME`; any other username platform
with neither a username nor a session is skipped by name in the notes.
Slack writes no key - its note says to capture the session with
`blowhorn profile auth --platform slack <profile>`.
Bluesky attaches only with its app password and GitHub only with its
token, each sent in the document or already stored for the profile under
the same handle or login the assignment writes (in any case, a leading
`@` ignored). An
assignment that turns either on with neither is refused before anything
is written: its result carries `"code": "blowhorn-engine-1022"` and an
`error` naming the platform, so a handle alone is never kept as a
connected account. Check the secret first with `blowhorn profile verify`.
A username omitted from the document is re-read from discovery.

An account is a connection in your Blowhorn account linked to the profile with
`addConnectionToProfile`, the only way an account becomes a profile's. Its
name is the username, and its `metadata.url` is the account page
(`https://x.com/<handle>`, `https://github.com/<handle>`,
`https://www.reddit.com/user/<handle>`,
`https://bsky.app/profile/<handle>`) when the username has that
platform's handle shape, else the platform's home. The profile's handles
(the ones a post is attributed to and a self-amplify check compares) are
read from those pages and from nothing else: a sign-in email names no
page, so it is never taken for a handle. LinkedIn's sign-in is always an
email, so a LinkedIn account found here names no handle until you record
its page with `blowhorn profile accounts <profile> --page
https://www.linkedin.com/in/<name>`; until then an `Amplify` row on
LinkedIn for that profile is skipped by name. The same command records an
X page when the saved X login is an email. `blowhorn profile accounts
<profile> --map <id>` links an account you already have.

`in_use: false` on an assignment records that Chrome profile as not in
use: this computer's mapping for the directory is removed, the Blowhorn
profile is added to `defaults.exclude`, and the profile and its
credentials are kept. `attach: false` on a platform records that account
not in use in `.blowhorn.chrome-not-in-use.json` beside the config file.
The credential is kept, and a later run on this computer skips that
account. Marking the profile in use again removes the name from
`defaults.exclude`. Deleting the Blowhorn profile removes its recorded
per-platform choices with it, so an account it had marked not in use is
not skipped for a different profile later mapped to the same Chrome
profile; a Chrome profile recorded not in use as a whole stays recorded
that way, because that mark is about the Chrome profile itself.
`profile status --chrome --json` reports the refusal on each platform as
`in_use`: `false` for a recorded refusal (a run on this computer skips the
account, whatever its connection says), `true` otherwise, and `null` when
Chrome was not read, the profile maps to no Chrome profile here, or the
record could not be read. The desktop
shows it as one note beside the account on Profiles and on the Browser tab
("Turned off on this computer, so runs skip it."). Nothing clears a refusal but
switching the account on again: a connection made another way never re-enables
an account a person turned off.
Omitting `in_use` applies only the attached activities, as
an older document does. `chrome discover` reports `in_use` on the profile
and on each platform, so the next confirm screen can start a recorded
choice unchecked.

Each assignment answers for itself in `results` (`written` names keys,
never values), so a partial confirm is a successful confirm: the exit
code is 0 when at least one assignment landed, 1 when none did, and 3
on a store outage. A profile recorded not in use has `mapped` null.
`--dry-run` runs every check and writes nothing. No pairing page is
opened; pairing happens on the first run or through `blowhorn chrome map`.

## `blowhorn chrome remember`

```bash
cat choices.json | blowhorn chrome remember --payload-stdin [--dry-run] --json
```

Remembers the confirm screen's choices as they stand, before Confirm -
what setup sends each time you flip a switch there, and what Profiles
sends when you change an account there. The document is read from stdin
(`--payload-stdin` is required) and has the same shape as confirm's, with
only the choices in it:

```json
{"assignments": [{"directory": "Profile 2", "profile": "ada", "in_use": true,
  "platforms": {"linkedin": {"attach": true}, "x": {"attach": false}}}]}
```

Per assignment: the Blowhorn profile the card is for (`profile`, the
proposed slug when the profile does not exist yet), whether the Chrome
profile is in use (`in_use`, omitted means in use), and each account the
card shows a switch for (`platforms`, `attach: false` records that
account not in use, `true` clears a recorded refusal for it). A platform
left out is left as it was recorded. Nothing is created, mapped or
written to your Blowhorn account: this only records what the screen
shows, in `.blowhorn.chrome-not-in-use.json` beside the config file, so
the next `chrome discover` starts a turned-off account off and an
account it has never seen on, and the choice survives an app restart.
It never adds a name to `defaults.exclude`: that is Confirm's, when the
choice is confirmed. The one change it makes there is tidying: before
recording, it drops remembered Chrome profiles that Chrome no longer
lists, and when the last of them was the one Confirm excluded a profile
for, that name comes off the list; every other name, and its comment,
stays as you wrote it. No store is read, so it works
before sign-in. Each assignment answers for itself in `results`, so a
partial remember is a successful remember: the exit code is 0 when at
least one assignment landed and 1 when none did. `--dry-run` runs every
check and writes nothing.

## One run per profile and platform

A profile's session on a browser platform (LinkedIn, X, Reddit, Hacker
News) belongs to one Blowhorn process at a time on a computer. Before a run
opens the session it takes a lock keyed by profile and platform, under
every launch mode. A second run that wants the same profile on the same
platform is refused with "profile `<name>` on `<platform>` is in use by
another blowhorn process; wait for it to finish or stop it": that profile
is skipped, its activities stay queued, and a scheduled job leaves it for the
next pass. Different profiles, or different platforms of one profile,
can run side by side. See [You're in control](/docs/explanation/youre-in-control/).

## Related

- [The Chrome extension, at a glance](/docs/reference/use-the-chrome-extension/) - the side panel and its layout.
- [You're in control](/docs/explanation/youre-in-control/) - every safety control in one place.
- [Install the Chrome extension](/docs/how-to/set-up/install-the-chrome-extension/) - install it.

- [Map Blowhorn profiles to Chrome profiles](/docs/how-to/set-up/map-chrome-profiles/) - write the mapping.
- [Choose how Blowhorn reaches Chrome](/docs/how-to/settings/launch-mode/) - when to leave the default.
- [Chrome extension permissions](/docs/reference/extension-permissions/) - what the extension may do.
- [Messages and exit codes](/docs/reference/messages/) - every refusal sentence.
- [Why Blowhorn uses your own browser](/docs/explanation/your-own-chrome/) - why your Chrome and not a bundled one.
