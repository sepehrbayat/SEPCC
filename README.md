<div align="center">

# SEPCC — Claude Code proxy and project context

**v2.3.0**

Run Claude Code with a cloud provider or a local model. SEPCC translates API requests, tracks sessions per project and helps you pick up work when a transcript is missing.

[Quick Start](#quick-start) · [Providers](#providers) · [Resume a session](#sessions-you-can-resume) · [Windows setup](#windows-desktop-shortcut)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)
[![Python 3.14](https://img.shields.io/badge/python-3.14-3776ab.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json&style=for-the-badge)](https://github.com/astral-sh/uv)

</div>

---

## Contents

- [The short version](#the-short-version)
- [What SEPCC adds](#what-sepcc-adds)
- [Quality Gates](#quality-gates)
- [Quick Start](#quick-start)
  - [1. Install](#1-install)
  - [2. Configure a provider](#2-configure-a-provider)
  - [3. Start the proxy](#3-start-the-proxy)
  - [4. Bootstrap your project](#4-bootstrap-your-project-optional)
  - [5. Launch Claude Code](#5-launch-claude-code)
- [Providers](#providers)
- [Connect your editor](#connect-your-editor)
- [Discord and Telegram bots](#discord-and-telegram-bots)
- [Agent Debugger](#agent-debugger)
- [Knowledge Graph](#knowledge-graph-graphify)
- [Auto prompt enhancement](#auto-prompt-enhancement)
- [Your first prompt](#your-first-prompt)
- [How it works](#how-it-works)
- [V2Ray system proxy (port 10808)](#v2ray-system-proxy-port-10808)
- [Windows Desktop Shortcut](#windows-desktop-shortcut)
  - [Creating the shortcut](#creating-the-shortcut)
  - [Zero-config first launch](#zero-config-first-launch-auto-dependency-installation)
  - [First-run setup](#first-run-setup)
  - [How it works](#how-it-works-1)
  - [Empty folder? No projects yet?](#empty-folder-no-projects-yet)
  - [Changing the projects root later](#changing-the-projects-root-later)
  - [How this differs on Linux and macOS](#how-this-differs-on-linux-and-macos)
  - [Opting out](#opting-out)
- [Development](#development)
- [Contributing](#contributing)
- [License and Attributions](#license-and-attributions)

---

## The short version

**Choose a backend.** Set a default model or map Opus, Sonnet and Haiku to different models. SEPCC supports 17 providers, including DeepSeek, Gemini, OpenRouter, LM Studio, llama.cpp and Ollama. SEPCC is open source. Your provider determines usage limits, pricing and model availability.

**Keep project context.** The launcher records sessions in SQLite. An optional project scaffold adds lifecycle hooks, a handoff, prompt enhancement, review agents and a knowledge graph.

SEPCC builds on [Free Claude Code](https://github.com/Alishahryar1/free-claude-code) by Ali Khokhar.

## What SEPCC adds

### Sessions you can resume

Run these commands from the project directory while the proxy is running. Replace `SESSION_ID` with an ID from the session list.

```bash
fcc                              # Launch or offer to resume a recent session
fcc sessions list                # Show up to 20 recent sessions
fcc sessions rename SESSION_ID api-fix
fcc resume api-fix               # Resume by name or ID
fcc resume                       # Resume the latest eligible session
fcc sessions doctor              # Check the registry and project context
```

The registry lives in `.fcc/sessions.sqlite`. By default, automatic resume looks for sessions in this project from the last seven days. Set `FCC_AUTO_RESUME_LAST_SESSION=false` in your configuration to start fresh with plain `fcc`.

When a transcript is available, SEPCC uses native Claude Code resume. If the transcript is missing, it starts a new session with a compact summary from the project handoff.

### Project handoff

Keep `.fcc/context/handoff.md` current. Before switching tasks, run `/handoff` in a bootstrapped project or edit the file directly. Record the current task, decisions, checks already run and the next step. The `SessionStart` hook reads a short excerpt, so put the most important details first.

Automatic handoff generation preserves an existing non-empty handoff and leaves `.fcc/context/decisions.md` alone. If the handoff is missing or empty, SEPCC seeds it from `.fcc/context/facts.md`. Review these files before committing them to a shared repository.

### Visible auto prompt enhancement

SEPCC can refine ordinary user prompts before the model starts working. `AUTO_PROMPT_ENHANCER=true` is enabled by default in the bootstrapped hook environment, and the enhancer uses the same proxy URL you already configured for Claude Code. The default enhancer model is `claude-haiku-4-5-20251001`, configurable with `PROMPT_ENHANCER_MODEL`.

The behavior is intentionally visible. In Claude Code hook launches, `UserPromptSubmit` cannot replace the text you typed, so SEPCC injects the enhanced prompt as additional context and prints a system message showing the refined version that will guide the turn. In Discord and Telegram sessions, SEPCC can rewrite the prompt before launching the CLI and emits a `prompt_enhancement` status event when it changes anything. Slash commands such as `/handoff`, `/recall`, `/verify-context`, and `/enhance` are never auto-rewritten.

If the enhancer cannot run because the proxy URL is missing, the upstream provider returns invalid JSON, or the request times out, SEPCC fails open: your original prompt is used and the visible status tells you why nothing changed. That makes enhancement auditable instead of silent.

### One command to bootstrap a project

```bash
fcc-bootstrap-context
```

The scaffold includes these files and directories.

- `CLAUDE.md` and `CLAUDE.local.md` — project rules and local machine facts
- `.claude/agents/` — four project agents (code reviewer, context auditor, product logic reviewer, researcher)
- `.claude/skills/` — three Claude Code skills (context-recall, handoff-writer, route-task)
- `.claude/commands/` — slash commands: `handoff`, `recall`, `verify-context`
- `.codex/agents/` and `.agents/skills/` — matching Codex project agents and local skills
- `.fcc/context/` — handoff, decisions, facts, agent runtime contract
- `.fcc/plugin-policy.yml` — enforces single-owner rules per hook
- `.mcp.json` — Token Savior config for code retrieval
- `.claude/settings.json` — all five lifecycle hooks wired and ready

Optional flags include `--force`, `--install-token-savior`, `--install-memsearch`, `--large-repo` and `--install-graphify`.

### Context doctor

```bash
fcc context doctor
```

Validates and auto-repairs the scaffolding. Checks:

- all runtime files are present
- all five hooks are configured
- no duplicate hook owners
- MemSearch and Claude-mem aren't both claiming memory
- Token Savior is the code retrieval owner
- Ralph Loop has bounds and verification
- SubagentStop is correctly used as the subagent lifecycle hook
- knowledge graph health (missing, stale, >50MB warning)

### Agent debugger and knowledge graph

The `UserPromptSubmit` hook can detect a task switch and give Claude instructions to review the previous task. The [debugger and fixer](#agent-debugger) keep their reports under `.fcc/debugger/`.

The optional [knowledge graph](#knowledge-graph-graphify) adds dependency lookup, impact analysis and code summaries to the project context.

---

## Quality Gates

In a bootstrapped project, the agent runtime asks Claude to read `.fcc/context/quality-gates.md` before starting a task. The checklist covers the following.

- **Pre-task gate**: scope, boundaries, outcome, failure modes, verification — must be answered before starting
- **Product-centered rule**: every change must support a real user story
- **Controlled confidence**: inspect context, preserve conventions, document tradeoffs
- **Red flags**: multiple warning signs of poor AI-assisted outcomes
- **Architecture, security, and testing gates**: specific anti-patterns to avoid
- **Definition of done**: scope respected, tests pass, TODOs documented
- **Golden rules**: don't trust polished UI without clear journey, don't trust tests that only cover happy paths, don't add features without purpose

The one-line rule: *"A project becomes poorly AI-assisted when its appearance moves faster than understanding, implementation moves faster than review, and claims move faster than reality."*

SessionStart includes excerpts from the quality gates, CLAUDE.md and the handoff.

---

## Quick Start

### 1. Install

The installer sets up Claude Code, uv, Python 3.14 and the SEPCC command-line tools. Have Git available. If you have no Claude Code installation, the installer uses npm.

**macOS / Linux**

```bash
curl -fsSL https://raw.githubusercontent.com/sepehrbayat/SEPCC/main/scripts/install.sh | sh
```

**Windows (PowerShell)**

```powershell
irm https://raw.githubusercontent.com/sepehrbayat/SEPCC/main/scripts/install.ps1 | iex
```

Open a new terminal if you just installed uv. For a local checkout, see [Running from source](#running-from-source).

### 2. Configure a provider

```bash
fcc-init
```

Edit `~/.fcc/.env` (on Windows, `%USERPROFILE%\.fcc\.env`). Running `fcc-init` again keeps your existing configuration. The launcher reads the managed file and an optional `FCC_ENV_FILE`. If you used an older installation, copy any settings you need from its configuration manually.

For example, to use DeepSeek, replace the placeholder with your own API key and choose a model available to your account.

```dotenv
HOST=127.0.0.1
MODEL=deepseek/deepseek-v4-pro
DEEPSEEK_API_KEY=your-key-here
```

For local use, `HOST=127.0.0.1` restricts the proxy to your machine. The default bind address is `0.0.0.0`. For a local model, start its server and set `MODEL` to the [provider prefix](#providers) followed by the loaded model name.

### 3. Start the proxy

```bash
fcc-server
```

Leave this terminal open. At the default port, [the health endpoint](http://127.0.0.1:8082/health) returns `{"status":"healthy"}`. This confirms that the proxy is running. To change the provider or model, open the [local admin page](http://127.0.0.1:8082/admin), then select **Validate** and **Apply**.

### 4. Bootstrap your project (optional)

In a second terminal, switch to your project root and run the following commands.

```bash
fcc-bootstrap-context
fcc context doctor
```

The bootstrapper installs the project hooks, agents, skills and slash commands. Run it again to refresh the hook configuration. The hooks look for scripts in the current directory and its parents, so they also work from subdirectories. A missing script exits cleanly. Use the doctor to check for missing files.

The proxy and session registry work without the scaffold. Use `--force` only when you want to replace existing template files. The bootstrapper protects handoff, facts and decisions files even with this flag.

### 5. Launch Claude Code

**Use a trusted project.** The `fcc` and `fcc-claude` launchers pass `--dangerously-skip-permissions` to Claude Code, bypassing normal tool approval prompts.

```bash
fcc
```

Try a read-only request such as “Summarize this repository and identify its main entry point.” A model response confirms the provider connection. If the proxy is unreachable, check the health URL and port. If the provider rejects the request, check the selected model, credentials and account quota.

---

## Providers

Set `MODEL` to `provider/model-name`. SEPCC splits the value at the first slash, so model names can include a namespace. Use the provider IDs below. Leave `MODEL_OPUS`, `MODEL_SONNET` and `MODEL_HAIKU` blank to use `MODEL` for everything, or set them individually to mix providers by model tier.

| Provider | ID | API key or local server URL |
|---|---|---|
| [NVIDIA NIM](https://build.nvidia.com/) | `nvidia_nim` | `NVIDIA_NIM_API_KEY` |
| [OpenRouter](https://openrouter.ai/) | `open_router` | `OPENROUTER_API_KEY` |
| [Google AI Studio (Gemini)](https://aistudio.google.com/) | `gemini` | `GEMINI_API_KEY` |
| [DeepSeek](https://platform.deepseek.com/) | `deepseek` | `DEEPSEEK_API_KEY` |
| [Mistral La Plateforme](https://console.mistral.ai/) | `mistral` | `MISTRAL_API_KEY` |
| [Mistral Codestral](https://console.mistral.ai/) | `mistral_codestral` | `CODESTRAL_API_KEY` |
| [OpenCode Zen](https://opencode.ai/) | `opencode` | `OPENCODE_API_KEY` |
| [OpenCode Go](https://opencode.ai/) | `opencode_go` | `OPENCODE_API_KEY` |
| [Wafer](https://wafer.ai/) | `wafer` | `WAFER_API_KEY` |
| [Kimi](https://platform.moonshot.ai/) | `kimi` | `KIMI_API_KEY` |
| [Cerebras](https://inference-docs.cerebras.ai/quickstart) | `cerebras` | `CEREBRAS_API_KEY` |
| [Groq](https://console.groq.com/) | `groq` | `GROQ_API_KEY` |
| [Fireworks AI](https://fireworks.ai/) | `fireworks` | `FIREWORKS_API_KEY` |
| [Z.ai](https://z.ai/) | `zai` | `ZAI_API_KEY` |
| [LM Studio](https://lmstudio.ai/) | `lmstudio` | `LM_STUDIO_BASE_URL` |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | `llamacpp` | `LLAMACPP_BASE_URL` |
| [Ollama](https://ollama.com/) | `ollama` | `OLLAMA_BASE_URL` |

For LM Studio and llama.cpp, use the OpenAI-compatible base URL ending in `/v1`. For Ollama, use the server root, such as `http://localhost:11434`. See [the configuration template](.env.example) for defaults.

---

## Connect your editor

### Claude Code CLI

```bash
fcc                  # launch (or resume latest)
fcc resume           # latest session
fcc resume <name>
fcc sessions list
fcc sessions doctor
fcc context doctor
fcc-bootstrap-context
```

`sdc` is an alias — `sdc resume` works the same.

### VS Code

Merge this example into `settings.json`. Match the URL and token to your proxy configuration.

```json
{
  "claudeCode.environmentVariables": [
    {
      "name": "ANTHROPIC_BASE_URL",
      "value": "http://localhost:8082"
    },
    {
      "name": "ANTHROPIC_AUTH_TOKEN",
      "value": "freecc"
    },
    {
      "name": "CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY",
      "value": "1"
    },
    {
      "name": "CLAUDE_CODE_AUTO_COMPACT_WINDOW",
      "value": "1000000"
    },
    {
      "name": "AUTO_PROMPT_ENHANCER",
      "value": "true"
    },
    {
      "name": "PROMPT_ENHANCER_MODEL",
      "value": "claude-haiku-4-5-20251001"
    },
    {
      "name": "PROMPT_ENHANCER_TIMEOUT",
      "value": "12"
    }
  ]
}
```

If VS Code is launching Claude Code outside `fcc` or `fcc-claude`, also set `FCC_PACKAGE_ROOT` to the SEPCC checkout path used to install the hook scripts. The launcher sets it automatically; direct editor launches need it so prompt enhancement, routing hints, and handoff helpers all import the same shared code.

### JetBrains

Edit `~/.jetbrains/acp.json` (or `%APPDATA%\JetBrains\acp-agents\installed.json` on Windows), find `acp.registry.claude-acp`, set the same env vars under `"env"`.

---

## Discord and Telegram bots

SEPCC can run Claude Code sessions through Discord or Telegram. You chat, it streams code back.

**Discord:** Create a bot in the Developer Portal, enable Message Content Intent, invite with read/send/message history, copy the token and channel ID.

**Telegram:** Create a bot with @BotFather, get your user ID from @userinfobot.

Configure in Admin UI → Messaging. `/stop` cancels, `/clear` resets, `/stats` shows state.

### Voice notes

Install with voice extras, configure in Admin UI → Messaging → Voice. Supports local Whisper or NVIDIA NIM.

---

## Agent Debugger

When a prompt appears to start a new task, the hook can ask Claude to review the previous task with two project agents.

### How it works

When the `UserPromptSubmit` hook detects that your next prompt describes a fundamentally different task from what you were just working on (keyword overlap < 40%), it captures the previous task's metadata — transcript path, changed files, git commit range — and injects a dispatch instruction into the agent's context. The debugger and fixer run as background subagents while you continue working:

1. **fcc-agent-debugger** — reads the previous task's full transcript, runs `git diff` on changed files, checks correctness (bugs, logic errors, type mismatches, race conditions), completeness (missing features, TODO markers, stubs, coverage gaps), and process compliance (did the agent follow CLAUDE.md rules, run tests, document decisions?). Produces a structured `DebugReport` to `.fcc/debugger/reports/`.

2. **fcc-agent-fixer** reads the report, works in a separate Git worktree, runs checks and records the result in `.fcc/debugger/fixes/`.

Read the reports in `.fcc/debugger/reports/` and `.fcc/debugger/fixes/`. Add any outstanding work to the handoff before closing the session.

### Transition detection

The trigger compares your new prompt's keywords against the previous task title. Continuations and clarifications pass through without interruption. Genuine task switches fire the pipeline. Cancellation terms ("skip debug", "cancel debug", "never mind") flush the pending queue.

### File layout

```
.fcc/debugger/
├── pending/           # Tasks awaiting analysis
├── reports/           # DebugReport output
├── fixes/             # FixReport output
├── failed/            # Unprocessable reports
├── skipped/           # User-cancelled tasks
└── lock               # Prevents concurrent fixer execution
```

### Error handling

- No previous task → silent skip
- Debugger subagent fails → The fixer checks for a missing report
- Rapid task switching → Queue in `pending/`, processed sequentially
- Fixer and main agent touch the same files → Review overlapping changes before integrating the fix
- No test suite → All fixes flagged as `verified: false`

---

## Knowledge Graph (Graphify)

SEPCC uses [Graphify](https://github.com/safishamsi/graphify) to extract entities, relations and communities. The graph layer in `core/graph/` loads this data into SQLite for full-text search, dependency queries and context summaries.

### Bootstrap

```bash
fcc-bootstrap-context --install-graphify
```

This installs `graphifyy[leiden]` and runs Graphify to build `.fcc/graph/graph.json`. Run `fcc context doctor` to check for a missing or stale graph. To refresh it, run this command from the project root.

```bash
graphify . --output .fcc/graph/ --no-viz
```

The SEPCC checkout includes an [MCP configuration](.mcp.json) for the [graph server](scripts/graph/mcp_server.py). For another project, configure that server separately if you want MCP access. The hooks can read the graph directly. To enable automatic updates on commit, run `graphify hook install` separately.

### How agents use it

| Touchpoint | What happens |
|---|---|
| **Session start** | Community overview + god nodes (top 8, test-filtered, usage-site-excluded) + changed files from git diff |
| **Every prompt** | Entity matches from graph injected with docstring excerpts + graph-driven multi-entity routing hints |
| **During work** | 10 MCP tools: search (progressive FTS5→LIKE→token-AND→token-OR), neighbors, impact (relation-filtered, test-excluded), explain (in/out, prod/test split), path (edge-filtered, test-excluded), god nodes (in-degree ranked, builtin+test+usage-site filtered), community, entity, stats (staleness), **inspect** (signature+docstring+callers) |
| **Pre-compaction** | Adaptive, conversation-aware context — extracts identifiers from transcript, injects only conversation-relevant entities and their communities |
| **Context doctor** | Checks graph availability, size, freshness and Git hook status |
| **Routing** | Suggests a model tier based on the entities matched in the prompt |

### Centrality and Direction

SEPCC uses **directional centrality** — computed from in-degree (how many things depend on this entity), not total degree. Multiple filters eliminate false positives:

- `exclude_external: true` filters Python builtins (`str`, `int`, `Exception`) from god node results
- `exclude_test_only: true` (default) removes entities whose dependents are 100% test files (e.g., `SmokeConfig` with 128 test-only dependents)
- `is_usage_site()` distinguishes definition sites from import references — `Settings` in `api/model_router.py` is an import, not the Settings class

### Semantic Enrichment (v2.3)

`core/graph/enrich.py` populates docstrings and signatures directly from source code using AST parsing — no LLM needed. After every `load_graph()`, enrichment extracts:

- Function/class signatures (type-annotated)
- Docstrings (first sentence)
- Base classes and decorators
- Entity kind (function, async function, class, property)

`inspect(entity_id)` returns the signature, docstring, callers, dependencies and community peers. The MCP tool is `fcc_graph_inspect`.

### Entity-Level Diff

`query.diff("last_build")` returns added, removed, and modified entities between graph builds. The entity snapshot is stored in `schema_meta` on every `load_graph()`. Supports git range diff for file-level change detection.

### Architecture

```
graphify . --output .fcc/graph/     ← extraction on bootstrap or manual rebuild
       │
       ▼
.fcc/graph/graph.json               ← source of truth
       │
       ▼
core/graph/loader.py                ← validates, normalizes, ingests, centrality
       │
       ▼
core/graph/enrich.py                ← AST parses source files, extracts docstrings + signatures
       │
       ▼
core/graph/store.py                 ← SQLite + FTS5 + in_degree/out_degree columns
       │
       ▼
core/graph/query.py                 ← search, neighbors, impact, path, explain, inspect, diff
       │
       ▼
core/graph/context.py               ← builds injection strings for hooks
       │
       ▼
core/hanser.py                      ← graph-native complexity scoring + prompt enrichment
       │
       ▼
scripts/hooks/session_start.py      ← structural summary + changed_files at session start
scripts/hooks/user_prompt_submit.py ← entity matches + graph-driven routing hints
scripts/hooks/precompact.py         ← adaptive conversation-aware graph context
scripts/graph/mcp_server.py         ← 10 MCP tools (incl. fcc_graph_inspect)
```

### Graph-informed model routing

`.fcc/router.yml` includes `graph_rules` that the `route-task` skill evaluates:

```yaml
graph_rules:
  - match: "graph:centrality > 0.8"
    tier: opus
    reason: "Editing a god node — broad transitive effects"
  - match: "graph:community:size > 20"
    tier: opus
    reason: "Large architectural domain warrants stronger reasoning"
  - match: "graph:impact:files > 10"
    tier: opus
    reason: "Broad change requires careful planning across many files"
  - match: "graph:unknown"
    tier: haiku
    reason: "No matching entity — exploratory task, start with fast model"
```

The routing hint considers the combined centrality of matching entities and the number of communities they span. Configure actual model mappings with `MODEL_OPUS`, `MODEL_SONNET` and `MODEL_HAIKU`.

### Graph System Observability

- **`fcc-prompts-stats`** — aggregates prompt enhancement metrics from `.fcc/prompt_stats.jsonl` and server.log TRACE events: status breakdown, avg char deltas, time range, effectiveness verdict
- **Entity-level diff** — `GraphQuery.diff()` compares the current graph with the saved snapshot and can list changed files for a Git range.
- **Entity snapshot** — stored in `schema_meta` on every `load_graph()`, enabling delta-based change awareness
- **Hanser complexity engine** — `core/hanser.py` provides graph-native complexity scoring (0.0–1.0) and model tier suggestion without LLM calls

### Error handling

- No graph exists → all injections return empty (graph is an enhancement, not a requirement)
- Graph corrupted → MCP returns distinct "corrupted" vs "missing" diagnostic
- Graph stale vs git HEAD → `fcc_graph_stats.needs_update` flag; doctor warns
- `graph.json` malformed → `GraphLoadError` raised; hooks catch and surface gracefully
- Entity not found → queries return `None` or empty; MCP returns structured `{error: "not_found"}`
- FTS5 unavailable → search falls back to `LIKE` on name+docstring, then token-level AND/OR
- Missing required params → JSON-RPC -32602 (Invalid params), not generic -32603
- Parse errors → JSON-RPC -32700 response, not silent skip

### Provider Recovery Layer (v2.3)

`providers/recovery.py` fills the gap between error definitions and ad-hoc retry logic in provider clients. The `ProviderRecovery` class classifies errors as `TRANSIENT` (retry), `CIRCUIT` (retry with backoff), or `FATAL` (never retry), then wraps any async operation with retry + exponential backoff + jitter. Fatal errors (auth, validation) are never retried. ConnectError gets one retry with 500ms delay — the proxy may still be starting when the hook fires.

---

## Auto prompt enhancement

Auto enhancement is designed for the exact moment where a vague prompt would otherwise waste a turn. When `AUTO_PROMPT_ENHANCER=true`, SEPCC sends the user prompt plus lightweight project context through the configured proxy, asks the enhancer model to make it more actionable, then feeds that refined prompt back into the active workflow.

The default settings are:

```bash
AUTO_PROMPT_ENHANCER=true
PROMPT_ENHANCER_MODEL=claude-haiku-4-5-20251001
PROMPT_ENHANCER_TIMEOUT=12
PROMPT_ENHANCER_MAX_OUTPUT_CHARS=2000
```

What you should see:

- In Claude Code launched through `fcc` or `fcc-claude`, a visible system message appears when the prompt is enhanced. Claude Code hooks do not let external tools replace the original submitted text, so SEPCC injects the enhanced prompt as additional context and shows you the refined version.
- In Discord and Telegram sessions, SEPCC rewrites the prompt before launching Claude Code and emits a prompt-enhancement status update so you can tell that the rewritten prompt is the one being used.
- If no proxy URL is available, the provider returns malformed JSON, or the enhancer times out, SEPCC reports that failure and continues with your original prompt.

Manual enhancement still exists:

```text
/enhance tighten this into a precise implementation prompt
```

`/enhance` returns the refined prompt inline so you can inspect or edit it before sending another message. Auto enhancement skips slash commands by design, so command protocols remain deterministic.

If the enhancer cannot reach the proxy (connection refused, still starting), it retries once with a 500ms delay. All errors now surface the actual exception type and message in the visible status output (e.g., `ConnectError: Connection refused`) instead of a generic "error" — making enhancement failures auditable and debuggable. Fatal errors (auth, validation) are never retried.

When you connect an editor directly instead of using `fcc`, make sure the editor process has the same proxy and enhancer environment variables. For source checkouts, `FCC_PACKAGE_ROOT` should point at the SEPCC repo root so hook scripts can import shared code instead of falling back to a degraded mode.

---

## Your first prompt

When you start a fresh project session, what you say first sets the tone for everything that follows. A good first prompt saves you hours of corrections later. A vague one has Claude guessing at what you actually want.

### The template

Here's a prompt that works for pretty much any new project. Copy it, fill in your details, and drop it into Claude Code:

```
I'm starting a new project called [NAME]. Here's what I'm building:

[2-3 sentences describing what the software does and who it's for.]

Tech stack: [languages, frameworks, database, anything relevant.]

Project structure so far:
- [key files and what they do]
- [any existing architecture decisions]

Before writing code, can you:
1. Read through the project files to understand what's already here
2. Confirm you understand the goal — ask me questions if anything is unclear
3. Suggest a plan for the first piece of work, in the order it should be built

I'd like to work incrementally. Let's start with [concrete first task] and build from there.
```

### Why this works

Most people open Claude Code and say "build me a todo app." That gets you something generic. This prompt does three things that matter:

- **Context first.** You're telling Claude to read and understand before it writes. SEPCC will inject your handoff and project rules via the SessionStart hook anyway, but being explicit about reading files means Claude actually looks at your codebase instead of hallucinating a structure.
- **Bounded scope.** "Let's start with this one thing" prevents Claude from writing 800 lines across 12 files before you've agreed on the approach. You can review, course-correct, and move on.
- **Questions allowed.** Telling Claude it can ask clarifying questions means it won't silently guess when something is ambiguous. Fewer wrong assumptions, fewer rewrites.

### A real example

Say you're building a CLI tool that converts CSV files to JSON. Your repo already has a `pyproject.toml` and an empty `src/` directory. Here's what you'd actually type:

```
I'm building a CLI tool called csv2json that reads CSV files and outputs JSON.
It should handle large files streaming, support custom delimiters, and have
pretty-print and compact output modes. Tech stack: Python, Click for CLI,
pytest for tests. Project structure: pyproject.toml, empty src/csv2json/.

Before writing code, can you:
1. Read pyproject.toml to understand the project setup
2. Confirm you understand the requirements
3. Suggest a plan starting with the CLI entry point and a basic streaming converter

Let's start with the Click CLI skeleton that accepts --delimiter, --pretty,
and an input file argument. We'll wire up the converter after.
```

For longer sessions, record decisions and outstanding work in the handoff before you stop.

---

## How it works

Claude Code speaks Anthropic's Messages API. SEPCC intercepts those requests and routes them to whichever provider you configured. Responses get normalized back into the shape Claude Code expects — thinking blocks, tool calls, streaming SSE, everything.

Request flow

```
Claude Code CLI
  → FastAPI routes (/v1/messages, /v1/models, ...)
    → model routing (Opus/Sonnet/Haiku → specific providers)
      → provider transport (Anthropic-compatible or OpenAI-compat)
        → upstream API
          ← response normalized back to Anthropic shape
```

Hooks maintain state across sessions:
- `SessionStart` — injects runtime contract + current handoff
- `SubagentStop` — checks whether a starter handoff is needed after a subagent finishes
- `PreCompact` — preserves critical context before compaction
- `UserPromptSubmit` — names active sessions, handles handoff recall, injects routing hints, and surfaces visible prompt enhancement
- `Stop` — seeds a missing or empty handoff at the end of a turn

Prompt enhancement is just another Anthropic-compatible request through `/v1/messages`. The enhancer accepts both streaming SSE and non-streaming JSON responses, extracts the refined text, and falls back to the original prompt with a visible reason when the proxy URL, upstream response, or timeout prevents enhancement. Compacting logic also keeps unmatched code fences from swallowing all later context, so the handoff stays useful even when a transcript contains broken Markdown.

---

## V2Ray system proxy (port 10808)

If you're behind internet restrictions or a firewall — common in some regions — SEPCC has you covered. It auto-detects local proxy software that's already running on your machine and routes provider API calls through it.

### How it works

SEPCC reads your Windows proxy settings from the registry (`HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Internet Settings`). When it finds a proxy configured on a known local SOCKS port — like V2Ray on **10808** — it normalizes the address to `socks5://127.0.0.1:10808` and uses it for outbound API calls.

The ports SEPCC recognizes:

| Port | Typical software |
|------|-----------------|
| 10808 | V2Ray / V2RayN (default SOCKS5) |
| 10809 | If this is an HTTP proxy, specify `http://127.0.0.1:10809` explicitly |
| 1080 | Generic SOCKS5 proxy |
| 1086 | Shadowsocks / alternative setups |
| 7890 | Clash / Clash Verge |
| 7891 | Clash mixed port |

### What "system-wide" means

On Windows, `AUTO_DETECT_SYSTEM_PROXY=true` lets SEPCC use the configured system proxy for provider requests. Other applications follow their own proxy settings.

You can also set per-provider proxies in the Admin UI (each provider has a `_PROXY` env var like `DEEPSEEK_PROXY`, `GEMINI_PROXY`, etc.) if you want different routing for different backends. Per-provider proxies take priority over system auto-detection.

To disable auto-detection, flip `AUTO_DETECT_SYSTEM_PROXY` to `false` in the Admin UI under Providers → Advanced.

---

## Windows Desktop Shortcut

On Windows, SEPCC comes with a desktop shortcut launcher that starts the proxy server and drops you directly into a project — no terminal commands needed. Double-click, pick a project, start coding.

### Creating the shortcut

The repo doesn't include a `.lnk` file (they don't track well in git). Instead, after cloning, double-click this file in Explorer:

```
scripts\windows\create-desktop-shortcut.bat
```

This drops an `SEPCC.lnk` on your desktop pointing at `launch-fcc-claude.cmd`. The script resolves paths from its own location, so it works wherever you cloned the repo.

If you move the repo later, just re-run the `.bat` — it overwrites the old shortcut with updated paths.

### Zero-config first launch (auto dependency installation)

The launcher checks for uv and runs `scripts/install.ps1` if needed. If uv is already installed, make sure `claude` is on your PATH. The launcher uses `uv run` in the checkout to prepare the environment and falls back to `uv sync` if necessary.

Configure the provider as described in [Quick Start](#2-configure-a-provider). The shortcut starts the server with automatic browser launch disabled. Open [the admin page](http://127.0.0.1:8082/admin) manually if you need to change settings.

If the launcher can't download anything (no internet, firewall, restricted network), it prints:

```
Dependency installation failed.

It looks like a network connectivity issue. If you are
behind a firewall or internet restriction, enable your
proxy and try again:

  Common proxy ports:
    V2Ray / V2RayN  →  socks5://127.0.0.1:10808
    Clash / Verge   →  http://127.0.0.1:7890
    Shadowsocks     →  socks5://127.0.0.1:1080
    V2Ray HTTP      →  http://127.0.0.1:10809
    Generic HTTP    →  port 3128, 8118, or 8888

After enabling your proxy, set it in the terminal:

  set HTTP_PROXY=http://127.0.0.1:10809
  set HTTPS_PROXY=http://127.0.0.1:10809

Then run this shortcut again.
```

The launcher recognizes network errors (connection refused, timeout, DNS failure, TLS errors) and surfaces them with the right proxy ports. It checks the same well-known local proxy ports that SEPCC's `AUTO_DETECT_SYSTEM_PROXY` uses — the same mechanism documented in the [V2Ray section](#v2ray-system-proxy-port-10808) above.

### First-run setup

The very first time you launch the shortcut, a setup wizard appears in the terminal:

```
============================================================
  SEPCC — First-Time Setup
============================================================

Where should your projects live?

  Suggested: C:\Users\<you>\Projects

  [Enter]  Accept the suggestion above
  [    B]  Browse for a different folder
  [    0]  Type a path manually
```

Press Enter to accept `%USERPROFILE%\Projects`. The wizard then asks:

```
Create 'C:\Users\<you>\Projects' as your projects folder? [Y/n]
```

Confirm, and the path is saved to `%APPDATA%\SEPCC\projects-root.txt`. You'll never see this screen again unless the stored path gets deleted or you explicitly reset it.

If you already have files in `%USERPROFILE%\projects` (a common default), the wizard detects it and adopts it silently — no prompt, no delay.

### How it works

Every launch after the first:

1. The launcher script stops any existing SEPCC `fcc-server` already bound to the configured port, then starts a fresh proxy server in a separate window.
2. It waits for the server to become healthy (up to 30 seconds).
3. `pick-project.ps1` reads your saved projects root and shows a numbered list of every project folder inside it.
4. You pick a project — by number, by [B]rowse dialog, or by [0] typing a path manually. You can also press [R] to reset and pick a new projects root.
5. **The projects root itself can never be selected as a project** — you must pick a subfolder inside it. If you browse to a folder outside the root, you get a friendly reminder but it still opens.
6. If the project hasn't been bootstrapped yet (no `.claude/settings.json`), the launcher auto-runs `fcc-bootstrap-context` to scaffold hooks, agents, and the handoff system.
7. It launches `fcc-claude` pointed at that project folder, with the full context layer active.

The path chain:

```
Desktop shortcut (launch-fcc-claude.cmd)
  → Resolves repo root from its own location (%~dp0..\..)
  → Runs stop-fcc-server-on-port.ps1 for the configured FCC port
  → Starts proxy server on port 8082
  → Runs pick-project.ps1:
      → Loads saved projects root from %APPDATA%\SEPCC\projects-root.txt
      → Lists subdirectories as numbered choices
      → [B]rowse, [0] type path, or [R] change projects root
  → Auto-bootstraps if needed
  → Launches fcc-claude
```

### Empty folder? No projects yet?

If your projects root exists but has no subfolders yet, the picker tells you exactly what to do:

```
  No project folders found yet.

  What to do:
    1. Create a subfolder here for your project, then re-launch.
    2. Copy an existing project folder into this location.
    3. Use B to browse to a project outside this root (not recommended).
```

You can still press B to browse anywhere or 0 to type a path directly — the picker won't block you. But the recommended workflow is: create a subfolder first (one per project), then re-launch. That way every project shows up in the list going forward.

If you pick a folder that's completely empty (no files at all), the launcher gives you a choice:

- **Press Enter** — start fresh. Auto-bootstrap runs, Claude Code launches, you tell it what to build.
- **Type `q`** — quit, copy your existing project into the folder, re-launch.

### Changing the projects root later

You have three options, from easiest to most deliberate:

1. **During picker**: Press `R` at the project selection prompt. This deletes the saved config and exits. Next launch shows the first-run wizard again.
2. **Delete the config file**: Delete `%APPDATA%\SEPCC\projects-root.txt`. Same effect — next launch re-runs setup.
3. **Use an environment variable**: Set `FCC_PROJECTS_ROOT` system-wide or in your shell. The picker uses this instead of the saved config. Useful for portable setups or if you share a machine.

```cmd
set "FCC_PROJECTS_ROOT=D:\all-my-coding-projects"
```

The env var takes priority over the saved config, so you can switch roots without deleting anything.

### How this differs on Linux and macOS

The desktop shortcut is Windows-only. On Linux and macOS, use two terminals.

Start `fcc-server` in one terminal. In the other, run `fcc /path/to/your/project`. The Windows project picker uses `FCC_PROJECTS_ROOT` to override its saved root.

### Opting out

If you don't want the picker, the stored path, or any of this logic:

- **Skip the shortcut entirely.** Start `fcc-server` in one terminal, run `fcc <project-path>` in another. The picker only runs when you click the desktop shortcut.
- **Delete `%APPDATA%\SEPCC\projects-root.txt`** to clear the saved config and go back to square one.
- **Remove the shortcut** by deleting `SEPCC.lnk` from your desktop.

---

## Development

### Project layout

```
SEPCC/
├── server.py              # entry point
├── api/                   # FastAPI routes, admin UI, model router
├── core/
│   ├── _sys.py            # shared process/slug utilities
│   ├── anthropic/         # protocol helpers, SSE, thinking, tools
│   ├── context/           # handoff, retrieval, SQLite store, summarizer
│   ├── debugger/          # agent debugger — report schema + trigger logic
│   └── graph/             # knowledge graph — store, loader, query, context
├── providers/             # 17 provider transports + registry
├── messaging/             # Discord, Telegram, voice
├── cli/                   # launcher, session mgmt, bootstrap, doctor
├── config/                # settings, provider catalog
├── scripts/
│   ├── hooks/             # lifecycle hook scripts (5 events)
│   ├── graph/             # MCP server (10 knowledge graph tools)
│   └── windows/           # desktop shortcut launcher
├── .agents/               # Codex project skills used by this repo
├── .claude/
│   ├── agents/            # project agents (code-review, debugger, fixer, ...)
│   ├── skills/            # Claude Code project skills
│   └── commands/          # slash commands
├── .codex/                # Codex project agents, config, and hooks
├── .fcc/                  # handoff, decisions, indexes, and local runtime state
├── templates/project/     # bootstrap scaffold
├── docs/                  # design specs and implementation plans
└── tests/                 # unit, integration, contract, advanced, and smoke tests
```

### Running from source

```bash
git clone https://github.com/sepehrbayat/SEPCC.git
cd SEPCC
uv python install 3.14.0
uv sync --locked
uv run fcc-init
# Configure ~/.fcc/.env as shown in Quick Start
uv run fcc-server
```

In a second terminal, run `uv run fcc /path/to/your/project` from the SEPCC checkout. To bootstrap that project, use `uv run fcc-bootstrap-context --target /path/to/your/project`.

### Checks before pushing

```bash
uv run ruff format
uv run ruff check
uv run ty check
uv run pytest
uv run python -m cli.bootstrap_context --check-template
```

CI also checks for type suppression comments, runs the context tests and installs the wheel in a clean environment. See [CI](.github/workflows/tests.yml) and [Context Bootstrap](.github/workflows/context.yml).

### Package entry points

- `fcc` — Claude Code launcher
- `sdc` — alias for `fcc`
- `fcc-server` — start the proxy
- `fcc-init` — scaffold `~/.fcc/.env`
- `fcc-claude` — compatibility launcher
- `fcc-bootstrap-context` — scaffold project context (hooks, agents, skills, handoff)
- `fcc-bootstrap-context --install-graphify` — also install knowledge graph tooling
- `fcc context doctor` — validate and auto-repair context scaffolding
- `fcc sessions list/doctor` — session registry management
- `fcc-prompts-stats` — show prompt enhancement statistics
- `fcc-context-query` and `fcc-context-store` — query and store project context
- `free-claude-code` — alias for `fcc-server`

### Adding a provider

Extend `OpenAIChatTransport` (OpenAI-compatible) or `AnthropicMessagesTransport` (Anthropic-compatible). Register in `config/provider_catalog.py` and `providers/registry.py`.

---

## Contributing

Keep PRs small and tested. Follow the [project guidelines](AGENTS.md) and run the [checks before pushing](#checks-before-pushing). Fix type errors at their source.

---

## License and Attributions

We take open-source licensing seriously. Every dependency in this project is used in compliance with its license terms, and we're grateful to the maintainers who make this work possible.

### SEPCC License

SEPCC is licensed under the **MIT License**. See [LICENSE](LICENSE) for the full text.

```
MIT License

Copyright (c) 2026 Ali Khokhar (original Free Claude Code)
Copyright (c) 2026 Sepehr Bayat (SEPCC additions and modifications)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### Runtime Dependencies

These are the libraries SEPCC depends on at runtime. Each is used under its own license. We include links to every project's source repository and license.

| Package | License | Source |
|---------|---------|--------|
| **FastAPI** | MIT | [github.com/fastapi/fastapi](https://github.com/fastapi/fastapi) |
| **Uvicorn** | BSD 3-Clause | [github.com/encode/uvicorn](https://github.com/encode/uvicorn) |
| **httpx** | BSD 3-Clause | [github.com/encode/httpx](https://github.com/encode/httpx) |
| **Pydantic** | MIT | [github.com/pydantic/pydantic](https://github.com/pydantic/pydantic) |
| **Pydantic Settings** | MIT | [github.com/pydantic/pydantic-settings](https://github.com/pydantic/pydantic-settings) |
| **tiktoken** | MIT | [github.com/openai/tiktoken](https://github.com/openai/tiktoken) |
| **OpenAI Python** | Apache 2.0 | [github.com/openai/openai-python](https://github.com/openai/openai-python) |
| **aiohttp** | Apache 2.0 | [github.com/aio-libs/aiohttp](https://github.com/aio-libs/aiohttp) |
| **Loguru** | MIT | [github.com/Delgan/loguru](https://github.com/Delgan/loguru) |
| **python-dotenv** | BSD 3-Clause | [github.com/theskumar/python-dotenv](https://github.com/theskumar/python-dotenv) |
| **markdown-it-py** | MIT | [github.com/executablebooks/markdown-it-py](https://github.com/executablebooks/markdown-it-py) |
| **python-telegram-bot** | LGPLv3 | [github.com/python-telegram-bot/python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) |
| **discord.py** | MIT | [github.com/Rapptz/discord.py](https://github.com/Rapptz/discord.py) |

### Optional Voice Dependencies

These are only installed when you opt into voice features. Their licenses apply only when you choose to install them.

| Package | License | Source |
|---------|---------|--------|
| **gRPC** | Apache 2.0 | [github.com/grpc/grpc](https://github.com/grpc/grpc) |
| **nvidia-riva-client** | NVIDIA Proprietary | NVIDIA Riva SDK |
| **PyTorch** | BSD 3-Clause | [github.com/pytorch/pytorch](https://github.com/pytorch/pytorch) |
| **Transformers** | Apache 2.0 | [github.com/huggingface/transformers](https://github.com/huggingface/transformers) |
| **Accelerate** | Apache 2.0 | [github.com/huggingface/accelerate](https://github.com/huggingface/accelerate) |
| **librosa** | ISC | [github.com/librosa/librosa](https://github.com/librosa/librosa) |

### Development Dependencies

Used for testing, linting, formatting, and type checking. Not required at runtime.

| Package | License | Source |
|---------|---------|--------|
| **pytest** | MIT | [github.com/pytest-dev/pytest](https://github.com/pytest-dev/pytest) |
| **pytest-asyncio** | Apache 2.0 | [github.com/pytest-dev/pytest-asyncio](https://github.com/pytest-dev/pytest-asyncio) |
| **pytest-cov** | MIT | [github.com/pytest-dev/pytest-cov](https://github.com/pytest-dev/pytest-cov) |
| **pytest-xdist** | MIT | [github.com/pytest-dev/pytest-xdist](https://github.com/pytest-dev/pytest-xdist) |
| **Ruff** | MIT | [github.com/astral-sh/ruff](https://github.com/astral-sh/ruff) |
| **Ty** | MIT | [github.com/paulz/ty](https://github.com/paulz/ty) |

### Anthropic and Claude Code

SEPCC is an independent proxy and is **not affiliated with, endorsed by, or associated with Anthropic PBC**. Claude Code is a product of Anthropic. The Anthropic Messages API, Claude Code client protocol, and all Anthropic trademarks are governed by Anthropic's own terms of service and commercial agreements. You are responsible for complying with Anthropic's terms when using Claude Code.

### Upstream Attribution

This project is a fork of [Free Claude Code](https://github.com/Alishahryar1/free-claude-code) by Ali Khokhar, licensed under MIT. The original work established the provider-agnostic proxy architecture that SEPCC builds on. We've preserved the original MIT license and added copyright for all SEPCC additions. Our changes are also MIT-licensed so the project remains fully open.

---

<div align="center">

[github.com/sepehrbayat/SEPCC](https://github.com/sepehrbayat/SEPCC) · [Issues](https://github.com/sepehrbayat/SEPCC/issues) · [Upstream FCC](https://github.com/Alishahryar1/free-claude-code)

</div>
