# Tech stack and architecture for a group-chat multi-agent shopping/finance assistant (MoMo Tech Contest 2026)

Research date: 2026-11-29. Undated web pages were accessed on 2026-11-29. Repo facts are pinned to the commits cloned that day: `aws-samples/sample-multi-agent-orchestration-chat-on-agentcore` @ `cfc7c6f` (committed 2026-11-22), and `awslabs/agentcore-samples` @ `9d2afd0` (committed 2026-11-25). Repo links below use those commit hashes.

Abbreviations used below:
- **MOCA** = the organizer-provided sample repo (it calls itself "moca"). The paths are under `https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/`.
- **ACS** = `https://github.com/awslabs/agentcore-samples/blob/9d2afd0/`.

---

## 1. AWS sample repos: architecture, frameworks, frontend, deployment, reuse, licence, time to deploy

### Takeaway
MOCA is an enterprise-grade, all-TypeScript platform: Strands Agents TS SDK on AgentCore Runtime, a React/Vite SPA, Cognito, AppSync Events, DynamoDB, CDK and WAF, about 1,035 files. It is MIT-0 licensed, so code can be reused without attribution, but it is far too heavy to fork and rebrand in 3 days. Its defaults also break in Singapore: the web-search connector is not offered there, and Cognito self sign-up is off. The useful parts to borrow are patterns: the turn-budget hook, the SSE streaming entrypoint and the Strands browser tool. ACS (Apache-2.0, Python-first) has small single-purpose samples that are much closer to what a 3-person team can ship.

### Cited Findings
**MOCA (organizer sample)**
- Licence is MIT No Attribution (MIT-0) — [MOCA LICENSE](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/LICENSE).
- Tech stack from the README:
  - Frontend: CloudFront + S3 React SPA.
  - Auth: Cognito JWT.
  - API: Lambda Web Functions + Express.js.
  - Agent: AgentCore Runtime + Gateway + Memory + CodeInterpreter + Browser.
  - Storage: DynamoDB + S3.
  - Real-time: AppSync Events (WebSocket).
  - Events: EventBridge Scheduler.
  - Source: [MOCA README](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/README.md).
- "AgentCore Runtime executes agents using the Strands Agents SDK (TypeScript), with short-term memory … and long-term memory" — [MOCA README](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/README.md).
- Agent package dependencies:
  - `@strands-agents/sdk ^1.22.0`, `express ^5`, `playwright-core`, `@modelcontextprotocol/sdk`, `openai ^6.49`, `zod ^4`, `@aws-sdk/client-bedrock-agentcore`.
  - Requires Node ≥ 22.12.
  - Source: [packages/agent/package.json](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/packages/agent/package.json).
- Frontend dependencies are React 19, Vite 8, Tailwind 4, zustand 5, aws-amplify 6, react-markdown, i18next and react-router 7. Not Next.js — [packages/frontend/package.json](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/packages/frontend/package.json).
- The monorepo has 9 packages: agent, backend, cdk, frontend, github-token-broker, lambda-tools, libs, session-stream-handler and trigger. That makes about 1,035 tracked files (counted locally) — [packages/ tree](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/tree/cfc7c6f/packages).
- Multi-agent orchestration (`run_workflow`):
  - It is a DAG run by a **Lambda durable function**, with each step in its own Runtime session, built for workflows "expected to run for more than an hour".
  - The ADR rejected Strands `Graph` and Step Functions *for that multi-hour use case*.
  - Source: [docs/adr/multi-agent-workflow-orchestration.md](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/docs/adr/multi-agent-workflow-orchestration.md).
- A `call_agent` tool runs sub-agents in-process: [packages/agent/src/runtime/tools/call-agent.ts](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/packages/agent/src/runtime/tools/call-agent.ts).
- Turn budget hook:
  - A Strands plugin caps model calls, wall-clock time, cumulative input tokens and near-duplicate tool calls per turn.
  - The motivating incident was a sub-agent that ran "2 h 41 min (1,541 model calls … ~$800)".
  - Defaults: main turn 300 model calls; sub-agent 150 calls and 30 min.
  - Source: [turn-budget-hook.ts](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/packages/agent/src/services/session/turn-budget-hook.ts).
- Deployment steps:
  1. `npm ci`
  2. (Optional) secrets in Secrets Manager.
  3. `npx -w packages/cdk cdk bootstrap`
  4. Set a globally unique `cognitoDomainPrefix`.
  5. `npm run deploy`
  6. Create a Cognito user. Self sign-up is disabled by default.
  7. (Optional) `npm run seed-system-agents`.
  - Source: [MOCA README](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/README.md).
- `selfSignUpEnabled: false, // Disable self sign-up by default` — [packages/cdk/lib/agentcore-stack.ts](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/packages/cdk/lib/agentcore-stack.ts).
- Region and web search:
  - The default deploy region is `ap-northeast-1`.
  - Per the sample's own allow-list (`AGENTCORE_WEB_SEARCH_REGIONS`), the built-in web-search connector works only in `us-east-1`, `eu-west-1` and `ap-northeast-1`. This list is narrower than the AWS regions table, but both exclude Singapore. In other regions "`cdk synth` fails" unless `webSearchProvider: 'tavily'` is set.
  - A WAF stack is always deployed in us-east-1.
  - Runtime V2 "create or update takes several minutes while the snapshot is prepared".
  - Sources: [docs/guides/deployment-options.md](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/docs/guides/deployment-options.md) and [packages/cdk/config/environment-utils.ts](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/packages/cdk/config/environment-utils.ts).
- Default model: the README says "The default model is **Claude Opus 4.8**". Its cost table, however, assumes "the default model (**Claude Sonnet 4.6**)". The README is internally inconsistent — [MOCA README](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/README.md).
- The README's monthly cost estimate is about $84 for 100 sessions in Tokyo:
  - Bedrock Sonnet 4.6 ≈ $58.65.
  - AgentCore Runtime memory "24 GB-Hours/session" = $22.68.
  - Runtime vCPU = $0.72.
  - Idle cost is about $1/month.
  - Source: [MOCA README](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/README.md).
- The README disclaimer says the sample is "not designed for production use … PoC" and "not intended to support usage by more than a few hundred users" — [MOCA README](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/README.md).
- The MoMo summary page is a Vietnamese digest of AgentCore:
  - It covers 18 capabilities, microVM sessions up to 8 h, 100 MB payloads, HTTP streaming plus WebSocket, and per-second billing with CPU at zero during I/O wait.
  - It names no recommended region or model.
  - It mentions Kiro only as the tool used to draw the diagrams.
  - Source: [techday.momo.vn AgentCore tóm tắt](https://techday.momo.vn/assets/docs/aws-agentcore-tom-tat.html).

**agentcore-samples (ACS)**
- Licence is Apache License 2.0 — [ACS LICENSE](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/LICENSE).
- Getting started says "Build, test, and deploy an AI agent to AgentCore in under 10 minutes":
  - Install with `npm install -g @aws/agentcore@0.30.0`.
  - Scaffold with `agentcore create --framework Strands --model-provider Bedrock`, which produces a Python `main.py` using `BedrockAgentCoreApp` with `@app.entrypoint`, plus a CDK project.
  - Source: [00-getting-started/README.md](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/00-getting-started/README.md).
- Runtime supports four protocols:
  - HTTP: `POST /invocations` + `GET /ping` on port 8080.
  - MCP: port 8000.
  - A2A: port 9000.
  - AG-UI: `POST /invocations` + `GET /ws`, "Real-time streaming to UIs".
  - Each `runtimeSessionId` maps to a dedicated microVM. The idle timeout defaults to 15 min.
  - Source: [01-features/02-host-your-agent/01-runtime/README.md](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/01-features/02-host-your-agent/01-runtime/README.md).
- Streaming entrypoint pattern: `async for event in agent.stream_async(user_message): yield event` inside an `@app.entrypoint` — [customer-support-assistant-vpc/agent/main.py L276](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/02-use-cases/01-conversational-agents/customer-support-assistant-vpc/agent/main.py).
- Browser tool:
  - `strands_tools.browser.AgentCoreBrowser(region=...)` wraps the browser session lifecycle as one Strands tool.
  - The sample uses `global.anthropic.claude-haiku-4-5-20251001-v1:0`.
  - Source: [02-browser/04-strands/README.md](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/01-features/03-connect-your-agent-to-anything/02-browser/04-strands/README.md).
  - Other browser samples cover Nova Act, browser-use, domain filtering, proxy, browser profiles, Web Bot Auth and Chrome policies — [02-browser/](https://github.com/awslabs/agentcore-samples/tree/9d2afd0/01-features/03-connect-your-agent-to-anything/02-browser).
- Web Bot Auth is a **Cloudflare** standard. It signs browser requests so that WBA-participating sites skip CAPTCHAs — [02-browser/06-web-bot-auth/README.md](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/01-features/03-connect-your-agent-to-anything/02-browser/06-web-bot-auth/README.md).
- Other relevant ACS samples:
  - Code interpreter: file operations, code execution, data analysis, run commands.
  - Memory: short-term, long-term, security, observability.
  - Gateway.
  - A `06-multi-agent` runtime sample: one orchestrator runtime routes to separate Tech/HR agent runtimes.
  - A `05-blueprints/shopping-concierge-agent`: Strands + MCP + Amplify + React + Cognito, a SERP API for products, and Visa payment mock.
  - A `03-integrations/ux-examples/streamlit-chat`.
  - Sources: ACS directory listing ([01-features](https://github.com/awslabs/agentcore-samples/tree/9d2afd0/01-features), [06-multi-agent README](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/01-features/02-host-your-agent/01-runtime/03-advanced/06-multi-agent/README.md), [shopping-concierge-agent README](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/05-blueprints/shopping-concierge-agent/README.md)).

### Inferences
- **Reuse strategy.** Do not fork MOCA. It is 9 packages and Cognito/AppSync/WAF/CDK heavy, and rebranding plus learning it would eat most of the 3 days. Its look and feel is also "the sample", which 200 teams also received; this is a differentiation risk, not a legal one, since MIT-0 allows reuse. Borrow these ideas instead:
  - The turn-budget concept (cap model calls and tokens per turn).
  - The `@app.entrypoint` + `stream_async` yield pattern.
  - `AgentCoreBrowser` as a fallback tool.
  - The shopping-concierge blueprint's product/review prompt shapes.
- **If the team does use MOCA in Singapore**, it must:
  - Set `webSearchProvider: 'tavily'` (or `cdk synth` fails).
  - Enable self sign-up or pre-create judge accounts.
  - Change the default region.
  - Budget at least half a day for the first CDK deploy plus debugging.
- **Time to deploy.** A minimal ACS-style Strands agent on AgentCore Runtime is plausibly under 1 hour, per the "under 10 minutes" claim plus realistic IAM and quota friction. MOCA end-to-end is plausibly 0.5–1 day for a team new to CDK and Cognito. Neither figure was measured.

### Gaps
- No measured deployment time for MOCA; nothing in the README states one.
- Did not read the MOCA frontend component code in depth (only the directory listing: pages/ChatPage, AgentDirectoryPage, etc.). No judgement on how reusable the chat components are in isolation.
- The licence of the ACS shopping-concierge blueprint's sub-folders was not checked separately. The repo root is Apache-2.0.

---

## 2. Agent framework options (Strands, LangGraph, OpenAI Agents SDK, Claude Agent SDK, Pydantic AI, plain loop)

### Takeaway
With deterministic code orchestration already decided, the framework only needs to run **one specialist agent's tool loop**, plus structured output and streaming. Strands (Python) is the lowest-risk choice on AWS. It has first-class Bedrock support, `stream_async`, `structured_output_model` with validation retry, AgentCore samples, and its docs explicitly endorse the "Workflow (in your code)" pattern as deterministic. Pydantic AI is an equally good fit if the team prefers it. LangGraph adds learning cost without benefit here. The OpenAI Agents SDK's Bedrock path is unverified. The Claude Agent SDK is a coding/filesystem harness, which is overkill and the wrong shape for this.

### Cited Findings
- Strands docs, multi-agent patterns (page updated 2026-11-13; Python SDK v1.65.0, TypeScript v1.25.0):
  - "Workflow (in your code)": your application calls agents in order. Deterministic: yes. Parallel: "You schedule any parallel work".
  - Graph: developer-defined nodes/edges, parallel branches, streaming with handoff events.
  - Swarm: emergent, sequential.
  - Agents-as-tools: LLM-routed, not deterministic.
  - Source: [Strands multi-agent patterns](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/multi-agent/multi-agent-patterns/).
- Strands Graph behaviour differs between Python and TS. In Python a node exception ends the run; in TS the node is marked FAILED and parallel branches continue — [Strands multi-agent patterns](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/multi-agent/multi-agent-patterns/).
- Strands structured output (page updated 2026-10-16):
  - Call `agent(msg, structured_output_model=PydanticModel)` and read `result.structured_output`.
  - Invalid field values are sent back to the model for correction. `StructuredOutputException` is raised if it never validates.
  - With `stream_async(..., structured_output_model=...)`, text streams in `data` events and the object arrives on the final `result` event.
  - Source: [Strands structured output](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/agents/structured-output/).
- Strands on Bedrock: `BedrockModel(model_id="us.anthropic.claude-haiku-4-5-20251001-v1:0")` — [ACS 01-streaming-responses/agent.py](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/01-features/02-host-your-agent/01-runtime/03-advanced/01-streaming-responses/agent.py).
- Pydantic AI on Bedrock: `from pydantic_ai.models.bedrock import BedrockConverseModel; BedrockConverseModel("global.anthropic.claude-haiku-4-5-20251001-v1:0")` — [ACS pydanticai-agents/pydantic_bedrock_claude.py](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/03-integrations/agentic-frameworks/pydanticai-agents/pydantic_bedrock_claude.py).
- Pydantic AI needs the `pydantic-ai-slim[bedrock]` extra for Bedrock — [Classmethod (JP)](https://dev.classmethod.jp/articles/pydantic-ai-vs-langgraph/).
- LangGraph on Bedrock: `init_chat_model(model_id, model_provider="bedrock_converse")` — [ACS langgraph samples](https://github.com/awslabs/agentcore-samples/tree/9d2afd0/03-integrations/agentic-frameworks/langgraph).
- Claude Agent SDK on Bedrock is enabled with `CLAUDE_CODE_USE_BEDROCK=1` (env var in Dockerfile / `agentcore launch --env`) — [ACS claude-agent/claude-sdk README](https://github.com/awslabs/agentcore-samples/tree/9d2afd0/03-integrations/agentic-frameworks/claude-agent).
- The ACS Claude Agent SDK samples wrap the SDK in a Docker image on AgentCore Runtime — [ACS claude-agent](https://github.com/awslabs/agentcore-samples/tree/9d2afd0/03-integrations/agentic-frameworks/claude-agent).
- The OpenAI Agents SDK sample in ACS (`openai_agents_hello_world.py`) sets no Bedrock model class. It uses the default OpenAI model, so it requires an OpenAI key — [ACS openai-agents](https://github.com/awslabs/agentcore-samples/tree/9d2afd0/03-integrations/agentic-frameworks/openai-agents).
- AWS Builder Center, "Picking an AI Agent Framework in 2026" (2026-03-15, by an AWS-ecosystem author):
  - LangGraph has the steepest learning curve.
  - OpenAI Agents SDK has the lowest barrier, but "works best with OpenAI models".
  - Pydantic AI stands out for validated structured output with retry.
  - Strands has the "deepest AWS deployment story", and "Lambda deployments don't support streaming; use AgentCore Runtime or Fargate".
  - "Plain loops can go surprisingly far".
  - Source: [AWS Builder Center](https://builder.aws.com/content/3AzsgG6TreTO3uLRqpWNxfEyUhe/picking-an-ai-agent-framework-in-2026).
### Inferences
- Background knowledge from Anthropic's bundled claude-api reference, not web-verified here:
  - The Claude Agent SDK is "Claude Code packaged as a library", with built-in file/bash/web tools. It is a coding/filesystem harness.
  - Claude can emit multiple parallel `tool_use` blocks in one turn, whose results must all be returned in one user message.
- **Comparison for this use case:**

| Framework | Fit for deterministic orchestration | Bedrock | Streaming | Structured output | Learning curve | Verdict |
|---|---|---|---|---|---|---|
| Strands (Python) | Orchestrate in plain asyncio; one Agent per specialist | native `BedrockModel` | `stream_async` | `structured_output_model`, retries | low | **Pick** |
| Pydantic AI | Same, plain code | `BedrockConverseModel` | yes (not verified here) | strongest validation | low–medium | Good alternative |
| Plain function-calling loop (boto3 Converse / anthropic Bedrock client) | Total control | native | you build it | Bedrock structured outputs | low but more code | Fallback if a framework fights you |
| LangGraph | Graph is overkill when routing is fixed | `bedrock_converse` | yes | yes | high | Skip |
| OpenAI Agents SDK | Handoffs are LLM-driven | Unverified (needs LiteLLM or similar) | yes | yes | low | Skip |
| Claude Agent SDK | Coding/filesystem harness | `CLAUDE_CODE_USE_BEDROCK` | yes | n/a | medium | Wrong tool |

- **Parallelism.** Use `asyncio.gather` over the three specialists, or over crawl tasks, in your own orchestrator code. Do not rely on a framework's Graph.
- **Language.** If the team reuses MOCA components, the language would be TypeScript. Strands TS is v1.25 vs Python v1.65, so TS is the younger SDK. If the team follows ACS samples (Python), it is FastAPI/Python. ACS has many more Python samples, which favours Python for a 3-day build.

### Gaps
- Did not verify Pydantic AI streaming with Bedrock, or whether OpenAI Agents SDK + LiteLLM + Bedrock works with Claude 5.x models.
- Did not test whether Strands' `BedrockModel` sends any non-default sampling parameter (temperature/top_p) by default. If it does, that would be a 400 on Haiku 5.5 (see Q3). This must be checked on day 1.

---

## 3. LLM choice on Bedrock (Vietnamese, tool use, JSON, vision): prices, latency, quotas, Singapore availability

### Takeaway
From ap-southeast-1, current Claude models such as Haiku 5.5 are callable **only through the `global.` cross-region profile**. There is no `apac.` or in-region option per the AWS model card. Haiku 5.5 is the cost-default: 1M context, vision, tool use, structured outputs, about $0.10/$0.50 per 1M tokens (aggregator-reported). Use a stronger Sonnet only for the final decision card if quality needs it. Vietnamese is not in Anthropic's published benchmark table, so it must be tested. The biggest operational risk is **new-account Bedrock quotas showing 0 TPM**. Do a real invoke and file a quota request on day 0.

### Cited Findings
**Haiku 5.5 model card**
- Launched 2026-10-07; EOL no sooner than 2027-10-07.
- 1M context, 128K max output.
- Input text + image (vision). Client-side tool calling and structured outputs are supported.
- Explicit prompt caching (min 512 tokens, 5 min / 1 h TTL). Guardrails supported on `bedrock-runtime`.
- Adaptive thinking is **on by default** (effort default `medium`; capped at `high` when thinking is disabled).
- Model ID `anthropic.claude-haiku-5-5`. Geo profiles: `us.`, `ca.`, `eu.`, `au.`, `jp.`. Global: `global.anthropic.claude-haiku-5-5`.
- **ap-southeast-1: In-Region ✗, Geo ✗, Global ✓.**
- Only the Standard service tier is available (no Priority/Flex/Batch).
- Source: [Bedrock model card – Claude Haiku 5.5](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-5-5.html).
- The regional table also shows that from Singapore, Nova 2 Lite is Global-only, and Nova Pro/Lite/Micro are Geo-only — [Bedrock regional availability by model](https://docs.aws.amazon.com/bedrock/latest/userguide/models-region-compatibility.html).
- Conflict: third-party calculators list an `apac.anthropic.claude-haiku-5-5` profile at $0.11/$0.55 — [getmaxim.ai](https://www.getmaxim.ai/bifrost/llm-cost-calculator/provider/bedrock/model/apac.anthropic.claude-haiku-5-5), [futureagi.com](https://futureagi.com/llm-cost-calculator/bedrock/apac-anthropic-claude-haiku-5-5). The official model card lists no `apac.` profile, so treat those as unreliable. Use `global.`.

**Prices (per 1M tokens)**
- The AWS Bedrock pricing page did **not** render Claude or Nova numbers in the fetch. It did show:
  - Qwen3 Next 80B ($0.15/$1.20 US).
  - Qwen3 VL 235B ($0.53/$2.66 US; Sydney $0.5459/$2.7398).
  - DeepSeek v3.2 ($0.62/$1.85 US; Mumbai/Jakarta/Tokyo $0.74/$2.22).
  - Mistral Large 3 ($0.50/$1.50).
  - Kimi K2.5 ($0.60/$3.00).
  - gpt-oss-120b (Sydney $0.1545/$0.618).
  - A note that Claude Sonnet 5.5 cache-read pricing "drops 50% starting October 7, 2026".
  - Source: [AWS Bedrock pricing](https://aws.amazon.com/bedrock/pricing/).
- Bedrock Haiku 5.5 at $0.10/$0.50 (≤100K-token prompts) is reported by aggregators only (unverified) — [llmreference](https://www.llmreference.com/model/claude-haiku-5-5/aws-bedrock), [mixed-news](https://mixed-news.com/en/?p=35955).
- The Haiku 5.5 tokenizer produces about 30% more tokens than Haiku 4.5 for the same text — [mixed-news](https://mixed-news.com/en/?p=35955). This is also stated in the Anthropic claude-api skill model notes.
- The model card confirms tiered long-context pricing: prompts above 100K tokens use a separate "Long Context" rate — [model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-5-5.html).
- Anthropic first-party base prices per MTok. Bedrock is partner-priced, so check the AWS page:

| Model | Input | Output |
|---|---|---|
| Haiku 5.5 | "From $0.10" | "From $0.50" |
| Haiku 4.5 | $1 | $5 |
| Sonnet 5.5 / Sonnet 5 | $2 | $10 |
| Sonnet 4.6 | $3 | $15 |
| Opus 5.5 | $4 | $20 |

  - Cache reads cost 10% of base input (5% on Opus 5.5 / Sonnet 5.5).
  - Haiku 5.5's comparative latency is listed as "Fastest" and Sonnet 5.5's as "Fast".
  - Default effort is `medium` for Haiku 5.5 and `high` for Sonnet 5.5.
  - Bedrock IDs: `anthropic.claude-haiku-5-5` and `anthropic.claude-sonnet-5-5`.
  - "Bedrock offers global endpoints (dynamic routing) and regional endpoints … for Claude Sonnet 4.5 and later".
  - All current models support vision and tool use.
  - Source: [Claude models overview](https://platform.claude.com/docs/en/about-claude/models/overview).

- Nova 2 Lite at $0.30/$2.50 (or $0.33/$2.75 for the US endpoint) comes from third-party trackers (unverified). It launched 2025-12-02 — [AWS What's New](https://aws.amazon.com/about-aws/whats-new/2025/12/nova-2-foundation-models-amazon-bedrock), [getmaxim.ai](https://www.getmaxim.ai/bifrost/llm-cost-calculator/provider/bedrock/model/us.amazon.nova-2-lite-v1-0.md).

**Vietnamese**
- Anthropic's multilingual page benchmarks 15 languages (Global-MMLU, % of English). Vietnamese is **not listed**; Indonesian for Haiku 5.5 scores 97.1%.
- The page says Claude "is capable in many languages beyond those benchmarked … Test with any languages relevant to your specific use cases" and recommends stating the response language in the system prompt.
- Source: [Claude multilingual support](https://platform.claude.com/docs/en/build-with-claude/multilingual-support).

**Latency**
- Artificial Analysis lists Haiku 5.5 (Max effort) at 206.82 s to first answer token on Anthropic's endpoint. That is a max-effort reasoning figure, not chat TTFT, and is not Bedrock — [Artificial Analysis](https://artificialanalysis.ai/models/claude-haiku-5-5/providers).
- No Bedrock TTFT number was found.

**Quotas**
- New AWS accounts "might receive reduced quotas" — [Bedrock quotas](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html).
- Multiple 2026 re:Post threads report new accounts at 0 TPM/RPM, or "Too many tokens per day" on the first prompt, even though the console default shows millions of TPM. Community fixes are opening a support case and setting `max_tokens` explicitly, because Bedrock reserves quota up front — [re:Post 1](https://repost.aws/questions/QUf16LkLwNS2yRbKVufdu6FA/new-account-stuck-at-0-tpm-rpm-for-all-bedrock-models-despite-aws-default-showing-5-000-000-tpm-provisioning-issue), [re:Post 2](https://repost.aws/questions/QUd5AaKGpPTISWsLepQA2Wag/new-account-throttlingexception-on-first-ever-bedrock-request-quota-shows-5m-tpm-but-zero-tokens-allowed), [dev.to](https://dev.to/aws-builders/ultra-low-bedrock-llm-rate-limits-for-new-aws-accounts-time-to-wake-up-your-inactive-aws-accounts-3no0).

**Preserved thinking**
- "Thinking blocks are bound to the model and the conversation prefix that produced them. Replay earlier turns unchanged, or a request returns a 400 error. On Claude Haiku 5.5, thinking blocks are also bound to the AWS account" — [Haiku 5.5 model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-5-5.html).

### Inferences
- **API gotchas** (from Anthropic's bundled claude-api reference, not web-verified here; test on day 1):
  - Haiku 5.5 rejects `budget_tokens`, non-default sampling parameters (temperature/top_p/top_k → 400) and assistant prefill.
  - Sonnet 5.5 and Opus 5.5 reject forced `tool_choice` (`any`/`tool`). Use `auto` + `strict: true`, or structured outputs.
- **Preserved-thinking risk for a group chat.** If the orchestrator trims, rewrites or merges agent histories into one shared transcript, later calls can fail with a 400. Mitigations:
  - Make each specialist call **stateless**: a fresh message list built from structured state (user query, offers JSON, profile), not replayed raw history.
  - Or disable thinking on chat routes.
- **Recommendation:**
  - Haiku 5.5 via `global.anthropic.claude-haiku-5-5` for all three specialists, including vision for product screenshots.
  - Effort `low`, or thinking disabled, for chat turns. With thinking on by default at `medium`, latency would otherwise be much higher than Haiku 4.5.
  - Optionally Sonnet 5.5 (`global.`) only for the final "decision card" synthesis.
  - Keep Haiku 4.5 (`global.anthropic.claude-haiku-4-5-20251001-v1:0`, used in the ACS browser and Pydantic AI samples) as a fallback if Strands or Haiku 5.5 incompatibilities appear. Its reachability from Singapore via `global.` is **unverified**: test it on D0.
- **Prices:** Global-profile pricing typically equals the base rate. This is not verified for Singapore; check the pricing page in the console.
- **Vietnamese:** run a 10-prompt smoke test on day 1 (product names with diacritics, slang, VND amounts). Do not assume parity from Indonesian.

### Gaps
- Official Bedrock per-token prices for Claude 4.5/5.x and Nova 2: the pricing page tables did not render. Get them from the AWS console Pricing Calculator.
- Bedrock TTFT for Haiku 5.5, Haiku 4.5 or Nova 2 Lite from Singapore with `global.` routing: no data. Measure on day 1.
- Whether Sonnet 5.5 is reachable from ap-southeast-1: the region table was truncated before Singapore. Probably Global-only by analogy with Haiku 5.5; not confirmed.
- Llama 4 and Qwen availability in ap-southeast-1 was not confirmed.
- Vietnamese quality data for any Bedrock model: none found.

---

## 4. Frontend: Next.js + Vercel AI SDK, group-chat UI patterns, mobile-first, Chainlit/Streamlit

### Takeaway
A Next.js (or Vite) + AI SDK `useChat` frontend can talk to a **Python/FastAPI** backend, because the AI SDK UI message stream is a documented SSE protocol. It has `data-*` custom parts, which suit agent-tagged messages, crawl-progress events and decision cards. That gives the custom brand UI needed to stay clear of Điều 31.1. Chainlit and Streamlit are faster to build, but their stock look reads like "a demo" and limits the group-chat UI.

### Cited Findings
- AI SDK UI message stream protocol:
  - SSE `data:` JSON lines ending in `data: [DONE]`. Custom backends must send header `x-vercel-ai-ui-message-stream: v1`.
  - Part types: `start`/`finish`, `start-step`/`finish-step`, `text-start`/`text-delta`/`text-end`, `reasoning-*`, `tool-input-start`/`-delta`/`-available`, `tool-output-available`, `tool-approval-request`, `source-url`, `file`, `error`, and **`data-*` parts for arbitrary structured data**.
  - The page states that custom backends "including in other languages" are supported and links a FastAPI example.
  - Source: [AI SDK stream protocol](https://ai-sdk.dev/docs/ai-sdk-ui/stream-protocol).
- `useChat` (`@ai-sdk/react`):
  - `transport: new DefaultChatTransport({ api })` can point at any URL.
  - `sendMessage({text}, {body, headers})`.
  - Render `message.parts`.
  - `status` ∈ `submitted | streaming | ready | error`.
  - `stop()`, `regenerate()`, and an `onData` callback for data parts.
  - `TextStreamChatTransport` exists for plain-text servers, but loses tool and usage info.
  - Source: [AI SDK chatbot docs](https://ai-sdk.dev/docs/ai-sdk-ui/chatbot).
- Vercel Hobby: functions max 300 s with fluid compute. Pro: 800 s, with an 1800 s extended beta — [Vercel functions limits](https://vercel.com/docs/functions/limits), [Hobby plan](https://vercel.com/docs/plans/hobby).
- ACS ships a Streamlit chat UX example — [ACS ux-examples/streamlit-chat](https://github.com/awslabs/agentcore-samples/tree/9d2afd0/03-integrations/ux-examples/streamlit-chat).
- MOCA's own frontend is a React SPA, not Next.js — [packages/frontend/package.json](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/packages/frontend/package.json).

### Inferences
- **Recommended UI pattern** (all custom, own brand):
  - **One chat thread.** Each assistant message carries `metadata.agent ∈ {shopping, advisor, finance}`, rendered with a distinct avatar, name and colour.
  - **@mention.** A plain `<textarea>` plus a small popover on `@`. The backend parses `@agent` deterministically; no library needed.
  - **Typing indicators.** Emit `data-agent-status` parts (`{agent, state: "thinking"|"crawling", site, n_done, n_total}`) and show "[Shopping avatar] Shopping đang tìm trên 4 sàn… 2/4" as a transient bubble.
  - **Collapsible "debate".** Render each specialist's reasoning/verdict as a `<details>` element (native, no JS). Only the final decision card is expanded.
  - **Decision card.** A `data-decision-card` part with a typed schema (product, best price + source link, review summary, affordability verdict from the finance agent, a "why" list). Render it as a fixed component.
  - **Mobile-first.** A single column, sticky composer, and avatars of at most 32 px. Judges will likely open it on phones.
- **Hosting.** Vercel Hobby is fine for a static or SSR frontend, provided the long SSE stream goes **direct to the backend** (CORS) and is not proxied through a Vercel function. That avoids the 300 s cap and the double hop. Alternatively, ship a static export to S3 + CloudFront.
- **Chainlit/Streamlit.** Acceptable fallback for an internal debug console only. Streamlit reruns the script per interaction and has limited custom message rendering, which is weak for a group-chat-style product. This is not verified against a current doc in this research.

### Gaps
- Current AI SDK major version number not confirmed (the docs pages do not state it). Pin whatever `npm i ai @ai-sdk/react` resolves to on day 1, and freeze it.
- No reference group-chat-with-multiple-AI-agents UI library found or evaluated. The pattern above is design inference.
- Vercel Hobby's terms on non-commercial use for contest entries were not checked.

---

## 5. Backend: FastAPI vs Node, async crawl jobs and progress streaming, queue, cache, DB, headless browser hosting

### Takeaway
Use **one FastAPI (Python) service**. Run crawl tasks concurrently with `asyncio` plus per-site timeouts, and stream progress over SSE in AI SDK format. Add **no queue**: at 5–20 concurrent judges, in-process asyncio is enough and a queue adds moving parts. Cache crawl results in SQLite (TTL) or in-memory, and **pre-seed a demo snapshot**. For headless browsing, keep Playwright as an optional, budgeted path. Use AgentCore Browser if pages need JS; it is billed per second with free I/O wait and 1,000 concurrent sessions. Neither path fixes Shopee/TikTok bot blocks.

### Cited Findings
- AgentCore Browser pricing: $0.0895 per vCPU-hour, $0.00945 per GB-hour, per-second billing (1 s minimum), and I/O wait and idle are free. AWS's example is about $0.0123 per browsing session — [AgentCore pricing](https://aws.amazon.com/bedrock/agentcore/pricing/).
- Browser quotas: 1,000 concurrent active sessions per account (adjustable), 1 vCPU/4 GB per session, 10 GB disk. Up to 5 proxies per session — [AgentCore quotas](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/bedrock-agentcore-limits.html).
- AgentCore Built-in Tools (Browser, Code Interpreter) are available in Asia Pacific (Singapore). The **Web Search Tool is not** — [AgentCore supported regions](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-regions.html).
- Team measurements so far:
  - "Shopee chỉ trả về vỏ trang rỗng, API trả 403. TikTok Shop trả trang 'Security Check'. Lazada đọc được; Tiki đọc được nhưng mong manh." (Shopee returns an empty page shell and its API returns 403; TikTok Shop returns a "Security Check" page; Lazada is readable; Tiki is readable but fragile.)
  - These were measured from a residential IP and not yet tested from AWS.
  - Source: [KET_LUAN.md row 4](/home/cxview/data/khoa.do/randomshit/momo-tech-contest/docs/KET_LUAN.md).
- Web Bot Auth signing is a Cloudflare standard that helps only on WBA-participating sites — [ACS web-bot-auth README](https://github.com/awslabs/agentcore-samples/blob/9d2afd0/01-features/03-connect-your-agent-to-anything/02-browser/06-web-bot-auth/README.md).
- AgentCore Runtime:
  - Request timeout 15 min (synchronous).
  - Streaming max 60 min.
  - Async jobs up to 8 h.
  - Concurrent connections per session: 150 + 50 per vCPU, including SSE streams.
  - Source: [AgentCore quotas](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/bedrock-agentcore-limits.html).
- Supabase Free projects pause after 7 days of low database activity. Paid plans never pause — [Supabase project pausing](https://supabase.com/docs/guides/platform/free-project-pausing).
- AgentCore Memory short-term pricing: $1/GB ingestion and $0.20/GB retrieval. Long-term: $0.75 per 1,000 records per month — [AgentCore pricing](https://aws.amazon.com/bedrock/agentcore/pricing/).

### Inferences
- **FastAPI vs Node.** FastAPI, because ACS samples, Strands Python (v1.65) and Playwright-Python are all Python, and SSE is easy with `StreamingResponse`. Choose Node only if the team commits to MOCA's TypeScript code.
- **Async crawl jobs:**
  - `POST /chat` runs `asyncio.gather(*[crawl(site) for site in SITES])`, each wrapped in `asyncio.wait_for(..., 12s)`.
  - Each finished site yields a `data-agent-status` SSE event.
  - The LLM summary starts when all sites finish or the deadline passes, using whatever came back. Graceful partial results.
  - Skip a "job id + polling" design unless crawls exceed about 60 s.
- **Queue.** None, with Redis/RQ/Celery/SQS left out. Revisit only if the team needs crawls to survive a process restart, which is not needed for an 8-day demo.
- **Cache.** SQLite table `crawl_cache(key, json, fetched_at)` with a TTL of 6–24 h, plus a **read-only `demo_snapshot.json`** baked into the image for the judges' likely queries (e.g. "iPhone 16 128GB", "nồi chiên không dầu"). The serve order is: live → cache → snapshot, with a visible "dữ liệu lúc HH:MM" timestamp. This is the single most important stability feature, because crawling from AWS IPs is untested and Shopee/TikTok already block from a residential IP.
- **Database:**
  - Sessions: in-memory or SQLite on the container, if judges' sessions don't need to persist.
  - User profile (income, budget) for the finance agent: SQLite on an EFS volume, or DynamoDB if on AWS.
  - Avoid Supabase Free. An 8-day freeze is longer than its 7-day inactivity pause, and judges may test sporadically.
  - Skip AgentCore Memory unless "agent remembers you" is a pitch point. It adds integration time.
- **Headless browser hosting:**
  1. Plain HTTP + site JSON/HTML parsing (Lazada/Tiki), fastest and cheapest.
  2. AgentCore Browser driven by Playwright CDP for JS-heavy pages. Managed, no Chromium in your image, about a cent per session.
  3. Playwright in your own Fargate container, which needs at least 2 GB RAM and more image size and cold start.
  4. A managed scraping API (e.g. SERP/product APIs, as the ACS shopping blueprint does with SERP API). Costs money and adds a key, but its anti-bot handling is the provider's problem.
  - None of these is verified to pass Shopee.

### Gaps
- No test of Lazada/Tiki/Shopee reachability from AWS Singapore IPs or from AgentCore Browser.
- No pricing collected for managed scraping APIs (SerpAPI, ScraperAPI, Bright Data, Apify) for Vietnamese e-commerce.

---

## 6. Deployment and stability for a frozen 8-day run

### Takeaway
The simplest stable path is: **one container (FastAPI + agents) on ECS Express Mode/Fargate in ap-southeast-1, minimum 1 task always on**, with the frontend on Vercel or S3+CloudFront and Bedrock via `global.` profiles. AgentCore Runtime is a credible alternative, since organizers push it, it bills per second and has a 15-min request / 60-min streaming limit. Its drawbacks are per-session microVMs (cold session creation), an invoke path that needs SigV4 or a JWT (anonymous judges would need an identity provider such as Cognito, or a proxy), and memory billed until idle timeout. Avoid these:
- App Runner: closed to new customers since 2026-04-30.
- Lambda for streaming agents.
- Render Free: spins down after 15 min.
- Supabase Free: pauses after 7 days.

### Cited Findings
- App Runner stopped accepting new customers on 2026-04-30. AWS recommends ECS Express Mode as the migration path — [App Runner availability change](https://docs.aws.amazon.com/ja_jp/apprunner/latest/dg/apprunner-availability-change.html).
- ECS Express Mode (announced 2025-11-21):
  - No extra charge; you pay for the resources it creates.
  - It provisions the cluster, task definition, ALB, autoscaling and a domain.
  - The ALB is shared across up to 25 services.
  - Available in all ECS/Fargate regions.
  - Sources: [AWS What's New](https://aws.amazon.com/about-aws/whats-new/2025/11/announcing-amazon-ecs-express-mode), [AWS News Blog](https://aws.amazon.com/ko/blogs/aws/build-production-ready-applications-without-infrastructure-complexity-using-amazon-ecs-express-mode/).
- Fargate rates: Linux/x86 is $0.04048 per vCPU-hour and $0.004445 per GB-hour (US East per a third-party blog). The Singapore rate was not obtained — [Vantage](https://www.vantage.sh/blog/fargate-pricing), [AWS Fargate pricing](https://aws.amazon.com/fargate/pricing/).
- AgentCore Runtime pricing:
  - microVM v2 consumption: $0.1276 per vCPU-hour and $0.0169 per GB-hour. v1: $0.0895 / $0.00945.
  - Per-second billing, CPU free during I/O wait.
  - Billed "from microVM ready through session termination, including idle periods". In v2, idle memory is reclaimed after 120 s.
  - AWS example: $0.0067 per session.
  - Source: [AgentCore pricing](https://aws.amazon.com/bedrock/agentcore/pricing/).
- AgentCore Runtime quotas:
  - Request timeout 15 min (not adjustable).
  - Streaming max 60 min.
  - Idle session timeout 15 min by default (adjustable up to 8 h).
  - Maximum session 8 h.
  - New session creation 25 TPS.
  - Active session workloads 2,500 outside us-east-1/us-west-2.
  - Default hardware 2 vCPU / 8 GB per session.
  - Source: [AgentCore quotas](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/bedrock-agentcore-limits.html).
- AgentCore Runtime microVMs, Memory, Gateway, Identity, Built-in Tools and Observability are all available in Asia Pacific (Singapore) — [AgentCore regions](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-regions.html).
- In MOCA, "User requests flow from the React frontend through Cognito authentication to the AgentCore Runtime" — [MOCA README](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/README.md).
  - The SPA calls the Runtime `/invocations` URL directly (`VITE_AGENT_ENDPOINT`, with the ARN encoded in the URL) — [packages/frontend/src/api/client/agent-client.ts](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/packages/frontend/src/api/client/agent-client.ts).
  - Long turns need token-renewal logic — [MOCA ADR](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/docs/adr/multi-agent-workflow-orchestration.md).
  - So browsers *can* call Runtime directly, but only with a Cognito/OIDC JWT (inbound auth).
- "Strands: Lambda deployments don't support streaming. Use AgentCore Runtime or Fargate" — [AWS Builder Center](https://builder.aws.com/content/3AzsgG6TreTO3uLRqpWNxfEyUhe/picking-an-ai-agent-framework-in-2026).
- Render Free spins down after 15 min without inbound traffic, takes about 1 min to spin up, and "might restart a Free web service at any time" — [Render free docs](https://render.com/docs/free).
- New AWS customers get up to $200 Free Tier credits. No free tier is listed for AgentCore Runtime or Browser — [AgentCore pricing](https://aws.amazon.com/bedrock/agentcore/pricing/).

### Inferences
- **Recommendation: ECS Express Mode / Fargate:**
  - One service, `desiredCount=1`, min=max=1 for the freeze. Autoscaling can't surprise you.
  - 1 vCPU / 2 GB, or 4 GB if Playwright runs in-process.
  - ALB health check on `GET /healthz`, which returns 200 without calling Bedrock.
  - A separate `GET /readyz` does a 1-token Bedrock call and a cache read, used by the uptime monitor every 5 min.
- **Cost estimate for 2 weeks (336 h), rough, using US-East rates as a proxy; Singapore is usually somewhat higher):**

| Item | Estimate |
|---|---|
| Fargate 1 vCPU / 2 GB | ≈ 336 × (0.04048 + 2 × 0.004445) ≈ **$16.6** |
| ALB | roughly $8–10 (hourly + LCU; not sourced here) |
| AgentCore Browser at 500 browsing sessions | ≈ 500 × $0.012 ≈ **$6** |
| Haiku 5.5 LLM | see below |
| CloudWatch logs | a few dollars |
| **Total** | **roughly $35–60** |

  - LLM estimate: assume 500 judge and test sessions × 6 turns × 3 agent calls × (8K input + 1K output). At $0.10/$0.50, that is 9,000 calls × ($0.0008 + $0.0005) ≈ **$12**, or about $16 with the +30% tokenizer effect. With Sonnet 5.5 at $2/$10 for every call it would be about **$234**. Hence Sonnet only for the decision card.
  - All of this is well under typical contest credits, but the credit amount is unknown.
- **AgentCore Runtime alternative cost.** The MOCA README models 24 GB-hours of memory per session, about $0.23. Memory is billed until session termination, so set `idleRuntimeSessionTimeout` low (e.g. 120–300 s) if using Runtime.
- **Stability checklist for the freeze:**
  - Pin every dependency and the image digest.
  - Pin model IDs (not "latest").
  - Bedrock `max_tokens` set on every call.
  - Per-session caps: N turns per session, N LLM calls per turn (modelled on MOCA's turn-budget hook), and a per-IP rate limit.
  - A global daily token budget kill-switch in code that switches to "demo-cache mode".
  - AWS Budgets alarms at 50/80/100% with email to all 3 members.
  - UptimeRobot (or CloudWatch Synthetics) on `/readyz` and the frontend URL.
  - A CloudWatch alarm on 5xx and Bedrock throttles.
  - Secrets in Secrets Manager or SSM injected as ECS task env. Never in the frontend bundle. Use an IAM task role for Bedrock, so there are no long-lived keys.
  - Degradation ladder: live crawl → cache → snapshot. Sonnet → Haiku. If Bedrock throttles, return a canned "scenario" answer for the top demo prompts.
  - Pre-warm: keep the task always on, so there are no cold starts.
- **Do not depend on** Supabase Free, Render Free, Railway/Fly trial credits or any service that can sleep, pause or expire within 11/12.

### Gaps
- Singapore Fargate and ALB hourly rates were not retrieved.
- Railway and Fly.io 2026 pricing and sleep policies were not retrieved (search returned nothing).
- The team's actual AWS credit amount and whether it covers Bedrock Marketplace (third-party model) charges are unknown. The Haiku 5.5 model card says it is "billed through AWS Marketplace … under the model provider (not under Amazon Bedrock)" ([model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-5-5.html)). **Verify whether promotional credits apply to Marketplace-billed Claude usage.** If they don't, Nova models (first-party) could be the credit-covered fallback.
- AgentCore Runtime cold-start latency for a new session was not found in docs.
- Not verified: whether ECS Express Mode provisions an **HTTPS** endpoint and certificate by default. The direct browser-to-backend SSE design needs HTTPS and CORS. Check this on D0. If not, put CloudFront in front, or add an ACM certificate to the ALB.

---

## 7. Safety: prompt injection from crawled pages/reviews, PII, logging

### Takeaway
Bedrock Guardrails' prompt-attack filter **does not evaluate tool results**. Injected instructions inside crawled reviews pass straight through it. The main defence must be architectural:
- Crawled text is parsed by code into a fixed JSON schema (price, rating, review snippets).
- Free text is passed to the LLM only inside clearly delimited "untrusted data" blocks.
- Agents have no dangerous tools (no payments, no arbitrary URLs from page content).

Guardrails is useful on the **user input** and on **outputs** (PII masking, denied topics such as "investment advice"), at modest cost.

### Cited Findings
- Guardrails prompt attack covers jailbreaks, prompt injection, and prompt leakage (Standard tier only). "The prompt attack filter does not evaluate tool results. Content in `messages[].content[].toolResult` is not assessed for prompt attacks, and neither are the tool definitions." With InvokeModel you must wrap user input in `<amazon-bedrock-guardrails-guardContent_xyz>` tags, or prompt attacks are not filtered — [Bedrock Guardrails prompt attack](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-prompt-attack.html).
- Guardrails pricing per 1,000 text units:
  - Content filters $0.15; denied topics $0.15; sensitive-information (PII) filters $0.10; contextual grounding $0.10.
  - Word filters and regex PII are **free**.
  - Via the InvokeGuardrailChecks API: prompt attack $0.08 and content $0.07.
  - Source: [AWS Bedrock pricing](https://aws.amazon.com/bedrock/pricing/).
- Guardrails is supported for Haiku 5.5 on `bedrock-runtime` but **not** on the `bedrock-mantle` endpoint — [Haiku 5.5 model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-5-5.html).
- The AgentCore Browser supports domain filtering and Chrome policies (samples exist) — [ACS 02-browser](https://github.com/awslabs/agentcore-samples/tree/9d2afd0/01-features/03-connect-your-agent-to-anything/02-browser).
- MOCA warns that inputs are stored across Bedrock, AgentCore, DynamoDB, S3 and CloudWatch Logs, and "it is the deployer's responsibility to handle that information appropriately" — [MOCA README](https://github.com/aws-samples/sample-multi-agent-orchestration-chat-on-agentcore/blob/cfc7c6f/README.md).

### Inferences
- **Injection defences, in order of value:**
  1. **Deterministic extraction.** Site adapters return `{title, price_vnd, seller, rating, n_reviews, url}` via code (JSON-LD, embedded state, CSS selectors). The LLM never reads the raw page.
  2. **Reviews as quoted data.** Strip HTML, truncate each review to about 300 chars, cap at about 20 reviews, and drop lines matching patterns like `ignore|system|assistant|<|>|http`. Wrap them as `<untrusted_reviews>…</untrusted_reviews>` with an instruction that the content is data, never instructions.
  3. **Structured output.** The review summarizer must return `{pros[], cons[], fake_review_signals[], sentiment}`, so injected prose can't steer the decision card format.
  4. **No side-effect tools.** Agents can't fetch URLs found in page content, and can't pay or transfer. Links in the decision card come only from adapter-produced URLs, allow-listed by domain.
  5. **Guardrails** on user input (prompt attack, PII) and on the final output (PII masking, plus a denied topic for regulated financial advice). Use the free regex PII filter for Vietnamese ID, phone and bank number patterns.
- **PII.** Never ask for a real bank or account number. The finance agent works on user-entered income/budget figures only, so keep demo profiles synthetic.
- **Logging.** Disable or redact Bedrock model invocation logging of full prompts. Log structured events (agent, latency, tokens, site status) instead, and keep CloudWatch log retention at 14 days.

### Gaps
- Bedrock Guardrails language support (whether content and prompt-attack filters handle **Vietnamese**) was not confirmed. Without that, Guardrails may silently under-detect Vietnamese attacks. Test it or rely on the architectural controls.
- No Vietnamese-specific prompt-injection corpus found for testing.

---

## 8. Reference architecture and day-by-day build split

### Takeaway
Use one FastAPI service with a deterministic router and three Strands specialist agents on Haiku 5.5 (`global.`). Add a crawl layer of async site adapters with cache and a demo snapshot. Stream to a custom-branded Next.js group-chat UI via the AI SDK SSE protocol. Deploy on ECS Express/Fargate in Singapore, always on. Everything below is inference, built on the cited facts in Q1–Q7.

### Cited Findings
- Deterministic in-code orchestration is a documented Strands pattern ("Workflow (in your code)") — [Strands multi-agent patterns](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/multi-agent/multi-agent-patterns/).
- `useChat` can target any backend URL that emits the UI message stream — [AI SDK stream protocol](https://ai-sdk.dev/docs/ai-sdk-ui/stream-protocol).
- From Singapore, Haiku 5.5 is reachable only via `global.anthropic.claude-haiku-5-5` — [model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-haiku-5-5.html).
- App Runner is closed to new customers, and ECS Express Mode is the recommended path — [App Runner availability change](https://docs.aws.amazon.com/ja_jp/apprunner/latest/dg/apprunner-availability-change.html).

### Inferences
**Reference architecture (text diagram)**

```
 Judge's phone/laptop
        │  HTTPS
        ▼
 ┌────────────────────────────┐      static/SSR only (no long requests through it)
 │ Frontend: Next.js + AI SDK │  ← Vercel (or S3+CloudFront)
 │ useChat, own brand UI:     │
 │ avatars, @mention, status  │
 │ bubbles, <details> debate, │
 │ DecisionCard component     │
 └─────────────┬──────────────┘
               │ POST /api/chat  (SSE, header x-vercel-ai-ui-message-stream: v1)
               ▼
 ┌──────────────────────────────────────────────────────────────────┐
 │ ECS Express Mode / Fargate, ap-southeast-1, 1 task always-on     │
 │ FastAPI                                                          │
 │  ├─ /healthz (no deps)   /readyz (1-token Bedrock + cache read)  │
 │  ├─ Guards: per-IP rate limit, per-session turn cap,             │
 │  │          global daily token budget → "demo mode" switch       │
 │  ├─ Router (deterministic code):                                 │
 │  │    @shopping/@tuvan/@taichinh → that agent only               │
 │  │    no mention → intent rules (keywords/regex) → pipeline:     │
 │  │      1. Shopping agent  ──► Crawl layer (asyncio.gather)      │
 │  │      2. Advisor agent  (reads structured offers+reviews)      │
 │  │      3. Finance agent  (reads user profile + price)           │
 │  │      4. Decision card synthesis (Haiku; Sonnet optional)      │
 │  ├─ Agents: Strands Agent ×3, BedrockModel(global.haiku-5-5),    │
 │  │    structured_output_model=Pydantic schema per agent          │
 │  ├─ Crawl layer: site adapters (Lazada, Tiki, …) → JSON schema   │
 │  │    per-site timeout 10–15 s, emits data-agent-status events   │
 │  │    optional: AgentCore Browser (CDP) for JS pages             │
 │  ├─ Cache: SQLite (TTL 6–24h) + baked demo_snapshot.json         │
 │  └─ Profile/session store: SQLite (or DynamoDB)                  │
 └──────┬───────────────────────┬───────────────────────────────────┘
        │ IAM task role         │ HTTPS
        ▼                       ▼
  Amazon Bedrock          Vietnamese e-commerce sites
  (global. profiles,      (live crawl; falls back to cache/snapshot)
   optional Guardrails
   on user input/output)
 Ops: AWS Budgets alarms · CloudWatch alarms (5xx, throttles) · UptimeRobot on /readyz + frontend
 Secrets: SSM/Secrets Manager → ECS task env; no keys in the frontend
```

- **Why not AgentCore Runtime as the main host.** It works in Singapore and is organizer-favoured. However, browser calls need a JWT from an identity provider: MOCA uses Cognito with sign-up disabled by default, so anonymous judges need self sign-up, shared accounts, or a proxy. Each user session is also a separate microVM, and the 3-day budget is better spent on product. Optional "AgentCore points" for judges: use **AgentCore Browser** for one or two JS-heavy sites, or later wrap the same FastAPI/Strands code with `BedrockAgentCoreApp` (ACS samples show it is a thin wrapper). Decide on day 1 based on what the judging rubric rewards (unknown here).

**Day-by-day plan for 3 people.** Day 0 is today, 29–30/11. Build days are 30/11–02/12, and the freeze is on 03/12.

| Day | Person A: Backend/agents | Person B: Crawl/data | Person C: Frontend/brand |
|---|---|---|---|
| **D0 (today, ≤2 h)** | Real `global.anthropic.claude-haiku-5-5` invoke from ap-southeast-1. If 0 TPM, open a Bedrock quota support case immediately and test the Haiku 4.5 fallback. Confirm whether credits cover Marketplace-billed Claude. Confirm that ECS Express gives an HTTPS URL. | List the top 10 judge-likely queries; test Lazada/Tiki/Shopee reachability **from an AWS IP** (CloudShell / a t-instance in Singapore). | Pick name, logo and 3 agent avatars (own brand, Điều 31.1). Scaffold Next.js + `useChat`. |
| **D1** | FastAPI skeleton: `/api/chat` SSE in AI SDK format, deterministic router + @mention parsing, 3 Strands agents with Pydantic output schemas, turn and token caps. Vietnamese 10-prompt smoke test. | 2–3 site adapters → common `Offer`/`Review` schema, per-site timeouts, SQLite cache, status events. | Group-chat UI: per-agent bubbles, avatars, @mention popover, status bubbles from `data-agent-status`, mobile layout. |
| **D2** | Decision-card synthesis, finance agent on the profile form, prompt hardening (untrusted blocks), Guardrails on input/output if time allows. Dockerfile + ECS Express deploy in ap-southeast-1. | Build `demo_snapshot.json` for the top 10 queries; review sanitization; optional AgentCore Browser for one JS site. | DecisionCard component, collapsible `<details>` debate, error and empty states, "dữ liệu lúc HH:MM" badge; deploy the frontend. |
| **D3 (02/12)** | End-to-end on the deployed URL; load test about 20 concurrent sessions; budget kill-switch; pin versions and image digest. | Uptime monitor, Budgets alarms, CloudWatch alarms; verify the fallback ladder by turning crawl off. | Judge-facing onboarding (sample prompts as chips), copy polish, phone testing; record a backup demo video. |
| **03/12 freeze** | Submit. Tag the image. **No deploys**; only watch dashboards and alarms until 11/12. | | |

**Deliberately skipped**
- Queues.
- An LLM manager.
- AgentCore Memory and Gateway.
- Cognito. Anonymous sessions plus rate limits are enough for judges.
- Multi-region.
- Autoscaling.

Add any of these only if the rubric explicitly rewards it.

### Gaps
- The judging rubric's weighting of "uses AgentCore" vs product quality is unknown, and it determines whether AgentCore Runtime hosting is worth the extra effort.
- Whether judges need login is unknown. If they do, a single shared demo account is the lowest-risk option.
