# MAISPO API and AI agents

Connect Claude, ChatGPT, Muse, an open model or your own program to [MAISPO](https://maispo.eu), the Italian management
software by MASPO SRL. [In italiano](LEGGIMI.md).

- [`materiali/`](materiali/README.md): user manual, starter guides, ready prompts and presentations, in Italian.
- [`openapi.yaml`](openapi.yaml): the calls.
- [`bridge/maispo_mcp.py`](bridge/maispo_mcp.py): an MCP server for the clients that run on your computer. One Python file, no package to install.
- [`examples/open_model_agent.py`](examples/open_model_agent.py): an agent on any model behind an OpenAI-compatible API.

## Before you start

You need a **token** and the **code of your company** (for example `az_12`). In the cloud ask for them at info@maspo.it:
there is no page yet to make a token by yourself. On your own server you set them in `.env` (`MAISPO_AGENTE_TOKEN`,
`MAISPO_AGENTE_AZIENDE`). Start on a demo company.

A token is a password: keep it in an environment variable, never in a prompt, a chat or a repository. Use one token per agent.

## The API

```bash
export MAISPO_URL=https://gestionale.maspo.it MAISPO_TOKEN=... MAISPO_AZIENDA=az_12
```

The tools of your token, with their fields:

```bash
curl -s "$MAISPO_URL/api/agenti/v1/strumenti" -H "Authorization: Bearer $MAISPO_TOKEN" -H "X-Azienda: $MAISPO_AZIENDA"
```

Use one (invoices still to be collected):

```bash
curl -s "$MAISPO_URL/api/agenti/v1/strumenti/fatture_da_incassare" -H "Authorization: Bearer $MAISPO_TOKEN" -H "X-Azienda: $MAISPO_AZIENDA" -H "Content-Type: application/json" -d '{"arguments":{}}'
```

`annotations.readOnlyHint` says that a tool only reads, `annotations.requiresPerson` that a person of the company decides
first: the answer carries the number of the request and `GET /richieste/{id}` tells what was decided. Do not repeat it.

If a write gets no answer (a timeout, a lost connection), read before you repeat it: it may have been done.

## Claude

Claude Code:

```bash
claude mcp add --env MAISPO_URL=https://gestionale.maspo.it MAISPO_TOKEN=... MAISPO_AZIENDA=az_12 --transport stdio maispo -- python3 /path/to/bridge/maispo_mcp.py
```

Claude Desktop, in `claude_desktop_config.json`:

```json
{"mcpServers": {"maispo": {"command": "python3", "args": ["/path/to/bridge/maispo_mcp.py"],
  "env": {"MAISPO_URL": "https://gestionale.maspo.it", "MAISPO_TOKEN": "...", "MAISPO_AZIENDA": "az_12"}}}}
```

Claude on the web and on the phone wants a remote MCP server: MAISPO does not offer one yet.

## ChatGPT

The ChatGPT desktop app, Codex CLI and the IDE extension share one configuration:

```bash
codex mcp add maispo --env MAISPO_URL=https://gestionale.maspo.it --env MAISPO_TOKEN=... --env MAISPO_AZIENDA=az_12 -- python3 /path/to/bridge/maispo_mcp.py
```

ChatGPT on the web does not read that configuration: it wants a remote MCP server, not offered yet. Custom GPTs with actions
were [retired by OpenAI](https://help.openai.com/en/articles/9442513-configuring-actions-in-gpts) in December 2026.

## Muse and open models

`examples/open_model_agent.py` works with a model that supports tool calling. It asks you before every write.

| Where | `MODEL_URL` | Notes |
|---|---|---|
| Muse, Meta Model API | `https://api.meta.ai/v1` | `MODEL_KEY` from Meta; check whether your country is served ([docs](https://dev.meta.ai/docs/overview)) |
| Ollama | `http://localhost:11434/v1` | the data stay on your computer ([docs](https://docs.ollama.com/capabilities/tool-calling)) |
| vLLM | `http://localhost:8000/v1` | start it with `--enable-auto-tool-choice` and the `--tool-call-parser` of your model ([docs](https://docs.vllm.ai/en/latest/features/tool_calling/)) |

```bash
MODEL_URL=http://localhost:11434/v1 MODEL_NAME=... python3 examples/open_model_agent.py "Quali fatture sono scadute e non incassate?"
```

## Settings of the bridge

`MAISPO_SOLA_LETTURA=1` refuses every write: start with it. `MAISPO_STRUMENTI=name1,name2` shows those tools directly.
By default the client sees four: `cerca_strumenti` (search), `leggi` (read), `scrivi` (write), `stato_richiesta` (state of a request).

## Your data

What the agent reads goes to the provider of the model you chose, under your contract with it. With a model on your own
server it stays there. Personal data need a legal basis and, usually, an agreement with the provider (art. 28 GDPR).

## What was tried

On 22 December 2026: the bridge with its tests and against MAISPO on a test installation. The configurations of the single
clients come from their documentation, read on the same day, and were not tried one by one. Tell us what does not work by
opening an issue, without tokens or company data.

```bash
python3 -m unittest
```

MIT licence for this repository, except the PDF documents in `materiali/` (© MASPO SRL, free to read and share unchanged). MAISPO itself is commercial software.
