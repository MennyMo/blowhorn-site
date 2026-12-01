{{- /* Markdown output of MCP configuration generator, matching tabs.md conventions */ -}}
### Claude Code

```bash
claude mcp add --transport http blowhorn https://mcp.blowhorn.ai
```

### Cursor

```json
{
  "mcpServers": {
    "blowhorn": {
      "url": "https://mcp.blowhorn.ai"
    }
  }
}
```

### VS Code with GitHub Copilot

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

### Claude Desktop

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

### Windsurf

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

### Zed

```json
{
  "context_servers": {
    "blowhorn": {
      "type": "http",
      "url": "https://mcp.blowhorn.ai"
    }
  }
}
```

### Gemini CLI

```bash
gemini mcp add --transport http blowhorn https://mcp.blowhorn.ai
```
