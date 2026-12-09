{
  "title": "Blowhorn MCP server",
  "linkTitle": "MCP server",
  "seo_title": "The Blowhorn MCP server - Blowhorn for any AI assistant",
  "description": "The Blowhorn MCP server lets your AI assistant inspect your posts, schedule, queue, and connections over Streamable HTTP, and queue a draft. 23 tools, standard OAuth 2.1, zero setup on your computer.",
  "tool": "MCP",
  "who": "your assistant",
  "mark": "MCP",
  "weight": 20,
  "lead": "Connect any AI assistant to your Blowhorn workspace. The hosted Blowhorn MCP server serves 23 tools at Cloud 1.0.415 over Streamable HTTP, backed by OAuth 2.1 or Bearer authentication: 13 reads, and 10 writes that add or change content and schedules.",
  "hook": "One endpoint, 23 tools",
  "crumb_label": "AI native",
  "crumb_url": "/ai/",
  "steps": [
    {
      "t": "Get your endpoint",
      "b": "Blowhorn's hosted MCP server runs at https://mcp.blowhorn.ai over Streamable HTTP."
    },
    {
      "t": "Connect your assistant",
      "b": "One command or a JSON config block points your MCP client at the server. Sign in with OAuth 2.1 or a Bearer token."
    },
    {
      "t": "Say what you want",
      "b": "Your assistant inspects your scheduled posts, queue, events, and platform sessions, and can queue a draft. It cannot approve or publish on its own."
    }
  ],
  "wire_title": "Plug it into your assistant",
  "mcp_generator": true,
  "wire_body": "Point your MCP client at Blowhorn's hosted server at https://mcp.blowhorn.ai. Streamable HTTP with OAuth 2.1 or Bearer token fallback. For Claude Code, one command connects it. Cursor, VS Code, and Claude Desktop configure in JSON.",
  "wire_file": "terminal",
  "wire_lang": "bash",
  "wire_code": "claude mcp add --transport http blowhorn https://mcp.blowhorn.ai",
  "extra_file": ".cursor/mcp.json",
  "extra_lang": "json",
  "extra_code": "{\n  \"mcpServers\": {\n    \"blowhorn\": {\n      \"url\": \"https://mcp.blowhorn.ai\"\n    }\n  }\n}",
  "wire_note": "New to this? [Connect an AI assistant over MCP](/docs/how-to/set-up/connect-mcp-client/) has the steps for every client, including [Claude Code](/docs/how-to/set-up/connect-mcp-client/#claude-code), [Cursor](/docs/how-to/set-up/connect-mcp-client/#cursor), [VS Code](/docs/how-to/set-up/connect-mcp-client/#vs-code-with-github-copilot), [Claude Desktop](/docs/how-to/set-up/connect-mcp-client/#claude-desktop), [Windsurf](/docs/how-to/set-up/connect-mcp-client/#windsurf-devin-desktop), [Zed](/docs/how-to/set-up/connect-mcp-client/#zed), [Gemini CLI](/docs/how-to/set-up/connect-mcp-client/#gemini-cli), [Grok](/docs/how-to/set-up/connect-mcp-client/#grok) and [Grok Bot](/docs/how-to/set-up/connect-mcp-client/#grok-bot). Grok Bot also has a [product page](/agents/grok-bot/). [Source and listings](https://github.com/blowhorn-ai/blowhorn-mcp): the launcher, plugin manifests and listing files live in the public blowhorn-mcp repo. The [MCP server reference](/docs/reference/mcp-server/) lists every tool and its inputs.",
  "prompts": [
    "What posts are currently scheduled across all my connected social accounts for this week?",
    "Show me recent publish events and delivery status for yesterday's release announcement.",
    "List all active platform connections and verify which accounts are currently authenticated.",
    "Read the upcoming queued items across my channels and check if anything needs attention."
  ],
  "commands_title": "What your assistant sees",
  "commands_file": "assistant",
  "commands_lang": "text",
  "commands_prompt": false,
  "commands": "# claude mcp list\nblowhorn: https://mcp.blowhorn.ai (HTTP) - Connected\n\n# the 23 tools served by the hosted MCP server\n# 13 reads\nlistContentItems, getContentItem, getEvents, getConnections,\ngetPlatformSessions, listSchedules, getScheduleById,\ngetMediaAssetQuota, listMediaAssets, getMediaAsset,\ngetChromeProfileMappings, getOrgSchedulePause, getOrgScheduleStop\n# 10 writes: content and media writes need content:write,\n# createSchedule and updateSchedule need schedule:write,\n# updateOrgSchedulePause and updateOrgScheduleStop need controls:write\ninsertContentItem, updateContentItem, updateContentItemFields,\nretractContentItem, createMediaAsset, completeMediaAsset,\ncreateSchedule, updateSchedule, updateOrgSchedulePause,\nupdateOrgScheduleStop",
  "uses": [
    {
      "t": "Release day",
      "b": "Have your assistant inspect what is scheduled, what is queued and what needs your attention across channels without opening the app."
    },
    {
      "t": "The first hour",
      "b": "Ask what published, check event logs, and verify delivery status. Reads run as asked, so the answer comes straight back."
    },
    {
      "t": "The weekly read-out",
      "b": "Let it review scheduled queues and connection health for Friday's summary. Nothing is changed or written."
    }
  ],
  "faq": [
    {
      "q": "Does it run in the cloud?",
      "a": "Yes. The hosted server runs at https://mcp.blowhorn.ai over Streamable HTTP with OAuth 2.1. Setups saved with https://mcp.blowhorn.ai/mcp keep working. See [Connect an AI assistant over MCP](/docs/how-to/set-up/connect-mcp-client/)."
    },
    {
      "q": "Can I npx it?",
      "a": "Coming soon. Today, connect directly to the hosted server URL at https://mcp.blowhorn.ai."
    },
    {
      "q": "Can the agent approve or publish on its own?",
      "a": "No. The write tools need the content:write scope. An item the assistant writes stays a draft unless it marks the item ready, and while no plan includes approval before publishing, a ready item is posted by the desktop app on your schedule. The assistant cannot approve, and the hosted server cannot post or publish on its own. [How the MCP server keeps you in control](/docs/explanation/mcp-and-safety/) has the whole picture."
    },
    {
      "q": "Where is the MCP server source?",
      "a": "The public [blowhorn-mcp repo](https://github.com/blowhorn-ai/blowhorn-mcp) on GitHub holds the launcher, the Claude Code and Cursor plugin manifests, the Gemini CLI extension (also in the [Gemini CLI extensions gallery](https://geminicli.com/extensions/?name=blowhorn-aiblowhorn-mcp)), the agent skill and the listing files."
    },
    {
      "q": "Is it listed in MCP catalogs?",
      "a": "Coming soon."
    },
    {
      "q": "Does my assistant see my passwords?",
      "a": "No. Tool results never carry secrets. See [how the MCP server keeps you in control](/docs/explanation/mcp-and-safety/)."
    },
    {
      "q": "Which assistants can use it?",
      "a": "Any MCP client that supports Streamable HTTP: Claude Code, Cursor, VS Code, Claude Desktop, Windsurf, Zed, Gemini CLI, Grok, and Grok Bot. [Connect an AI assistant over MCP](/docs/how-to/set-up/connect-mcp-client/) has the steps for each."
    }
  ],
  "cta_title": "Inspect your marketing with any assistant",
  "more_title": "Other ways to bring your assistant",
  "major": "Any assistant can report for duty. Connect to the hosted server in seconds.",
  "status": "Available now",
  "label": "AI native",
  "layout": "agent",
  "lastmod": "2026-11-29",
  "sitemap": {
    "changefreq": "monthly",
    "priority": 0.5
  }
}
