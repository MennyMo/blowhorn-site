---
title: "Platform sessions and Chrome mappings in your account"
linkTitle: "Platform sessions"
description: "What each computer reports to your Blowhorn account about its Chrome mappings and sign-ins, when, what is never sent, and how a sign-in reads it back."
weight: 229
---

Each computer you sign in to Blowhorn on tells your Blowhorn account which
Google Chrome profiles it maps to which Blowhorn profiles, and which social accounts
those Chrome profiles are signed in to. Your account keeps one report per
computer. A sign-in reads this computer's report back, so a computer whose
mapping file is gone gets its mappings again, and your other computers can see
where each profile is signed in.

## What a computer reports

One entry per Blowhorn profile, Chrome profile and platform:

| Field | What it holds |
| --- | --- |
| platform | the platform, for example `x`, `linkedin`, `reddit`, `hn` |
| handle | the account's handle on that platform, without a leading `@`, when Blowhorn knows it from the profile's accounts; left out otherwise |
| state | `signed_in`, `signed_out` or `unknown`, from the last session check (`blowhorn profile status --check-sessions`); `unknown` when none was recorded |
| last verified | when that check ran, by this computer's clock; when the mapping was made, if no check ran |
| Blowhorn profile | the profile's name |
| Chrome profile | Chrome's directory name (`Profile 2`) and the name Chrome shows for it |
| identity | `ok`, `drift`, `missing` or `unknown`: whether that Chrome profile still shows the name and account it showed when you mapped it |
| account connection | the id of the profile's account on that platform, when it has one |

Which platforms an entry is for:

- A mapping made with `--for` reports the platforms it names.
- A mapping made without `--for` reports each of LinkedIn, X, Reddit and
  Hacker News the profile has an account or a recorded session check on,
  except a platform another of the profile's mappings is `--for`.
- A mapping made without `--for` for a profile with no account and no session
  check on those platforms reports nothing yet. Map it `--for` a platform, or
  run a session check, and it is reported. A computer that reports nothing
  clears what your account held for it: see [When a computer
  reports](#when-a-computer-reports), and `blowhorn chrome unmap` for removing
  a mapping.

Your account computes nothing from the report: it stores it and shows it to
you, and to the admins of the organization.

## What is never sent

No cookie, token, password, app password or other credential. No folder path:
not Chrome's data folder, not a profile folder, not Blowhorn's. No process id
or lock. Not the Google account email a Chrome profile is signed in to, though
the mapping file on this computer keeps it to check the mapping's identity.

A handle, a Chrome profile name or a Blowhorn profile name that contains `@`
is left out of its entry, so an email address is never sent in its place.

## When a computer reports

The report is the computer's whole list and replaces the last one:

- after `blowhorn chrome map`, `blowhorn chrome unmap` and a real
  `blowhorn chrome confirm`;
- after a session check (`blowhorn profile status --check-sessions` or
  `--check-platform`);
- when you sign in (`blowhorn auth login`, `blowhorn auth sign-up`), after
  the read-back below.

A report with no entries is sent when the last mapping is removed: it clears
what your account holds for the computer.

Nothing is sent when this computer is not registered with your account in the
organization you are using (it registers when you sign in), or when there is no
mapping file on this computer at all: a sign-in rebuilds that file from your
account first.

Reporting never fails the command it follows. When your account cannot be
reached, the command still does what you asked and prints one line starting
`Blowhorn:` on standard error; the next change or sign-in sends the report
again.

At most 64 entries are sent, and one per platform and handle. An entry left
out for either reason is named in that `Blowhorn:` line.

## Read back at sign-in

When you sign in, Blowhorn reads your account's report for this computer and
compares it with the mapping file here. The newer one wins:

| This computer | Your account | Result |
| --- | --- | --- |
| no mapping file | holds mappings for this computer | the mappings are rebuilt here |
| mapping file changed after the last report | holds older mappings | this computer's are kept and reported |
| mapping file older than the last report | holds different mappings | the file is rewritten from your account's |
| mapping file older than the last report | holds only some of the mappings here | the file is rewritten from your account's, so a mapping that exists only on this computer is removed |
| any | holds nothing for this computer | this computer's are kept and reported |
| same mappings | same mappings | nothing changes, and nothing is sent |

"Newer" compares the time your account stored the last report with the time
the mapping file last changed. Removing a mapping with `blowhorn chrome
unmap` is a change, so it wins over an older report.

A rebuilt mapping takes the Chrome profile's name and account from this
computer's Chrome. It is not rebuilt when Chrome here no longer has that
profile, when Chrome now names it differently than the report did, when the
report does not name the Chrome profile at all, or when another Blowhorn
profile already has it here. Each one not rebuilt is named in
a `Blowhorn:` line, and you map it again with `blowhorn chrome map`. A rebuilt
mapping is for the platforms its report named.

If this computer's mapping file changes while you sign in, the file on disk is
kept, one `Blowhorn:` line says so, and signing in again compares them afresh.
If the time the file last changed cannot be read, nothing is compared, changed
or sent.

When Chrome's profile list cannot be read at sign-in, a newer report is not
applied and nothing is sent, so a mapping is never rebuilt without checking
Chrome.

Your account cannot tell a computer that never reported from one whose last
report was empty: both show no entries. So no entries is never a reason to
remove the mappings on this computer.

The read-back compares the clock of your account's server with this computer's
clock. A computer whose clock is far off can keep a file it should have
replaced, or the other way round.

## Your other computers

`blowhorn chrome suggest` lists what your other computers reported, after its
own proposal, read-only:

```
signed in on your other computers (read-only; nothing is applied):
  ada    x         @ada_x  signed in  on studio (connected)
  grace  linkedin  -       unknown    on laptop (disconnected)
to map one on this computer once you have checked it is the same person:
  blowhorn chrome map 'grace' 'Profile 4'
```

Nothing is mapped from another computer: Chrome's directory names differ from
one computer to the next. A `chrome map` line is printed for a profile not
mapped here when exactly one Chrome profile on this computer has the name the
other computer's Chrome showed; run it only once you have checked it is the
same person's Chrome profile. With `--json` the same list is the `elsewhere`
array of the answer. It is left out when this computer is not registered with
your account in the organization, or when the read failed.

Only your own computers are listed. An organization admin can read every
member's computers in their account, but `chrome suggest` lists only the
computers registered by you.

## Organizations

A computer registers with your account in the organization you sign in to, and
reports and reads back in that organization only, with that organization's
mapping file. After `blowhorn auth switch-organization` it reports again once
it is registered in the new organization, which happens at the next sign-in.

## Related

- [Map Chrome profiles](/docs/how-to/set-up/map-chrome-profiles/) - make, check
  and remove a mapping.
- [Chrome reference](/docs/reference/chrome/) - every `chrome` command.
- [Profile reference](/docs/reference/profiles/) - what a profile is.
