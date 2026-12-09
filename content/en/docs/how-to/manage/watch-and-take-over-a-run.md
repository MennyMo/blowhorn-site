---
title: "Watch, pause or take over a run in Chrome"
description: "Open the Blowhorn side panel to see what Blowhorn is doing in Chrome, pause or stop it, and take over for a sign-in or a check."
weight: 185
---


When Blowhorn works in your Google Chrome through the extension, the Blowhorn side
panel shows what it is doing and lets you stop it, pause it, or take the tab
over for a sign-in or an are-you-human check. Nothing is added to the pages
Blowhorn works on: the panel is part of Chrome, beside the page.

## Open the panel

Click the Blowhorn button in Chrome's toolbar. The side panel opens on the
right of the window. If you do not see the button, open the extensions menu
(the puzzle piece) and pin Blowhorn. While a run is working, the panel stays
closed on the tab Blowhorn is using, so open it from another tab; it is back on
that tab when Blowhorn needs you, when it asks whether to keep working, when you
take over, and when the run ends.

With nothing running the heading reads **Standing by** and the line under it
reads "Blowhorn's work shows here." The bar at the bottom is always there, in
the same order: **Stop**, **Pause**, and **Take over**. With nothing running,
**Stop** and **Pause** are disabled and the right-hand button reads **New
activity**. Click it to start an activity for the page you are on; **Back**
returns to **Standing by**. Below the run, **This Chrome profile** shows whether
this profile is linked and ready, as the toolbar button did before (see
[Install the Chrome extension](/docs/how-to/set-up/install-the-chrome-extension/#check-it-from-the-toolbar)).

## Watch a run

While a run works, the panel shows:

- the task, such as **Post the queue**;
- one status line: a dot, the step Blowhorn is on (or **Working**), and how
  long the run has gone;
- **Details**, which opens the address of the Blowhorn tab and each step as a
  short line: done, in progress, or failed. Typing is one line; the panel
  never shows what was typed.

A **?** beside the status line says: "The debugging bar means Blowhorn is
typing. It can show in other windows." That bar is Chrome's own, while
Blowhorn drives. The **?** in the header says: "Close this panel any time.
Blowhorn keeps going."

## Pause and resume

Click **Pause** in the bar at the bottom. Blowhorn finishes the step it is on,
then does nothing at all, in any tab, until you click **Resume** in that same
spot. A paused run is not timed out and is not counted as a failure. The
status line reads **Paused** and keeps the elapsed time. Chrome's debugging bar
goes away a few seconds after you pause, and comes back when the run needs the
debugger again.

## Stop a run

Click **Stop**, the left-hand button in the bar. Blowhorn finishes recording the
post it is on, then does nothing more in any tab and lets go of the tab. The
run is recorded as stopped
by you, never as failed or as a crash; a scheduled activity that was not yet
posted goes back to the queue for its next turn.

You can also press **Alt+Shift+S** (**Control+Shift+S** on a Mac) from any tab,
even with the panel closed. To change the keys, open `chrome://extensions/shortcuts`.
Hover **Stop** to see the keys you have set.

The panel shows **Stopped by you** for a few seconds, then goes back to
**Standing by**.
The stopped run stays stopped: nothing it asks for afterwards is done.

If Blowhorn had already clicked Post, it records that post as clicked but not
confirmed and does not post it again. Check the profile on the site before you
retry it. Stop between steps when you can.

Known limit: the panel does not remember its state when Chrome restarts the
extension's background worker.

## When Blowhorn needs you

When a site asks for a sign-in, a two-step code or an are-you-human check,
Blowhorn waits. The Blowhorn button shows **!**, the Blowhorn tab group turns
yellow and reads **Blowhorn needs you**, and the status line says what is needed.

1. Click **Take over**, the right-hand button in the bar. Chrome brings the
   Blowhorn tab and its window to the front. Blowhorn does nothing while you
   have the tab. The status line reads **You have control**.
2. Sign in or finish the check in that tab.
3. Click **Give back** in that same spot. Blowhorn carries on from the page
   you leave it on; it reads the page again rather than repeating what it did.

You can also sign in in the yellow tab without opening the panel, as before:
Blowhorn notices when you are done.

You can take over at any time, not only when Blowhorn asks, and give back the
same way. Dragging the Blowhorn tab out of the Blowhorn tab group, into another
group or into a window of its own, is a take over too: the panel reads **You
have control** and **Give back** hands the tab back. The tab stays where you
put it, and Blowhorn carries on in it outside the group. While you have the tab, Blowhorn holds no debugger connection to it,
so Chrome's debugging bar goes away within a few seconds.

## When you press Cancel on Chrome's debugging bar

Pressing Cancel on Chrome's "started debugging this browser" bar during a run
pauses the run, and the panel's status line asks **Keep Blowhorn working?**.
The panel shows on every tab of that window while it asks, the Blowhorn tab
included. Answer in the bar at the bottom:

- **Keep working**, the right-hand button, carries on where the run was. A
  click or key press that was under way is done again only if none of it had
  reached the page; otherwise the run reports it, so check the page before you
  run it again.
- **Stop**, the left-hand button, stops the run, as above.

The run waits for your answer. If the panel is closed, the Blowhorn button
shows **!** and its tooltip asks the question until you open the panel and
answer.

## Teach Blowhorn a step it got stuck on

When a click fails because Blowhorn found nothing to click, or another element
covered the target, the panel offers **Show me**.

1. Click **Show me**. Blowhorn takes you to the tab, as with Take over.
2. Click the element yourself, the way the step should have.
3. Click **Give back**. Blowhorn reads the element you clicked through its
   debugger connection - its role, its name and a selector for it - and keeps
   it as a hint for that page. The next time the same step fails there,
   Blowhorn tries your hint before giving up.

Hints stay on this computer, in the extension's own storage; they are never
sent to your Blowhorn account or anywhere else. A hint only applies to the
page you taught it on. If the site changes and the hint stops matching,
Blowhorn fails the step as it did before, and you can teach it again.

Known limit: Blowhorn records the element your click focused. If your click
moved to another page, there is nothing focused to record and the panel says
so.

## Related

- [The Chrome extension, at a glance](/docs/reference/use-the-chrome-extension/) - the side panel layout when nothing is running.
- [Chrome extension permissions](/docs/reference/extension-permissions/) - what
  the side panel permission allows.
- [Fix the Chrome extension connection](/docs/how-to/troubleshoot/extension-connection/)
