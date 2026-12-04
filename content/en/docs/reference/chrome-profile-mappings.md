---
title: "Chrome profile mappings in your account"
linkTitle: "Chrome profile mappings"
description: "What each computer tells your Blowhorn account about the Google Chrome profiles you mapped, when, what is never sent, how a sign-in reads it back, and what your other computers see."
weight: 230
---

Each computer you sign in to Blowhorn on tells your Blowhorn account which
Google Chrome profiles you mapped there, and to which Blowhorn profiles. Your
account keeps one list per computer. A sign-in reads this computer's list
back, so a computer whose mapping file is gone gets its mappings again, and
your other computers can see where each profile is mapped.

The sign-ins those Chrome profiles hold are a separate report, each sign-in
naming the mapping that holds it: see
[Platform sessions in your account](/docs/reference/platform-sessions/).

## What is sent

Only the mappings you made: a Chrome profile you mapped with
`blowhorn chrome map` (or a real `blowhorn chrome confirm`) to a Blowhorn
profile of the organization you are using. A Chrome profile that
`blowhorn chrome discover` or `blowhorn chrome suggest` found but you never
mapped is never sent. A mapping has no "turned off" state on this computer:
`blowhorn chrome unmap` removes it, and the next list leaves it out. So every
mapping this computer holds for a profile of the organization is sent, and
nothing else.

One entry per mapping:

| Field | What it holds |
| --- | --- |
| Blowhorn profile | the profile's id, the same on every computer and through a rename, and its name now |
| Chrome profile | Chrome's folder name for it on this computer (`Default`, `Profile 3`), never a path, and the name Chrome showed for it when you mapped it |
| for | the platforms you mapped it `--for`; a mapping made without `--for` is the profile's default, for every platform no other mapping of the profile names |
| mapped, changed | when you made the mapping and when it last changed, by this computer's clock |

A mapping with no sign-in, no account and no session check is sent all the
same: it is a mapping you made.

The list is this computer's whole list, and replaces the last one. When you
remove the last mapping, an empty list is sent: your account then records that
you cleared this computer's mappings, and when. An empty list is sent only
then, never because the mappings this computer holds could not be sent.

## What is never sent

No cookie, token, password, app password or other credential. No folder path:
not Chrome's data folder, not a profile folder, not Blowhorn's. No process id
or lock. Not the Google account email a Chrome profile is signed in to, though
the mapping file on this computer keeps it to check the mapping's identity.

A Chrome profile name or a Blowhorn profile name that contains `@` is left out
of its entry, so an email address is never sent in its place.

Some mappings cannot be sent at all: a Chrome folder name that contains `/`,
`\`, `:`, `@` or a control character (DEL included), is `.` or `..`, or is only
spaces; a profile with no id that can be sent; the same mapping twice; more
than 64 mappings. The list replaces your account's whole list, so sending the
rest would remove those from your account, and a later sign-in would then
remove them from this computer too. So while this computer holds one, nothing
is sent: not the list, and not the sign-ins either. One `Blowhorn:` line on
standard error names each one and why; remove it with `blowhorn chrome unmap`
(and map it again if you need it), and the next change or sign-in sends the
whole list.

## When a computer sends it

- after `blowhorn chrome map`, `blowhorn chrome unmap` and a real
  `blowhorn chrome confirm`;
- after a session check (`blowhorn profile status --check-sessions` or
  `--check-platform`);
- when you sign in (`blowhorn auth login`, `blowhorn auth sign-up`), after
  the read-back below.

Each time, the sign-ins report follows it.

Nothing is sent when this computer is not registered with your account in the
organization you are using (it registers when you sign in), or when there is no
mapping file on this computer at all: a sign-in rebuilds that file from your
account first.

Sending never fails the command it follows. When your account cannot be
reached, the command still does what you asked and prints one line starting
`Blowhorn:` on standard error; the next change or sign-in sends the list again.

At most 64 mappings are sent.

## Cleared and never sent

Your account tells the two apart:

| Your account says | Meaning |
| --- | --- |
| reported | the last list held at least one mapping |
| cleared | the last list was empty: every mapping was removed, at the time it records |
| not reported | this computer never sent a list (it predates this, or never mapped anything) |

## Read back at sign-in

When you sign in, Blowhorn reads your account's list for this computer and
compares it with the mapping file here. It reads only the list of this
computer, registered by you: an organization admin's account can see every
member's computers, and Blowhorn checks each list's owner itself, never
trusting a list to be yours because it was asked for.

| This computer | Your account | Result |
| --- | --- | --- |
| any | not reported | this computer's mappings are kept and sent |
| same mappings | reported or cleared | nothing changes, and nothing is said |
| no mapping file | reported | the mappings are rebuilt here |
| mapping file changed after the last list | reported or cleared | this computer's are kept and sent |
| mapping file older than the last list | reported | the file is rewritten from your account's list |
| mapping file older than the last list | cleared | this computer's mappings are removed, as you cleared them |

"Newer" compares the time your account stored the last list with the time
this computer's mappings last changed: the later of when the mapping file last
changed and when its newest mapping was made or changed. Removing a mapping
with `blowhorn chrome unmap` is a change, so it wins over an older list.

A rebuilt mapping takes the Chrome profile's name and account from this
computer's Chrome. It is not rebuilt when Chrome here no longer has that
profile, when Chrome now names it differently than the list did, when the
list does not name the Chrome profile at all, or when another Blowhorn profile already has that Chrome profile here.
A mapping whose Blowhorn profile is gone is no longer registered, so it is
named in a `Blowhorn:` line and dropped, and it never holds the rest. Every
other one not rebuilt is named in a `Blowhorn:` line. When any of those cannot
be rebuilt, the whole read-back is held: the mapping file here is left exactly
as it was (or absent), and no list and no sign-ins are sent, at that sign-in or
the next, so your account keeps its copy. Open Chrome so the profile exists,
or map or unmap here with `blowhorn chrome map` and `blowhorn chrome unmap`.
A rebuilt mapping is for the platforms the list named,
or the profile's default when it named none.

Mappings are compared by Blowhorn profile, Chrome profile and platforms. A
Blowhorn profile renamed, or a Chrome profile Chrome now names differently, is
not a difference: the list sent after the read-back carries the names as they
are now.

If this computer's mapping file changes while you sign in, the file on disk is
kept, one `Blowhorn:` line says so, and signing in again compares them afresh.
If the time the file last changed cannot be read, nothing is compared or
changed, and this computer's mappings, which are what it holds, are sent as
they are; one `Blowhorn:` line says so. When a mapping has to be rebuilt and
Chrome's profile list cannot be read, nothing is changed or sent, so a mapping
is never rebuilt without checking Chrome. When your account answers with a
computer it does not name whole, nothing is compared or changed, and one
`Blowhorn:` line says the mappings were not read back.

The read-back compares the clock of your account's server with this computer's
clock. A computer whose clock is far off can keep a file it should have
replaced, or the other way round.

## Your other computers

`blowhorn chrome suggest` lists the mappings your other computers sent, after
its own proposal, read-only, with what each one is signed in to:

```
mapped on your other computers (read-only; nothing is applied):
  ada    'Profile 3' (Work)  for x    on studio (connected); x @ada_x signed in
  grace  'Default' (Grace)   default  on laptop (disconnected)
to map one on this computer once you have checked it is the same person:
  blowhorn chrome map 'ada' 'Profile 2' --for x
```

Nothing is mapped from another computer: Chrome's folder names differ from one
computer to the next. A `chrome map` line is printed for a profile not mapped
here when exactly one Chrome profile on this computer has the name the other
computer's Chrome showed; run it only once you have checked it is the same
person's Chrome profile. With `--json` the same list is the `elsewhere` array
of the answer ([`blowhorn chrome suggest`](/docs/reference/cli/chrome/)). It is left out
when this computer is not registered with your account in the organization,
or when the read failed; when only the sign-ins could not be read, the
mappings are listed without them.

Only your own computers are listed, never another member's, even when your
account is an organization admin's.

## Organizations

A computer registers with your account in the organization you sign in to,
and sends and reads back in that organization only, with that organization's
mapping file. A computer registered in several organizations sends each
organization its own list when a command runs in it. After
`blowhorn auth switch-organization` it sends again once it is registered in
the new organization, which happens at the next sign-in.

## Related

- [Map Chrome profiles](/docs/how-to/set-up/map-chrome-profiles/) - make, check
  and remove a mapping.
- [Platform sessions in your account](/docs/reference/platform-sessions/) - the sign-ins
  each mapped Chrome profile holds.
- [Chrome reference](/docs/reference/chrome/) - every `chrome` command.
- [Profile reference](/docs/reference/profiles/) - what a profile is.
