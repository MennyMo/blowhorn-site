---
title: "Install the Windows preview"
description: "Install, update and remove the early Blowhorn build for Windows, and what it does and does not do yet."
weight: 31
---

Install the early preview of Blowhorn for Windows. It is a test build for a
few people: the parts listed below work, and a good deal is not there yet. If
you want the full app today, use a Mac ([Install the app](/docs/how-to/set-up/install-the-app/)).

## Install

Requires 64-bit Windows 10 or 11 and Google Chrome 142 or newer.

1. Download the installer (`Blowhorn-<version>-x64-setup.exe`) from the
   Windows card on the [download page](https://blowhorn.ai/download/), which
   also links its `.sha256` file. Both are on the latest Blowhorn release on
   the
   [blowhorn-site releases](https://github.com/blowhorn-ai/blowhorn-site/releases)
   page too, next to the Mac disk image. (Up to version 3.0.4, each installer
   was a separate **Blowhorn for Windows (preview)** release there.)
2. To check the download first, in PowerShell, in the folder you saved them
   to:

   ```powershell
   Get-FileHash .\Blowhorn-<version>-x64-setup.exe -Algorithm SHA256
   ```

   The hash must match the one in the `.sha256` file.
3. Run the installer. It installs for your user only and asks for no
   administrator password. Windows SmartScreen shows "Windows protected
   your PC", because the preview is signed with our own preview certificate
   (`CN=Blowhorn Preview`), not yet with a publisher certificate. Choose
   **More info**, then **Run anyway**.
4. Open **Blowhorn** from the Start menu.

The app is installed in `%LOCALAPPDATA%\Programs\blowhorn-desktop` (for
example `C:\Users\me\AppData\Local\Programs\blowhorn-desktop`).

The release also carries `Blowhorn-Preview.cer`, the public half of the
preview certificate, if you want to compare its fingerprint with the one in
the release notes. You do not need to import it to install.

## Run the `blowhorn` command

The installer does not put `blowhorn` on your `PATH` yet, so a terminal does
not know the command by its name. The program is in the app's own folder:

```
%LOCALAPPDATA%\Programs\blowhorn-desktop\resources\engine\bin\blowhorn.exe
```

Every `blowhorn ...` command on this page means that program. To run it by
its short name in PowerShell, give it an alias first:

```powershell
Set-Alias blowhorn "$env:LOCALAPPDATA\Programs\blowhorn-desktop\resources\engine\bin\blowhorn.exe"
blowhorn --version
```

The alias lasts until you close that PowerShell window. To have it in every
new window, add the `Set-Alias` line to your PowerShell profile (`notepad
$PROFILE` opens it, and offers to create it if there is none).

In Command Prompt, or without the alias, run it by its full path:

```
"%LOCALAPPDATA%\Programs\blowhorn-desktop\resources\engine\bin\blowhorn.exe" --version
```

The command, the app and the background service share one folder for their
settings (`.blowhorn.yaml`), this computer's pause and their logs:
`%LOCALAPPDATA%\Blowhorn\home` (for example
`C:\Users\me\AppData\Local\Blowhorn\home`). A setting you change in the app
is the one the command and the service read, and the other way round.

## What works in the preview

- Installing and removing the app, silently or with the wizard, with no
  administrator rights.
- The app opening to its setup, and the menu bar hidden until you press Alt.
  Setup checks Google Chrome before anything else: if Google Chrome is
  missing, older than 142 or has never been opened, the first screen asks for
  that (for example "Open Google Chrome once so it can set itself up"), and
  carries on by itself once it is done. If its button does not open Google
  Chrome, the screen says so: open it from the Start menu, then come back to
  Blowhorn. The welcome screen and its sign-in
  button come after. The tray icon is drawn white on a dark
  taskbar and black on a light one, so it can be seen.
- The app registering its Chrome connection and its start-at-sign-in task for
  your user when it starts, with no extra step from you, and the uninstaller
  removing both.
- The engine's own commands, with no Python on your computer: its version
  (`blowhorn --version`), its settings (`blowhorn config show`), and what each
  platform can do (`blowhorn platforms capabilities`).
- `blowhorn --help` lists the commands this version answers on Windows, and
  `blowhorn <command> --help` explains each one. A command that is not in
  that list is not available on Windows yet.
- Account, profile, schedule and content reads, as the native engine answers
  them. These are built and tested elsewhere and not yet tried against a real
  account on Windows.
- Seeing your Google Chrome and its profiles, and connecting a Blowhorn profile
  to one: `blowhorn chrome status`, `blowhorn chrome profiles`,
  `blowhorn chrome map` (which opens the connect page in that Chrome profile) and
  `blowhorn chrome unmap`. These are tested on a throwaway Chrome, not yet on
  your own signed-in Chrome.
- More of what the app's screens read and write, which earlier previews
  refused with "not available on Windows yet": the suggested Chrome
  connections (`blowhorn chrome suggest`), the extension mode
  (`blowhorn chrome extension-mode`), the Chrome profiles you mark as not in use
  (`blowhorn chrome remember`), what a dropped link is
  (`blowhorn classify-url`), your Google Drive connections
  (`blowhorn storage`), the Profiles screen's read (`blowhorn profile status`,
  without `--check-sessions`), checking a Bluesky app password or GitHub token
  (`blowhorn profile verify`), the starter schedule
  (`blowhorn schedule bootstrap`), and the saved support packages and failure
  reports (`blowhorn diagnostics opened`, `reports`, `report` and `spool`).
  These were tried on one Windows 11 computer before sign-in; the ones that
  read your account are not yet tried against a real account on Windows.
- Making a support package with `blowhorn diagnostics bundle`, to keep when you
  ask for help. It needs two folders: `--log-dir`, the logs to read, and
  `--output`, a new folder to create (it must not exist yet). In PowerShell,
  with the alias above:

  ```powershell
  blowhorn diagnostics bundle --log-dir "$env:LOCALAPPDATA\Blowhorn\home\data\logs\machine" --output "$env:USERPROFILE\Desktop\blowhorn-support"
  ```

  It writes `support.tgz` into the new folder and uploads nothing. `machine`
  is the logs folder before anyone is signed in; once you are signed in, use
  the folder the app's Service tab names in its Logs row. Tried on one
  Windows 11 computer, before sign-in. To read the package back and send it,
  see [Send a support package](#send-a-support-package).

## What does not work yet

- Posting to X, LinkedIn, Reddit, Hacker News and Bluesky. A command the
  Windows engine does not answer says so plainly, points you to
  `blowhorn --help` for the ones it does, and changes nothing.
- The background service that runs your schedule when you sign in to Windows:
  the app sets it up the first time it starts and it runs a pass, but the only
  scheduled command a Windows computer can run so far is `report`. A schedule
  row for any other command is left for another computer to run, and
  `blowhorn schedule why` says so. Nobody has yet watched it start at a real
  sign-in.
- The Chrome extension doing anything with the app. The app registers the
  connection for your user when it starts, Chrome starts it, and
  `blowhorn chrome map` opens the connect page, but finishing the pairing and
  acting on a page have not been tried on Windows yet. The app cannot yet tell
  whether the extension is connected (`blowhorn chrome extension-status` is
  not available on Windows yet), so setup does not show it.
- From the app on Windows, these are not available yet: the first-run setup
  step (`blowhorn setup`), finding the accounts signed in to your Chrome
  profiles and confirming them (`blowhorn chrome discover` and
  `chrome confirm`), installing the extension in every Chrome profile and
  turning it on in one (`chrome extension-install --all-profiles`,
  `chrome extension-enable`), opening a profile's Chrome window
  (`chrome open-profile`, `chrome create-profile`), the front tab
  (`chrome active-tab`), stopping every computer (`blowhorn stop --all`),
  checking sign-ins (`blowhorn profile status --check-sessions`), signing in
  to a platform (`blowhorn profile auth`), collecting analytics, and a dry run
  of a post (`blowhorn post --dry-run`).
- The tray icon, notifications and every screen after sign-in: nobody has yet
  checked them on a real Windows computer. Tell us what you see.
- `blowhorn` as a command on your `PATH`: the installer adds nothing to it
  yet. See [Run the `blowhorn` command](#run-the-blowhorn-command).
- Windows Store packaging and a publisher-signed installer.

## Send a support package

A support package is read and approved by you before anything leaves your
computer. [Reviewed support packages](/docs/reference/support-packages/)
explains each step and what the package holds. Windows previews up to 3.0.5
run only the first command below and answer that the others are not available;
with one of those, make the package and write to
[support@blowhorn.ai](mailto:support@blowhorn.ai) or use the form at
[blowhorn.ai/support](https://blowhorn.ai/support/).

In PowerShell, with the alias above:

1. Make the package and read it back. Neither command uploads anything.

   ```powershell
   $review = "$env:USERPROFILE\Desktop\blowhorn-support"
   blowhorn diagnostics bundle --log-dir "$env:LOCALAPPDATA\Blowhorn\home\data\logs\machine" --output $review --json
   blowhorn diagnostics bundle-preview --file "$review\support.tgz" --json
   ```

   The preview prints every file in the package and the package's `sha256`.
   Read all of it.

2. Save what you want to tell us as `feedback.json` in that folder:

   ```json
   {
     "reason": "issue",
     "message": "Expected: ... Actual: ... Steps to reproduce: ...",
     "contactPreference": "anonymous"
   }
   ```

   Then prepare the case, with the `sha256` from the preview in place of
   `ARCHIVE_SHA256`. This is still on your computer only:

   ```powershell
   blowhorn diagnostics case-prepare --file "$review\support.tgz" --feedback-file "$review\feedback.json" --state-file "$review\case.json" --approve-sha256 ARCHIVE_SHA256 --api-base https://cloud.blowhorn.ai --json
   ```

   It prints your feedback as it will be sent and a `requestSha256`. Keep
   `case.json` to yourself: it is the private record a retry uses.

3. Send it, with that `requestSha256` in place of `REQUEST_SHA256`. This is
   the one step that uploads:

   ```powershell
   blowhorn diagnostics case-send --state-file "$review\case.json" --approve-sha256 ARCHIVE_SHA256 --approve-feedback-sha256 REQUEST_SHA256 --json
   ```

   An answer with a `packageReference` and `"state": "pending"` or
   `"submitted"` means your package arrived. `"error": "no-client-key"` means
   this build of the preview carries no support key: nothing was sent and
   trying again will not help, so write to
   [support@blowhorn.ai](mailto:support@blowhorn.ai) or use the form at
   [blowhorn.ai/support](https://blowhorn.ai/support/) instead. Any other
   error says whether trying again can help (`retryable`). To try again, run
   the same `case-send` command; never run `case-prepare` a second time for
   the same report.

Tried on one Windows 11 computer: steps 1 and 2, and step 3 as far as
`no-client-key`. A send that arrives has not been tried from Windows yet.

## Stop the background service

```
blowhorn service stop
```

stops the background service: it lets a pass in flight finish, then turns the
service's start-at-sign-in task off. **On Windows a stopped service stays
stopped when you sign in again.** (On macOS a stop lasts until your next
sign-in.) `blowhorn service status` then says it was stopped by you, which is
not a failure. `blowhorn service start`, or opening Blowhorn again, turns it
back on. `blowhorn service uninstall` removes the task altogether.

## Update and remove

To update, download the newer installer from the
[download page](https://blowhorn.ai/download/) and run it over the old one;
your data stays in your Blowhorn account. The app keeps its own settings on
this computer in `%APPDATA%\Blowhorn` (for example
`C:\Users\me\AppData\Roaming\Blowhorn`). Earlier previews kept them in
`%APPDATA%\Blowhorn Dev`: the first time a newer preview opens, it copies them
across, so you are not asked to set up again, and it leaves the old folder as
it is.

Earlier previews also kept the engine's settings and logs for the app in a
`home` folder inside that app folder, apart from the ones the background
service and the command used in `%LOCALAPPDATA%\Blowhorn\home`. The first
time a newer preview opens, it copies whatever that `home` folder has and
`%LOCALAPPDATA%\Blowhorn\home` lacks into `%LOCALAPPDATA%\Blowhorn\home`, once.
It never replaces a file already there: where both had a `.blowhorn.yaml`, the
one in `%LOCALAPPDATA%\Blowhorn\home` stays, and the app's earlier copy is left
in `%APPDATA%\Blowhorn Dev\home` for you to compare. To remove Blowhorn, open **Settings, Apps,
Installed apps**, choose **Blowhorn** and **Uninstall**. The uninstaller
removes the app, its Chrome connection and its start-at-sign-in task, and
leaves your data folder alone.
