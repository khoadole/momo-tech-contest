# Methods and tools for automated, systematic testing of a multi-turn LLM shopping chatbot

Context for the report writer: the system is a Vietnamese group-chat shopping assistant. It runs a FastAPI engine. Claude Haiku handles intent classification and reply phrasing. Deterministic code handles routing, product matching, price and seller decisions, and the wallet check. Live Shopee/Lazada search takes 10-25 s per query. There are about 550 deterministic pytest tests. A 118-case routing eval of one- and two-turn cases runs against real Claude: `python -m momo_agent.eval chat` replays `dataset/chat_eval.jsonl` through `TestClient(app)` and maps responses to outcome labels such as greet, refuse, product, ask, alternatives, follow_finance and no_fake_price, using `_outcome()` in `engine/src/momo_agent/eval.py`. The deadline is 03/12/2026 and the API budget is about $20.

Research date: 02/12/2026. Primary sources were fetched where possible. Anything taken from memory rather than fetched is labelled "(recall, not fetched)" and kept out of Cited Findings.

## 1. Test generation: behavioral, metamorphic/perturbation, adversarial, personas, LLM-generated cases, property-based

### Takeaway
Don't ask an LLM for generic test queries. List the dimensions along which real users vary, write about 20 tuples by hand, then let an LLM expand them into more tuples and phrase each one in natural language as a separate step. For Vietnamese, the perturbations that matter are well documented in the research: teencode ("ko"/"k" for "không"), dropped diacritics, and dialect rewrites. They should be applied as metamorphic tests where the expected output is the same intent as the clean message.

### Cited Findings
- **Dimensions → tuples → natural language.** Husain and Shankar's FAQ advises against prompting an LLM for generic test queries. Instead, define dimensions, which are categories of variation in user queries such as "Dietary Restriction" or "Query Complexity". Hand-write about 20 tuples, each picking one value per dimension. Then scale in two steps: generate structured tuples, then turn each tuple into natural language in a separate prompt, which "avoids repetitive phrasing". Use cross-product-then-filter when most combinations are valid, and direct LLM generation when many are invalid. — [Hamel Husain & Shreya Shankar, AI Evals FAQ (Jul 2025)](https://hamel.dev/blog/posts/evals-faq/)
- **Grow the eval set from real failures.** Start with about 100 diverse traces and annotate at least the first 30 yourself. Keep going until new traces stop revealing new failure modes. Error analysis is "the most important activity in evals". Open coding means a domain expert writes free-form notes on each trace, focusing on the *first* failure because upstream errors cause downstream ones. Axial coding then groups those notes into a failure taxonomy, and you count failures per category. — [AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- **Start small, test both directions.** Anthropic recommends starting with "20-50 simple tasks drawn from real failures", testing both cases where a behavior should occur and cases where it shouldn't, and writing a reference solution to prove each task is solvable. A 0% pass rate across many trials is "most often a signal of a broken task". — [Anthropic Engineering, "Demystifying evals for AI agents" (9 Jan 2026)](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- **Anthropic's docs on test design.**
  - Tests should be task-specific and include edge cases: irrelevant or nonexistent input, overly long input, "poor, harmful, or irrelevant user input" for chat, and ambiguous cases where even humans would disagree.
  - "More questions with slightly lower signal automated grading is better than fewer questions with high-quality human hand-graded evals."
  - The docs' multi-turn examples tag edge cases such as "relies on context from much earlier" and "abrupt topic shift".
  - They suggest getting Claude to "generate more from a baseline set of example test cases".
  - Their consistency eval is "50 groups of paraphrased questions", checked with SBERT cosine similarity.
  - Source: [Claude Docs, "Create strong empirical evaluations"](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)
- **Vietnamese perturbations.**
  - **Teencode:** substituting "ko"/"k" for "không" is used as a sensitivity probe. A Vietnamese text-classification study found 194 such instances across four NLI benchmarks. — [arXiv 2610.31422](https://arxiv.org/pdf/2610.31422)
  - **Lexical normalization:** work on Vietnamese social-media normalization treats teencode and diacritic omission as distinct phenomena, for example "chầm zn" → "trầm cảm", and notes that missing diacritics create ambiguity. — [arXiv 2409.20467](https://arxiv.org/html/2409.20467v1)
  - **Dialects:** VialectBench has 400 Standard Vietnamese source items and 2,400 human dialect rewrites. The largest average drops it reports are 6.17% and 4.73% (for the categories it labels PNT3 and PNT2). — [arXiv 2608.10414](https://arxiv.org/pdf/2608.10414)
  - **Customer support:** the CSConDa benchmark notes that real support queries "frequently include teencode, abbreviations, and domain-specific jargon". — [arXiv 2507.22542](https://arxiv.org/html/2507.22542v1)
- **Red-team generation.** promptfoo has red-team "strategies", including a "mischievous user" strategy. — [promptfoo docs, mischievous-user](https://www.promptfoo.dev/docs/red-team/strategies/mischievous-user/)
- **CheckList repository.** The repo (marcotcr/checklist) is MIT-licensed but was last pushed in January 2024, so it is effectively unmaintained. — GitHub API, checked 02/12/2026: [github.com/marcotcr/checklist](https://github.com/marcotcr/checklist)

### Inferences
- **CheckList as a taxonomy.** CheckList (Ribeiro et al., ACL 2020) defines three test types: MFT (minimum functionality), INV (invariance under a perturbation) and DIR (directional expectation) (recall, not fetched; it predates the 2023 window but is foundational). They map directly onto this bot:
  - **MFT:** "chào bạn" → greet; "mua người giúp việc giá rẻ" → refuse. The existing `chat_eval.jsonl` is already this.
  - **INV:** the same intent must hold under no-diacritics, teencode, typos, slang, an added emoji, or an @mention prefix.
  - **DIR:** adding "rẻ hơn" must yield items whose prices are ≤ the previous card; adding a budget below the wallet balance must not flip to a wallet warning.
  - No library is needed; a 30-line perturbation function plus `pytest.mark.parametrize` does it.
- **Cheap Vietnamese perturbation set, all deterministic and code-only.**
  - Strip diacritics: `unicodedata.normalize('NFD', s)`, drop combining marks, then map đ→d.
  - Teencode swaps: không→ko/k, được→dc/đc, gì→j, vậy→v/z, bạn→b, mình→mk, rồi→r, quá→wá, nhiều→nhìu.
  - Drop or duplicate one character, lowercase/uppercase, add or remove "ạ/nha/nhé/á".
  - Apply each perturbation to every existing routing case. 118 cases × about 5 perturbations ≈ 600 Haiku classification calls, which is cheap. Expected label = the original label.
- **Avoid an LLM-as-oracle for generated cases.** Generate the expected label from the tuple, not from the LLM. For example, the tuple (intent=compare_price, slot=brand, language=no-diacritics, turn=follow-up) itself defines the expected handler.
- **Dedupe and review generated cases.** Dedupe by normalized string (diacritics stripped, lowercased) plus a quick embedding or similarity pass, or simply `difflib`. Then have a human review the batch before it enters the regression set.
- **Hypothesis for deterministic parts (recall, not fetched).** `@given(st.lists(st.integers(min_value=1000, max_value=50_000_000)))` style property tests fit the price/seller selector and the wallet check. Example properties:
  - The chosen "cheapest" offer is ≤ all offers of the SAME product.
  - Wallet remaining equals balance minus price exactly.
  - Formatting then parsing a VND price round-trips.
  - `brand_of` returns either a known brand or None.
  - Hypothesis is mature and pytest-native.

### Gaps
- I did not fetch the CheckList paper or the Hypothesis docs in this session; the details above are from recall. No fetched source covers metamorphic testing of LLMs specifically.
- I found no off-the-shelf Vietnamese teencode/no-diacritics perturbation library for LLM testing. Hand-rolled is the realistic option.
- Synthetic-persona generation guidance beyond Husain's dimensions approach and DeepEval's `Persona` object (section 2) was not researched further.

## 2. Multi-turn testing with user simulators

### Takeaway
The standard pattern is a second LLM playing a user persona with a hidden goal, while the grade comes from final state plus a few transcript constraints. This is the τ-bench pattern, and Anthropic, Shopify, DeepEval, promptfoo and LangSmith all use it. For this bot, simulator runs must stub or replay the 10-25 s live Shopee/Lazada search. Scripted multi-turn scenarios with code assertions on state give most of the value for a fraction of the cost and flakiness.

### Cited Findings
- **Anthropic's guidance.** Conversational agents "often require a second LLM to simulate the user". Grade with verifiable end-state outcomes plus rubrics. Example criteria from the post: ticket resolved (state check), fewer than 10 turns (transcript constraint), appropriate tone (LLM rubric). Grade "what the agent produced, not the path it took", because rigid step-order checks are brittle. Each trial should start from a clean environment, since shared state causes correlated failures. — [Anthropic, Demystifying evals (Jan 2026)](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- **τ-bench** (Yao et al., Sierra; arXiv 2406.12045, ICLR 2025):
  - It has retail and airline domains in which an LM-simulated user with a scenario talks to a tool-using agent that must follow domain policy.
  - Scoring compares the final database state with the ground-truth state.
  - It introduced pass^k. gpt-4o scored about 61% pass^1 on retail and 35% on airline, and fell to about 25% pass^8 on retail.
  - User scenarios were created and verified manually.
  - Sources: [arXiv 2406.12045](https://export.arxiv.org/pdf/2406.12045); [sierra-research/tau-bench](https://github.com/sierra-research/tau-bench). The repo recommends its successor, τ²-bench (MIT, active Dec 2026): [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench)
- **Laban et al., "LLMs Get Lost in Multi-Turn Conversation"** (Microsoft/Salesforce; arXiv 2505.06120; ICLR 2026):
  - The method is "sharded" simulation: a fully specified single-turn instruction is split into shards, and the simulated user reveals at most one shard per turn.
  - The average performance drop was 39% across six generation tasks. It decomposes into about a 15% loss in aptitude and about a 112% rise in unreliability, defined as the best-run-minus-worst-run gap.
  - Models make premature assumptions and over-rely on their own earlier answers, then don't recover.
  - The authors think the measured degradation likely *underestimates* real-world unreliability.
  - Code is at microsoft/lost_in_conversation (MIT).
  - Sources: [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1); [repo](https://github.com/microsoft/lost_in_conversation)
  - A follow-up paper (arXiv 2602.07338, Feb 2026) reports that a mediator rewriting sharded input into one fully specified instruction substantially improves results. — [arXiv 2602.07338](https://arxiv.org/pdf/2602.07338)
- **Shopify Sidekick.** Shopify built an LLM-powered merchant simulator that captures the goals of real conversations and replays them through new system candidates (paraphrased from a search summary) to choose between candidate systems before release. — [Shopify Engineering, "Building production-ready agentic systems" (2025)](https://shopify.engineering/building-production-ready-agentic-systems)
- **DeepEval `ConversationSimulator`.**
  - Each `ConversationalGolden` has a `scenario`, an `expected_outcome` and a `persona=Persona(characteristics=...)`, and can be seeded with initial `turns`.
  - You supply `async def model_callback(input: str) -> Turn`. The callback can also receive `turns` and `thread_id`.
  - `simulator.simulate(conversational_goldens=[...], max_user_simulations=10)` returns `ConversationalTestCase`s, which you then score with multi-turn metrics such as `TurnRelevancyMetric`.
  - By default, `expected_outcome` decides when the conversation stops; a custom controller can override this.
  - `simulator_model` accepts any `DeepEvalBaseLLM`, so a non-OpenAI model needs a wrapper class. The page shows no Anthropic example.
  - The docs disagree on the import path (`deepeval.simulator` vs `deepeval.conversation_simulator`).
  - Sources: [DeepEval docs, conversation simulator](https://www.deepeval.com/docs/conversation-simulator); [stopping logic](https://deepeval.com/docs/conversation-simulator-stopping-logic)
- **promptfoo `promptfoo:simulated-user` provider** (inspired by τ-bench):
  - Configuration: `maxTurns` (default 10), `instructions` (a Nunjucks template using test vars), `initialMessages`, and `stateful`.
  - The target can be a Python provider (`file://my_custom_agent.py`).
  - Stop conditions: `maxTurns` reached, or the simulated user emits `###STOP###`.
  - **By default, the simulated-user turns come from promptfoo's hosted models (remote generation).** `PROMPTFOO_DISABLE_REMOTE_GENERATION=true` turns this off.
  - The target must accept OpenAI chat-format messages.
  - Source: [promptfoo docs, simulated-user](https://www.promptfoo.dev/docs/providers/simulated-user)
  - Shape:
    ```yaml
    defaultTest:
      provider: { id: 'promptfoo:simulated-user', config: { maxTurns: 6 } }
    tests:
      - vars: { instructions: 'Bạn là nhân viên văn phòng, muốn mua tai nghe dưới 500k, viết không dấu...' }
    ```
- **LangSmith / openevals.** Install with `pip install openevals langsmith`. The API is `create_llm_simulated_user(system=..., model="openai:...", fixed_responses=[...])` plus `run_multiturn_simulation(app=app, user=user, trajectory_evaluators=[judge], max_turns=5, stopping_condition=...)`. `app(inputs, *, thread_id)` receives one message dict and returns one. The examples use OpenAI models; the page says other providers work but shows no Anthropic example. — [LangChain docs, multi-turn simulation](https://docs.langchain.com/langsmith/multi-turn-simulation)
- **Other simulators.** AWS Strands Evals and MLflow GenAI also now ship user simulators. These are background only; they are not a fit for this codebase. — [AWS ML blog](https://aws.amazon.com/blogs/machine-learning/simulate-realistic-users-to-evaluate-multi-turn-ai-agents-in-strands-evals); [MLflow simulator source](https://mlflow.org/docs/latest/api_reference/_modules/mlflow/genai/simulators/simulator.html)

### Inferences
- **Two tiers fit the time and budget.**
  1. **Scripted multi-turn scenarios** extend the existing `after` field in `chat_eval.jsonl` to a `turns: [...]` list with an `expect` per turn. Run them through `TestClient(app)` on the same `session_id`, and assert on structured output and state: agent name, handler, card present, `options`, price values, and the wallet result. They are deterministic apart from Haiku's classification and need no simulator LLM. Most of the value is here.
  2. **A small simulator run.** About 10-20 personas × 1-3 trials, with Haiku as the simulated user via a 40-line loop: system prompt = persona + hidden goal + "reply in Vietnamese, casual, sometimes không dấu, say ###STOP### when satisfied or after N turns". Grade the end state in code: the goal product was surfaced, no fabricated price, the wallet warning appeared iff over budget, and turns ≤ N. Read every transcript by hand.
- **Stub or replay the marketplace search.** Use a fixture/VCR-style cache keyed by the query string, recorded once. Without it, a 6-turn conversation adds roughly 1-2.5 minutes of live search, results drift between runs (false failures), and marketplace rate limits may bite. Keep one or two live smoke tests only.
- **Laban-style sharding fits shopping.** Split "tai nghe bluetooth Sony dưới 1 triệu, giao nhanh, ví còn 800k" into shards revealed one per turn. Assert that the final answer respects *all* shards, and compare against the single-turn version of the same request. This directly tests the bot's follow-up/context handling, including follow-up behaviour such as @taichinh follow-ups and "rẻ hơn".
- **Isolation.** Use a fresh `session_id` per trial, as `eval.py` already does with `eval-{i}`. Anthropic's isolation point means shared wallet/session state across trials would correlate failures.
- **Promptfoo and openevals are a poor fit here.** promptfoo's default remote user generation, its OpenAI-format requirement, and Node tooling, together with openevals's OpenAI-first examples, make a home-grown Python loop over the existing `TestClient` simpler than adopting either one.

### Gaps
- Not confirmed: whether openevals' simulated user works with `anthropic:` model strings, and whether it needs a LangSmith account when run without tracing.
- The Hamel FAQ's answers on multi-turn trace debugging and on CI were truncated in the fetch and are not used.
- Not confirmed: whether promptfoo's simulated user can be pointed at a local Anthropic model instead of its hosted generator (the docs only mention disabling remote generation).
- No published evidence was found on how realistic LLM user simulators are for Vietnamese casual or teencode chat.

## 3. Graders: code assertions, invariants, LLM-as-judge, human

### Takeaway
Grade everything that is structured or factual in code: intent, handler, card or no card, prices, the wallet decision, and grounding of names and prices in the fetched data. Use an LLM judge only for phrasing and tone, with binary pass/fail per dimension. Calibrate it against about 50-100 human labels before trusting it. Judge agreement with humans is near the human-human ceiling at best (Shopify: κ 0.61 against 0.69), and it starts near random without rubric iteration (κ 0.02).

### Cited Findings
- **Grader order.** Anthropic's docs rank grading methods as: (1) code-based grading, "fastest and most reliable, extremely scalable" but lacking nuance; (2) human grading, "most flexible and high quality, but slow and expensive. Avoid if possible"; (3) LLM-based grading, "Test to ensure reliability first, then scale".
  - Tips for LLM grading: detailed, clear rubrics; "be empirical or specific" (correct/incorrect or 1-5); "encourage reasoning" by using a grader with thinking on.
  - "Generally best practice to evaluate with a different model from the one used to generate the evaluated output."
  - Source: [Claude Docs, develop-tests](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)
- **Grader types and judge hygiene.** Anthropic's agent-evals post lists the grader types:
  - code-based: string match, binary tests, outcome or tool-call checks;
  - model-based: rubric, natural-language assertions, pairwise, reference-based, multi-judge;
  - human: spot-checks and inter-annotator agreement.
  For model graders, "give the LLM a way out" by letting it return "Unknown", and "grade each dimension with an isolated LLM-as-judge". Use partial credit for multi-part tasks, and make graders resistant to hacks. — [Anthropic, Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- **Binary over Likert.** "Binary evaluations force clearer thinking and more consistent labeling." To track gradual progress, use several binary sub-checks such as "4 of 5 expected facts". Generic off-the-shelf metrics "waste time and create false confidence". ROUGE and BERTScore-type similarity is generally not useful for LLM outputs. — [AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- **Validating a judge.** Measure TPR (catches real failures) and TNR (passes good outputs) against human labels. Split the labelled data into train 10-20% (few-shot examples in the prompt), dev 40-45% (to iterate the prompt) and test 40-45% (one final check). Aim for 30-50 passes and 30-50 fails in each of dev and test, and label 100-200 examples per failure mode. — [AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- **Shopify's kappa numbers.**
  - Through iterative prompting, Shopify improved its judges from barely better than random (Cohen's κ 0.02) to near-human performance (0.61 vs a human baseline of 0.69); wording is from a search summary, not a fetched page. They used Cohen's κ, Kendall τ and Pearson correlation for agreement. — [Shopify Engineering (2025)](https://shopify.engineering/building-production-ready-agentic-systems)
  - A later post says that if agreement is very low (around 0.2), the rubric is ambiguous and should be revised. — [Shopify, "Sidekick's continual learning loop" (2026)](https://shopify.engineering/sidekicks-continual-learning-loop)
  - A 4-model judge ensemble reached κ > 0.75 and about 90% accuracy against seed labels. This is a different task, so the numbers are not comparable to the 0.61. — [Shopify, "Teaching Sidekick to say no" (2026)](https://shopify.engineering/sidekick-curation)
- **MT-Bench.** Zheng et al. (NeurIPS 2023) found GPT-4 as a judge agrees with human preferences above 80%, the same level as human-human agreement. They document position bias, verbosity bias, self-enhancement bias and limited reasoning ability as judge limitations, some of them mitigable. — [arXiv 2306.05685](https://arxiv.org/abs/2306.05685)
- **Position bias at scale.** Shi et al. (2024), "Judging the Judges", study position bias across 15 LLM judges in pairwise MT-Bench-style comparisons and propose metrics for it. — [arXiv 2406.07791](https://arxiv.org/pdf/2406.07791v9)
- **Reporting agreement.** Arize recommends reporting human-human agreement alongside LLM-human agreement on the same examples, with the same metric. — [Arize, measuring human-LLM judge alignment](https://arize.com/blog/measuring-human-llm-judge-alignment.md)
- **Read the grades.** "You won't know if your graders are working well unless you read the transcripts and grades from many trials." — [Anthropic, Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

### Inferences
- **Invariant graders, all code and zero API cost, run on every eval transcript.** Each can be a pure function over `msgs` plus the search fixture.
  1. **Price grounding:** every number matching `\d[\d\.]*\s?(k|đ|₫|triệu)` in reply text maps to a price present in the fetched listings/facts for that turn. This generalizes the existing `no_fake_price` regex.
  2. **"Rẻ hơn" monotonicity:** every alternative's price < the previous card's price for the same request.
  3. **Name grounding:** every product, shop or brand name in the text appears in the facts passed to the phrasing prompt. Check via a substring or normalized-token match.
  4. **Wallet consistency:** a warning appears iff price > balance (or limit), and the remaining amount = balance − price.
  5. **No "Mua ngay" on a single seller or a stale price**, matching the existing rule in the engine.
  6. **Refusals carry no card or listings.**
  7. **Reply length ≤ N characters**, since short replies are a product goal.
- **One LLM judge, only where code can't decide.** Example dimensions: "Is the Vietnamese natural and polite for a group chat?" and "Does the reply answer the user's latest question?". Use binary output with an "unknown" option, one dimension per call, and a different or stronger model than Haiku per Anthropic's docs (e.g. Sonnet).
- **Calibrate that judge on a small human set.** Two students each label about 60 replies. Compute κ between the students (`sklearn.metrics.cohen_kappa_score`) and between the judge and each student. If human κ is below about 0.4, fix the rubric first (Shopify's 0.2 warning).
- **Pointwise binary, not pairwise.** Pairwise is only useful for an A/B prompt comparison, and if used, run both orders to cancel position bias (recall of the standard mitigation from Zheng et al.).

### Gaps
- No Vietnamese-specific evidence was found on LLM-judge reliability; all agreement numbers are for English.
- I did not fetch a 2024-2025 LLM-as-judge survey (e.g. Gu et al.) for a fuller bias taxonomy, so verbosity and self-preference magnitudes are not quantified here.

## 4. Metrics, statistics, flakiness, cost/latency, and regression/CI

### Takeaway
Report pass rate with a confidence interval, and report pass^k, not pass@k, for a customer-facing bot. Run regression evals that sit at about 100% on every change, and keep a separate capability set that is allowed to fail. With 118-600 cases, a Wilson or bootstrap interval is about ±2-9 points, depending on n and the pass rate. A paired comparison on the same cases (old vs new prompt) is far more sensitive than comparing two independent pass rates.

### Cited Findings
- **pass@k vs pass^k.** pass@k "measures the likelihood that an agent gets at least one correct solution in k attempts". pass^k "measures the probability that all k trials succeed" and suits customer-facing agents where consistency matters. Example: 75% per trial gives about 42% pass^3. — [Anthropic, Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- **pass^k in τ-bench.** τ-bench introduced pass^k as reliability over k i.i.d. trials. gpt-4o dropped from about 61% pass^1 to about 25% pass^8 on retail. — [arXiv 2406.12045](https://export.arxiv.org/pdf/2406.12045)
- **Unreliability across runs.** Laban et al. quantify it as the best-minus-worst-run gap, and it grew about 112% in multi-turn settings. — [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1)
- **Regression vs capability evals.** Regression evals "should have a nearly 100% pass rate". Capability evals "start at a low pass rate" and graduate into the regression suite once saturated. "An eval at 100% tracks regressions but provides no signal for improvement." Run multiple trials because outputs vary. Correlated failures from a shared environment are not independent. — [Anthropic, Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- **Error bars** (Miller 2024, Anthropic; arXiv 2411.00640):
  - Report CLT standard errors.
  - Use **clustered** SEs when questions come in groups, such as paraphrases of one intent or turns of one conversation. On popular evals these ran up to about 3× naive SEs.
  - Use **paired differences** when comparing two systems on the same questions, which removes question-difficulty variance.
  - Report the mean difference, SE, CI and correlation.
  - The PyPI package `errorbars` implements this.
  - Sources: [arXiv 2411.00640](https://arxiv.org/abs/2411.00640v1); [Anthropic research post](https://www.anthropic.com/research/statistical-approach-to-model-evals); [errorbars on PyPI](https://pypi.org/project/errorbars/)
- **Keep the regression set cheap.** Husain and Shankar say to "Run this set when you change your application" and to keep it cheap enough to run often. They report spending "60-80% of our development time on error analysis and evaluation". — [AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- **Inspect reports stderr by default.** Most Inspect scorers report `accuracy` and `stderr`. — [Inspect docs, scorers](https://inspect.aisi.org.uk/scorers.html)

### Inferences
- **Sample sizes (standard binomial statistics, recall, not fetched).**
  - Wilson 95% CI half-width at p≈0.9 is about ±5.5 pts for n=118 and about ±2.4 pts for n=600. At p≈0.5 and n=20 personas it is about ±21 pts, so simulator scores on 20 personas only detect large regressions.
  - Compute with `statsmodels.stats.proportion.proportion_confint(k, n, method="wilson")`, or with 10 lines of stdlib.
  - For before/after comparisons, use McNemar's test on discordant cases (`statsmodels.stats.contingency_tables.mcnemar`). This is the paired-difference idea applied to binary outcomes.
- **Clustering.** The perturbation variants of one seed case are a cluster, and so are the turns of one conversation. Either report accuracy per seed (all variants pass) or use clustered SEs. Otherwise 600 perturbed cases look like 600 independent observations when they are closer to 118.
- **Flakiness policy.**
  - Use temperature 0 for the classifier, which reduces but does not eliminate variance.
  - Run the LLM-backed eval k=3 times. Report pass^3 per case, and flag cases that pass only 1-2 of 3 as "flaky" for human review instead of re-running until green.
  - Pin the model ID.
  - Cache the marketplace search (section 2).
  - Keep the ~550 deterministic tests in normal `pytest` (blocking).
  - Put LLM-backed evals behind `pytest -m llm` or `python -m momo_agent.eval chat`, run manually before merging prompt or routing changes, gated on "no regression vs last saved baseline JSON" rather than an absolute threshold.
- **Cost and latency tracking.**
  - Record `usage.input_tokens`/`output_tokens` and wall time per call, which the Anthropic SDK response exposes.
  - Write per-run totals into the results JSON next to accuracy.
  - Budget arithmetic: tokens per case × cases × trials × price. Get current Haiku prices from Anthropic's pricing page before planning.
  - Routing calls are short, so the 118 × 3 trials plus about 600 perturbations are likely a small fraction of $20 (inference, see Gaps). Simulator conversations with a judge cost several times more per case.
- **Baseline diff.** Save each eval run as `eval_runs/<date>_<gitsha>.json`, holding per-case results, and print new failures vs the previous run. This is the regression signal that matters, and it is about 20 lines on top of `chat()`.

### Gaps
- Current Claude Haiku per-token prices were not verified in this session, so no exact dollar estimate is given.
- I did not fetch Inspect's epochs/reducer docs (e.g. pass_at_k, at_least reducers); the syntax is unverified.

## 5. Tools: promptfoo, DeepEval, Ragas, Giskard, LangSmith, Braintrust, Inspect AI, OpenAI Evals, Arize Phoenix

### Takeaway
For a 1-2 day window with a Python/pytest codebase that already has an eval runner, the minimal stack is **pytest + the existing `momo_agent.eval` runner, extended with multi-turn scripts, perturbations, invariant graders, k-trial runs, Wilson CIs and a baseline diff.** Optionally add DeepEval or Inspect if the team wants a ready-made simulator or report viewer, but neither is needed to meet the deadline. Frameworks are "only as good as the eval tasks you run through them" ([Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)).

### Cited Findings
- **Licenses and activity** from the GitHub API, queried 02/12/2026:

| Tool | License | Stars | Last push |
|---|---|---|---|
| [deepeval](https://github.com/confident-ai/deepeval) | Apache-2.0 | ~19.8k | 01/12/2026 |
| [promptfoo](https://github.com/promptfoo/promptfoo) | MIT | ~27.9k | 02/12/2026 |
| [inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) | MIT | ~3.4k | 02/12/2026 |
| [giskard](https://github.com/Giskard-AI/giskard) | Apache-2.0 | ~6.0k | 02/12/2026 |
| [ragas](https://github.com/explodinggradients/ragas) | Apache-2.0 | ~16.5k | 14/11/2026 |
| [phoenix](https://github.com/Arize-ai/phoenix) | ELv2 (LICENSE file; GitHub API shows NOASSERTION) | ~12.5k | 02/12/2026 |
| [openai/evals](https://github.com/openai/evals) | GitHub reports NOASSERTION | ~19.8k | 14/04/2026 |
| [tau2-bench](https://github.com/sierra-research/tau2-bench) | MIT | ~2.6k | active |

  - Phoenix's LICENSE file is Elastic License 2.0 (verified via `gh api repos/Arize-ai/phoenix/license`). That means source-available and self-hostable, but not OSI open source.
  - Secondary comparisons conflicted on DeepEval's license (MIT vs Apache); the GitHub API settles it as Apache-2.0.
  - openai/evals had seen no push since April 2026 as of this check.
- **promptfoo.**
  - YAML config with a Node CLI (`npx promptfoo eval`).
  - Anthropic provider: `anthropic:messages:<model>` with `ANTHROPIC_API_KEY` ([promptfoo, Anthropic provider](https://promptfoo.dev/docs/providers/anthropic)).
  - Python providers via `file://x.py`.
  - The `promptfoo:simulated-user` multi-turn provider (remote-generated user by default; OpenAI message format required).
  - Red-team strategies ([simulated-user](https://www.promptfoo.dev/docs/providers/simulated-user), [mischievous-user](https://www.promptfoo.dev/docs/red-team/strategies/mischievous-user/)).
  - A search summary of 2026 tool comparisons said promptfoo joined OpenAI in March 2026 and remains MIT. The specific source was not identified, so this is unverified.
- **DeepEval.** Python and pytest-style. It has `ConversationalGolden` plus `ConversationSimulator` for multi-turn work and multi-turn metrics (e.g. `TurnRelevancyMetric`). Non-OpenAI judge or simulator models plug in via a `DeepEvalBaseLLM` subclass. — [DeepEval docs](https://www.deepeval.com/docs/conversation-simulator)
- **LangSmith / openevals.** Python and TS. Offers `run_multiturn_simulation` and `create_llm_simulated_user`. Its pytest and experiment workflows depend on LangSmith (`LANGSMITH_API_KEY`). — [LangChain docs](https://docs.langchain.com/langsmith/multi-turn-simulation)
- **Inspect AI** (UK AISI, MIT). It has built-in support for multi-turn dialog, tool use and model-graded evaluation. Scorers include `match`, `pattern`, `model_graded_qa` and `model_graded_fact`, with accuracy and stderr metrics and multiple grader models. — [inspect.aisi.org.uk](https://inspect.aisi.org.uk); [scorers](https://inspect.aisi.org.uk/scorers.html)
- **Anthropic's own tool list.** It names Harbor (containerized agent trials), Braintrust (offline evals plus observability; `autoevals` scorers), LangSmith, Langfuse (self-hosted OSS) and Arize Phoenix/AX. — [Anthropic, Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

### Inferences
Fit for this codebase. Cells marked "not verified" were not checked in this session.

| Tool | Python/pytest fit | Multi-turn | Claude support | Red-team | Verdict for 1-2 days |
|---|---|---|---|---|---|
| **pytest + own runner** | Native, already exists | Scripted turns via `TestClient` plus a 40-line Haiku user loop | Direct SDK | Hand-written cases (already have refuse/injection cases) | **Recommended** |
| DeepEval | Good (pip, pytest-like) | Yes (ConversationSimulator) | Via custom `DeepEvalBaseLLM` wrapper | Not verified | Optional if a ready simulator is wanted |
| Inspect AI | Good (Python, log viewer) | Yes (multi-turn dialog) | Not verified in this session (believed first-class) | Not verified | Optional; a learning curve for 1-2 days |
| promptfoo | Node CLI, Python via `file://` | Yes (simulated-user) | Yes (`anthropic:messages:`) | Yes (red-team strategies) | Use only for a one-off red-team scan |
| LangSmith/openevals | OK | Yes | Not verified | Not verified | Skip (account/LangChain-centric) |
| Ragas | RAG metrics | Not verified | Not verified | No | Skip (not a RAG QA problem) |
| Giskard | Python | Not verified | Not verified | Has a scan (not verified) | Skip for the deadline |
| Braintrust | SaaS plus SDK | Not verified | Not verified | Not verified | Skip (SaaS) |
| OpenAI Evals | Registry/YAML | Not verified | Not verified | No | Skip (stale) |
| Arize Phoenix | Tracing/observability | n/a | Not verified | No | Skip (observability, not testing) |

Realistic 1-2 day plan, all on top of `engine/src/momo_agent/eval.py`:

0. **First: cache or stub the marketplace search.** `chat()` posts to `/api/chat`, so product-intent cases may trigger the 10-25 s live search. Record results keyed by the query string and replay them.
1. **Day 1 morning: perturbation INV tests.** Add `perturb.py` with diacritic stripping, teencode swaps and typos. Generate variants of the existing 118 cases with the expected label inherited from the seed. Run `python -m momo_agent.eval chat --perturb`. Report per-seed "all variants pass" plus a Wilson CI. Cost: a few hundred Haiku calls per trial, plus phrasing calls on product cases. This is only fast and cheap once step 0 is done.
2. **Day 1 afternoon: invariant graders.** Add pure functions (price grounding, rẻ-hơn monotonicity, name grounding, wallet consistency, refusals with no card) applied to every response the runner sees. Also add them to the deterministic pytest suite with fixture data, plus Hypothesis property tests on price/seller selection and the wallet check.
3. **Day 1 evening: scripted multi-turn scenarios.** Write 20-30 `{"turns": [{"msg": ..., "expect": ...}, ...]}` scenarios in JSONL, including Laban-style sharded versions of 5-10 shopping requests. Replay them with the marketplace search cached.
4. **Day 2 morning: small simulator.** Use 10-20 personas (dimensions: role {nhân viên, trưởng nhóm}, language {có dấu, không dấu, teencode}, goal {buy under budget, compare, over-budget, off-topic drift, injection}). Haiku plays the user, the end state is graded in code, k=3, and the report gives pass^3. Read every transcript.
5. **Day 2 afternoon: run hygiene and judge.** Add k=3 runs, a saved baseline JSON with the diff, and token/latency totals in the output. Add one binary LLM judge for tone/naturalness, calibrated against about 60 labels from two students (Cohen's κ), only if time remains.

Skipped until there is a reason: dashboards, tracing platforms (Phoenix, Langfuse, LangSmith), a framework migration, and promptfoo red-team (add it once the bot is exposed to untrusted users at scale).

### Gaps
- Inspect AI's exact Anthropic model-string syntax, multi-turn solver API and epochs/reducers were not verified.
- Licenses and versions of Braintrust (SaaS), LangSmith (SaaS) and Langfuse were not checked.
- Giskard's current LLM-scan, red-team and multi-turn features were not verified.
- Ragas multi-turn support was not verified.
- promptfoo's acquisition by OpenAI comes from an unidentified secondary source.
- OpenAI's evaluation best-practices guide and Eugene Yan's eval posts were requested but not researched in this session.
