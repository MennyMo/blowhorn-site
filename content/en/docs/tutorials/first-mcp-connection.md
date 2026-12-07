---
title: "Connect an assistant and read your queue"
description: "Add Blowhorn's hosted MCP server to Claude Desktop and ask it to read your content items."
weight: 30
---

In this tutorial you connect Claude Desktop to Blowhorn's hosted MCP
server. You ask it which tools it has, then you ask it to read your
content items. The read steps below do not post or change anything. It
takes a few minutes.

## Before you start

You need:

- A Blowhorn account. To create one from the command line, see
  [Create an account as an agent](/docs/how-to/set-up/create-an-account-as-an-agent/).
- Claude Desktop, installed and signed in.
- A Blowhorn API token, if Claude Desktop does not finish the OAuth
  sign-in. The steps are in [Get a Blowhorn API
  token](/docs/how-to/set-up/connect-mcp-client/#get-a-blowhorn-api-token).

## 1. Add the hosted server {#section-1-add-the-hosted-server}

1. In Claude Desktop, open **Settings**, then **Developer**, then
   **Edit Config**.
2. Add this entry to `claude_desktop_config.json`. If Claude Desktop
   completes OAuth for the URL, omit the `headers` object. Otherwise
   replace `<token>` with your Blowhorn API token.

   ```json
   {
     "mcpServers": {
       "blowhorn": {
         "type": "http",
         "url": "https://mcp.blowhorn.ai",
         "headers": {
           "Authorization": "Bearer <token>"
         }
       }
     }
   }
   ```

3. Save the file and restart Claude Desktop.

The other clients, and what to do when sign-in fails, are in
[Connect an AI assistant over
MCP](/docs/how-to/set-up/connect-mcp-client/).

## 2. Ask which tools it has {#section-2-ask-which-tools-it-has}

In a new chat, ask:

> Which Blowhorn tools do you have?

Cloud 1.0.415 serves 23 tools, so you should see 23 tools: 13 reads,
`listContentItems`, `getContentItem`, `getEvents`, `getConnections`,
`getPlatformSessions`, `listSchedules`, `getScheduleById`,
`getMediaAssetQuota`, `listMediaAssets`, `getMediaAsset`,
`getChromeProfileMappings`, `getOrgSchedulePause` and
`getOrgScheduleStop`, and 10 writes, `insertContentItem`,
`updateContentItem`, `updateContentItemFields`, `retractContentItem`,
`createMediaAsset`, `completeMediaAsset`, `createSchedule`,
`updateSchedule`, `updateOrgSchedulePause` and `updateOrgScheduleStop`.
Newer Cloud versions add more tools; `tools/list` shows the current set.
If the list is empty, or the client says it cannot connect, check the
URL and the token, then restart Claude Desktop. A `401` means the
header is missing, the token is no longer valid, or you need to sign
in again.

## 3. Read your content {#section-3-read-your-content}

Ask:

> List my content items and tell me the status of each one you can see.

The assistant calls `listContentItems` and answers from that result.
This step writes nothing.

## 4. Before you let it write {#section-4-before-you-let-it-write}

Stop here for this lesson, and read this before you ask the assistant
to write anything. The 10 write tools each need a write scope: the
content and media writes need `content:write`, `createSchedule` and
`updateSchedule` need `schedule:write`, and `updateOrgSchedulePause`
and `updateOrgScheduleStop` need `controls:write`. A content item an
assistant writes stays a draft unless it is marked ready. Your desktop
app posts a ready item on your own schedule, so a post your assistant
adds and marks ready goes out when your schedule picks it up. The assistant cannot publish
directly, approve or run a job; the app does the posting. Approval before publishing is a plan feature
([Pricing](https://blowhorn.ai/pricing)), and no plan includes it yet.

So when you want a post from it later:

1. Ask the assistant to show you the draft in the chat first, and read
   it before you say yes.
2. Then let it write the post, and check it in the app's Content
   screen before your schedule runs. Pause your schedule in the app if
   you want more time.

A token without `content:write` is refused with
`403 insufficient_scope`, so a token without that scope can only read.

## Related

- [Connect an AI assistant over MCP](/docs/how-to/set-up/connect-mcp-client/) -
  the same hosted URL in every other client
- [MCP server reference](/docs/reference/mcp-server/) - what the hosted
  server serves
