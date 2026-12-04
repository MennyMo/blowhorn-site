---
title: "Turn on Bluesky"
description: "Switch a profile's Bluesky on from the Google Chrome sign-in you already have, with nothing to copy or paste."
weight: 66
---

Bluesky needs an app password before Blowhorn can act there. You can have
Blowhorn make one for you from the bsky.app sign-in already in your Google Chrome,
so you never have to copy or paste anything.

## Before you start

- The profile has a Chrome profile mapped to it
  ([Map Blowhorn profiles to Chrome profiles](/docs/how-to/set-up/map-chrome-profiles/)).
- In that Chrome profile, you are signed in at bsky.app with your **main
  password**. A sign-in made with an app password cannot make another one.
- The signed-in account is the profile's Bluesky account.
- If Blowhorn says to, open bsky.app once in that Chrome profile and try
  again. This refreshes a sign-in that has gone stale.

## Turn it on

From the app, open the profile's **Browser** tab and switch **Bluesky** on.

From the command line:

```bash
blowhorn profile auth --platform bluesky --profile NAME --from-chrome
```

Replace `NAME` with the profile's name. To check everything first without
changing anything, add `--dry-run`.

## What it does

It takes about 20 seconds. Blowhorn uses your bsky.app sign-in only while it
runs, to ask Bluesky for a new app password named `Blowhorn NAME`. It then
logs in with that password, checks that it can reach your direct messages,
and saves it in the profile. Your own bsky.app sign-in is never changed or
ended, and Blowhorn does not keep it.

## What you see

- **Success:** the profile says Bluesky is on, and the run reports the
  password's name. The password itself is never shown.
- **Not ready:** a plain sentence says what to do, such as signing in to
  bsky.app, signing in with your main password, or opening bsky.app once.
  Nothing was created.
- **A check failed after the password was made:** Blowhorn deletes the new
  password again and saves nothing.

## What the app password can do

The password can read and send direct messages as well as post. Blowhorn needs
that to check it works. It is kept only in the profile's Bluesky credential
in your account.

## Turning Bluesky off

Turning Bluesky off in Blowhorn does not delete the app password on Bluesky.
To remove it, open bsky.app, then **Settings**, **Privacy and security**,
**App passwords**, and delete the one named `Blowhorn NAME`.

## If it does not work

You can paste an app password instead. Make one in bsky.app under **Settings**,
**Privacy and security**, **App passwords**, with direct message access
turned on, then follow the Bluesky steps in
[Sign a profile in to each platform](/docs/how-to/set-up/platform-accounts/#bluesky).

For every check and result, see [Profiles](/docs/reference/profiles/#bluesky-from-your-chrome-sign-in---from-chrome).
