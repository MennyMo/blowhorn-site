---
title: "Platform sessions in your account"
linkTitle: "Platform sessions"
description: "What each computer reports to your Blowhorn account about the sign-ins its mapped Google Chrome profiles hold, when, and what is never sent."
weight: 229
---

Each computer you sign in to Blowhorn on tells your Blowhorn account which
social accounts its mapped Google Chrome profiles are signed in to. Your
account keeps one report per computer, and your other computers show those
sign-ins beside the mappings in `blowhorn chrome suggest`.

The mappings themselves (which Chrome profile serves which Blowhorn profile),
the read-back at sign-in and what your other computers see are in
[Chrome profile mappings in your account](/docs/reference/chrome-profile-mappings/).

## What a computer reports

One entry per Blowhorn profile, Chrome profile and platform:

| Field | What it holds |
| --- | --- |
| platform | the platform, for example `x`, `linkedin`, `reddit`, `hn` |
| handle | the account's handle on that platform, without a leading `@`, when Blowhorn knows it from the profile's accounts; left out otherwise |
| state | `signed_in`, `signed_out` or `unknown`, from the last session check (`blowhorn profile status --check-sessions`); `unknown` when none was recorded |
| last verified | when that check ran, by this computer's clock; when the mapping was made, if no check ran |
| mapping | the mapping that holds the sign-in: its Blowhorn profile's id and its Chrome profile's folder name, the same pair the [mappings list](/docs/reference/chrome-profile-mappings/) names it by |
| Blowhorn profile | the profile's name (kept for readers that predate the mapping) |
| Chrome profile | Chrome's directory name (`Profile 2`) and the name Chrome shows for it (kept for readers that predate the mapping) |
| identity | `ok`, `drift`, `missing` or `unknown`: whether that Chrome profile still shows the name and account it showed when you mapped it |
| account connection | the id of the profile's account on that platform, when it has one |

Which platforms an entry is for:

- A mapping made with `--for` reports the platforms it names.
- A mapping made without `--for` reports each of LinkedIn, X, Reddit and
  Hacker News the profile has an account or a recorded session check on,
  except a platform another of the profile's mappings is `--for`.
- A mapping made without `--for` for a profile with no account and no session
  check on those platforms has no sign-in to report yet. The mapping itself is
  still in [your account's list of mappings](/docs/reference/chrome-profile-mappings/), so
  it is never lost for having no sign-in.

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
  `blowhorn chrome confirm`, right after the mappings list;
- after a session check (`blowhorn profile status --check-sessions` or
  `--check-platform`), right after the mappings list too, so each sign-in
  names a mapping your account holds;
- when you sign in (`blowhorn auth login`, `blowhorn auth sign-up`), after
  the [read-back of the mappings](/docs/reference/chrome-profile-mappings/#read-back-at-sign-in).

A report with no entries is sent when no mapping holds a sign-in: it clears
the sign-ins your account holds for the computer, and leaves its mappings as
they are.

Nothing is sent when this computer is not registered with your account in the
organization you are using (it registers when you sign in), or when there is no
mapping file on this computer at all: a sign-in rebuilds that file from your
account first.

Reporting never fails the command it follows. When your account cannot be
reached, the command still does what you asked and prints one line starting
`Blowhorn:` on standard error; the next change or sign-in sends the report
again.

At most 64 entries are sent, and one per platform and handle. An entry left
out for either reason is named in that `Blowhorn:` line. While this computer
holds a mapping that [cannot be sent](/docs/reference/chrome-profile-mappings/#what-is-never-sent),
neither the mappings list nor this report is sent.

When your account's server predates the mapping field and refuses a report
because of it (its answer names a session's `mapping`), the same report is
sent again at once without it. Any other refusal is not retried.

## Read back and your other computers

A sign-in does not rebuild anything from this report: mappings come back from
[your account's list of mappings](/docs/reference/chrome-profile-mappings/#read-back-at-sign-in).
`blowhorn chrome suggest` lists, under each mapping your other computers sent,
the sign-ins they reported for it
([Your other computers](/docs/reference/chrome-profile-mappings/#your-other-computers)).

## Organizations

A computer registers with your account in the organization you sign in to, and
reports and reads back in that organization only, with that organization's
mapping file. After `blowhorn auth switch-organization` it reports again once
it is registered in the new organization, which happens at the next sign-in.

## Related

- [Chrome profile mappings in your account](/docs/reference/chrome-profile-mappings/) - the
  mappings list, the read-back at sign-in and your other computers.
- [Map Chrome profiles](/docs/how-to/set-up/map-chrome-profiles/) - make, check
  and remove a mapping.
- [Chrome reference](/docs/reference/chrome/) - every `chrome` command.
- [Profile reference](/docs/reference/profiles/) - what a profile is.
