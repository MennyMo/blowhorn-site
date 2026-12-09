---
title: "Sample activities"
description: "The sample activities Blowhorn can seed your schedule with: what each does, when it runs, and what it needs."
weight: 233
---

The sample activities are ready-made routines. `blowhorn schedule bootstrap`
seeds an empty schedule with them, the desktop app's **add sample routines**
dialog offers the same list, and setup's final step picks from it. The one
list they all read is the schema-owned catalog
`schemas/data/sample-activities.json`; this page renders it.

A sample that publishes or sends starts **off**: add it, look at it, and turn
it on when you are happy with it. A parameter shown in `<angle brackets>` is a
placeholder you fill in with your own value before the sample can really run.
A sample that acts as one profile names the first profile connected on its
platform, considering profiles in name order and never naming a deleted
profile; until one is connected, its profile is the `<profile>` placeholder
to fill in the same way.

The list holds 19 samples. Reddit numbers, GitHub numbers and a YouTube
comment sample are not on it, because none of the three can be scheduled
today; the YouTube numbers sample is.

| Sample | What it does | When | Needs | Starts |
|---|---|---|---|---|
| Morning numbers (`morning-numbers`) | Counts your real likes, replies and follows across every connected account. | every day at 08:00 | a connected account on any platform | on |
| Weekly report (`weekly-report`) | Writes a weekly record of what went out and where it landed. | every Monday at 08:30 | a connected account on any platform | on |
| Post your LinkedIn queue (`post-linkedin-queue`) | Posts whatever is waiting in your LinkedIn queue, once. | once at 09:30 | LinkedIn connected | off |
| Accept invitations (`accept-invitations`) | Accepts the LinkedIn invitations you have received, up to ten a day. | every day at 11:00 | LinkedIn connected | on |
| Clear stale invitations (`clear-stale-invitations`) | Withdraws LinkedIn invitations you sent that are older than 21 days, up to ten a week. | every Sunday at 09:00 | LinkedIn connected | off |
| Invite connections to your page (`invite-connections`) | Invites your LinkedIn connections to follow your company page, up to twenty a day. | every day at 10:00 | LinkedIn connected; a LinkedIn company page you manage | off |
| Follow accounts on X (`follow-accounts-x`) | Follows the X accounts on your list, a few a day. | every day at 18:00 | X connected; a list of accounts to follow | off |
| Post your X queue each morning (`post-x-queue`) | Posts whatever is waiting in your X queue, every morning. | every day at 09:00 | X connected | off |
| X numbers, weekly (`x-numbers`) | Counts your X likes, replies and follows once a week. | every Monday at 09:00 | X connected | on |
| Post your Bluesky queue (`post-bluesky-queue`) | Posts whatever is waiting in your Bluesky queue, every morning. | every day at 09:15 | Bluesky connected | off |
| Follow accounts on Bluesky (`follow-accounts-bluesky`) | Follows the Bluesky accounts on your list, a few a day. | every day at 17:30 | Bluesky connected; a list of accounts to follow | off |
| Bluesky numbers, weekly (`bluesky-numbers`) | Counts your Bluesky likes, replies and follows once a week. | every Monday at 09:15 | Bluesky connected | on |
| Post your Reddit queue (`post-reddit-queue`) | Posts whatever is waiting in your Reddit queue, once. | once at 09:30 | Reddit connected | off |
| Announce in Slack (`announce-in-slack`) | Posts your announcement to the Slack channel you name, each morning. | daily at 10:00 | Slack connected; the channel Blowhorn announces in | off |
| Amplify your GitHub releases (`amplify-github-releases`) | Adds uplifting reactions to the GitHub release you name, once a day. | every day at 12:00 | GitHub connected; a release to amplify | off |
| Follow your project's contributors (`follow-github-contributors`) | Follows contributors to the GitHub repository you name, a few a week. | every Friday at 16:00 | GitHub connected; a repository whose contributors to follow | off |
| Submit to Hacker News, held for approval (`submit-to-hacker-news`) | Submits whatever is waiting in your Hacker News queue, once. A submission cannot be taken back. | once at 09:30 | Hacker News connected | off |
| YouTube numbers, weekly (`youtube-numbers`) | Counts your YouTube views, likes and comments once a week. | every Monday at 09:30 | YouTube connected | on |

## Related

- [Job options and schedules](/docs/reference/jobs/): what a schedule activity holds and when it runs.
