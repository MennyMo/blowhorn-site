---
title: "How the MCP server keeps you in control"
description: "How the MCP server, the CLI, dry runs, confirms and approvals fit together when an AI assistant drives Blowhorn."
weight: 292
---

An AI assistant that connects to Blowhorn over MCP gets no powers of
its own. The hosted server at `https://mcp.blowhorn.ai` serves
23 tools at Cloud 1.0.415: 13 read tools and 10 write tools. The writes
add or change content in your queue, create or change schedules, pause
or stop an organization's scheduled work, or upload an image or video
through your Google Drive. They do not publish, approve or run
anything:
your desktop app posts what they write, on your own schedule. Writes
you make in the app,
or through the CLI, keep the rules below. This page explains how those
pieces fit together. The
setup steps are in [Connect an AI assistant over
MCP](/docs/how-to/set-up/connect-mcp-client/), and the exact rules are
in the [MCP server reference](/docs/reference/mcp-server/).

## A thin layer over the CLI

The desktop app's process holds no Blowhorn logic of its own. When it
runs a tool, it runs the matching `blowhorn` command on your computer
and hands back what it printed. The hosted server does not do that:
it serves 23 tools at Cloud 1.0.415, 13 reads and 10 writes that add or
change content and schedules and never publish, approve or run
anything. There is one
tool per command on the desktop process, built
from the same command descriptions the CLI reference is built from,
except a few that are hidden by default (see below). A new command
becomes a new tool once the app's `blowhorn mcp-server` binary is
rebuilt, since the binary carries the command descriptions inside it.

That design is deliberate. Every limit Blowhorn already enforces
lives in the command, not in the door you came through. Pacing, risk
limits, pauses, quiet hours, the approval gate and the rule against
posting twice all apply to a tool call because a tool call is a
command run. There is no second path that could drift from the first.

## What the server tells the assistant

Each tool carries hints that MCP clients read: whether it only reads,
whether it may destroy or overwrite something, and whether it reaches
beyond your computer. Blowhorn records those facts once per command,
in the command descriptions the tools are built from, and the server
refuses to start if any command lacks them. It never guesses.

The destructive hint draws a line between two kinds of change. An
additive tool only adds new things, such as a post, a comment, a
follow, a Slack message or a new record. Blowhorn's own bookkeeping
on the record it just acted on, such as marking a content item as
posted, does not count as changing what already exists. A
destructive tool may change or remove something that is already
there: it edits, overwrites, deletes, unfollows, pauses or stops.
Where a command could do either, it counts as destructive. A client
may ask you only before a destructive call, so keep in mind that an
additive call still reaches the outside world: a post is new, and it
is also public.

Hints are advice to the client. Many clients use them to decide when
to ask you before a call. The rules below are what Blowhorn itself
enforces, whatever the client does with the hints.

## Dry run first, confirm to act

A tool that only reads runs as asked. A tool that changes anything
runs as a dry run unless the call says `confirm`. So the first answer
to "queue this post" is a rehearsal: what would be written, with
nothing written. The assistant has to come back and confirm.

That gives you a natural place to say no. A careful assistant shows
you the dry run and asks before it confirms. Your client's own
approval prompt adds a second stop before any tool runs at all.

## Some tools stay out of reach

A few commands remove or replace your Blowhorn install or sign you
out: uninstalling Blowhorn, uninstalling the background service,
signing out, and building or installing the desktop app. Those are
hidden from MCP clients by default. An assistant cannot see them, so
it cannot call them by mistake or be talked into it.

You can serve one when you need it, by naming it in the server's
settings in your client's config. Each tool is named on its own, so
opening one never opens the rest, and a name that is not a hidden
tool stops the server at startup instead of being quietly ignored. An
opted-in tool is still a dry run until the call confirms it.

## Approvals stay with a person

The server marks every call it runs as an agent's
(`BLOWHORN_ACTOR=agent`), whatever its own environment says. Setting
`BLOWHORN_ACTOR=human` in a client's config does not change that: the
server ignores it and says so when it starts, so no config can make an
assistant look like a person. Blowhorn's approval mode reads that mark.
Approval mode is a Team plan feature: on a plan that includes approval
before publishing, under approval mode `agent` or `all`, what an
assistant queues waits for a person, and its ad-hoc actions are held the
same way. No plan includes it yet, so for now the mode is `off`.

Approving is a person's act. The approve command refuses an agent
caller in every mode, so an assistant can queue work but cannot
approve it. On this server, `confirm` is the assistant's go-ahead for
a single call. It is not your approval in the app. If you want to see
every post before it goes out, use the approval mode and the queue on a
plan that includes it, not a confirmed call.

Under approval mode `off`, which is every run's mode until your plan
includes approval before publishing, nothing waits. An assistant's
confirmed writes keep the approval it sets, and a confirmed action
publishes. Until then, leave calls unconfirmed (they run as dry runs)
and confirm only what you have read.

## Secrets stay out of the conversation

The assistant never needs your platform credentials. The commands
read them the way they always do, from your Blowhorn account
and your computer. On the way back, the server replaces any value
under a secret-named key that could carry a secret, and any
secret-shaped text, before the result reaches the client. A yes or no,
an empty value, or a value from a fixed list, such as whether a token
is set, comes through as it is, so the assistant can still tell what
is configured. It never logs a tool's arguments, because
an argument can itself be a secret.

## The hosted server

Clients connect to the hosted server at `https://mcp.blowhorn.ai`
(Streamable HTTP). The steps are in [Connect an AI assistant over
MCP](/docs/how-to/set-up/connect-mcp-client/). Sign-in is OAuth 2.1 with
dynamic client registration and PKCE, or a Bearer Cloud API token.
Cloud 1.0.415 serves 23 tools through it. Thirteen
reads: `listContentItems`, `getContentItem`, `getEvents`,
`getConnections`, `getPlatformSessions`, `listSchedules`,
`getScheduleById`, `getMediaAssetQuota`, `listMediaAssets`,
`getMediaAsset`, `getChromeProfileMappings`, `getOrgSchedulePause` and
`getOrgScheduleStop`. Ten writes: `insertContentItem`,
`updateContentItem`, `updateContentItemFields`, `retractContentItem`,
`createMediaAsset`, `completeMediaAsset`, `createSchedule`,
`updateSchedule`, `updateOrgSchedulePause` and
`updateOrgScheduleStop`. Newer Cloud versions add more tools; `tools/list` shows the current set.
The content and media writes need the `content:write` scope, the
schedule writes `createSchedule` and `updateSchedule` need
`schedule:write`, and `updateOrgSchedulePause` and
`updateOrgScheduleStop` need `controls:write`. Approval before publishing is a plan feature
(see [Pricing](https://blowhorn.ai/pricing)), and no plan includes it
yet. Your desktop app posts an item only when two gates agree: it is
marked ready, and your account does not hold it for approval. Until
your plan includes approval, an AI app's write is never held, so an
item it marks ready is posted on your own schedule and one it leaves
unmarked waits as a draft for you: the app still does the posting, and
the hosted server has no tool that publishes, approves or runs anything.
Its schedule tools can create or change schedules and pause or stop an
organization's scheduled work. Once your plan includes approval, what an AI app writes is
held until a person approves it, even when the app marked it ready.

What holds the hosted writes is not an approval step. A token without
`content:write` is refused with `403 insufficient_scope`. Each
organization has a daily cap on items created by AI apps, and a create
past it answers `429`. Send an `idempotencyKey`
argument on `insertContentItem` so a retry is safe. Send `expectedFingerprint`
from the latest read on `updateContentItem`; a stale value answers 409
and changes nothing. Those hosted writes do not use the dry-run and
confirm path above, so read a draft with the assistant before you let
it write, and grant `content:write` only to an AI app you trust to add
to your queue. Pausing your schedule in the app stops what it wrote
from going out.

The desktop app also ships a process that runs on your computer over
stdio. That process is not the way to connect a client. Approvals for
writes you make in the app, or through the CLI, still follow the rules
above.

## Related

- [You're in control](/docs/explanation/youre-in-control/) - every safety control in
  one place, and what changes when an AI agent is driving
- [MCP server reference](/docs/reference/mcp-server/) - the tools, the
  options and the safety rules in full
- [Connect an assistant and read your
  queue](/docs/tutorials/first-mcp-connection/) - try the hosted server
  end to end
