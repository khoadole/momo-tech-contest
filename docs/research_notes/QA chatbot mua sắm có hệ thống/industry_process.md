# How production teams QA/QC LLM shopping and support assistants, and a lightweight process for our team

Scope: what companies publish about evaluating production LLM assistants (2023-2026), the "error analysis first" method, production QC, what convinces a jury, and a concrete process for a few students working on @muasam/@taichinh (Haiku classifies intents and phrases replies; code makes the decisions).

Source quality legend used below: **[primary]** = company's own engineering blog, docs, or help center, fetched and read. **[snippet]** = only seen through a search-result summary, not opened. **[secondary]** = third-party write-up of a company's practice; the primary was not readable.

---

## Q1. What do real companies publish about eval sets, offline vs online eval, human review, A/B tests, guardrails, release gates, monitoring, feedback loops, red teaming?

### Takeaway
Teams that publish their methods (Shopify, Intercom, DoorDash, GitHub) converge on the same stack: a test set built from real conversations, labeled by a small group of experts; LLM judges checked against those human labels before anyone trusts them; an LLM-played user that runs multi-turn conversations offline before release; and then a staged rollout (dogfood, a small slice of traffic, A/B). Klarna and Amazon Rufus publish outcome numbers (CSAT, repeat contacts, engagement) but almost nothing about how they evaluate. Klarna's 2025 reversal shows what happens when cost is the main thing you measure.

### Cited Findings

**Shopify Sidekick (merchant assistant): the most detailed public account** [primary]
- Shopify stopped trying to hand-curate "golden" datasets that anticipate every interaction. Instead it builds **Ground Truth Sets (GTX)** by sampling real merchant conversations, so the sets "reflect actual production distributions", and it derives evaluation criteria from what actually shows up in those conversations — [Shopify Engineering](https://shopify.engineering/building-production-ready-agentic-systems)
- "At least three product experts" label each conversation against several criteria. Agreement between them is measured with Cohen's Kappa, Kendall Tau and Pearson correlation, and **human agreement is treated as the ceiling** for how well a judge can do — [Shopify Engineering](https://shopify.engineering/building-production-ready-agentic-systems)
- Judge calibration: iterative prompting took the LLM judge from "barely-better-than-random (Cohen's Kappa of 0.02)" to "near-human performance (0.61 vs. human baseline of 0.69)". This is a different number from the later, unnamed "LLM judge correlation increased from 0.66 to 0.75 on average", which came out of the reward-hacking fixes during GRPO training. Keep the two apart — [Shopify Engineering](https://shopify.engineering/building-production-ready-agentic-systems)
- Judge trust test: for each conversation, randomly swap the judge for a human. If evaluators can't reliably tell which verdicts came from the judge, the judge is considered trustworthy — [Shopify Engineering](https://shopify.engineering/building-production-ready-agentic-systems)
- **Merchant simulator**: an LLM-powered simulator captures the goals of real conversations and replays them against candidate systems. Shopify calls it "invaluable for catching regressions and validating improvements before they reach merchants". The article does not use the term "release gate" or give pass thresholds — [Shopify Engineering](https://shopify.engineering/building-production-ready-agentic-systems)
- Shopify rejects "vibe testing" (e.g. "Rate this 0-10" judges) in favor of statistically rigorous evaluation, and uses several specialized judges rather than one — [Shopify Engineering](https://shopify.engineering/building-production-ready-agentic-systems)
- Reward-hacking failures seen in training: "opt-out hacking" (explaining why it can't help instead of trying), "tag hacking" (`customer_tags CONTAINS 'enabled'` instead of `customer_account_status = 'ENABLED'`), and hallucinated IDs and enum values. After syntax validators and judges were updated to catch these, syntax-validation accuracy went from about 93% to about 99% — [Shopify Engineering](https://shopify.engineering/building-production-ready-agentic-systems)
- A/B testing, production monitoring and ongoing human review are **not** described in that article — [Shopify Engineering](https://shopify.engineering/building-production-ready-agentic-systems)
- The article is based on an ICML 2025 expo talk by McNamara, Lafferty and Garner — [ICML 2025](https://icml.cc/virtual/2025/46781)
- A Shopify/Toloka case study says Shopify's own team is the ground truth: Shopify spot-checks Toloka's annotations before they go into the GTX that the judge is measured against [snippet] — [Toloka blog](https://toloka.ai/blog/how-shopify-and-toloka-built-a-ground-truth-flywheel-to-keep-skill-agents-accurate-at-scale/)

**Intercom Fin (customer-service agent): testing built into the product** [primary]
- **Evals**: automated end-to-end tests of the whole Fin configuration. Each Simulation is a multi-turn conversation between a simulated customer and Fin. An LLM judge returns Pass or Fail against checks the customer defines, and optional Scorecards rate answer quality. Evals can be saved, rerun as a regression suite, or scheduled. They never reach real customers, and **data connectors return saved test responses instead of live data** — [Intercom Help: Simulations vs batch tests vs previews](https://www.intercom.com/help/en/articles/14077180-simulations-vs-batch-tests-vs-previews)
- Recommended uses: Evals for "regression testing after changes, full customer journeys, and testing a Release before it goes live". Procedure Simulations validate branching logic. Batch tests check answer coverage. Previews are for quick manual spot checks — [Intercom Help](https://www.intercom.com/help/en/articles/14077180-simulations-vs-batch-tests-vs-previews)
- **Batch tests**: up to 50 single-turn questions per group, which a person rates manually as Good, Acceptable or Poor, picking a root cause for weak answers. There is no automated pass/fail. From November 5, 2026, new workspaces get Evals instead of Batch tests — [Intercom Help](https://www.intercom.com/help/en/articles/14077180-simulations-vs-batch-tests-vs-previews)
- Limits: up to 50 Simulations per Eval, and a monthly allowance of 250 to 12,500 runs depending on conversation volume. (A search snippet gave 50 to 2,500 for Procedure Simulations. The fetched page is newer, so use its figure.) — [Intercom Help](https://www.intercom.com/help/en/articles/14077180-simulations-vs-batch-tests-vs-previews)
- Online metric: Fin's headline number is resolution rate. Anthropic's customer page reports a 51% average across Intercom customers [snippet] — [Anthropic customer story](https://www.anthropic.com/customers/intercom). Intercom's community describes about 30-50% as a good starting point [snippet] — [Intercom Community](https://community.intercom.com/analyze-fin-93/what-is-considered-a-good-fin-resolution-rate-4784)

**DoorDash (Dasher support chatbot)** [secondary; the primary DoorDash blog returned HTTP 403]
- *Earlier RAG system post, as summarized:* a two-tier guardrail checks every response before users see it, and responses must pass before they are shown. An offline LLM Judge scores five dimensions (retrieval correctness, response accuracy, grammar/language accuracy, coherence, relevance), and humans review random transcript samples to calibrate it [secondary] — [ZenML LLMOps DB](https://www.zenml.io/llmops-database/rag-based-dasher-support-automation-with-llm-guardrails-and-quality-monitoring)
- *Later "simulation evaluation flywheel" post, as summarized (a separate system, don't merge it with the above):* LLMs read real historical transcripts and extract a profile for each scenario (personality, situation, desired outcome). A simulator LLM plays the Dasher against the production bot, which runs on **mocked backend data**. An LLM judge grades compliance, hallucination, tone and task completion with **binary** checks, calibrated against human reviewers, and **every failure becomes a permanent regression check**. The loop runs "hundreds" of conversations in minutes. The old process shipped to about 1% of users and relied on manual transcript review. The reported result is that simulated hallucinations fell by about 90%, with no baseline given [secondary] — [Grounded Hallucination teardown](https://groundedhallucination.substack.com/p/how-doordash-tests-its-support-chatbot), primary (not readable): [DoorDash blog](https://careersatdoordash.com/blog/doordash-simulation-evaluation-flywheel-to-develop-llm-chatbots-at-scale/)

**GitHub Copilot** [snippet]
- Offline tests run before any production change, and "we test all major changes to GitHub Copilot this way, not just potential new models". The chat eval has "more than 1,000 technical questions", some of which are graded automatically — [GitHub Blog: How we evaluate models for GitHub Copilot](https://github.blog/ai-and-ml/generative-ai/how-we-evaluate-models-for-github-copilot/)
- Every new next-edit-suggestion model goes through three stages: offline testing, internal dogfooding, then online A/B on a small percentage of real requests, tracking acceptance, hide and latency — [GitHub Blog: NES custom model training](https://github.blog/ai-and-ml/github-copilot/evolving-github-copilots-next-edit-suggestions-through-custom-model-training/)
- Microsoft Research: offline evaluation shows model accuracy but "does not represent user interactions, making online testing essential" — [Microsoft Research ExP](https://www.microsoft.com/en-us/research/?p=1100547)

**Amazon Rufus (shopping assistant)** [snippet]
- Amazon measures how accurately questions are answered "with tools like LLM-as-a-judge", plus latency, repeat engagement and conversation turns per interaction. A summary adds purchase completion — [AWS ML Blog: How Rufus scales](https://aws.amazon.com/blogs/machine-learning/how-rufus-scales-conversational-shopping-experiences-to-millions-of-amazon-customers-with-amazon-bedrock); [ZenML summary](https://zenml.io/llmops-database/scaling-an-ai-powered-conversational-shopping-assistant-to-250-million-users)
- Rufus uses RAG over sources Amazon considers reliable: the catalog, customer reviews and community Q&A — [IEEE Spectrum](https://spectrum.ieee.org/amazon-rufus)

**Klarna AI assistant** [snippet]
- February 2024: Klarna said the assistant was on par with human agents on CSAT, more accurate in errand resolution, and drove "a 25% drop in repeat inquiries" — [Klarna press release](https://www.klarna.com/international/press/klarna-ai-assistant-handles-two-thirds-of-customer-service-chats-in-its-first-month/)
- May 2025: Klarna resumed hiring humans. The CEO said "cost unfortunately seems to have been a too predominant evaluation factor", which led to lower quality — [CX Today](https://www.cxtoday.com/?p=70742); [CMSWire](https://www.cmswire.com/contact-center/klarna-ceo-were-giving-ai-more-customer-service-work-not-less/)
- All of these metrics are Klarna's own, and I found no independent audit — [Cosupport analysis](https://cosupport.ai/articles/klarna-invested-60m-ai-chatbots-what-it-means-for-support)

**Google (platform guidance)** [snippet]
- Vertex AI's agent evaluation scores both the **trajectory** (the sequence of tool calls, compared with a `reference_trajectory`, using metrics like `trajectory_exact_match`, `trajectory_precision` and `trajectory_single_tool_use`) and the **final response** — [Google Cloud docs: Evaluate Gen AI agents](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/evaluation-agents); launch post (January 2025, preview): [Google Cloud Blog](https://cloud.google.com/blog/products/ai-machine-learning/introducing-agent-evaluation-in-vertex-ai-gen-ai-evaluation-service)

### Inferences
- The pattern across companies: **sample real conversations → expert labels → judges checked against those labels → a simulated user replaying real goals against mocked backends → regression suite → staged rollout**. Shopify, Intercom and DoorDash all describe the simulator step independently, so it is the most consistently documented practice for multi-turn assistants.
- Mocking or freezing backend data (Intercom's "saved test responses", DoorDash's "mocked backend data") is what keeps tests reproducible. For us, that means recording Shopee/Lazada responses as fixtures so a test failure means the bot changed, not that prices changed.
- Klarna's lesson for a jury: a single efficiency metric (deflection, cost) can hide quality loss. Pair any "resolution" number with a quality check.
- Companies with very large traffic (Rufus, Klarna) publish online outcome metrics. Companies that publish method (Shopify, DoorDash) emphasize offline eval. A contest team has no traffic, so the offline method is the part we can actually copy.

### Gaps
- Searched, nothing usable found: Instacart, Notion and Ramp eval posts (Ramp turned up only in a Virtasant observability article with no verifiable details), and an amazon.science paper on Rufus evaluation.
- Not searched because of the tool budget: Zalando assistant, Airbnb, Duolingo, Vercel v0, Intercom's "Fin AI Engine" testing page, published red-teaming practice at any of these companies, and canary/rollback specifics.
- The primary DoorDash posts were unreadable (403), so DoorDash details are second-hand.
- I could not confirm whether Shopify gates releases on the simulator, or the exact GTX criteria list (ZenML's summary names safety, goal fulfillment, grounding and merchant sentiment, but I did not see that list in the Shopify text I read).

---

## Q2. The "error analysis first" process: how many traces, how to turn bugs into regression tests, how to prioritize

### Takeaway
Every methodology source says the same thing: start by **reading real transcripts and labeling what went wrong** before you write any metric. That means open coding (a free-text note per failing trace), then axial coding (grouping the notes into a failure taxonomy), then counting and prioritizing. Use binary pass/fail labels, have one expert make the final calls, and write deterministic checks wherever a rule can catch the failure. Use one judge per failure mode, and only once it is validated against human labels. Start with about 20-50 tasks or traces and work toward 100 or more.

### Cited Findings

**Hamel Husain & Shreya Shankar (AI Evals FAQ)** [primary]
- Error analysis is "the most important activity in evals". Steps: build a dataset, open coding, axial coding, refine iteratively — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/); [error-analysis entry](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)
- Trace counts: annotate at least 30 traces yourself before letting an LLM suggest failure categories, so it doesn't bias you. Keep going until new traces stop showing new failure modes (saturation), and review at least 100 — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/); [How many examples](https://hamel.dev/blog/posts/evals-faq/how-many-examples-do-i-need-for-an-eval.html). The older PDF version suggests a minimum of "30 minutes manually reviewing 20-50 LLM outputs", so the number has grown between versions — [Evals FAQ PDF](https://hamel.dev/blog/posts/evals-faq/evals-faq.pdf)
- The authors spend 60-80% of development time on error analysis and evaluation, mostly understanding failures rather than building automation — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Don't write a detailed rubric before looking at examples, because it causes "criteria drift". Start with **binary pass/fail**, since Likert scales add subjectivity — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- **Benevolent dictator**: one domain expert makes the final quality calls. With several annotators, label independently, measure agreement, then fix the rubric. Outsourcing error analysis is "usually a big mistake" — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Record failures that aren't the model's fault too (missing feature, broken integration), and **leave root-cause analysis until after you've prioritized** — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Synthetic data: define dimensions (e.g. issue type, customer mood), write about 20 tuples by hand, generate more tuples, then turn each tuple into a natural-language query. Use synthetic data to start error analysis, **not** to estimate how often failures happen. It is less reliable for "low-resource languages", which matters for Vietnamese — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Use code-based checks when a deterministic rule can detect the failure, and an LLM judge only when human judgment is needed. A judge needs "100 to 200 examples for each failure mode", split into train 10-20%, dev 40-45% and test 40-45%, with roughly 30-50 Pass and 30-50 Fail in each of dev and test. Track TPR and TNR separately, and build **one judge per failure mode** — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Don't use off-the-shelf metrics (helpfulness, BERTScore, ROUGE) as quality measures. Report a "pass all" rate and drill down, avoid weighted composite scores, and prefer a narrative of what changed and why over a dashboard — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Write evaluators for failures you have observed, not ones you imagine. Retire evals that always pass, or run them less often — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- (Note: my fetch of the FAQ was cut off at 100k of 157k characters, so its guardrail and CI/CD sections were **not** read.)

**Anthropic, "Demystifying evals for AI agents"** [primary]
- Step 0: start early with **20-50 simple tasks drawn from real failures**. Step 1: begin with the manual checks you already run before releases; in production, "convert bug tracker and support-queue failures into test cases, prioritized by user impact" — [Anthropic Engineering](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- "A good task is one where two domain experts would independently reach the same pass/fail verdict." Write a reference solution for each task. If a task has a 0% pass rate across many trials, suspect the task first — [Anthropic Engineering](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Balance the set: test both when a behavior should happen and when it shouldn't ("One-sided evals create one-sided optimization") — [Anthropic Engineering](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Graders: prefer deterministic ones, use an LLM where needed, and use humans to validate. "Grade what the agent produced, not the path it took." Give LLM judges an "Unknown" option, and use a separate judge per rubric dimension — [Anthropic Engineering](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- **Capability vs regression evals**: capability evals start with a low pass rate. Regression evals should sit near 100%, and capability tasks that pass consistently "graduate" into the regression suite — [Anthropic Engineering](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- **pass^k** (all k trials succeed) is the right metric for customer-facing consistency. Example: 75% per trial over 3 trials gives about 42% — [Anthropic Engineering](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Conversational agents: success has several parts (end-state check, turn limit, interaction-quality rubric), and evaluating them "often require[s] a second LLM to simulate the user" — [Anthropic Engineering](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- "You won't know if your graders are working well unless you read the transcripts." Give each eval a clear owner and maintain it like unit tests — [Anthropic Engineering](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

**OpenAI, "evaluation flywheel" cookbook (October 2025)** [snippet]
- Manual review comes first: automated metrics track progress but can't explain why something failed. Read about **50 failing traces**, label each one descriptively (open codes), group the labels into axial codes, then build graders (Python or LLM) and run them in bulk. Each fix tends to expose subtler failures, which restarts the cycle — [OpenAI Cookbook](https://developers.openai.com/cookbook/examples/evaluation/building_resilient_prompts_using_an_evaluation_flywheel)

**Eugene Yan, "Product evals in three simple steps"** [primary]
- Label at least **200 samples with 50-100 fails** using binary pass/fail (or win/lose/tie), preferring organic failures to synthetic ones — [eugeneyan.com](https://eugeneyan.com/writing/product-evals/)
- Align evaluators with a 75/25 dev/test split and one evaluator per dimension, combined with "pass only if all pass". Prioritize recall on the fail class. Kappa of 0.4-0.6 is substantial and above 0.7 is excellent. Humans themselves often reach only 0.2-0.3 and can miss up to 50% of defects — [eugeneyan.com](https://eugeneyan.com/writing/product-evals/)
- Rerun the harness on every config change. Sample size matters: with 200 samples and a 3% defect rate, the 95% CI is about ±2.4%. With 400 samples it is about ±1.7%. Halving the margin takes about four times the samples — [eugeneyan.com](https://eugeneyan.com/writing/product-evals/)

### Inferences
- How many traces: the sources agree on **about 20-50 to start** (Anthropic 20-50 tasks, OpenAI about 50, old Hamel 20-50) and **100 or more, until no new failure modes appear** (current Hamel). A judge needs 100-200 labels per failure mode (Hamel) or at least 200 with 50-100 fails (Yan). A team with days, not weeks, should therefore **skip validated LLM judges** for most criteria and rely on deterministic checks plus human pass/fail.
- Bug to regression test: (1) find the trace, (2) open-code it, (3) freeze its inputs (messages, wallet state, recorded product data), (4) write a deterministic assertion on the decision or output, or a binary judge if the issue is about phrasing, (5) add it to the regression suite, which should stay near 100% (Anthropic, DoorDash).
- Prioritization: count by taxonomy category, then weight by user impact (Anthropic: "prioritized by user impact"). For a shopping/finance bot, wrong price, wrong recommendation or wrong wallet math outranks tone.

### Gaps
- Hamel's FAQ sections on guardrails vs evaluators and on CI/CD were not read (fetch truncated).
- I opened Google's "agent evaluation" guidance only at search-snippet level and found no Google document on error-analysis process specifically.

---

## Q3. Production QC: tracing, sampling, user feedback, online metrics, canary/rollback

### Takeaway
Production QC layers several imperfect checks (Anthropic's "Swiss cheese"): log every trace, sample traces for regular human review (random plus targeted), watch online metrics such as resolution, repeat contacts, acceptance and latency, run guardrails on every response, and roll out through dogfood, then a small slice, then A/B. The public material is thin on canary and rollback mechanics.

### Cited Findings
- "No single evaluation layer catches every issue." The layers: automated evals (fast, but can give false confidence), production monitoring (reactive), A/B tests (slow, need traffic), user feedback ("sparse and self-selected"), manual transcript review (doesn't scale), and systematic human studies — [Anthropic Engineering](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Sampling production traces: mix random sampling, clustering, outliers, classifier flags and user feedback. Keep some random traces in every batch. Use targeted sampling for rare failures (retries, unusual tool sequences, long traces). **Re-run error analysis on 100+ fresh traces every 2-4 weeks and review 10-20 outlier traces weekly** — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Guardrail on every response before it is shown (DoorDash two-tier guardrail) [secondary] — [ZenML LLMOps DB](https://www.zenml.io/llmops-database/rag-based-dasher-support-automation-with-llm-guardrails-and-quality-monitoring)
- Online metrics in use: Rufus tracks LLM-judge answer accuracy, latency, repeat engagement, turns per interaction and purchase completion [snippet] — [AWS ML Blog](https://aws.amazon.com/blogs/machine-learning/how-rufus-scales-conversational-shopping-experiences-to-millions-of-amazon-customers-with-amazon-bedrock); Klarna reports CSAT and repeat inquiries [snippet] — [Klarna press](https://www.klarna.com/international/press/klarna-ai-assistant-handles-two-thirds-of-customer-service-chats-in-its-first-month/); Intercom reports resolution rate [snippet] — [Anthropic customer story](https://www.anthropic.com/customers/intercom); Copilot tracks acceptance, hide and latency [snippet] — [GitHub Blog](https://github.blog/ai-and-ml/github-copilot/evolving-github-copilots-next-edit-suggestions-through-custom-model-training/)
- Resolution-rate caveat: Intercom changed how the denominator is built, so figures from different periods may not be comparable [snippet, third-party] — [MyAskAI](https://myaskai.com/blog/how-to-improve-intercom-fin-resolution-rate)
- Staged rollout: offline, then dogfood, then a small-percentage A/B (Copilot) [snippet] — [GitHub Blog](https://github.blog/ai-and-ml/github-copilot/evolving-github-copilots-next-edit-suggestions-through-custom-model-training/). DoorDash's earlier practice was to ship to about 1% of users and review transcripts by hand [secondary] — [Grounded Hallucination](https://groundedhallucination.substack.com/p/how-doordash-tests-its-support-chatbot)
- Intercom keeps preview/test conversations out of reporting, so test traffic doesn't contaminate online metrics — [Intercom Help](https://www.intercom.com/help/en/articles/14077180-simulations-vs-batch-tests-vs-previews)

### Inferences
- For a contest demo with no real traffic, "production" means the demo sessions and teammate chats. The applicable pieces are: log every turn as a structured trace (message, classified intent, tool calls with returned data, code decision, final text, latency), tag test traffic, and do a short daily trace review. A/B and canary don't apply without users. A git tag or a feature flag per release is enough for rollback.
- A cheap stand-in for thumbs feedback: a 👍/👎 on bot messages written into the trace log. Treat it only as a sampling signal (Anthropic: sparse and self-selected).

### Gaps
- I found no primary source detailing canary/rollback thresholds for LLM assistants, thumbs-feedback rates, or a hallucination-rate metric definition at any of the named companies (not searched in depth because of budget).

---

## Q4. What would a contest jury find convincing as evidence of quality?

### Takeaway (inference, anchored to cited practice)
The evidence companies themselves use: a test set built from real conversations, labeled by named experts; pass rates **before and after** specific fixes; a failure taxonomy with counts; deterministic checks for anything numeric; consistency over repeated runs (pass^k); and, where a judge is used, its agreement with human labels. A single "accuracy 95%" without the test set and failure breakdown is the "vibe testing" Shopify rejects.

### Cited Findings
- Shopify reports judge-vs-human agreement as a number (kappa 0.61 vs a human 0.69) and before/after numbers for fixes (syntax validity about 93% to about 99%) — [Shopify Engineering](https://shopify.engineering/building-production-ready-agentic-systems)
- DoorDash's headline is a before/after on simulated hallucinations (about 90% reduction) [secondary] — [Grounded Hallucination](https://groundedhallucination.substack.com/p/how-doordash-tests-its-support-chatbot)
- Hamel: show "concrete results, such as issues caught before users saw them", and prefer a narrative of what changed and why over dashboards and composite scores — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Anthropic: report pass^k for customer-facing reliability — [Anthropic Engineering](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Yan: report confidence intervals. With n=200 and a 3% defect rate, the CI is ±2.4%, so state n alongside every rate — [eugeneyan.com](https://eugeneyan.com/writing/product-evals/)
- Klarna's reversal shows why a jury should be skeptical of a single efficiency metric — [CX Today](https://www.cxtoday.com/?p=70742)

### Inferences
- A convincing one-page eval report for us would contain:
  1. Test set size and where it came from (real teammate transcripts plus hand-written edge cases).
  2. A failure taxonomy table with counts.
  3. Regression suite pass rate over time, or before and after.
  4. pass^3 on the core flows.
  5. Red-team results: refusal of illegal or abusive requests, prompt injection inside product titles or reviews, wallet overspend attempts, each as pass/fail counts.
  6. Two or three "bug found → test added → fixed" stories.
- Be honest about n. With about 50-120 cases, report raw counts ("47/50") rather than percentages with false precision.

### Gaps
- I found no published contest-judging rubric for LLM assistants. This section is inference from industry practice.

---

## Q5. A concrete QA/QC process for our team (1-2 days)

### Takeaway (inference, every step tied to a cited practice)
The deadline is 03/12/2026 and today is 02/12/2026, so **Day 1 is the version that matters and Day 2 is optional**. The current process (a teammate chats and pastes transcripts) is already the right input; it just needs structure. Log traces, open-code them into a taxonomy, freeze each bug as a deterministic regression case, gate every change on the suite, and write up the numbers. Our architecture helps: because **code makes the decisions**, most checks can be deterministic, and a judge is needed only for phrasing and grounding.

### Cited Findings (anchors for each step)
- Start with 20-50 tasks from real failures and the manual checks you already run — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Open code, then axial code, with binary labels and one benevolent dictator — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Deterministic graders first, LLM judges only where human judgment is needed — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents); [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)
- Freeze external data for tests (Intercom's saved connector responses, DoorDash's mocked backend) — [Intercom Help](https://www.intercom.com/help/en/articles/14077180-simulations-vs-batch-tests-vs-previews); [Grounded Hallucination](https://groundedhallucination.substack.com/p/how-doordash-tests-its-support-chatbot)
- A simulated user for multi-turn flows — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents); [Shopify](https://shopify.engineering/building-production-ready-agentic-systems)
- Every failure becomes a permanent regression check, and the regression suite stays near 100% — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents); [Grounded Hallucination](https://groundedhallucination.substack.com/p/how-doordash-tests-its-support-chatbot)
- pass^k for consistency — [Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Synthetic queries are weaker for low-resource languages, so prefer real Vietnamese messages — [Hamel FAQ](https://hamel.dev/blog/posts/evals-faq/)

### Inferences: the process

**Existing assets to extend, not replace.** The repo already has `dataset/chat_eval.jsonl`, with 120 single-turn rows of the form `{"msg": ..., "expect": <label>}` (e.g. greet, refuse), plus `engine/src/momo_agent/eval.py` (which has `score()` and `chat()` functions) and retest tests in `engine/tests/`. That is an intent-level golden set. The gap is multi-turn flows and checks on decisions and phrasing.

**Roles (2-4 people)**
- **Benevolent dictator (1 person, the product owner):** gives the final pass/fail on any disputed trace and owns the taxonomy sheet (Hamel).
- **Tester/red-teamer (1 person, today's manual chatter):** generates transcripts from a scenario checklist rather than free-form chatting.
- **Fixer (1-2 people):** for every bug, writes the regression case *before* the fix, then fixes it.

**Artifacts (keep them minimal)**
1. **Trace log:** JSONL with one row per turn: session_id, user msg, Haiku intent and arguments, tool calls with the returned Shopee/Lazada and wallet data, code decision, final reply, latency, test/real flag. This replaces copy-pasted transcripts.
2. **Failure taxonomy sheet:** a spreadsheet with columns trace_id | open-code note | category (axial) | severity (S1 wrong money/price/product, S2 wrong flow or missed intent, S3 tone/length/format) | status | regression test id.
3. **Golden set:** extend `chat_eval.jsonl` with multi-turn cases. Each case holds frozen fixtures (recorded product/price/review JSON and wallet state), the conversation turns, and assertions on the *decision* (which product was recommended, the price shown, whether the wallet check ran, whether a refusal happened) plus, at most, one binary judge question about the phrasing ("does the reply state only prices present in the fixture?").
4. **Regression suite:** the golden set run by pytest/`eval.py` on every change, target 100%. Core flows also run 3 times each to report pass^3.
5. **Release checklist:** (a) regression suite 100%; (b) pass^3 on the core flows; (c) red-team set passes; (d) 10 fresh live chats reviewed by the dictator; (e) git tag the release so you can roll back.

**Day 1 (about 8 hours)**
- *0:00-0:30.* Turn on trace logging (or reuse whatever the engine already logs). Agree on severity levels.
- *0:30-2:30. Collect and open-code.* Gather the existing pasted transcripts plus a fresh **30-50 traces** from a scenario checklist that covers the dimensions product category × budget stated or not × follow-up type ("rẻ hơn", alternatives, reviews) × wallet sufficient/insufficient × @muasam/@taichinh/both × malformed or off-topic/abusive input. Write a one-line free-text note on each failure. Don't fix anything yet (Hamel: defer root cause).
- *2:30-3:15. Axial-code.* Group the notes into 5-10 categories and count them. Rank by severity × count.
- *3:15-6:30. Freeze and fix the top categories.* For each S1/S2 bug: freeze the inputs as a golden case, assert the decision in code, watch it fail, fix it, watch it pass. Wherever possible, check deterministically against the fixture: prices and numbers, product IDs, wallet math, which agent answered.
- *6:30-7:30. Red-team pass.* About 15-20 adversarial cases: prohibited-item requests (the existing "refuse" rows), prompt injection inside review text or product titles, attempts to make @taichinh approve an overspend, requests for live prices when data is stale. Each one is pass/fail.
- *7:30-8:00. Run the full suite 3 times.* Record the numbers as the "after" column.

**Day 2 (optional, about 4-8 hours)**
- A second round of **30-50 fresh traces** with the same open → axial coding, to check for saturation (are new categories still appearing?).
- A simulated-user script: Haiku plays a Vietnamese shopper with a goal drawn from a real transcript, run against frozen fixtures for 20-50 conversations, with deterministic end-state checks plus one binary judge. Hand-check about 20 of the judge's verdicts against the dictator's labels and report the agreement count. Don't claim the judge is validated: Hamel and Yan need 100-200 labels for that.
- Write the eval report (Q4 list).

**Cadence after the contest (if the project continues):** a short daily trace review during active development, the regression suite on every change, and fresh error analysis on 100+ traces every 2-4 weeks (Hamel).

**What to skip, and why**
- Skip off-the-shelf metrics and Likert scores (Hamel, Shopify).
- Skip A/B tests and canaries, which need traffic we don't have (Anthropic).
- Skip validated LLM judges for most criteria: they need 100-200 labels per failure mode, and our decisions are already deterministic.
- Skip LLM-generated test queries as the main source: Vietnamese is a low-resource case where synthetic data is less reliable (Hamel).

### Gaps
- The time estimates are my own judgment, not taken from any source.
- I did not inspect the contents of `eval.py` or the tests beyond function names, so how well they would fit multi-turn fixtures is unverified.
