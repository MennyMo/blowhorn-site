---
title: "Plans and limits"
description: "Blowhorn is free during early access, with no tiers and no per-action charges."
weight: 221
---


Blowhorn is free during early access. There are no tiers, no per-action
charges, and no limits on the platforms or profiles you run. Every
feature is all-you-can-eat while early access lasts, except the Team plan
features below.

## Team plan features

Approval before publishing is a Team plan feature: with it, an agent's
posts and actions (or everyone's) wait until a person approves them
(see [Approval mode](/docs/reference/configuration/#approval-mode)). It is off until
your organization's plan includes it, whatever `defaults.approval.mode`
says, and the app shows **Require approval before publishing** in Posture
switched off and unavailable. Prices and plans are at
[blowhorn.ai/pricing](https://blowhorn.ai/pricing).

Future packages will be priced by which platforms you automate and how
many profiles you run: never a charge per action, and never a surprise
bill. Prices are not confirmed yet, so this page names no numbers;
when tiers exist, they will be listed here.

What the plan counts, when plans arrive, is profiles and platforms: how
many identities post, and where. The app, the engine, and dry runs stay
free in every future: a dry run publishes nothing and is never refused.

Plan enforcement is off unless you set the environment variable
`BLOWHORN_ENTITLEMENT=required` on your computer; with it off, nothing is
ever refused for being offline. With it on, if your computer loses its
connection to your account, publishing keeps working for 72 hours on
the plan already held, then refuses until the connection returns. See
[Plans, offline use and lapses](/docs/explanation/plans/).

## Related

- [Get help](/docs/reference/support/) - questions about access and billing.
- [System requirements](/docs/reference/requirements/) - what you need before anything else.
- [Plans, offline use and lapses](/docs/explanation/plans/) - why plans count what they count.
- [How Blowhorn works](/docs/explanation/how-it-works/) - where the plan is checked.
