# Spaces MCP server

[![Spaces MCP server on Glama](https://glama.ai/mcp/connectors/com.spacesos/spaces/badges/score.svg)](https://glama.ai/mcp/connectors/com.spacesos/spaces)

Spaces lets your AI agent read and answer Instagram, WhatsApp, LinkedIn, Facebook Messenger and Telegram messages from the accounts a business already uses. It can also reply to comments and publish posts. Spaces paces every action inside each platform's limits and warms new accounts up, which lowers the risk of a block; no tool can guarantee a platform will never restrict an account.

This repository holds setup snippets for each AI client, and small examples for the REST API and webhooks. The server itself is hosted, so there is nothing to install or run.

- MCP server: `https://api.spacesos.com/mcp` (streamable HTTP)
- Onboarding server, no key needed: `https://api.spacesos.com/mcp/start`
- REST API: `https://api.spacesos.com/v1` ([OpenAPI](https://www.spacesos.com/openapi.json))
- Guide for agents: [llms.txt](https://www.spacesos.com/llms.txt), with every tool and limit in [llms-full.txt](https://www.spacesos.com/llms-full.txt)
- Official MCP Registry: `com.spacesos/spaces`

## Try it on Glama

Spaces is listed on [Glama](https://glama.ai/mcp/connectors/com.spacesos/spaces). There you can browse its tools, check their quality score, and test the server online with the [MCP Inspector](https://glama.ai/mcp/inspector) before you connect it.

## Connect your AI client

Claude (web, desktop and mobile), ChatGPT and Cursor can sign in with OAuth, so they need no key. Other clients send an API key from [app.spacesos.com](https://app.spacesos.com) as `Authorization: Bearer spc_live_...`.

| Client | How |
|---|---|
| Claude Code | `claude mcp add --transport http spaces https://api.spacesos.com/mcp`, or install the plugin: `/plugin marketplace add spacesOS-com/spaces-plugins` |
| Claude (web, desktop, mobile) | Settings, Connectors, Add custom connector, URL `https://api.spacesos.com/mcp` |
| ChatGPT | Settings, Apps and connectors, Create, URL `https://api.spacesos.com/mcp`, sign in with OAuth |
| Cursor | Install the Spaces plugin (see [Cursor](#cursor) below), or put [clients/cursor-mcp.json](clients/cursor-mcp.json) in `~/.cursor/mcp.json` |
| VS Code | [clients/vscode-mcp.json](clients/vscode-mcp.json) in `.vscode/mcp.json` |
| Claude Desktop (config file) | [clients/claude-desktop.json](clients/claude-desktop.json) |
| Windsurf | [clients/windsurf-mcp.json](clients/windsurf-mcp.json) |
| Codex CLI | [clients/codex-config.toml](clients/codex-config.toml) |
| n8n | MCP Client Tool node, URL `https://api.spacesos.com/mcp`, Bearer auth. Ready-made workflows are in [n8n/](n8n/) |

No account yet? Add `https://api.spacesos.com/mcp/start` to your client. Your agent can then sign you up with an emailed code and send you the link to connect your first account.

A single channel has its own address too, for example `https://api.spacesos.com/mcp/whatsapp`.

## Cursor

This repository is also a Cursor plugin. The manifest is [.cursor-plugin/plugin.json](.cursor-plugin/plugin.json) and the server is set in [mcp.json](mcp.json), so there is no key or secret in it. Install Spaces from the Cursor plugin marketplace, or add the server by hand with [clients/cursor-mcp.json](clients/cursor-mcp.json). Cursor then signs you in to Spaces with OAuth.

## What your agent can do

- See the connected accounts and their health.
- Read chats and messages. Reading is always free.
- Reply in a chat, or start one with someone who expects to hear from you.
- Read and answer comments, and publish posts.
- Hand a chat to a person on the team, and take it back later.
- Wait for new messages with `wait_for_events`, so it never has to poll.
- Send a link that lets the owner connect a new account.

Messages that other people wrote pass through a prompt-injection firewall before your agent reads them. A message that repeats too often is held until a person approves it.

## Examples

Each example uses only Node 18+ or Python 3.9+ and needs no packages.

| File | What it does |
|---|---|
| [examples/node/watch-messages.mjs](examples/node/watch-messages.mjs) | Waits for new messages with `GET /v1/events` and prints them |
| [examples/node/reply.mjs](examples/node/reply.mjs) | Replies in a chat, safely retried with an Idempotency-Key |
| [examples/node/webhook-server.mjs](examples/node/webhook-server.mjs) | Receives event webhooks and checks the `Spacesos-Signature` header ([verify.mjs](examples/node/verify.mjs)) |
| [examples/python/webhook_server.py](examples/python/webhook_server.py) | The same webhook check in Python |

```bash
export SPACES_API_KEY=spc_live_...
node examples/node/watch-messages.mjs
```

## n8n

The [n8n/](n8n/) folder has workflows you can import:

- `ai-agent-answers-dms.json`: Spaces sends each new message to an n8n webhook, which checks the signature. An AI Agent node then answers through the Spaces MCP server.
- `ai-agent-answers-dms-polling.json`: the same workflow without a public URL. It asks for new events every minute.

Each workflow has a note with the setup steps. They need n8n 2.x or later, an Anthropic credential and a Bearer Auth credential with your Spaces API key. The webhook version also keeps the webhook secret in a Crypto credential. To change them, edit `n8n/build.py` and run `python3 n8n/build.py`.

There is also a Spaces node for n8n: [n8n-nodes-spaces](https://github.com/spacesOS-com/n8n-nodes-spaces).

## Pricing

Every workspace starts with a 14-day free trial: 1 account and 200 actions, no card needed. LinkedIn needs Growth from the first account. Growth costs $19 a month per connected account, or $179.88 a year (21% off), and includes 1,000 actions per account a month, shared across the workspace. Each action after that costs $0.005. Reading is free. See [spacesos.com/pricing](https://www.spacesos.com/pricing).

## Support

- [spacesos.com/support](https://www.spacesos.com/support)
- [Privacy](https://www.spacesos.com/privacy) and [terms](https://www.spacesos.com/terms)

The examples in this repository are MIT licensed.
