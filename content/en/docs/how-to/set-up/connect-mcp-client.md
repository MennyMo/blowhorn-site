---
title: "Connect an AI assistant over MCP"
description: "Point Claude, ChatGPT, Codex, Cursor, VS Code, GitHub Copilot CLI, Windsurf, Gemini CLI, Zed, Cline, Goose, Muse, Grok, Grok Bot, or Arcade at https://mcp.blowhorn.ai."
weight: 70
---

Connect an MCP client to Blowhorn's hosted MCP server at
`https://mcp.blowhorn.ai`. `https://mcp.blowhorn.ai/mcp` still works for
setups saved before December 2026, with its own metadata at
`https://mcp.blowhorn.ai/.well-known/oauth-protected-resource/mcp`. The
server is Streamable HTTP. Cloud
1.0.415 serves 23 tools. Thirteen reads: `listContentItems`,
`getContentItem`, `getEvents`, `getConnections`, `getPlatformSessions`,
`listSchedules`, `getScheduleById`, `getMediaAssetQuota`,
`listMediaAssets`, `getMediaAsset`, `getChromeProfileMappings`,
`getOrgSchedulePause` and `getOrgScheduleStop`. Ten writes:
`insertContentItem`, `updateContentItem`, `updateContentItemFields`,
`retractContentItem`, `createMediaAsset`, `completeMediaAsset`,
`createSchedule`, `updateSchedule`, `updateOrgSchedulePause` and
`updateOrgScheduleStop`. Newer Cloud versions add more tools; `tools/list` shows the current set.
The content and media writes need the `content:write` scope, the
schedule writes `createSchedule` and `updateSchedule` need
`schedule:write`, and `updateOrgSchedulePause` and
`updateOrgScheduleStop` need `controls:write`.
`insertContentItem`, `updateContentItem`, `updateContentItemFields` and
`retractContentItem` add, change or withdraw content in your queue. An
item the assistant writes stays a draft unless it marks the item ready
(`data.approved` true). A ready item is not held for a person's
approval, because approval before publishing is a plan entitlement no
plan includes yet ([Pricing](https://blowhorn.ai/pricing)): your
desktop app posts it on your own schedule. The assistant cannot
approve. No hosted tool publishes, approves or runs anything. The
schedule tools can create or change schedules and pause or stop an
organization's scheduled work, but the desktop app still does the
posting from your computer. Have the assistant show you a draft before
it writes. An organization's daily cap on items created by AI apps
answers `429` once reached. Send an `idempotencyKey` argument on
`insertContentItem`, and `expectedFingerprint` from the latest read on
update. A token without `content:write` is refused with
`403 insufficient_scope`. The media writes upload an image or video
through your Google Drive, as in
[Upload images and video](#upload-images-and-video). The server also
serves one resource, `cloud://account/context` (your account,
organizations, selected organization, plan and desktop check-ins), and
two prompts, `draft-posts` and `weekly-results`. Where a tool needs an
organization, pass it as the `organizationId` argument.

Sign in with OAuth when the client can. A client that supports MCP
OAuth 2.1 needs only the URL. Dynamic client registration and PKCE are
on. The resource is `https://mcp.blowhorn.ai`. The authorization
server is the one advertised in
`https://mcp.blowhorn.ai/.well-known/oauth-protected-resource`. A
client that cannot finish that sign-in sends a Blowhorn API token as
`Authorization: Bearer <token>`. Create the token in
[Get a Blowhorn API token](#get-a-blowhorn-api-token). Put no other
secret in a client config.

What the hosted server is, and how it relates to the desktop app's own
process, is in the [MCP server reference](/docs/reference/mcp-server/).
New to this? Follow [Connect an assistant and read your
queue](/docs/tutorials/first-mcp-connection/) first.

## The server URL

Every client uses the same URL.

```json
{
  "mcpServers": {
    "blowhorn": {
      "type": "http",
      "url": "https://mcp.blowhorn.ai"
    }
  }
}
```

When the client cannot finish OAuth, add the token header:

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

Replace `<token>` with the token from
[Get a Blowhorn API token](#get-a-blowhorn-api-token). Restart the
client after you save the config. Most clients only pick up a new
server on restart.

## Connect your client

### Claude Desktop

Open **Settings**, then **Developer**, then **Edit Config**, and add the
entry above to `claude_desktop_config.json`. Save and restart Claude
Desktop. If it offers an OAuth sign-in for this URL, use that and omit
the header.

### Claude Code

```bash
claude mcp add --transport http blowhorn https://mcp.blowhorn.ai
```

If sign-in does not complete, add the header:

```bash
claude mcp add --transport http blowhorn https://mcp.blowhorn.ai \
  --header "Authorization: Bearer <token>"
```

Check it with `claude mcp list`.

### ChatGPT

ChatGPT on the web connects only to remote servers. Add a custom
connector with the URL `https://mcp.blowhorn.ai`. Sign in with
OAuth if ChatGPT offers it. Otherwise send the Bearer token where it
asks for an authorization header.

### OpenAI Codex CLI

```bash
codex mcp add blowhorn --url https://mcp.blowhorn.ai
```

If the CLI asks for a bearer token, give it the Blowhorn API token.

### Cursor

In **Settings**, then **MCP**, add a server with the URL
`https://mcp.blowhorn.ai`. Or write `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "blowhorn": {
      "url": "https://mcp.blowhorn.ai"
    }
  }
}
```

Add the `headers` object from above when Cursor does not complete
OAuth sign-in.

### VS Code with GitHub Copilot

In `.vscode/mcp.json`:

```json
{
  "servers": {
    "blowhorn": {
      "type": "http",
      "url": "https://mcp.blowhorn.ai"
    }
  }
}
```

Add `"headers": { "Authorization": "Bearer <token>" }` when sign-in
does not complete. For GitHub Copilot in the terminal, see
[GitHub Copilot CLI](#github-copilot-cli).

### GitHub Copilot CLI

```bash
copilot mcp add --transport http blowhorn https://mcp.blowhorn.ai
```

Check it with `copilot mcp list`, and see its details with
`copilot mcp get blowhorn --json`. Remove it with
`copilot mcp remove blowhorn`.

If sign-in does not complete, add the header:

```bash
copilot mcp add --transport http --header "Authorization: Bearer <token>" blowhorn https://mcp.blowhorn.ai
```

The add command writes the user config at `~/.copilot/mcp-config.json`.
For one workspace instead, write `.mcp.json` or `.github/mcp.json` in
the workspace:

```json
{
  "mcpServers": {
    "blowhorn": {
      "type": "http",
      "url": "https://mcp.blowhorn.ai"
    }
  }
}
```

### Windsurf (Devin Desktop)

Add an MCP server with the URL `https://mcp.blowhorn.ai`. Use the
same JSON entry as [The server URL](#the-server-url), including the
Bearer header when Windsurf does not finish OAuth.

### Gemini CLI

Install the Blowhorn extension, which is
[listed in the Gemini CLI extensions gallery](https://geminicli.com/extensions/?name=blowhorn-aiblowhorn-mcp):

```bash
gemini extensions install https://github.com/blowhorn-ai/blowhorn-mcp
```

The extension points Gemini CLI at the hosted server. Or add the server
directly, without the extension:

```bash
gemini mcp add --transport http blowhorn https://mcp.blowhorn.ai
```

If it cannot finish OAuth, pass the Bearer header the same way Claude
Code does.

### Zed

In Zed's settings, add an MCP server whose URL is
`https://mcp.blowhorn.ai`. Add the Bearer header when Zed does not
finish OAuth.

### Cline

In Cline's MCP settings, set the server URL to
`https://mcp.blowhorn.ai`. Add the Bearer header when Cline does
not finish OAuth.

### Goose

Add an extension of type **streamable HTTP** with the URI
`https://mcp.blowhorn.ai`. Add the Bearer header when Goose does
not finish OAuth.

### Muse

A Muse bot connects as a custom MCP connector. Set the server URL to
`https://mcp.blowhorn.ai` and send the Blowhorn API token as a
Bearer token.

### Grok

Grok Build connects over HTTP. If it completes the OAuth sign-in from
the URL alone, add the server with no header:

```bash
grok mcp add --transport http blowhorn https://mcp.blowhorn.ai
```

If it cannot finish OAuth, pass a Blowhorn API token instead:

```bash
grok mcp add --transport http blowhorn https://mcp.blowhorn.ai \
  --header "Authorization: Bearer <token>"
```

Check it with `grok mcp list`.
[Vendor docs](https://docs.x.ai/build/features/mcp-servers).

Grok on the web can use the same URL as a custom connector and
complete the Blowhorn OAuth sign-in. If it cannot finish OAuth, send a
Blowhorn API token as a Bearer token instead.
[Vendor docs](https://docs.x.ai/grok/connectors).

### Grok Bot

Blowhorn is not in Grok Bot's connector catalog yet. Add it as a
custom MCP server. Grok Bot runs in the cloud, so it cannot start
Blowhorn's local server on your Mac. It connects to the hosted server
at `https://mcp.blowhorn.ai`. No token or header is needed for the
add step: you sign in with OAuth.

The hosted server has the 23 tools named at the top of this page, so
your bot can read your queue, a post, your activity, your connections,
where your social accounts are signed in and your schedules, can
add or change a post in your queue, can create or change schedules,
and can upload an image or video through your Google Drive. The writes
need `content:write`. They do not publish, approve or run anything. A
post the bot writes without marking it ready stays a draft. If it
marks the post ready and your plan has no approval step yet, your
desktop app posts it on your own schedule; the bot cannot approve it.
To publish right away instead, use the
[CLI](/docs/how-to/publish/post-content/) or
[blowhorn-axi](/docs/reference/cli/blowhorn-axi/) on the Mac where
Blowhorn runs, or the desktop app's own process described in the
[MCP server reference](/docs/reference/mcp-server/).

1. In a chat with your bot, ask it to add a custom MCP server. Say
   "custom" so the bot does not look in the catalog:

   > Add a custom MCP server named blowhorn at
   > https://mcp.blowhorn.ai.

2. The bot shows the name and the URL and asks you to confirm. Check
   that the URL is exactly `https://mcp.blowhorn.ai`, then confirm.
3. The bot shows a connect card. Open it. You land on the Blowhorn
   sign-in page at [cloud.blowhorn.ai](https://cloud.blowhorn.ai). Sign
   in, or create a new Blowhorn account there. Approve access.
4. Back in the chat, check it in your next message. Ask:

   > Which Blowhorn tools do you have? Then list my Blowhorn
   > connections.

   The bot should list the 23 tools above and answer from
   `getConnections`. Where a tool needs an organization, it is passed
   as the `organizationId` argument.

If a client cannot finish OAuth, send a Blowhorn API token as
`Authorization: Bearer <token>` instead. The steps are in
[Get a Blowhorn API token](#get-a-blowhorn-api-token).

To connect a second Blowhorn account, such as a demo account, without
replacing an existing connector, add another custom MCP server under a
different name, for example `blowhorn-demo`, at the same URL. If the
connector dialog offers a header, send `Authorization: Bearer <token>`
with an API token made while signed in to that account.

If the bot reports `401 Unauthorized` when it connects, the OAuth
sign-in did not finish, or a Bearer header is missing or malformed.
Sign in again, or use the header `Authorization: Bearer <token>` with
a current token. If it connects but a tool call fails with a `401`,
the sign-in expired or the token was revoked: sign in again, or get a
new token and update the header. If you connected before 20 November
2026, sign in once more: the sign-in address changed, so the client
registers again and completes sign-in once. If you opened the URL in a
browser and saw a JSON error, that is expected: see
[Opening the gateway URL in a browser](#opening-the-gateway-url-in-a-browser).

### Arcade

Arcade connects to the hosted server. Do not create a new Arcade
server or deploy one. Register the existing hosted server as a Remote
MCP.

1. Open the [Arcade servers dashboard](https://app.arcade.dev/servers).
2. Choose **Add Server**, then **Remote MCP**.
3. Set the ID to `blowhorn` and the URI to `https://mcp.blowhorn.ai`.
4. Under **Advanced settings**, choose **OAuth2 authorization**. Leave
   Client ID, Client Secret, Authorization URL, and Token URL empty so
   Arcade can use dynamic client registration. That is the same pattern
   as Arcade's Atlassian remote MCP guide.
5. Save, then complete the Blowhorn OAuth sign-in.
6. Pick the tools in an MCP Gateway.

The tools are the 23 tools named at the top of this page.
This is a connection in your Arcade account. Blowhorn is not listed in
Arcade's public catalog.

[Arcade Remote MCP docs](https://docs.arcade.dev/en/operate/governance/remote-mcp-servers).


## Upload images and video

Before the first upload, connect Google Drive once, in a browser,
through `GET /api/integrations/gdrive/authorize` on the same Cloud host
you are signed in on. The agent cannot do this step and never signs in
to Google. Only the `gdrive` backend is served.

1. `getMediaAssetQuota` lists the limits and your live
   `driveConnections` (an empty array, never null, when there is none).
2. `createMediaAsset` with `contentType`, `bytes`, `sha256`,
   `locationStripped` and `backend` `gdrive`. It answers a `pending`
   asset and a Google resumable session URL.
3. `PUT` the bytes to that session URL with the `Content-Type` and no
   `Authorization` header. Cloud is not in this path. Never store or
   log the session URL.
4. `completeMediaAsset` makes the asset `ready`. Completing a `ready`
   asset again is `200`. If the file is not in Drive yet, you get `409`
   `meshery_cloud-3881`; retry after the upload finishes.
5. `insertContentItem` or `updateContentItem` with `mediaAssetIds` (at
   most 20 distinct ready assets).
6. Your desktop app posts an item only when it is marked ready
   (`data.approved` true) and not held for approval. No plan includes
   approval before publishing yet, so an item left unmarked stays a
   draft. There is no hosted approve or post tool.

The posted item carries the asset, not any link in `image_url`,
`video_url` or `gdrive_link`. Name one asset per item: a post takes one
file. An item whose asset is not ready, has expired or does not suit
the platform fails alone with a reason and stays queued; it is never
posted as text alone
([codes](/docs/reference/content-queue/#media-assets-on-a-post)).

Limits, error codes (`meshery_cloud-3870` to `meshery_cloud-3882`) and
the optional `connectionId` rules are in the
[MCP server reference](/docs/reference/mcp-server/#upload-images-and-video).
A token without `content:write` is refused with `403 insufficient_scope`.


## Authentication

### Create an account as an agent

If you do not have a Blowhorn account yet, do not look for an MCP tool
that creates one. The `auth_sign_up` tool is intentionally not
exposed, because account creation is consequential. Create the
account with `blowhorn auth sign-up` or `blowhorn-axi auth sign-up`,
then come back here for a token. The steps are in
[Create an account as an agent](/docs/how-to/set-up/create-an-account-as-an-agent/).

### Get a Blowhorn API token

Use this when the client cannot finish OAuth. The Blowhorn desktop app
has no screen for creating a token. Create it on your Blowhorn
account's web page:

1. Open [cloud.blowhorn.ai/security/tokens](https://cloud.blowhorn.ai/security/tokens)
   and sign in with your Blowhorn account. This is the **Tokens** tab
   under **Security**.
2. Click **Create**.
3. Enter a **Token Name** that says where the token is used, such as
   `grok-bot-mcp`, and a **Token Purpose**, then click **Create**. The
   new token appears in the list.
4. In that token's row, click the **Download** icon. The download saves
   a file named `token_<id>.json`.
5. Open the file. Its `"token"` field is not the API token itself: it
   holds a base64-encoded JSON object. Decode it and take the
   `access_token` value inside. For example,
   `jq -r .token token_<id>.json | base64 -d | jq -r .access_token`
   does it; base64 may be unpadded, so use a decoder that tolerates
   missing padding, or add `=` signs to the end. Give a client the
   `access_token` value, and nothing else, where it asks for the Bearer
   token; the client sends it as `Authorization: Bearer <token>`. The
   undecoded `"token"` value is refused with `401 invalid_token`.

Make one token per client, so you can revoke one without breaking the
others, and delete the downloaded file once the token is in the
client. To stop using a token, delete it from the same page with the
**Delete** icon in its row, or see
[Revoke a leaked token](#revoke-a-leaked-token).

### Opening the gateway URL in a browser

`https://mcp.blowhorn.ai` is an endpoint for MCP clients, not a web
page. A client sends each request as a JSON-RPC `POST`. A browser
sends a plain `GET` without a token, so it gets a short JSON error
instead of a page, such as:

```json
{"error":"unauthorized","error_description":"Bearer token required. Discover the authorization server via the resource_metadata URL in WWW-Authenticate."}
```

or:

```json
{"jsonrpc":"2.0","error":{"code":-32000,"message":"Method not allowed: this stateless gateway answers POST only."},"id":null}
```

That is the server working as designed, not a fault. It keeps no
session between requests, so it answers MCP messages sent as `POST`
only. To check from a browser that the server is up, open
[mcp.blowhorn.ai/healthz](https://mcp.blowhorn.ai/healthz) instead,
which answers `{"ok":true,...}`. To check your token, connect a
client and ask it which Blowhorn tools it has.

### Revoke a leaked token

If an API token for your Blowhorn account leaks, revoke it at once.
Having the token is enough; no sign-in is needed:

```bash
read -rs TOKEN   # paste the token, then press Enter
printf '{"token": "%s"}' "$TOKEN" | curl -sS -X POST https://cloud.blowhorn.ai/revoke \
  -H 'Content-Type: application/json' --data-binary @- -w 'HTTP %{http_code}\n'
```

A 200 response means the token no longer works, if it existed. A 200
does not confirm the token existed. A 503 response means nothing was
revoked, so run the call again.

While you are still signed in with a token you trust, you can delete
the token by ID instead. List your tokens with
`GET https://cloud.blowhorn.ai/api/identity/tokens`, then send
`DELETE https://cloud.blowhorn.ai/api/identity/tokens?tokenId=<id>`
with `Authorization: Bearer <token>`.

## Example prompts

The server can read. Ask for a read, and read the result before you
ask for another:

> List my content items.

> Show me one content item and tell me its status.

> What events do you see, and which connections are set up?

There is no hosted tool that posts or publishes; the desktop app posts
on your own schedule. There are tools that queue, change or withdraw
content items and that create, change, pause or stop schedules. The
assistant should say which of those a request needs, and say so when it
needs a post.

## Troubleshooting

- **The client shows no Blowhorn server.** The URL must be exactly
  `https://mcp.blowhorn.ai`. Restart the client after saving the
  config. Claude Desktop only reads its config at startup.
- **The client reports 401.** The OAuth sign-in did not finish, or the
  Bearer header is missing or malformed. Use the header
  `Authorization: Bearer <token>` with a current token, or sign in
  again. If you connected before 20 November 2026, sign in once more:
  the sign-in address changed, so the client registers again and
  completes sign-in once.
- **A tool call returns 401 after the client connected.** The sign-in
  expired, or the token was revoked. Sign in again, or create a new
  token and update the header.
- **The tool list is not the 23 tools.** The client is pointed
  at a different server. Set the URL to `https://mcp.blowhorn.ai`
  and remove any command that starts a local process.
- **A browser shows a JSON error at `/mcp`.** That is expected. See
  [Opening the gateway URL in a browser](#opening-the-gateway-url-in-a-browser).

## Related

- [Create an account as an agent](/docs/how-to/set-up/create-an-account-as-an-agent/) -
  create a Blowhorn account from the command line
- [MCP server reference](/docs/reference/mcp-server/) - the hosted
  server and the desktop app's own process
- [How the MCP server keeps you in control](/docs/explanation/mcp-and-safety/) -
  how the server, the CLI and approvals fit together
- [You are in control](/docs/explanation/youre-in-control/) -
  approval modes, pauses, and every safety control in one place
- [blowhorn-axi](/docs/reference/cli/blowhorn-axi/) - the agent
  CLI, for an assistant that runs shell commands instead of MCP
