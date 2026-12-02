# Methods for LLM shopping assistants: multi-turn state, clarify-vs-show, memory, evaluation

Scope: (1) carrying a vague product request plus later constraints across turns ("bình giữ nhiệt" ... "mẫu nào cũng được, tầm 100k"); (2) when to ask a clarifying question and when to show results, budget handling, and how many candidates to show; (3) within-session working memory vs long-term memory, and answering "what was I looking for?"; plus how to evaluate multi-turn assistants.

Each number is tagged **[verified]** when it was read in the paper or abstract itself, or **[snippet]** when it came only from a search-result summary and should be checked before it is quoted in the final report.

---

## Q1. Which approach is most robust for a small team (Claude Haiku + deterministic code): an explicit structured state the LLM updates each turn, raw history, or rule-based slot filling?

### Takeaway
No retrieved paper compares the three head to head on shopping. The evidence points toward a hybrid. Keep a small explicit state object (category, budget, must-haves, exclusions), have the LLM write the update each turn and have code validate it. Give the model that state together with the recent raw turns, not instead of them. The strongest result is that LLMs lose reliability when requirements arrive over several turns but not when they arrive consolidated: putting all constraints into one prompt recovers about 95% of single-turn performance. That favours re-stating a consolidated brief every turn. One independent memory study cautions against compressing away the raw history.

### Cited Findings

**Multi-turn degradation, and consolidation as the remedy**
- In "LLMs Get Lost in Multi-Turn Conversation" (Laban et al., Microsoft/Salesforce, ICLR 2026), performance across 15+ LLMs and six generation tasks drops by an average of 39% when a fully specified instruction is split into shards revealed over turns. The introduction puts it as about 90% to about 65%. The drop already appears in two-turn conversations and affects every model tested, from Llama-3.1-8B to Gemini 2.5 Pro. **[verified]** — [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1); [ICLR 2026 oral](https://iclr.cc/virtual/2026/oral/10009147)
- The loss is mostly unreliability rather than missing capability. Aptitude (90th-percentile performance) falls about 16%, while unreliability rises by an average of 112%. **[verified]** — [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1)
- **Concat** (the same shards given together in one prompt) reaches 95.1% of the fully specified score, so splitting the information is not what causes the drop; spreading it over turns is. **[verified]** — [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1)
- Mitigations (Table 2):

  | Setting | GPT-4o-mini | GPT-4o |
  |---|---|---|
  | Full | 86.8 | 93.0 |
  | Concat | 84.4 | 90.9 |
  | Sharded | 50.4 | 59.1 |
  | Recap | 66.5 | 76.6 |
  | Snowball | 61.8 | 65.3 |

  Recap means one final turn that restates every shard. Snowball means restating all earlier shards on every turn; the authors say it mitigates the degradation "by 15-20%", which is still well short of Full or Concat. **[verified]** — [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1)
- Setting temperature to 0 does not fix multi-turn unreliability, which stays around 30 (GPT-4o 29.7) even with both assistant and user at T=0. **[verified]** — [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1)
- The failure causes the authors name: overly verbose replies, proposing a final answer too early, making wrong assumptions about details that were never specified, and leaning on earlier (wrong) attempts. **[verified, abstract]** — [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1)
- The authors' advice to users is to start a new conversation with consolidated requirements rather than continue a derailed one. **[verified]** — [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1)
- A follow-up paper ("Intent Mismatch…", Feb 2026) puts a Mediator LLM in front of the assistant that rewrites user input into "explicit, well-structured instructions". It reports that this "significantly mitigates" multi-turn degradation, but the abstract gives no numbers. **[verified abstract, no numbers]** — [arXiv 2602.07338](https://arxiv.org/abs/2602.07338)
- A May 2026 paper ("Found in Conversation") reports recovering 92–100% of single-turn performance through self-distillation training. This requires training a model, so it is not applicable to an API-only Haiku setup. **[snippet]** — [arXiv 2605.24432](https://arxiv.org/pdf/2605.24432)

**LLMs as belief-state trackers**
- Hudeček & Dušek (SIGDial 2023) found that "for explicit belief state tracking, LLMs underperform compared to specialized task-specific models". However, LLMs "show ability to guide the dialogue to successful ending if given correct slot values", and this improves with access to the true belief state. **[verified, abstract; 2023-era models]** — [arXiv 2304.06556](https://arxiv.org/abs/2304.06556)
- Later LLM-based DST work raised joint goal accuracy (JGA) on MultiWOZ. The MultiWOZ versions and setups differ between papers, so these numbers are not comparable with each other:
  - LDST, a fine-tuned open model, went from 65.3% to 82.2% JGA in its zero-shot setting. **[snippet]** — [arXiv 2310.14970](https://arxiv.org/pdf/2310.14970)
  - FnCTOD casts DST as function calling. It reports a 5.6% average JGA gain for ChatGPT over the previous state of the art, and its fine-tuned 13B models beat ChatGPT. **[snippet]** — [arXiv 2402.10466](https://arxiv.org/html/2402.10466v4)
  - DST-as-SRP reports up to 90% fewer LLM calls than prompting slot by slot, plus strict JGA gains of +20% / +3% / +2% on MultiWOZ 2.1 / 2.4 / SGD. **[snippet]** — [arXiv 2409.15861](https://arxiv.org/html/2409.15861v1)
  - ParsingDST has the LLM parse the dialogue into a JSON update and lets code apply the update rules. It reports zero-shot gains over earlier in-context methods. **[snippet]** — [arXiv 2310.10520](https://arxiv.org/pdf/2310.10520v2)

**Query rewriting: turning context into a standalone query**
- An e-commerce product-QA RAG system uses a context-aware rewriter that turns the raw query plus history into a self-contained query. It reports about 99% on first-turn and about 96% on multi-turn queries, but the metric wording in the snippet was garbled. **[snippet, unverified]** — [arXiv 2508.01990](https://www.arxiv.org/pdf/2508.01990)
- Few-shot in-context-learning rewriting has been studied for low-resource conversational query rewriting, motivated by follow-up queries that are elliptical and depend on context. **[snippet]** — [arXiv 2502.15009](https://arxiv.org/pdf/2502.15009)
- One alternative builds intent into the retriever, which avoids the latency of a rewrite step. **[snippet]** — [arXiv 2509.19700](https://arxiv.org/pdf/2509.19700)
- Practitioner pattern (vendor blog, opinion): send the last few turns plus the new message to a small LLM to produce one standalone query, and keep the raw message as a fallback. — [Alhena blog](https://alhena.ai/blog/query-rewriting-before-retrieval-multi-turn-rag/)
- Instacart's "Intent Engine" layers LLM query understanding. It first uses context engineering with RAG, retrieving the top-K candidate categories and having an LLM re-rank them with injected Instacart context, and then fine-tunes to distil that knowledge into a model. **[snippet of primary blog]** — [Instacart tech blog](https://company.instacart.com/tech-innovation/building-the-intent-engine-how-instacart-is-revamping-query-understanding-with-llms)

**Industry guidance on curating context**
- Anthropic's guidance treats context as "a finite resource with diminishing marginal returns", because recall degrades as context grows ("context rot"). The goal is "the smallest possible set of high-signal tokens that maximize the likelihood of some desired outcome." **[verified]** — [Anthropic engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- The same post recommends **structured note-taking**: "the agent regularly writes notes persisted to memory outside of the context window", which "provides persistent memory with minimal overhead". It also recommends compaction (summarise near the limit) and just-in-time retrieval through lightweight identifiers. **[verified]** — [Anthropic engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

**Counter-evidence: compressed memory vs full history**
- The Mem0 paper reports 91% lower p95 latency, more than 90% token savings, and a 26% relative LLM-judge gain over OpenAI memory on LoCoMo, compared with full context. **[snippet; vendor-authored]** — [arXiv 2504.19413](https://arxiv.org/abs/2504.19413)
- An independent study contradicts this. Feeding the full history was more accurate than a Mem0-style fact memory on 2 of 3 benchmarks (LongMemEval, LoCoMo, PersonaMem v2), by about 33–35 points. Memory only became cheaper after roughly 10 turns at a context of about 100k. **[snippet]** — [arXiv 2603.04814](https://arxiv.org/html/2603.04814)

### Inferences
- These inferences are drawn from evidence on generation tasks, task-oriented dialogue and long-term memory, not from shopping-specific experiments.
- **Recommended pattern: an explicit brief plus a raw tail.** On every turn, give Haiku:
  1. A compact JSON "shopping brief", such as `{category, budget_min/max, must_have[], nice_to_have[], excluded[], brand_pref, open_questions[]}`. This is the Concat/Recap idea applied on every turn, at a cost of about 100 tokens.
  2. The last 4–8 raw turns.

  The brief removes the "spread over turns" penalty that Laban et al. measured. The raw tail guards against the large losses the independent Mem0 study found when only extracted facts are kept.
- **Let the LLM propose changes and let code apply them.** Hudeček & Dušek and ParsingDST suggest LLMs are weaker at producing the full belief state than at using a correct one. The robust split is:
  - The LLM emits a small delta each turn, such as `set budget_max=100000` or `add must_have="giữ nhiệt 12h"`.
  - Deterministic code merges the delta, checks types (prices as integers in VND), resolves "khoảng/tầm 100k" into a range, and refuses to store a value that does not appear in the user's text. That last check is the defence against hallucinated constraints.
- **Rules only for closed slots.** Pure rule-based slot filling handles closed slots well (prices, brands from a known list), but Vietnamese free-form needs break it. Use rules as the validator or normaliser, not as the parser.
- **Don't rely on raw history alone with Haiku.** Every model in Laban et al. degraded, and Laban recommends consolidation even to end users, so the state should not live only in history.
- **Use the brief to build the search query.** Each turn, generate a standalone search query from the brief (query rewriting), so retrieval never sees "mẫu nào cũng được".

### Gaps
- No retrieved study compares structured state, raw history and rules head to head in a shopping assistant, and none tests Claude Haiku.
- None of the DST JGA numbers were verified against full tables, and they mix MultiWOZ versions and fine-tuned with prompted setups.
- LangGraph's state and checkpointer documentation was not retrieved within budget. Neither were Walmart, Zalando, Alibaba, JD or Shopify engineering posts on conversational state.
- The e-commerce rewriter's 99% / 96% figures need checking against the paper.

---

## Q2. Known failure modes (context loss, over-asking, under-asking, hallucinated constraints, choice overload) and their mitigations; when to ask and how many results to show

### Takeaway
User studies in conversational product search agree on two points. Ask early, when intent is vague and results are diverse. Then switch to recommending, because each extra question and each extra turn lowers satisfaction. LLMs left to themselves tend to under-ask: they assume one interpretation and answer too early. The practical pattern is to ask at most one targeted question, only when the brief lacks something that splits the candidates, and otherwise show a small, diverse shortlist.

### Cited Findings

**When to ask and when to show (human-subject evidence)**
- **Ma, Zou, Aliannejadi, Kanoulas et al., "Ask or Recommend", CIKM 2024.** Wizard-of-Oz study: 196 participants; 904 conversations; 291 clarifying questions; 2,491 recommended items; on average 3.37 turns and 2.76 items per conversation. Products came from the Amazon search API. **[verified, read PDF]** — [Ma et al. 2024](https://pure.uva.nl/ws/files/292941595/3627673.3679875.pdf)
  - **Assistants ask early.** They asked a clarifying question 74.8% of the time after "Chitchat" turns and 9.68% after "Reveal" (the user stating needs), and less than 1% after "Interpret" or "Revise". **[verified]**
  - **Early questions find more targets.** The found-target rate when a question was asked fell by stage: 95.19% (Chitchat), 87.50% (Reveal), 66.67% (Interpret). Satisfaction followed the same pattern: 4.84, 4.59, 4.17 out of 5. Both differences were significant (p<0.05), so the evidence favours asking early. **[verified]**
  - **Recommending pays off later.** Recommendations made at later stages had found rates of 90.59%, 97.81% and 100% and satisfaction of 4.49, 4.96 and 4.86 for Reveal, Interpret and Revise, both higher than recommending early. **[verified]**
  - **Diverse results trigger questions.** Higher result-page diversity (nERR-IA@20) led to more clarifying questions. **[verified]**
  - **Questions help retrieval.** Asking increased the number of recommended and relevant products, and more fine-grained keywords per search helped. With 1, 2 or 3 keywords, the assistant recommended 2.57, 4.16 and 7.12 products, of which 1.24, 2.17 and 3.41 were relevant. **[verified]**
  - **Satisfaction falls with more questions and more waiting.** More clarifying questions (Fig. 5b covers only 0–2), more turns (3 to 5) and longer assistant "clarify" time all lowered satisfaction significantly. Longer conversations also lowered the hit rate of recommended items. **[verified]**
  - Caveats: the assistants were humans, not LLMs; the analysis is correlational; satisfaction sits near the ceiling (about 4.2–5.0); and the questions-vs-satisfaction plot spans only 0–2 questions.
- **Zou, Kanoulas & Liu, CIKM 2020** (online question-based product search). Users answered 11–21 clarifying questions on average, "but not many more than that". Some stopped early from fatigue or irrelevant questions. 12–17% of answers contradicted the target product (noisy answers). 66–84% found the system helpful. **[verified, abstract]** — [arXiv 2008.00279](https://arxiv.org/abs/2008.00279)
  - This seems to conflict with Ma 2024, but the setups differ. Zou's questions were cheap yes/no attribute questions in a dedicated question-based system. Ma's were free-text chat, where each question costs a turn. In a chat assistant, Ma's "fewer is better" is the closer analogue.
- **Zou et al. 2022** (web search, lab study with 89 participants). Good clarifying questions improved performance and satisfaction; off-topic ones disturbed users. The authors conclude that always asking is risky. **[snippet]** — [Zou et al. 2022](https://irlab.science.uva.nl/wp-content/papercite-data/pdf/zou2022asking.pdf)
- **Rahmani et al. 2024.** Specific clarifying questions are more useful than generic ones, and the question's subjectivity and tone matter. **[snippet]** — [arXiv 2402.01934](https://arxiv.org/abs/2402.01934v1)

**LLM behaviour: under-asking by default**
- **Zhang et al., ICLR 2025 ("Modeling Future Conversation Turns").** LLMs tend to presuppose a single interpretation of an ambiguous request. Training preferences on simulated future turns gave +5% F1 and +3% accuracy at deciding when to ask versus answer directly. The abstract gives no base over-ask or under-ask rates. **[verified, abstract]** — [arXiv 2410.13788](https://arxiv.org/abs/2410.13788)
- **CLAMBER (2024).** LLMs fail to ask high-quality clarifying questions because they cannot judge their own knowledge boundaries. **[snippet]** — [arXiv 2405.12063](https://arxiv.org/pdf/2405.12063)
- **Active Task Disambiguation (2025).** Zero-shot prompted clarifying questions are less efficient than questions chosen by explicitly estimating their utility (information gain). **[snippet]** — [arXiv 2502.04485](https://arxiv.org/pdf/2502.04485)
- **RegretBench (2026)** treats clarification as a policy decision under hidden intent, penalising both always-ask and never-ask. Its metrics were not retrieved. **[snippet]** — [arXiv 2607.21143](https://arxiv.org/pdf/2607.21143)
- Laban et al. list two failure modes of their own: premature final answers and wrong assumptions about details that were never specified. **[verified]** — [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1)

**How many results to show (choice overload)**
- **Chernev, Böckenholt & Goodman 2015** (meta-analysis of 99 observations, N=7,202). Choice overload is significant once four moderators are accounted for: choice-set complexity, decision-task difficulty, preference uncertainty and decision goal. **[snippet of abstract]** — [Kellogg](https://www.kellogg.northwestern.edu/faculty/research/detail/2015/when-product-assortment-leads-to-choice-overload-a-conceptual)
- This is contradicted by Scheibehenne et al. 2010 (63 conditions), which found a mean effect "virtually zero" with high variance between studies. The debate is ongoing. **[snippet]** — [Scheibehenne et al. 2010](https://abcwest.cogs.indiana.edu/pmwiki/pdf/scheibehenne.options.2010.pdf)
- Ma 2024 observed an average of 2.76 recommended items per conversation (range 1–30) in a human-assisted chat. **[verified]** — [Ma et al. 2024](https://pure.uva.nl/ws/files/292941595/3627673.3679875.pdf)

**Industry signals (vendor-reported)**
- Amazon says Rufus was used by more than 250M customers in a year and that Rufus users are 60% more likely to complete a purchase. This is a correlational vendor statistic, not an A/B result. **[snippet]** — [About Amazon](https://www.aboutamazon.com/news/retail/amazon-rufus?afsrc=1)
- Rufus routes queries to different models through Bedrock and calls live tools for price and availability. AWS's shopping-tools page lists Nova, Claude Sonnet and an in-house model. **[snippet]** — [AWS ML blog](https://aws.amazon.com/blogs/machine-learning/how-rufus-scales-conversational-shopping-experiences-to-millions-of-amazon-customers-with-amazon-bedrock)
- IEEE Spectrum reports Rufus was trained on catalogue, review and community-Q&A data. **[snippet]** — [IEEE Spectrum](https://spectrum.ieee.org/amazon-rufus)
- Amazon's COSMO is an LLM-built commonsense knowledge graph of why people buy things. In a secondary account, about one third of the search-buy candidate explanations passed a typicality filter. Its link to Rufus is unconfirmed by Amazon. **[snippet, secondary]** — [ByteByteGo](https://blog.bytebytego.com/p/how-amazon-uses-llms-to-recommend)

### Inferences
- **Ask-once-then-show policy, run by code rather than left to the LLM:**
  - **Ask** only if the brief has no category, or the candidate set is highly diverse on an attribute that splits it (Ma's diversity signal). Examples: price spread over 5x, or two clearly different sub-types such as a mug-style vs a bottle-style thermos.
  - **Show** otherwise.
  - **Cap** at one question per need. After the user answers, or says "mẫu nào cũng được", always show results.
  - **Write specific questions with options** (Rahmani), for example "Bạn cần loại ~350ml mang đi làm hay ~1L đi dã ngoại?", not "Bạn cần gì thêm?".
- **Mitigations for each failure mode:**
  - **Under-asking or premature answers:** use the code gate above instead of trusting Haiku's judgement, since CLAMBER and Zhang et al. show LLMs misjudge when to ask.
  - **Over-asking:** the hard cap, and never ask about something already in the brief.
  - **Hallucinated constraints:** every brief field must trace back to a user utterance (validator). Surface the brief back to the user ("Đang tìm: bình giữ nhiệt, ~100k") so mistakes are visible and correctable.
  - **Context loss:** the brief plus the raw tail (Q1).
- **Budget handling (inference only; no paper retrieved).** Turn "tầm 100k" into a soft band, around ±20–30%, as a hard filter with a wider fallback band. Rank in-band items by fit first and price second. When nothing is in band, say so explicitly and show the closest items, rather than silently dropping the constraint.
- **Shortlist size (inference).** Show about 3–5 diverse items. This rests on Ma's 2.76-item mean and on the choice-overload moderators (preference uncertainty is high for vague shoppers, which strengthens overload), rather than on a measured optimum.

### Gaps
- No retrieved study gives an optimal shortlist size for chat shopping, or a tested budget-band width.
- No LLM-based (rather than human-wizard) shopping user study measured clarify-vs-show satisfaction.
- No over-ask rate was found for Claude or other frontier models in shopping.
- Walmart, Zalando, Alibaba, JD and Instacart A/B results on clarification were not retrieved within budget.
- The Zou 2020 and Ma 2024 settings differ too much to reconcile "11–21 questions OK" with "fewer questions = higher satisfaction" directly.

---

## Q3. Concrete numbers on memory (within-session vs long-term, "what was I looking for?") and on evaluating multi-turn assistants

### Takeaway
Long-term memory benchmarks show that even commercial assistants lose about 30% accuracy recalling facts across sessions, and that the results depend heavily on design (how memory is granulated, indexed and queried by time). Within a single shopping session that problem is avoidable: "what was I looking for?" should be answered by reading the explicit brief, not by retrieval. For evaluation, the field's standard is now simulated users plus pass^k consistency (τ-bench), plus shopping-specific suites such as ShoppingBench, on which the best models solve fewer than half the tasks.

### Cited Findings

**Long-term memory benchmarks**
- **LongMemEval (ICLR 2025).** 500 questions testing five abilities: information extraction, multi-session reasoning, temporal reasoning, knowledge updates and abstention. Commercial chat assistants and long-context LLMs show "a 30% accuracy drop on memorizing information across sustained interactions". The proposed fixes are session decomposition for value granularity, fact-augmented key expansion for indexing, and time-aware query expansion. The abstract reports gains without numbers. **[verified, abstract]** — [arXiv 2410.10813](https://arxiv.org/abs/2410.10813)
  - Critiques: the filler sessions are drawn from other datasets, so models may succeed on stylistic cues, and some categories are small (for example, 30 preference questions). **[snippet]** — [ConvoMem, arXiv 2511.10523](https://arxiv.org/pdf/2511.10523)
  - Headline memory-system scores on LongMemEval can rest on lenient recall metrics; one system's 96.6% claim was criticised on these grounds. **[snippet]** — [arXiv 2604.21284](https://arxiv.org/pdf/2604.21284)
  - ConvoMem's title argues that "your first 150 conversations don't need RAG": full context suffices at small scale. **[snippet, title only]** — [arXiv 2511.10523](https://arxiv.org/pdf/2511.10523)
- **LoCoMo.** Conversations average about 300 turns and 9K tokens, spanning up to 35 sessions. Long-context LLMs and RAG "still substantially lag behind human performance"; the abstract gives no number. **[verified, abstract]** — [arXiv 2402.17753](https://arxiv.org/abs/2402.17753)
- **Mem0.** The vendor's page reports 92.5 on LoCoMo (1,540 questions) at about 6,956 tokens per call, against 25,000+ for full context. This is vendor-reported. An independent study found full history more accurate on 2 of 3 benchmarks by about 33–35 points (see Q1). **[snippet]** — [mem0.ai/research-3](https://mem0.ai/research-3); [arXiv 2603.04814](https://arxiv.org/html/2603.04814)

**Production memory designs**
- **ChatGPT** uses two layers:
  - **Saved memories:** explicit facts the user asked it to remember. They persist when a chat is deleted, are user-editable, and are injected into context.
  - **Reference chat history:** insights gathered from past chats.

  Newer help pages describe a "continually updated synthesis" of past chats. Temporary chats neither read nor write memory. Internal retrieval mechanics are undocumented. **[snippet of OpenAI primary pages]** — [OpenAI blog](https://openai.com/blog/memory-and-new-controls-for-chatgpt); [Memory FAQ](https://help.openai.com/en/articles/8590148-memory-faq); [Reference saved memories](https://help.openai.com/en/articles/11146739-how-does-reference-saved-memories-work)
- **Anthropic** names three techniques for long-horizon agents: compaction, structured note-taking (persisted outside the context window), and sub-agents that return condensed summaries. **[verified]** — [Anthropic engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

**Evaluating multi-turn assistants**
- **τ-bench** (Sierra, ICLR 2025) uses an LLM-simulated user, tools and domain policy, and checks the final database state. GPT-4o function calling reached about 61% pass^1 on retail and about 35% on airline. Consistency is poor: pass^8 is below 25% on retail. **[snippet of paper abstract]** — [arXiv 2406.12045](https://export.arxiv.org/pdf/2406.12045)
  - The leaderboard has Claude 3.5 Sonnet (Oct 2024) at 69.2% retail and 46.0% airline. Sources conflict on GPT-4o airline (35.2% vs 42.0%). **[snippet]** — [tau-bench repo](https://github.com/sierra-research/tau-bench)
  - The repo now points to τ³-bench, which fixes tasks in the retail and airline domains, so old and new scores are not comparable. **[snippet]** — [tau-bench repo](https://github.com/sierra-research/tau-bench)
- **τ²-bench** (June 2025) is a dual-control environment where both agent and user act. It finds "significant performance drops when agents shift from no-user to dual-control". Its user simulator is constrained by tools and observable state to improve fidelity. **[verified abstract, no numbers]** — [arXiv 2506.07982](https://arxiv.org/abs/2506.07982)
- **ShoppingBench** (AAAI 2026): 3,310 instructions covering product finding, knowledge, multi-product sellers, and coupons with budgets. GPT-4.1 succeeds on fewer than half the tasks, and a fine-tuned Qwen3-4B is competitive with it. A competing benchmark notes that it has no task-validation step. **[snippet]** — [arXiv 2508.04266](https://arxiv.org/abs/2508.04266v3); [EComAgentBench critique](https://arxiv.org/html/2606.17698)
- **Laban et al.** built a "sharded" simulation from about 200k simulated conversations. This is a cheap recipe for any team: take a fully specified test request, split it into shards, have a simulated user reveal one shard per turn, and compare against the single-turn version. It reports two metrics, aptitude (90th percentile) and unreliability (90th minus 10th percentile). **[verified]** — [arXiv 2505.06120](https://arxiv.org/html/2505.06120v1)

### Inferences
- **Within the session, answer from state, not retrieval.** "Hồi nãy tôi tìm gì?" should be answered from the brief: the category plus constraints plus any shortlist already shown. The brief is short and exact, while retrieval adds the recall losses LongMemEval measures.
- **Long-term memory is optional for a contest-scale product.** If added, follow ChatGPT's split:
  - a few explicit, user-visible, editable facts (preferred brands, budget habits, sizes);
  - plus "last search" briefs stored per session.

  Do not adopt automatic free-form memory. The independent Mem0 study and the LongMemEval critiques show that accuracy depends heavily on design and that the benchmarks are fragile.
- **A cheap eval harness for a small team:**
  1. Write about 30–50 shopping scenarios with a hidden target and constraints, for example "bình giữ nhiệt, ≤120k, giữ nóng ≥6h, không cần thương hiệu".
  2. Shard each one in the Laban style: a vague first turn, with constraints added later.
  3. Simulate the user with an LLM and run each scenario k times (τ-bench pass^k).
  4. Score with code:
     - Final brief: do the fields match the hidden constraints?
     - Hallucinated constraints: any brief field the simulated user never said.
     - Shortlist: does it contain an in-budget match?
     - Questions: number asked, never more than one before results are shown.
     - Turns to the first result.
  5. Compare full-spec single-turn runs against sharded runs to measure the multi-turn gap directly.

### Gaps
- MemGPT/Letta, LangGraph's memory store and checkpointer, and the original WebShop numbers were not retrieved within the research budget.
- None of the memory papers examined within-session shopping recall specifically.
- No retrieved study measured the multi-turn degradation for Claude Haiku specifically.
- Exact τ²-bench drop figures and the size of LongMemEval's design-choice gains were not obtained, because the abstracts give no numbers.
- Amazon's internal shopping benchmarks (for example, those used for Rufus) were not found in public sources.
