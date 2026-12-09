---
title: "The Chrome extension, at a glance"
description: "What the Blowhorn side panel is for, how its layout is arranged, and links to install, permissions, and troubleshooting."
weight: 227
---


The Blowhorn extension is how Blowhorn works in your Google Chrome. It opens as
a side panel on the right of the window. It shows what Blowhorn is doing in this
Chrome and gives you the controls to pause, stop, or take over. It does not add
anything to the pages themselves.

Install and setup are in [Install the Chrome extension](/docs/how-to/set-up/install-the-chrome-extension/).
What the extension may do is in [Chrome extension permissions](/docs/reference/extension-permissions/).
If the panel cannot reach the app, see [Fix the Chrome extension connection](/docs/how-to/troubleshoot/extension-connection/).

## At a glance

Click the Blowhorn button in Chrome's toolbar to open the side panel. If you do
not see the button, open the Extensions menu (the puzzle piece) and pin Blowhorn.

While Blowhorn is working, the panel does not open on the tab it is using, so that
page keeps its full width. Open the panel from any other tab. It comes back on
Blowhorn's tab when Blowhorn needs you, when you take over, and when the run ends.

<figure class="docs-figure">
  <a href="/assets/docs/chrome-extension/extension-layout-annotated.webp"><img src="/assets/docs/chrome-extension/extension-layout-annotated.webp" alt="A Google Chrome window with the Blowhorn side panel open on the right. Numbered callouts mark the Blowhorn toolbar button, the run area, and the This Chrome profile section. The tab is empty." width="1600" height="1156" loading="lazy" decoding="async"></a>
  <figcaption>The side panel, docked on the right of a Chrome window. Shown with the Blowhorn app not connected yet, so the toolbar button is grey and the profile section asks you to install the app. The picture predates the status line and the bar at the bottom; the list below is the panel as it is now.</figcaption>
</figure>

- **1. The toolbar button.** Opens and closes the side panel. When Blowhorn needs you, the button shows **!**.
- **2. The status line.** With nothing running, the heading reads **Standing by** and one line reads "Blowhorn's work shows here." During a run, one line shows a dot and the status: the current step, or **Working**, **Paused**, **Needs you**, **You have control**, **Stopped by you**, or **Done**. The elapsed time shows while Blowhorn is working, paused, or waiting on you.
- **3. The run area.** The task, then the status line. **Details** opens the address and each step. It never shows what was typed. A **?** beside the status line says: "The debugging bar means Blowhorn is typing. It can show in other windows."
- **4. The control bar.** Fixed to the bottom in every state, same three buttons: **Stop**, **Pause** or **Resume**, and **Take over** or **Give back**. While nothing is running **Stop** and **Pause** stay in place and are disabled, and the right-hand button reads **New activity**: it opens a New activity view for the current page on the same bar, with **Back** to return. When the page has exactly one activity (accept, withdraw, invite to the LinkedIn admin page you are on, or a single post), the view preselects it and shows only its fields, such as **Limit**, **Older than** and **Withdraw now** (unchecked, so a withdraw only previews). When the page has several, the title is **This post** for a post you can answer or rally, or **New activity** otherwise, and the view lists the choices. **Answer the line** and **Compose** include a message, a **Snippets** hook (Snippets are not in this version), and a compact **Media** well for images or video. Each platform has its own size and count limits, which the well's tooltip says without inventing numbers. When the page is Hacker News or a site Blowhorn has no orders for (including Facebook, which is not a platform), the title is **No orders here**, the current link is shown, and the run button reads **Share page**. A tip on that title lists the sites Blowhorn works on. The run button starts an ad hoc run now for Accept, Withdraw, Rally, Answer the line (LinkedIn, Reddit and Bluesky) and Invite, and it runs even when the duty toggle is Off; the toggle is a status, not a lock. The button reads **March**, or **Accept** for accept. A message is required before March is available for Answer the line; Rally, Accept, Withdraw and Invite can run with the fields already shown. Invite runs for the admin page you are on. **Compose**, **Share page** and a Slack **Answer the line** cannot start from the panel yet, so the button is disabled with a short tooltip, and so is March while files are in the **Media** well (media does not go with a start yet). When a start fails, the view stays open and its notice reads "Couldn't reach the Blowhorn app." (the app or its command line is missing) or "Didn't start. Try again." Starting means Blowhorn's app launched the run; it does not confirm the run began, so watch the status line. Dragging the Blowhorn tab out of its tab group is the same as **Take over**. **Show me** sits under the status line only when Blowhorn offers to be taught a step. How to use them is in [Watch, pause or take over a run in Chrome](/docs/how-to/manage/watch-and-take-over-a-run/).
- **5. This Chrome profile.** Whether this Chrome profile is linked and ready. Here it reads "Blowhorn needs its app on your Mac," with a setup guide link and **Download the Blowhorn app**. When the app is connected, this section tells you whether the profile is ready, or asks you to map it.

## The toolbar button

<figure class="docs-figure">
  <a href="/assets/docs/chrome-extension/toolbar-button.webp"><img src="/assets/docs/chrome-extension/toolbar-button.webp" alt="The right side of Chrome's toolbar, showing the star, the grey Blowhorn button, the Extensions puzzle piece, a separator, the profile button, and the Chrome menu." width="700" height="113" loading="lazy" decoding="async"></a>
  <figcaption>The Blowhorn button in Chrome's toolbar, to the left of the Extensions puzzle piece. It is grey while the app is not connected.</figcaption>
</figure>

<figure class="docs-figure">
  <a href="/assets/docs/chrome-extension/toolbar-button-connected.webp"><img src="/assets/docs/chrome-extension/toolbar-button-connected.webp" alt="The right side of Chrome's toolbar, showing the star, the full-color Blowhorn button (a teal square with an orange crest and a yellow-and-black horn), the Extensions puzzle piece, a separator, the profile button, and the Chrome menu." width="700" height="113" loading="lazy" decoding="async"></a>
  <figcaption>The Blowhorn button in Chrome's toolbar, to the left of the Extensions puzzle piece. While the app is connected, it shows the full-color icon: a rounded teal square with an orange crest and a yellow-and-black horn.</figcaption>
</figure>

## The side panel when idle

<figure class="docs-figure docs-figure--narrow">
  <a href="/assets/docs/chrome-extension/sidepanel-idle.webp"><img src="/assets/docs/chrome-extension/sidepanel-idle.webp" alt="The Blowhorn side panel when nothing is running. The This Chrome profile section says Blowhorn needs its app on your Mac, with a setup guide link and a Download the Blowhorn app button." width="720" height="993" loading="lazy" decoding="async"></a>
  <figcaption>The side panel when nothing is running, and the Blowhorn app is not connected yet. The heading reads Standing by. The line reads Blowhorn's work shows here.</figcaption>
</figure>

## Related

- [Install the Chrome extension](/docs/how-to/set-up/install-the-chrome-extension/) - add it in each Chrome profile you post from.
- [Watch, pause or take over a run in Chrome](/docs/how-to/manage/watch-and-take-over-a-run/) - Stop, Pause, and Take over in the bar at the bottom.
- [Chrome extension permissions](/docs/reference/extension-permissions/) - what the extension may do.
- [Fix the Chrome extension connection](/docs/how-to/troubleshoot/extension-connection/) - when the panel cannot reach the app.
- [Map Blowhorn profiles to Chrome profiles](/docs/how-to/set-up/map-chrome-profiles/) - link a Chrome profile in the app.
- [The Blowhorn app, screen by screen](/docs/reference/use-the-desktop-app/) - the desktop app that the extension talks to.
- [Chrome reference](/docs/reference/chrome/) - launch modes and the extension default.
