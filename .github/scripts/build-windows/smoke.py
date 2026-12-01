#!/usr/bin/env python3
"""Smoke for a built Windows preview installer, run on the Windows runner.

Installs the per-user NSIS installer silently into a throwaway folder, runs the packaged
Rust-only engine with every user folder pointed at throwaway ones, and removes it again.
This site is public and the product is private, so nothing the product prints is ever echoed:
each check reports only a fixed label and ok or failed, and its output is discarded.

What it proves: the installer installs with no prompt, the engine answers `--version`,
`config show` and `platforms capabilities --json` (parsable JSON), and the uninstaller runs.
It also registers the native host as the app does and reads the HKCU value back, and runs the
commands a tester meets first. Chrome loading the extension, the app's own registrations, its
window and the uninstall cleanup are `chrome_lab.py`, which the workflow runs after this.

Usage: smoke.py <installer.exe>
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tick_stub  # noqa: E402

TIMEOUT = 300
# The native messaging host's registry key under HKEY_CURRENT_USER (Chrome reads it on Windows).
HOST_KEY = r"HKCU\Software\Google\Chrome\NativeMessagingHosts\com.blowhorn.chrome_extension"
# The one line of the engine's own the smoke may repeat: the front door's fixed trace sentence saying
# why it handed a command to Python ("blowhorn: <words> goes to Python: <why>"), switched on by
# BLOWHORN_FRONT_DOOR_TRACE. Nothing else the program prints is ever shown.
HANDOVER = re.compile(
    r"^(blowhorn: [a-z ]{1,40} goes to Python: [A-Za-z0-9 ,.'()=_-]{1,160}"
    r"|The native host was not registered: [A-Za-z0-9 ,.'():_\\/-]{1,200})$"
)


# A Rust panic's own location and message, the one thing a crash (exit 101) may say, kept to a narrow
# alphabet so nothing else the program printed leaves here ("panicked at <file>:<line>:<col>:" and the line after).
PANIC_AT = re.compile(r"^(thread '[A-Za-z0-9_ <>:-]{1,40}'( \(\d+\))? )?panicked at [A-Za-z0-9_./\\:-]{1,160}:\d+:\d+:$")
PANIC_WHY = re.compile(r"^[A-Za-z0-9 ,.'`()_:\\/<>=-]{1,200}$")


def panic_lines(text):
    """The panic's location line and the message line after it, when the program crashed; else nothing."""
    lines = [line.strip() for line in text.splitlines()]
    for at, line in enumerate(lines):
        if PANIC_AT.match(line):
            why = lines[at + 1] if at + 1 < len(lines) and PANIC_WHY.match(lines[at + 1]) else ""
            return line, why
    return None


def handover_line(text):
    """The program's one fixed handover sentence, when it printed one; nothing else of `text` leaves here."""
    return next((line.strip() for line in text.splitlines() if HANDOVER.match(line.strip())), None)


def run(label, argv, env=None, want_json=False, ok_codes=(0,), cwd=None):
    """Run one check; print its label and ok/failed; never print what the program said."""
    try:
        done = subprocess.run(
            argv, env=env, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT, check=False, stdin=subprocess.DEVNULL
        )
        ok = done.returncode in ok_codes
        why = f"exit {done.returncode & 0xFFFFFFFF:#x}"
        handover = handover_line(done.stderr) or handover_line(done.stdout)
        if handover and not ok:
            why += f"; {handover}"
        panic = panic_lines(done.stderr) if done.returncode == 101 else None
        if panic and not ok:
            print(f"smoke: {label}: panic: {panic[0]} {panic[1]}".rstrip())
        if ok and want_json:
            json.loads(done.stdout)
    except (OSError, subprocess.TimeoutExpired, ValueError) as error:
        ok = False
        why = type(error).__name__
    # Only the exit status or the exception's class: never what the program printed.
    print(f"smoke: {label}: {'ok' if ok else f'failed ({why})'}")
    return ok


# Words only (no secrets, no ids of anything real): commands the Windows engine answers natively.
SWEEP = [
    ["config", "get", "defaults"],
    ["profile", "list"],
    ["profile", "current"],
    ["profile", "get", "nobody"],
    ["content", "list"],
    ["content", "get", "1"],
    ["content", "posts"],
    ["schedule", "list"],
    ["schedule", "get", "1"],
    ["schedule", "why", "1"],
    ["schedule", "destinations"],
    ["schedule", "fleet"],
    ["org", "members"],
    ["store"],
    ["risk", "show"],
    ["analytics", "activity", "1"],
    ["analytics", "activities", "1"],
    ["analytics", "operations"],
    ["analytics", "history"],
    ["analytics", "pages", "list"],
]


def pause_stands(engine, env, cwd):
    """Whether `schedule status --json` reports this computer paused (a fixed true or false is all that leaves here)."""
    try:
        done = subprocess.run(
            [str(engine), "schedule", "status", "--json"], env=env, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT, check=False, stdin=subprocess.DEVNULL
        )
        return json.loads(done.stdout).get("pause", {}).get("paused") is True
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return False


def claimed_report_tick(engine, env, root):
    """A real pass that claims one due `report` row, runs it as the binary's own child and releases it.

    Against the loopback stand-in Cloud (`tick_stub`): one due report schedule, claimed and released. A pass that
    cannot start its job child, runs it wrong or never releases the row fails. Only labels and ok or failed leave here.
    """
    home = root / "claimed-home"
    cloud = home / "cloud"
    cloud.mkdir(parents=True, exist_ok=True)
    (cloud / "desktop-connection.json").write_text(json.dumps(tick_stub.CONNECTION))
    stand = tick_stub.Stand().start()
    try:
        tick_env = dict(
            env,
            BLOWHORN_CLOUD_API_BASE=stand.base,
            BLOWHORN_CLOUD_TOKEN="smoke-token",
            BLOWHORN_CLOUD_ORGANIZATION=tick_stub.ORGANIZATION,
            BLOWHORN_CLOUD_CONFIG_DIR=str(cloud),
            BLOWHORN_HOST_NAME="smoke",
            BLOWHORN_REPORT_ANALYTICS_DIR=str(root / "claimed-analytics"),
            BLOWHORN_REPORT_PROFILE_CACHE_DIR=str(root / "claimed-profiles"),
            BLOWHORN_NO_PLATFORM_HOSTS="1",
        )
        ran = run(
            "schedule tick claims and runs a report row",
            [str(engine), "schedule", "tick", "--log-dir", str(root / "claimed-logs")],
            tick_env,
            False,
            (0,),
            cwd=root,
        )
        released = stand.released()
        print(f"smoke: the claimed row was released: {'ok' if released else 'failed'}")
        return ran and released
    finally:
        stand.stop()


# One refusal sentence of the service's own (`service run` says why it will not start in one line): kept to a narrow
# alphabet and a length, so nothing else the program printed leaves here.
REFUSAL = re.compile(r"^[A-Za-z0-9 ,.'()=_:/\\-]{20,260}$")


def captured_text(path):
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def refusal_line(text):
    """The last three non-empty lines of `text`, every character outside a narrow alphabet shown as '?' and each line
    cut short, so what leaves here is a sentence's words and nothing else (no quotes, braces or control characters)."""
    keep = re.compile(r"[^A-Za-z0-9 .,:;()/\\=_-]")
    lines = [keep.sub("?", line.strip())[:220] for line in text.splitlines() if line.strip()]
    return " | ".join(lines[-3:]) or None


def resident_service(engine, env, root):
    """The resident `service run` the sign-in task starts: it must start, run a pass and write its state.

    Against the loopback stand-in Cloud (`tick_stub`): the service claims and runs the one due report row in its
    first pass, which the stand-in sees released, and writes its `state.json`. Then it is stopped. Only labels and
    ok or failed leave here.
    """
    home = root / "service-home"
    cloud = home / "cloud"
    cloud.mkdir(parents=True, exist_ok=True)
    (cloud / "desktop-connection.json").write_text(json.dumps(tick_stub.CONNECTION))
    logs = root / "service-logs"
    stand = tick_stub.Stand().start()
    service_env = dict(
        env,
        BLOWHORN_CLOUD_API_BASE=stand.base,
        BLOWHORN_CLOUD_TOKEN="smoke-token",
        BLOWHORN_CLOUD_ORGANIZATION=tick_stub.ORGANIZATION,
        BLOWHORN_CLOUD_CONFIG_DIR=str(cloud),
        BLOWHORN_HOST_NAME="smoke",
        BLOWHORN_REPORT_ANALYTICS_DIR=str(root / "service-analytics"),
        BLOWHORN_REPORT_PROFILE_CACHE_DIR=str(root / "service-profiles"),
        BLOWHORN_NO_PLATFORM_HOSTS="1",
        # An AF_UNIX path may be about a hundred bytes: the runner's temp folder is long, so the control socket gets a
        # short folder of its own (the product refuses a longer path and says so).
        BLOWHORN_SERVICE_SOCKET_DIR=tempfile.mkdtemp(prefix="bh"),
    )
    child = None
    ran = False
    state = False
    why = ""
    captured = open(root / "service-output.txt", "w+b")
    try:
        child = subprocess.Popen(
            [str(engine), "service", "run", "--log-dir", str(logs)],
            env=service_env,
            cwd=root,
            stdin=subprocess.DEVNULL,
            stdout=captured,
            stderr=subprocess.STDOUT,
        )
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            if stand.released():
                ran = True
            state = any(logs.rglob("state.json")) if logs.exists() else False
            if ran and state:
                break
            code = child.poll()
            if code is not None:
                why = f"exit {code & 0xFFFFFFFF:#x}"
                captured.flush()
                said = refusal_line(captured_text(root / "service-output.txt"))
                if said:
                    why += f"; {said}"
                break
            time.sleep(1)
        if not (ran and state) and not why:
            why = "no pass within 120s"
    except (OSError, ValueError) as error:
        why = type(error).__name__
    finally:
        captured.close()
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=30)
            except subprocess.TimeoutExpired:
                child.kill()
        stand.stop()
    print(f"smoke: service run claims and runs a pass: {'ok' if ran else 'failed (' + why + ')'}")
    print(f"smoke: service run wrote its state: {'ok' if state else 'failed (' + why + ')'}")
    return ran and state


def service_state(engine, env, cwd):
    """The `state` of `service status --json` (a fixed word, or "running"), or "unreadable"; nothing else leaves here."""
    try:
        done = subprocess.run(
            [str(engine), "service", "status", "--json"], env=env, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT, check=False, stdin=subprocess.DEVNULL
        )
        state = json.loads(done.stdout).get("state")
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return "unreadable"
    if isinstance(state, dict) and "running" in state:
        return "running"
    return state if state in ("absent", "registered", "stopped") else "unreadable"


def service_stop_cycle(engine, env, root):
    """The sign-in task through its life on the runner's Task Scheduler: install, stop (the task is disabled, so it
    stays stopped), read as stopped, uninstall. The task starts the real service in the runner's own session, not in
    the smoke's throwaway folders, so the drain may find nothing to talk to and the stop ends the instance instead;
    what is proven is the disable, the end and the stopped state."""
    work = root / "stop-work"
    work.mkdir(exist_ok=True)
    results = [run("service install (task registered)", [str(engine), "service", "install", "--json"], env, True, cwd=work)]
    results.append(run("service stop", [str(engine), "service", "stop", "--json"], env, True, cwd=work))
    state = service_state(engine, env, work)
    print(f"smoke: service status says stopped: {'ok' if state == 'stopped' else 'failed (' + state + ')'}")
    results.append(state == "stopped")
    results.append(run("service uninstall", [str(engine), "service", "uninstall", "--json"], env, True, cwd=work))
    gone = service_state(engine, env, work)
    print(f"smoke: service status says not set up: {'ok' if gone == 'absent' else 'failed (' + gone + ')'}")
    results.append(gone == "absent")
    return all(results)


def running_from(folder):
    """The names (letters, digits, dots and dashes only) of the processes whose program sits under `folder`, with how
    many of each; what keeps an uninstaller from deleting its files. Nothing else about a process leaves here."""
    quoted = str(folder).replace("'", "''")
    script = (
        "$ErrorActionPreference = 'SilentlyContinue'; "
        f"$root = '{quoted}'; "
        "Get-Process | Where-Object { $_.Path -and $_.Path.StartsWith($root, 'OrdinalIgnoreCase') } "
        "| ForEach-Object { $_.ProcessName } | Sort-Object | Group-Object | ForEach-Object { '{0}x{1}' -f $_.Name, $_.Count }; "
        "exit 0"
    )
    try:
        done = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, timeout=60, check=False, stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return type(error).__name__
    if done.returncode != 0:
        return f"the query failed (exit {done.returncode & 0xFFFFFFFF:#x})"
    names = [line.strip() for line in done.stdout.splitlines() if re.fullmatch(r"[A-Za-z0-9._-]{1,60}x\d{1,3}", line.strip())]
    return ", ".join(names) or "none"


def main(installer):
    root = Path(tempfile.mkdtemp(prefix="blowhorn-smoke-"))
    app = root / "app"
    home = root / "home"
    for folder in (app, home / "AppData" / "Roaming", home / "AppData" / "Local"):
        folder.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update(
        USERPROFILE=str(home),
        HOME=str(home),
        APPDATA=str(home / "AppData" / "Roaming"),
        LOCALAPPDATA=str(home / "AppData" / "Local"),
        BLOWHORN_CLOUD_CONFIG_DIR=str(home / "cloud"),
        BLOWHORN_FRONT_DOOR_TRACE="1",
    )
    results = []
    # NSIS: /S is silent and /D= (last, unquoted) is the install folder.
    results.append(run("install", [installer, "/S", f"/D={app}"], env))
    engine = app / "resources" / "engine" / "bin" / "blowhorn.exe"
    present = engine.is_file() and (app / "resources" / "engine" / "RUST_ENGINE").is_file()
    print(f"smoke: engine present: {'ok' if present else 'failed'}")
    results.append(present)
    if present:
        results.append(run("engine --version", [str(engine), "--version"], env))
        results.append(run("config show", [str(engine), "config", "show"], env))
        results.append(run("platforms capabilities", [str(engine), "platforms", "capabilities", "--json"], env, True))
        # What a tester runs first, with no account: each answers on the Windows engine with no sign-in
        # and no network, and fails the build if it stops doing so.
        results.append(run("config path", [str(engine), "config", "path"], env))
        # Signed out, the engine answers `ok: false` as JSON and exits 3 (a named cause): that is the answer.
        results.append(run("auth status (offline, signed out)", [str(engine), "auth", "status", "--offline", "--json"], env, True, (3,)))
        results.append(run("desktop activity kinds", [str(engine), "desktop", "activity-kinds", "--json"], env, True))
        results.append(run("risk grid (signed out)", [str(engine), "risk", "grid", "--json"], env, True, (3,)))
        results.append(run("service status", [str(engine), "service", "status", "--json"], env, True))
        # What the app runs when a person presses Sign in, as a dry run: the engine names where it would send them
        # and starts no browser and no listener; and the matching sign-out, which removes nothing in a dry run.
        results.append(run("sign-in (dry run)", [str(engine), "auth", "login", "--no-browser", "--dry-run", "--json"], env, True))
        results.append(run("sign-out (dry run)", [str(engine), "auth", "logout", "--dry-run", "--json"], env, True))
        # A no-crash sweep over the rest of the commands the Windows engine answers natively: each is run
        # signed out, in a throwaway folder, and may answer or refuse (exit 0 to 3) but must never crash
        # (a Rust panic is exit 101, a fault 0xC0000005). `schedule status` once panicked here for want of a handler.
        sweep = root / "sweep"
        sweep.mkdir(exist_ok=True)
        crashed = []
        for words in SWEEP:
            done = None
            try:
                done = subprocess.run([str(engine), *words, "--json"], env=env, cwd=sweep, capture_output=True, text=True, timeout=TIMEOUT, check=False, stdin=subprocess.DEVNULL)
            except (OSError, subprocess.TimeoutExpired):
                pass
            if done is None or done.returncode not in (0, 1, 2, 3):
                code = "no answer" if done is None else f"exit {done.returncode & 0xFFFFFFFF:#x}"
                crashed.append(f"{' '.join(words)} ({code})")
                panic = panic_lines(done.stderr) if done is not None and done.returncode == 101 else None
                if panic:
                    print(f"smoke: sweep {' '.join(words)}: panic: {panic[0]} {panic[1]}".rstrip())
        print(f"smoke: no-crash sweep of {len(SWEEP)} commands: {'ok' if not crashed else 'failed (' + '; '.join(crashed) + ')'}")
        results.append(not crashed)
        # This computer's own pause - the file the On duty switch writes, in a throwaway working folder: pause,
        # see it paused in `schedule status`, resume. No sign-in is needed for any of the three.
        work = root / "work"
        work.mkdir(exist_ok=True)
        results.append(run("schedule pause", [str(engine), "schedule", "pause", "--json"], env, True, cwd=work))
        results.append(run("schedule status sees the pause", [str(engine), "schedule", "status", "--json"], env, True, cwd=work) and pause_stands(engine, env, work))
        results.append(run("schedule resume", [str(engine), "schedule", "resume", "--json"], env, True, cwd=work))
        # A real pass, signed out, in the same throwaway folders: it takes the tick lock, writes its heartbeat and its
        # ledger line, claims nothing (a Windows pass claims only the rows this computer can run) and exits 3, the
        # named cause of a store it cannot read. A pass that crashed, hung or left no heartbeat fails the build.
        tick_logs = root / "tick-logs"
        results.append(run("schedule tick (signed out)", [str(engine), "schedule", "tick", "--log-dir", str(tick_logs)], env, False, (3,), cwd=work))
        beat = any(tick_logs.rglob("last-tick.json"))
        print(f"smoke: schedule tick heartbeat: {'ok' if beat else 'failed'}")
        results.append(beat)
        results.append(claimed_report_tick(engine, env, root))
        results.append(resident_service(engine, env, root))
        results.append(service_stop_cycle(engine, env, root))
        # `report`, the one command a Windows pass can run as a job: with no data it writes an empty dashboard into a
        # throwaway folder and opens nothing (--no-open), exiting 0 with a JSON document.
        report_env = dict(env, BLOWHORN_REPORT_ANALYTICS_DIR=str(root / "analytics"), BLOWHORN_REPORT_PROFILE_CACHE_DIR=str(root / "profiles"))
        results.append(run("report (no data, not opened)", [str(engine), "report", "--no-open", "--json"], report_env, True, cwd=work))
        page = any((root / "analytics").glob("*.html"))
        print(f"smoke: report page written: {'ok' if page else 'failed'}")
        results.append(page)
        # The native host registration: write it, read the registry value back, and remove it so the
        # runner's profile is left as found. The key names a throwaway manifest under the smoke's own folder.
        # Called as the desktop app calls it: with the runner's own --json --tee-stdout and --log-dir.
        results.append(run("host registration", [str(engine), "chrome", "extension-install", "--json", "--tee-stdout", "--log-dir", str(root / "logs")], env, True))
        results.append(run("host registry value", ["reg", "query", HOST_KEY, "/ve"], env))
        run("host registry cleanup", ["reg", "delete", HOST_KEY, "/f"], env)
    uninstaller = next(iter(sorted(app.glob("Uninstall*.exe"))), None)
    if uninstaller is None:
        print("smoke: uninstall: failed")
        results.append(False)
    else:
        print(f"smoke: processes still running from the install folder: {running_from(app)}")
        results.append(run("uninstall", [str(uninstaller), "/S", f"_?={app}"], env))
    failed = results.count(False)
    print(f"smoke: {len(results) - failed} ok, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: smoke.py <installer.exe>", file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
