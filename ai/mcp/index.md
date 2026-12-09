# Blowhorn MCP server

> Connect any AI assistant to your Blowhorn workspace. The hosted Blowhorn MCP server serves 23 tools at Cloud 1.0.415 over Streamable HTTP, backed by OAuth 2.1 or Bearer authentication: 13 reads, and 10 writes that add or change content and schedules.

## How it works

1. Get your endpoint: Blowhorn's hosted MCP server runs at https://mcp.blowhorn.ai over Streamable HTTP.
2. Connect your assistant: One command or a JSON config block points your MCP client at the server. Sign in with OAuth 2.1 or a Bearer token.
3. Say what you want: Your assistant inspects your scheduled posts, queue, events, and platform sessions, and can queue a draft. It cannot approve or publish on its own.

`terminal`

```bash
claude mcp add --transport http blowhorn https://mcp.blowhorn.ai
```

`.cursor/mcp.json`

```json
{
  "mcpServers": {
    "blowhorn": {
      "url": "https://mcp.blowhorn.ai"
    }
  }
}
```

## Try saying

- "What posts are currently scheduled across all my connected social accounts for this week?"
- "Show me recent publish events and delivery status for yesterday's release announcement."
- "List all active platform connections and verify which accounts are currently authenticated."
- "Read the upcoming queued items across my channels and check if anything needs attention."

## What your assistant sees

```text
# claude mcp list
blowhorn: https://mcp.blowhorn.ai (HTTP) - Connected

# the 23 tools served by the hosted MCP server
# 13 reads
listContentItems, getContentItem, getEvents, getConnections,
getPlatformSessions, listSchedules, getScheduleById,
getMediaAssetQuota, listMediaAssets, getMediaAsset,
getChromeProfileMappings, getOrgSchedulePause, getOrgScheduleStop
# 10 writes: content and media writes need content:write,
# createSchedule and updateSchedule need schedule:write,
# updateOrgSchedulePause and updateOrgScheduleStop need controls:write
insertContentItem, updateContentItem, updateContentItemFields,
retractContentItem, createMediaAsset, completeMediaAsset,
createSchedule, updateSchedule, updateOrgSchedulePause,
updateOrgScheduleStop
```

## Where it pays off

- **Release day**: Have your assistant inspect what is scheduled, what is queued and what needs your attention across channels without opening the app.
- **The first hour**: Ask what published, check event logs, and verify delivery status. Reads run as asked, so the answer comes straight back.
- **The weekly read-out**: Let it review scheduled queues and connection health for Friday's summary. Nothing is changed or written.

## What your assistant can do on each platform

### LinkedIn

Your own signed-in browser, through the Blowhorn extension. [LinkedIn docs](https://blowhorn.ai/docs/reference/platforms/linkedin/)

- **[Post](https://blowhorn.ai/docs/reference/platforms/linkedin/#action-post)**: Publishes your message to your LinkedIn feed, to a group, or to a Page you manage, with an image or link preview when you add one.
- **[Comment](https://blowhorn.ai/docs/reference/platforms/linkedin/#action-comment)**: Comments on the LinkedIn post you point it at. Anything that isn't a LinkedIn post address stays a normal post.
- **[Amplify](https://blowhorn.ai/docs/reference/platforms/linkedin/#action-amplify)**: Reposts a post from each of your profiles. A post you already reposted is never reposted twice.
- **[Accept](https://blowhorn.ai/docs/reference/platforms/linkedin/#action-accept)**: Accepts the invitations people sent you, one at a time. An invitation LinkedIn flags with its "Take care when connecting" warning is skipped, never accepted. Limits: At most 20 confirmed acceptances a run, unless you set --limit.
- **[Withdraw](https://blowhorn.ai/docs/reference/platforms/linkedin/#action-withdraw)**: Withdraws invitations you sent that have waited 21 days or more, to free room for new ones. Shows a preview until you add --apply. Limits: At most 20 confirmed withdrawals a run, unless you set --limit. LinkedIn blocks re-inviting a withdrawn person for up to three weeks.
- **[Analytics](https://blowhorn.ai/docs/reference/platforms/linkedin/#action-analytics)**: Reads your Page's analytics for a date range and saves them, so you can watch the trend. Limits: Read-only.

### X (Twitter)

Your own signed-in browser, through the Blowhorn extension. [X (Twitter) docs](https://blowhorn.ai/docs/reference/platforms/x/)

- **[Post](https://blowhorn.ai/docs/reference/platforms/x/#action-post)**: Publishes your message, with an image if you add one. A message longer than 274 characters goes out as a thread. Limits: X publishes 50 original posts a day for an account without a checkmark, and no setting in Blowhorn goes past it.
- **[Reply](https://blowhorn.ai/docs/reference/platforms/x/#action-reply)**: Replies in a conversation when your post is addressed to it. Limits: X publishes 200 replies a day for an account without a checkmark, and no setting in Blowhorn goes past it.
- **[Amplify](https://blowhorn.ai/docs/reference/platforms/x/#action-amplify)**: Retweets or quotes a post from each of your profiles.
- **[Follow](https://blowhorn.ai/docs/reference/platforms/x/#action-follow)**: Name a target account. With --limit 0, follow that account, or several comma-separated. With a positive limit, follow up to that many of the target's followers, never the target itself, skipping anyone you already follow. Limits: At most 400 follows per profile a day, and 15 in any 15 minutes, counted from that profile's follow log on this computer.
- **[Analytics](https://blowhorn.ai/docs/reference/platforms/x/#action-analytics)**: Records your follower and following counts on each run, so you can watch the trend. Limits: Read-only.

### Reddit

Your own signed-in browser, through the Blowhorn extension. [Reddit docs](https://blowhorn.ai/docs/reference/platforms/reddit/)

- **[Post](https://blowhorn.ai/docs/reference/platforms/reddit/#action-post)**: Publishes your post to the subreddit you name, as r/<name>. Limits: A post with no subreddit is skipped, never guessed.
- **[Comment](https://blowhorn.ai/docs/reference/platforms/reddit/#action-comment)**: Comments on the Reddit post or comment you point it at.
- **[Amplify](https://blowhorn.ai/docs/reference/platforms/reddit/#action-amplify)**: Upvotes a post from each of your profiles.

### Hacker News

Your own browser, through the Blowhorn extension. [Hacker News docs](https://blowhorn.ai/docs/reference/platforms/hacker-news/)

- **[Post](https://blowhorn.ai/docs/reference/platforms/hacker-news/#action-post)**: Submits a link or a text post. Titles hold up to 80 characters; a longer title is refused, never cut short, because a submission can't be edited once it's up. Limits: At most 2 link submissions per profile per UTC day; only link submissions are recorded, so only they count toward the cap. Preview first with --dry-run, because every submission is permanent. Blowhorn never votes.
- **[Comment](https://blowhorn.ai/docs/reference/platforms/hacker-news/#action-comment)**: Comments on the Hacker News item your post is addressed to, under your name.

### Slack

Slack's API, never the browser. [Slack docs](https://blowhorn.ai/docs/reference/platforms/slack/)

- **[Post](https://blowhorn.ai/docs/reference/platforms/slack/#action-post)**: Sends a message as you to a channel or to a person, as #channel, @user, a channel ID, or a channel link. Shows a preview until you confirm. Limits: One profile sends per run. A target Blowhorn can't read is refused, never sent somewhere else.
- **[Reply](https://blowhorn.ai/docs/reference/platforms/slack/#action-reply)**: Replies in a thread when you give it the link to the message.
- **[React](https://blowhorn.ai/docs/reference/platforms/slack/#action-react)**: Adds an emoji reaction to a message. A reaction already there is left as-is. Take it back with --remove.

### Bluesky

Bluesky's API, never the browser. [Bluesky docs](https://blowhorn.ai/docs/reference/platforms/bluesky/)

- **[Post](https://blowhorn.ai/docs/reference/platforms/bluesky/#action-post)**: Publishes your message. A message longer than 300 characters goes out as a thread.
- **[Reply](https://blowhorn.ai/docs/reference/platforms/bluesky/#action-reply)**: Replies to the Bluesky post you point it at.
- **[Amplify](https://blowhorn.ai/docs/reference/platforms/bluesky/#action-amplify)**: Reposts a post from each of your profiles.
- **[Follow](https://blowhorn.ai/docs/reference/platforms/bluesky/#action-follow)**: Name a target account. With --limit 0, follow that account, or several comma-separated. With a positive limit, follow up to that many of the target's followers, never the target itself.
- **[Unfollow](https://blowhorn.ai/docs/reference/platforms/bluesky/#action-unfollow)**: Unfollows one account.
- **[Find](https://blowhorn.ai/docs/reference/platforms/bluesky/#action-find)**: Searches Bluesky posts for the words you give it.
- **[Analytics](https://blowhorn.ai/docs/reference/platforms/bluesky/#action-analytics)**: Records your follower and following counts on each run, so you can watch the trend. Limits: Read-only.

### GitHub

GitHub's API, never the browser. [GitHub docs](https://blowhorn.ai/docs/reference/platforms/github/)

- **[React](https://blowhorn.ai/docs/reference/platforms/github/#action-react)**: Adds the five upbeat reactions (+1, laugh, hooray, heart, rocket) to an issue or pull request from each of your profiles. Running it again adds none of them twice. Limits: GitHub doesn't publish posts; it needs an issue or pull request link.
- **[Star](https://blowhorn.ai/docs/reference/platforms/github/#action-star)**: Stars each named repository from every selected profile, over the REST API. A repository already starred is counted apart, never starred twice. Limits: GitHub only. Repositories are named on the command line; star cannot be scheduled.
- **[Follow](https://blowhorn.ai/docs/reference/platforms/github/#action-follow)**: Name a target account. With --limit 0, follow that account, or several comma-separated. With a positive limit, follow up to that many of the target's followers, never the target itself.
- **[Find](https://blowhorn.ai/docs/reference/platforms/github/#action-find)**: Searches issues and pull requests by query, with repository, type, and state filters. Limits: Read-only. Issues and pull requests only, not repositories or code.

### YouTube

Your own signed-in browser, through the Blowhorn extension, once you turn on YouTube; after YouTube Data API consent, YouTube's official API. [YouTube docs](https://blowhorn.ai/docs/reference/platforms/youtube/)

- **[Post](https://blowhorn.ai/docs/reference/platforms/youtube/#action-post)**: Uploads a video through YouTube Studio in your signed-in browser by default (after YouTube Data API consent, through YouTube's official API) with its title, description and visibility (private unless you choose unlisted or public), or as a Short. With Community set to yes, it publishes a post on your channel's Posts tab instead, always in the signed-in browser. Limits: At most 3 uploads and 2 Posts tab posts per profile a day. A Short longer than 3 minutes or wider than it is tall is refused before anything opens. Check each upload in YouTube Studio.
- **[Comment](https://blowhorn.ai/docs/reference/platforms/youtube/#action-comment)**: Comments on the YouTube video you point it at. Limits: At most 10 a day per profile. A comment with an @name in it is refused. A scheduled run never comments; it waits for a run you start.
- **[Reply](https://blowhorn.ai/docs/reference/platforms/youtube/#action-reply)**: Replies to the YouTube comment you point it at, by the comment's own link. Limits: At most 10 a day per profile. A reply to a reply, or one with an @name in it, is refused. A scheduled run never replies.
- **[Amplify](https://blowhorn.ai/docs/reference/platforms/youtube/#action-amplify)**: Likes a video from each of your profiles. Limits: At most 20 likes a day per profile. A scheduled run never likes; it waits for a run you start.
- **[Analytics](https://blowhorn.ai/docs/reference/platforms/youtube/#action-analytics)**: Reads your channel's and videos' figures through the YouTube Analytics and Data APIs, with the profile's own OAuth consent. Limits: Read-only. A profile without the consent is skipped. YouTube figures are kept for 30 days.

## Frequently Asked Questions {#questions}

**Does it run in the cloud?** Yes. The hosted server runs at https://mcp.blowhorn.ai over Streamable HTTP with OAuth 2.1. Setups saved with https://mcp.blowhorn.ai/mcp keep working. See [Connect an AI assistant over MCP](/docs/how-to/set-up/connect-mcp-client/).

**Can I npx it?** Coming soon. Today, connect directly to the hosted server URL at https://mcp.blowhorn.ai.

**Can the agent approve or publish on its own?** No. The write tools need the content:write scope. An item the assistant writes stays a draft unless it marks the item ready, and while no plan includes approval before publishing, a ready item is posted by the desktop app on your schedule. The assistant cannot approve, and the hosted server cannot post or publish on its own. [How the MCP server keeps you in control](/docs/explanation/mcp-and-safety/) has the whole picture.

**Where is the MCP server source?** The public [blowhorn-mcp repo](https://github.com/blowhorn-ai/blowhorn-mcp) on GitHub holds the launcher, the Claude Code and Cursor plugin manifests, the Gemini CLI extension (also in the [Gemini CLI extensions gallery](https://geminicli.com/extensions/?name=blowhorn-aiblowhorn-mcp)), the agent skill and the listing files.

**Is it listed in MCP catalogs?** Coming soon.

**Does my assistant see my passwords?** No. Tool results never carry secrets. See [how the MCP server keeps you in control](/docs/explanation/mcp-and-safety/).

**Which assistants can use it?** Any MCP client that supports Streamable HTTP: Claude Code, Cursor, VS Code, Claude Desktop, Windsurf, Zed, Gemini CLI, Grok, and Grok Bot. [Connect an AI assistant over MCP](/docs/how-to/set-up/connect-mcp-client/) has the steps for each.

