---
title: "Content queue columns and activity states"
description: "Every content column, what each platform reads from an activity, and what each activity state means."
weight: 213
---


The queue is the set of content activities `blowhorn post` publishes. Each
activity is one message; each run publishes the activities that are still owed to
the profiles in scope. Columns may arrive in any order, and extra
columns beside them are preserved on write.

## Columns

| Column | Means | Read by |
|---|---|---|
| Platform | Where the activity goes: `linkedin`, `x`, `reddit`, `hn`, `slack`, `bluesky`, `github`, or `youtube` (`twitter` reads as `x`, `bsky` as `bluesky`; `Venue` is the old spelling) | Every run, as the platform gate |
| Profile | Which profile publishes it; blank or naming nothing resolvable is refused, never widened to everybody | The profile match |
| Destination | Where on the platform: a subreddit as `r/<name>` for Reddit; the channel, person, or thread for Slack's "Amplify" use | Reddit, Slack |
| Message Text | The message itself | Every platform that publishes |
| Title | The title where the platform needs one: Hacker News submissions, and YouTube uploads | Hacker News, YouTube |
| Encoded Post | The pre-encoded form, when the activity carries one | The post path |
| Approved? | `yes` or `true` selects the activity; anything else leaves it out | `get_posts_to_process` |
| Approved by | Who approved the activity and when, as `<who> at <when>`; empty until then. Written by `blowhorn content approve` alone - a payload naming it is refused | The approval record |
| Promote On | When the activity becomes due; unparseable is refused, never guessed | The due check |
| Date Promoted | When each profile published it; clear it to try the activity again | The done bookkeeping |
| Promotion Link | Where the published post landed, when a read-back showed it | Reporting |
| GDrive Link | Drive attachment source for activities that carry one | The post path |
| Image URL | Image attached to the post | Platforms that take images |
| Video URL | Video attached to the post | Platforms that take video |
| Amplify | Address of existing content to amplify instead of publishing: a post URL for repost, retweet, quote, or upvote; an issue or pull request for GitHub reactions; a Slack channel, person, or thread as the send target | The amplify path per platform |
| Comment on | Address to comment on instead of publishing: a LinkedIn, Reddit, or Bluesky post or comment address with a Message Text | `post` and `comment` |

An activity can also carry media assets (`mediaAssetIds`): files uploaded
to your account, by an AI app or another client, instead of a link. When it
does, the assets win: see [Media assets on a post](#media-assets-on-a-post).

An activity with "Comment on" set can only ever be a comment. An activity with an
"Amplify" GitHub target can only ever be reactions. Timestamps in
content values read `%Y-%m-%d %H:%M:%S`.

## Media assets on a post

An activity that names media assets posts those files, not its links.

- **Precedence.** When `mediaAssetIds` names any asset, `Image URL`,
  `Video URL` and `GDrive Link` are not used for that post, and the run
  says so. The stored activity is not changed.
- **When.** Each asset is read and downloaded just before the activity is
  posted, a dry run included, through a download address that lasts
  minutes and is never stored or printed. The file goes to a private folder
  of the run, is checked against the size, type and checksum recorded at
  upload, and is attached exactly as a linked file is. The folder is removed
  when the run ends.
- **Platforms.** One file per post on X, LinkedIn, Bluesky, Instagram,
  TikTok and YouTube; an image lands where the platform takes an image and a
  video where it takes a video. Reddit, Hacker News, Slack, GitHub and
  Facebook attach no file.
- **A row that cannot post its media fails alone.** The run goes on with the
  other activities, the activity stays queued, and it never posts as text
  alone. The run prints `Activity <n> cannot post its media: <reason>
  [<code>]` and keeps the same line in its run record's note.

| Code | Meaning | What to do |
|---|---|---|
| `media_asset_count` | More files than one post on the platform takes (or any file where it takes none) | Name one asset, or post to a platform that takes media |
| `media_asset_missing` | No asset of the organization has the id (deleted) | Upload the file again and update the activity |
| `media_asset_not_ready` | The upload was never completed | Complete the upload, then run again |
| `media_asset_rejected` | The upload did not match its declared size, type or checksum | Upload the file again |
| `media_asset_expired` | The asset's retention ended | Upload the file again |
| `media_asset_unsupported_type` | A file type the platform's post does not attach | Upload a type the platform takes |
| `media_asset_too_large` | Larger than the platform's recorded limit or Blowhorn's own cap (25 MiB for an image, 1 GiB for a video) | Upload a smaller file |
| `media_asset_mismatch` | The downloaded file is not the one uploaded | Upload the file again |
| `media_asset_unavailable` | Your account or the file's storage did not answer, the download was refused because the asset stopped being ready, or the download grant was malformed | Run again later; if it repeats, check the asset's status |

## YouTube settings

A YouTube activity carries three settings beside its columns. Every other
platform refuses these settings by name. What each does on YouTube is on
the [YouTube page](/docs/reference/platforms/youtube/).

| Setting | Takes | Blank means |
|---|---|---|
| Visibility | `private`, `unlisted`, or `public` | `private` |
| Short | `yes` or `no` (JSON `true` and `false` are written as `yes` and `no`; the string `"true"` is refused) | Not a Short |
| Community | `yes` or `no`: `yes` makes the activity a post on the channel's Posts tab instead of an upload | An upload |

A payload may spell a setting's name in any case. A setting shows in an
activity's values only once it's set; clearing it to blank removes it. A
value that is not in the table is refused, for example `Visibility` set
to `members`.

These settings are rejected on a non-YouTube activity. This payload is
refused:

```bash
blowhorn content upsert --payload '{"Platform":"LinkedIn","Profile":"your-profile","Message Text":"Hello from the launch.","Visibility":"private","Approved?":"yes"}'
```

The refusal names the setting: `Visibility is a YouTube setting; a
LinkedIn activity does not take it (leave it blank)`. The same sentence
is used for `Short` and `Community`, and for any other non-YouTube
platform.

## Approval

`Approved?` is the gate, and `draft` is what an unapproved activity reads
as. Who may set it is a policy - approval mode, `defaults.approval.mode`
(see [Configuration](/docs/reference/configuration/#approval-mode)). Approval mode is a
Team plan feature: until your plan includes approval before publishing,
the mode is `off` whatever it is set to, and whoever writes an activity
sets its `Approved?`. Activities that already wait stay waiting until a
person approves them. With `agent` or `all` in force, a
held caller's activity is stored with `Approved?` unset whatever its
payload asked, and waits like any other draft. A run never picks it up:
`get_posts_to_process` reads `yes` and `true` as approved and everything
else - `no`, blank, anything - as not approved.

`blowhorn content approve <activity>` is the person's door: it sets
`Approved?` and writes the `Approved by` record. The desktop app's
Content screen runs the same verb from the approve control beside a
waiting activity - the app's calls run as the person at it, so the
record is the same either way. The record names the approver's signed-in
identity from the cloud session cache when there is one, else the local
user name, with the time. The desktop app shows an email there as the
display name of the profile whose person has that email, and shows no name
when no profile matches; the stored record is unchanged. The record is a record, not a claim: no payload
can set it, editing an approved activity keeps it, un-approving an
activity clears it, and approving an already-approved or missing activity
is refused. An agent-signalled caller is refused by the command itself,
in every mode: approval is a person's act.

### Two gates

An activity is posted only when both of these say yes:

1. **Marked ready.** Its `Approved?` is `yes` (what `content approve` and
   the approve control set). An activity that is not is a `draft`.
2. **Not held for approval.** Your Blowhorn account holds an activity for
   approval when it was written under a policy that requires approval -
   for example, an AI app's write when your plan includes approval before
   publishing. Until someone with the right to decide approves it there,
   a marked-ready activity reads as `held` and no run picks it up. An
   activity your account never held, and any activity read from an
   account that does not report holds, is held by nothing.

Activities you write yourself, on this computer or in the desktop app, are
never held by this second gate unless your account holds them: a draft
stays a draft and a marked-ready activity posts on its schedule, as before.
The `Approved?` column always shows the first gate; it never reads the
account's hold. A run's own write-back (`Date Promoted`, `Promotion Link`)
sends the activity back exactly as stored with only those values changed.

## Activity states

| State | Means |
|---|---|
| pending | Eligible by the activity's own fields; whether a profile picks it up is per-profile |
| scheduled | Due in the future under "Promote On" |
| partial | Landed for some profiles, still owed to others |
| done | Published and recorded, with "Date Promoted" stamped |
| unread | Clicked, outcome not read: the sending control was clicked and no confirmation was read back. Not pending again, and not done. "Date Promoted" carries `clicked, outcome not read` and no promotion link is written |
| draft | Not marked ready: `Approved?` is not `yes` |
| held | Marked ready, and held for approval in your Blowhorn account; posted once it is approved there |
| invalid | Refused: an unresolvable profile, a blank profile, an unparseable date, an overlong HN title. A stored "Promote On" that cannot be read as a time makes only that activity invalid - `content list --json` gives the reason in its `problem` and the rest of the queue is read and posted as usual. Fix it with `content upsert --activity N` and a good time, or delete it; `content approve` refuses it until then |
| unsupported | Names a platform no command in scope acts on |

Clearing an unread activity's "Date Promoted" tries the activity again. Neither a
retry nor a drop is a run's to decide: the run records, you decide.

## Threads

Activities that answer one another form a thread: one root, then its replies in order. The Activity screen groups each thread under its root, with a `thread · N` line you can expand and collapse. The root carries no thread fields; a reply names the root, the activity it answers, and its position from 1. The fields are set when the activity is created and never change afterwards. See [Content item contract](/docs/reference/content-item-contract/).

## Related

- [Manage the content queue](/docs/how-to/publish/manage-the-content-worksheet/) - add, edit, and approve activities.
- [Preview and publish queued posts](/docs/how-to/publish/post-content/) - the run that reads the activities.
- [Post to Hacker News](/docs/how-to/publish/post-to-hacker-news/) - titles, caps, permanence.
- [Platforms](/docs/reference/platforms/) - what each platform does with an activity.
- [Messages and exit codes](/docs/reference/messages/) - what each refusal sentence means.
- [How Blowhorn avoids repeat posts](/docs/explanation/never-twice/) - why unread is not done.
