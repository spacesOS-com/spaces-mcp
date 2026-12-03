"""Writes the two n8n workflow templates. Run: python3 n8n/build.py"""
import json, os, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
NS = uuid.UUID("6f1c3a52-6a4e-4d5e-9b5e-5d3c2b1a0f00")
nid = lambda name: str(uuid.uuid5(NS, name))

SYSTEM = (
    "You answer customer messages for this business on Instagram, WhatsApp, LinkedIn, Facebook Messenger and Telegram, "
    "through the Spaces tools.\n"
    "1. Call get_business_brief first and follow it: hours, prices, tone, languages and what never to promise.\n"
    "2. Call list_messaging_messages for the chat to read what was said before.\n"
    "3. Answer once with reply_in_chat, using the account_id and chat_id you were given. Keep it short and in the customer's language.\n"
    "4. If the brief says a person should handle it, or you are not sure, call hand_to_person instead of guessing.\n"
    "Never send more than one reply per message."
)

PROMPT = (
    "={{ $json.channel }} message from {{ $json.data.message.sender.name || 'a customer' }}.\n"
    "account_id: {{ $json.account_id }}\n"
    "chat_id: {{ $json.data.chat_id }}\n"
    "Message: {{ $json.data.message.text || '(an attachment)' }}"
)

TOOLS = ["get_business_brief", "list_messaging_messages", "reply_in_chat", "hand_to_person"]


def agent_nodes(x, y):
    return [
        {
            "parameters": {"promptType": "define", "text": PROMPT, "options": {"systemMessage": SYSTEM, "maxIterations": 8}},
            "id": nid("agent"), "name": "AI Agent", "type": "@n8n/n8n-nodes-langchain.agent", "typeVersion": AGENT_V,
            "position": [x, y],
        },
        {
            "parameters": {"model": {"__rl": True, "mode": "list", "value": "claude-sonnet-5-5", "cachedResultName": "Claude Sonnet 5.5"}, "options": {}},
            "id": nid("model"), "name": "Anthropic Chat Model", "type": "@n8n/n8n-nodes-langchain.lmChatAnthropic", "typeVersion": ANTHROPIC_V,
            "position": [x - 120, y + 220],
        },
        {
            "parameters": {
                "endpointUrl": "https://api.spacesos.com/mcp",
                "serverTransport": "httpStreamable",
                "authentication": "bearerAuth",
                "include": "selected",
                "includeTools": TOOLS,
                "options": {},
            },
            "id": nid("mcp"), "name": "Spaces MCP", "type": "@n8n/n8n-nodes-langchain.mcpClientTool", "typeVersion": MCP_V,
            "position": [x + 120, y + 220],
        },
    ]


AI_CONN = {
    "Anthropic Chat Model": {"ai_languageModel": [[{"node": "AI Agent", "type": "ai_languageModel", "index": 0}]]},
    "Spaces MCP": {"ai_tool": [[{"node": "AI Agent", "type": "ai_tool", "index": 0}]]},
}


def note(text, x, y, w=420, h=360):
    return {"parameters": {"content": text, "height": h, "width": w}, "id": nid(text[:30]), "name": "Note " + str(x),
            "type": "n8n-nodes-base.stickyNote", "typeVersion": STICKY_V, "position": [x, y]}


def webhook_workflow():
    setup = (
        "## Answer DMs with an AI agent\n\n"
        "Spaces sends each new message here. The workflow checks the signature, and the AI Agent answers it through the Spaces MCP server.\n\n"
        "**Setup**\n"
        "1. Get a Spaces API key at app.spacesos.com (Settings, API keys).\n"
        "2. Add a Bearer Auth credential with that key to **Spaces MCP**, and an Anthropic credential to the model.\n"
        "3. Activate the workflow and copy the production URL of **Spaces webhook**.\n"
        "4. Register it once:\n"
        "`curl -X POST https://api.spacesos.com/v1/events/webhooks -H \"Authorization: Bearer $KEY\" -H \"content-type: application/json\" -d '{\"url\":\"<production URL>\",\"events\":[\"message.received\"]}'`\n"
        "5. Put the `secret` from the answer in a Crypto credential (HMAC secret) on **Compute signature**. It is shown only once.\n\n"
        "Fill in the business brief in Spaces so the agent knows your hours, prices and tone."
    )
    nodes = [
        note(setup, -560, -120, 460, 560),
        {"parameters": {"httpMethod": "POST", "path": "spaces", "options": {}}, "id": nid("webhook"), "name": "Spaces webhook",
         "type": "n8n-nodes-base.webhook", "typeVersion": WEBHOOK_V, "position": [0, 0], "webhookId": nid("webhookId")},
        {"parameters": {"assignments": {"assignments": [
            {"id": nid("a2"), "name": "signature", "value": "={{ $json.headers['spacesos-signature'] || '' }}", "type": "string"},
            {"id": nid("a3"), "name": "t", "value": "={{ ($json.headers['spacesos-signature'] || '').split(',')[0].replace('t=', '') }}", "type": "string"},
            {"id": nid("a4"), "name": "v1", "value": "={{ (($json.headers['spacesos-signature'] || '').split(',')[1] || '').replace('v1=', '') }}", "type": "string"},
            {"id": nid("a5"), "name": "signed", "value": "={{ ($json.headers['spacesos-signature'] || '').split(',')[0].replace('t=', '') }}.{{ JSON.stringify($json.body) }}", "type": "string"},
            {"id": nid("a6"), "name": "event", "value": "={{ $json.body }}", "type": "object"},
        ]}, "options": {}}, "id": nid("settings"), "name": "Settings", "type": "n8n-nodes-base.set", "typeVersion": SET_V, "position": [220, 0]},
        {"parameters": {"action": "hmac", "type": "SHA256", "value": "={{ $json.signed }}", "dataPropertyName": "expected", "encoding": "hex"},
         "id": nid("crypto"), "name": "Compute signature", "type": "n8n-nodes-base.crypto", "typeVersion": CRYPTO_V, "position": [440, 0]},
        {"parameters": {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
            "conditions": [
                {"id": nid("c1"), "leftValue": "={{ $json.expected }}", "rightValue": "={{ $json.v1 }}", "operator": {"type": "string", "operation": "equals"}},
                {"id": nid("c2"), "leftValue": "={{ Math.abs(Date.now() / 1000 - Number($json.t)) < 300 }}", "rightValue": "", "operator": {"type": "boolean", "operation": "true", "singleValue": True}},
                {"id": nid("c3"), "leftValue": "={{ $json.event.type }}", "rightValue": "message.received", "operator": {"type": "string", "operation": "equals"}},
                {"id": nid("c4"), "leftValue": "={{ $json.event.data.message.is_sender }}", "rightValue": "", "operator": {"type": "boolean", "operation": "false", "singleValue": True}},
            ], "combinator": "and"}, "options": {}},
         "id": nid("if"), "name": "Signed new message?", "type": "n8n-nodes-base.if", "typeVersion": IF_V, "position": [660, 0]},
        {"parameters": {"assignments": {"assignments": [
            {"id": nid("b1"), "name": "channel", "value": "={{ $json.event.channel }}", "type": "string"},
            {"id": nid("b2"), "name": "account_id", "value": "={{ $json.event.account_id }}", "type": "string"},
            {"id": nid("b3"), "name": "data", "value": "={{ $json.event.data }}", "type": "object"},
        ]}, "options": {}}, "id": nid("event"), "name": "Event", "type": "n8n-nodes-base.set", "typeVersion": SET_V, "position": [880, -20]},
        *agent_nodes(1120, -20),
    ]
    conns = {
        "Spaces webhook": {"main": [[{"node": "Settings", "type": "main", "index": 0}]]},
        "Settings": {"main": [[{"node": "Compute signature", "type": "main", "index": 0}]]},
        "Compute signature": {"main": [[{"node": "Signed new message?", "type": "main", "index": 0}]]},
        "Signed new message?": {"main": [[{"node": "Event", "type": "main", "index": 0}], []]},
        "Event": {"main": [[{"node": "AI Agent", "type": "main", "index": 0}]]},
        **AI_CONN,
    }
    return {"name": "Answer Instagram, WhatsApp and LinkedIn DMs with an AI agent (Spaces)", "nodes": nodes, "connections": conns,
            "settings": {"executionOrder": "v1"}, "pinData": {}, "meta": {"templateCredsSetupCompleted": False}}


POLL_CODE = r"""// Keeps the place in the event stream between runs. Static data is saved only for an active workflow,
// so a manual test run always starts from "now".
const state = $getWorkflowStaticData('global');
const page = $input.first().json;
if (page.next_cursor) state.cursor = page.next_cursor;
return (page.events || [])
  .filter((e) => e.type === 'message.received' && !e.data?.message?.is_sender)
  .map((e) => ({ json: { channel: e.channel, account_id: e.account_id, data: e.data } }));
"""

CURSOR_CODE = r"""const state = $getWorkflowStaticData('global');
return [{ json: { after: state.cursor || 'now' } }];
"""


def polling_workflow():
    setup = (
        "## Answer DMs with an AI agent (no public URL)\n\n"
        "For n8n on your own computer or behind a firewall. Every minute it asks Spaces for new messages since the last run, and the AI Agent answers each one through the Spaces MCP server.\n\n"
        "**Setup**\n"
        "1. Get a Spaces API key at app.spacesos.com (Settings, API keys).\n"
        "2. Add one Bearer Auth credential with that key, and use it on **Get new events** and **Spaces MCP**.\n"
        "3. Add an Anthropic credential to the model.\n"
        "4. Activate the workflow. It starts from new messages; earlier ones are skipped.\n\n"
        "Fill in the business brief in Spaces so the agent knows your hours, prices and tone."
    )
    nodes = [
        note(setup, -560, -120, 460, 460),
        {"parameters": {"rule": {"interval": [{"field": "minutes", "minutesInterval": 1}]}}, "id": nid("schedule"), "name": "Every minute",
         "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": SCHEDULE_V, "position": [0, 0]},
        {"parameters": {"jsCode": CURSOR_CODE}, "id": nid("cursor"), "name": "Last cursor", "type": "n8n-nodes-base.code", "typeVersion": CODE_V, "position": [220, 0]},
        {"parameters": {"url": "https://api.spacesos.com/v1/events", "authentication": "genericCredentialType", "genericAuthType": "httpBearerAuth",
                        "sendQuery": True, "queryParameters": {"parameters": [
                            {"name": "after", "value": "={{ $json.after }}"},
                            {"name": "types", "value": "message.received"},
                            {"name": "limit", "value": "50"},
                        ]}, "options": {}},
         "id": nid("http"), "name": "Get new events", "type": "n8n-nodes-base.httpRequest", "typeVersion": HTTP_V, "position": [440, 0]},
        {"parameters": {"jsCode": POLL_CODE}, "id": nid("split"), "name": "New messages", "type": "n8n-nodes-base.code", "typeVersion": CODE_V, "position": [660, 0]},
        *agent_nodes(900, 0),
    ]
    conns = {
        "Every minute": {"main": [[{"node": "Last cursor", "type": "main", "index": 0}]]},
        "Last cursor": {"main": [[{"node": "Get new events", "type": "main", "index": 0}]]},
        "Get new events": {"main": [[{"node": "New messages", "type": "main", "index": 0}]]},
        "New messages": {"main": [[{"node": "AI Agent", "type": "main", "index": 0}]]},
        **AI_CONN,
    }
    return {"name": "Answer DMs with an AI agent, polling (Spaces)", "nodes": nodes, "connections": conns,
            "settings": {"executionOrder": "v1"}, "pinData": {}, "meta": {"templateCredsSetupCompleted": False}}


VERSIONS = json.load(open(os.path.join(HERE, "versions.json")))
globals().update(VERSIONS)

for fname, wf in [("ai-agent-answers-dms.json", webhook_workflow()), ("ai-agent-answers-dms-polling.json", polling_workflow())]:
    with open(os.path.join(HERE, fname), "w") as f:
        json.dump(wf, f, indent=2)
        f.write("\n")
    print("wrote", fname)
