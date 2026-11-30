---
title: "Connect Google Drive"
description: "Connect a Google Drive account to your Blowhorn account, from the app or the command line, and rename or disconnect it."
weight: 67
---


Connect a Google Drive account to your Blowhorn account. The
connection belongs to you, not to a profile, and you can connect more than one
Google account. Google's answer goes to your Blowhorn account: Blowhorn on your
computer never sees a Google password or token.

## From the app

1. Open Settings from the account menu (or press ⌘,), then choose **Connections**.
2. Choose **Connect**. Your browser opens your Blowhorn account's Google Drive page.
3. Sign in to Blowhorn there if it asks, as the same person who is signed in to
   the app. Then choose your Google account and allow access.
4. Come back to the app. The card says **Connected as** your Google email as soon
   as the connection appears. It checks again every few seconds for five minutes,
   and whenever you come back to the window; **Check again** checks at once.

If your browser showed a problem instead, choose **Connect** again. The `?`
beside the line lists what each problem means.

To change a connection's name, choose **Rename**. To remove it, choose
**Disconnect** and confirm: your Blowhorn account takes back Blowhorn's access
with Google and removes the connection.

## From the command line

Open the page in your browser and wait up to five minutes for the new
connection:

```bash
blowhorn storage connect gdrive --wait 300
```

`--no-browser` prints the address instead of opening it. List, rename and
disconnect your connections by id:

```bash
blowhorn storage list
blowhorn storage rename <id> "Work Drive"
blowhorn storage disconnect <id> --yes
```

`--dry-run` shows what a rename or disconnect would do and changes nothing.
Every command takes `--json`. See [`blowhorn storage`](/docs/reference/cli/storage/).

## When it does not connect

- **Signed in to Blowhorn as someone else in your browser:** sign in there as the
  same person who is signed in to the app, then connect again. An attempt started
  as one person cannot finish as another.
- **Google Drive connections are not available yet:** your Blowhorn account cannot
  connect Google Drive yet. Try again later.
- **No organization chosen:** a connection takes the organization chosen in your
  Blowhorn account on the web, not the one in the app. Choose your organization
  there, then connect again. This comes up only when the app is set to a Blowhorn
  address other than the default `cloud.blowhorn.ai`.
