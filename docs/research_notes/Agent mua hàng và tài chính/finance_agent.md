# Finance agent for a Vietnamese group-chat shopping assistant: frameworks, defaults, decision logic, use cases (research cut-off 2026-11-29)

Scope: what the finance agent should do inside the team's decided architecture (a group-chat bot with shopping, recommendation and finance agents). The central question is how it answers "is this worth it / affordable for ME" and "tại sao agent tài chính quyết định món hàng đó đáng mua?". User financial data is simulated.

This file builds on `../Kiểm chứng ý tưởng MoMo Tech Contest/budget_spending_pain.md`, cited below as **[prior notes]**. That file already covers the e-commerce size, impulse and regret papers, VNPAY BNPL self-reports, the MoMo Ví Trả Sau terms, the MoMo budget alerts and the UOB/Decision Lab figures. Those figures are not re-searched here.

Tag legend (same as the prior notes):
- **[primary]**: the publisher's own page or the original paper, which I opened.
- **[secondary]**: a news or aggregator report, which I opened.
- **[snippet, not opened]**: the figure comes only from a search-result summary. Treat it as unverified until someone opens the page.

Only five pages were opened in this round: the MoMo 6-jars blog, momo.vn/tui-than-tai, the MoMo app-comparison blog, the CFPB BNPL newsroom release, and the NSO Q3/2026 labour release. The VIR/Visa article was also opened.

Labels used inside the notes:
- **"Proposed, uncalibrated"** marks a default number the team would have to pick. It is not a sourced number.
- **"Design"** marks a design suggestion, which is an inference.

---

## Q1. Budgeting and saving frameworks: their numbers, and which fit young Vietnamese earners

### Takeaway
The **6 jars ("6 chiếc lọ", 55/10/10/10/10/5)** is the framework Vietnamese banks and fintechs actually teach. It already appears in MoMo's own "Phân Bổ Lương" tool alongside **50/30/20** and **80/20**. So the agent should speak in jars and should not invent a new framework.

Vietnamese sources themselves admit the 55% essentials jar breaks for new workers in big cities. They also put family support ("hỗ trợ người thân") in the 5% giving jar, which is unrealistic for "gửi tiền về quê". The agent therefore needs an adaptive split, not a fixed one.

The numeric guardrails commonly quoted in English (36% DTI, 3–6-month emergency fund) are **weaker than folklore suggests**:
- The CFPB's 43% DTI cap applied to mortgages and was replaced by a price-based test in 2020.
- I could not confirm that the CFPB itself prescribes "3–6 months".

### Cited Findings
**6 jars / JARS (T. Harv Eker), as taught in Vietnam**
- MoMo's blog (14 Oct 2026) lists the jars as follows. — [MoMo blog](https://www.momo.vn/blog/phuong-phap-6-chiec-lo-tai-chinh-c181dt1615) [primary]

  | Jar | Name | Share |
  |---|---|---|
  | 1 | Thiết yếu (essentials) | 55% |
  | 2 | Đầu tư (investment) | 10% |
  | 3 | Tiết kiệm & quỹ dự phòng (savings and emergency fund) | 10% |
  | 4 | Giáo dục (education) | 10% |
  | 5 | Hưởng thụ (enjoyment) | 10% |
  | 6 | Cho đi (giving) | 5% |

  - The examples use incomes of 10, 20 and 30 million VND.
  - Essentials include rent, utilities and children's tuition.
  - **Family support is placed in the giving jar**: "Hỗ trợ người thân hoặc bạn bè khi cần thiết."
  - For high living costs (new workers, big cities), the blog says to cut unnecessary spending, temporarily adjust the other jars and prioritise the emergency fund.
  - For low income, the giving jar may be reduced.
- Another Vietnamese source states explicitly that the fixed split is hard at low income or in expensive cities, where essentials easily exceed 55%, and suggests starting with smaller percentages. — summary of the [MoMo blog](https://www.momo.vn/blog/phuong-phap-6-chiec-lo-tai-chinh-c181dt1615) [primary, consistent with the above]
- The jar names and order are **inconsistent across Vietnamese sources**:
  - Topi calls jar 4 "tự do tài chính" (financial freedom). — [Topi](https://topi.vn/quy-tac-6-chiec-lo.html) [snippet, not opened]
  - Home Credit calls jar 3 education and jar 4 enjoyment. — [Home Credit](https://www.homecredit.vn/blog/quy-tac-6-chiec-lo-tai-chinh) [snippet, not opened]
  - VPBank and Simplize also publish versions. — [VPBank](https://www.vpbank.com.vn/bi-kip-va-chia-se/retail-story-and-tips/savings-category/quy-tac-6-chiec-lo) [snippet, not opened]
- **MoMo already ships the frameworks as a tool.** Its "Phân Bổ Lương" (salary allocation) supports **50/30/20, 6 jars (JARS) and 80/20**. — [MoMo app-comparison blog, 14 Oct 2026](https://www.momo.vn/tai-chinh/blog/app-quan-ly-chi-tieu-5166) [primary]; [MoMo 6-jars blog](https://www.momo.vn/blog/phuong-phap-6-chiec-lo-tai-chinh-c181dt1615) [primary]
- MoMo's 6-jars blog describes 50/30/20 as essentials / personal needs / savings and investment, suited to people who want a simpler plan. — [MoMo blog](https://www.momo.vn/blog/phuong-phap-6-chiec-lo-tai-chinh-c181dt1615) [primary]
- Timo (a digital bank) also uses a jar-based budgeting approach, but it tracks only Timo transactions. — [MoMo app-comparison blog](https://www.momo.vn/tai-chinh/blog/app-quan-ly-chi-tieu-5166) [primary; written by a competitor]

**Debt-to-income (DTI) / debt service**
- The CFPB's Qualified Mortgage rule generally required **DTI ≤ 43%** (2013). The 2020 General QM final rule **replaced the 43% DTI limit with a price-based limit**. This is a US mortgage rule, not a consumer-spending rule. — [CFPB 2013 explainer](https://files.consumerfinance.gov/f/201309_cfpb_ability-to-repay-rule_what-it-means-for-consumers.pdf) [snippet, not opened]; [CFPB General QM final rule, Dec 2020](https://files.consumerfinance.gov/f/documents/cfpb_atr-qm-general-qm-final-rule_2020-12.pdf) [snippet, not opened]
- The **"36%" figure** is a lender or planner rule of thumb. **No CFPB source for it was found.**
- Vietnam:
  - VIB says a high DTI is a risk-warning sign but gives **no threshold**. — [VIB](https://www.vib.com.vn/vn/cam-nang/vay/vay-the-chap/dti-trong-ngan-hang-la-gi) [snippet, not opened]
  - **No SBV DSR ceiling for consumer loans was found.**
  - The SBV has proposed raising finance companies' per-customer consumer-loan cap from **100M to 400M VND**. This is a cap on outstanding balance, not a DSR. — [Thời báo Tài chính VN](https://thoibaotaichinhvietnam.vn/ngan-hang-nha-nuoc-de-xuat-tang-han-muc-cho-vay-tieu-dung-gap-4-lan-len-400-trieu-dong-186202.html) [snippet, not opened]

**Emergency fund**
- "3–6 months of living expenses" is the common benchmark (Chase: "typically ... three to six months"). — [Chase](https://www.chase.com/personal/banking/education/budgeting-saving/cash-buffer) [snippet, not opened]
- The CFPB's own pages frame the target as depending on circumstances (job stability, dependents, past unexpected expenses) rather than a fixed number. Secondary sites conflict on what the CFPB "recommends". — [CFPB blog](https://www.consumerfinance.gov/about-us/blog/preparedness-means-rebuilding-toward-brighter-future-emergency-savings) [snippet, not opened]; [Remitly glossary](https://www.remitly.com/financial-glossary/emergency-fund) [snippet, not opened]
- Vietnam: UOB reports that **57%** of Vietnamese say they have 3–6 months of expenses saved, and **8 in 10** save more than 10% of monthly income. These are self-reports with no stated sample. — [prior notes, Q2]

**Mental accounting / labelled pots (the evidence behind jars)**
- Soman & Cheema field experiment, India:
  - 146 low-income households over 15 weeks; earmarked savings were sealed weekly in envelopes.
  - Splitting the amount into **two envelopes instead of one raised savings**: about 269 vs 373 rupees at the low target, and about 211 vs 456 at the high target, as given in the WEF summary.
  - — [Russell Sage / JMR supplementary](https://www.russellsage.org/sites/default/files/u137/jmr-C-s014-s021-online.pdf) [snippet, not opened]; [Rotman](https://rotman.utoronto.ca/Connect/Rotman-MAG/IdeaExchange/Dilip-Soman) [snippet, not opened]
- Uganda: 861 refugee households receiving cash transfers. **Labelled envelopes** were associated with higher savings and income, with larger effects among households that kept using them. — [IZA conference paper 2025](https://conference.iza.org/GLMLIC_BREAD_Conference_2025/wicker_t36233.pdf) [snippet, not opened]

### Inferences
- **Design:** Use the 6 jars as the user-facing vocabulary, because it is familiar in Vietnam and MoMo already supports it. Internally, collapse it to the three buckets the purchase check needs:
  - **Needs** = jar 1.
  - **Wants** = jar 5, optionally plus jar 4.
  - **Protected** = jars 2 and 3 (savings and investment).
  - Family support should be a **fixed obligation inside needs**, not the 5% giving jar.
- **Proposed, uncalibrated default for a new HCMC/Hà Nội earner:** start from the user's real essentials share rather than 55%.
  - Example: needs 60–65%, wants 10–15%, savings 10–20%, family 0–15% as declared.
  - Rent alone can be about 30% of income; see Q2.
- **Guardrails to use, labelled as rules of thumb rather than law (proposed):**
  - Total monthly debt payments (BNPL + installments) ≤ about 20–30% of take-home pay.
  - BNPL outstanding ≤ 1 month of the wants budget.
  - Emergency-fund target of 3 months of essentials for salaried users, more for irregular income.
  - The agent should say "rule of thumb", never "regulation".

### Gaps
- **Not searched:**
  - The original source of 50/30/20 (Elizabeth Warren's *All Your Worth*) is commonly attributed but not verified here.
  - 70/20/10, pay-yourself-first, and zero-based budgeting (YNAB's method).
  - SBV financial-literacy materials, and Vietnamese financial educators (e.g. Phạm Thành Long).
- **No Vietnamese lender DSR threshold** and no SBV guidance on BNPL as a share of income was found.
- **The CFPB's exact emergency-fund wording** was not confirmed.

---

## Q2. Vietnam numbers to calibrate defaults (income, salaries, rent, savings, BNPL, minimum wage)

### Takeaway
Calibrate on **NSO wage-worker income**:
- About **10.1M VND/month** nationally.
- **11.2M VND** urban.
- **9.2M VND** rural.
- These are 9-month 2026 averages.

New-graduate offers mostly fall in **6–12M VND** (IT about 10–15M). A basic HCMC room costs **2–6M VND**, so rent alone can be **20–40% of a new graduate's pay**.

Over 60% of employment is informal and youth (15–24) unemployment is about 9%. So **irregular income is a mainstream case, not an edge case**.

**No source** was found for income by age, rent share, remittance share, or youth BNPL delinquency.

### Cited Findings
**Income (NSO / Cục Thống kê, released 3 Oct 2026)**
- **All workers:**
  - **Q3/2026: 9.2M VND/month**, +9.9% YoY.
  - **9 months 2026: 9.1M VND/month**.
  - By gender, 9 months: men 10.2M, women 7.8M.
  - By area, 9 months: urban 10.7M, rural 8.0M.
  - — [NSO press release](https://www.nso.gov.vn/tin-tuc-thong-ke/2026/10/thong-cao-bao-chi-ve-tinh-hinh-lao-dong-viec-lam-quy-iii-va-9-thang-nam-2026/) [primary]. Note: a search summary attributed the gender/area split to Q3 alone, but the page gives it for 9 months.
- **Wage workers ("lao động làm công hưởng lương"), 9 months 2026:**
  - **10.1M VND/month**.
  - Men 10.6M, women 9.6M.
  - **Urban 11.2M**, rural 9.2M.
  - — same [NSO release](https://www.nso.gov.vn/tin-tuc-thong-ke/2026/10/thong-cao-bao-chi-ve-tinh-hinh-lao-dong-viec-lam-quy-iii-va-9-thang-nam-2026/) [primary]
- **Youth unemployment (15–24), Q3/2026:** **9.07%** (urban 12.49%). — same [NSO release](https://www.nso.gov.vn/tin-tuc-thong-ke/2026/10/thong-cao-bao-chi-ve-tinh-hinh-lao-dong-viec-lam-quy-iii-va-9-thang-nam-2026/) [primary]
- **Informal employment, Q3/2026:** **60.6%**; services 52.7%. — same [NSO release](https://www.nso.gov.vn/tin-tuc-thong-ke/2026/10/thong-cao-bao-chi-ve-tinh-hinh-lao-dong-viec-lam-quy-iii-va-9-thang-nam-2026/) [primary]
- **No breakdown by age, or for Hà Nội / TP.HCM**, is in the NSO release. — same [primary]
- **Enterprise wage (a different scope):** Cục Tiền lương và BHXH (Bộ Nội vụ) estimates the average 2025 wage at **9.76M VND/month** (+11%). This covers enterprise employees, so do not mix it with the NSO figures. — [VietnamNet EN](https://vietnamnet.vn/en/average-tet-bonus-rises-to-8-69-million-vnd-per-worker-2488044.html) [snippet, not opened]
- **Household income structure:** wages are **57.4%** of household income (Khảo sát mức sống dân cư 2025, as cited by a MoMo blog). — [search summary via MoMo blog](https://www.momo.vn/blog/quan-ly-chi-tieu-ca-nhan-la-gi-bi-quyet-giup-ban-c181dt2570) [snippet, not opened]

**New-graduate salaries (2026)**
- **By field:** IT about 10–15M, economics about 6–8M (a Joboko report, as relayed). — [huongnghiep360](https://huongnghiep360.com/en/news/luong-sinh-vien-moi-ra-truong-2026-theo-nganh) [snippet, not opened]
- **UEH (ĐH Kinh tế TP.HCM) class of 2025:** 97% employed within a year, and **72% earn over 9M VND/month**. This is a top university, so the figure is biased upward. — [PLO](https://plo.vn/72-sinh-vien-dai-hoc-nghin-ti-o-tphcm-co-thu-nhap-hon-9-trieuthang-sau-tot-nghiep-post891917.html) [snippet, not opened]
- **Logistics:** new graduates earn 10–34M VND depending on role (Navigos). — [VietnamPlus](https://www.vietnamplus.vn/muc-luong-nganh-logistics-cho-sinh-vien-moi-ra-truong-la-bao-nhieu-post1114529.vnp) [snippet, not opened]

**Rent**
- A small HCMC room with basic furniture costs **2–6M VND/month** depending on district. Thủ Đức is a cheaper "buffer zone" for students and young workers. — [Báo Pháp luật, early 2026](https://baophapluat.vn/o-gan-trung-tam-hay-ra-thanh-pho-thu-duc-thue-phong-tro-dau-toi-uu-chi-phi-hon.html) [snippet, not opened]

**Minimum wage**
- **Nghị định 293/2025/NĐ-CP**, effective **1 Jan 2026**. Monthly minimums by region:

  | Region | Monthly minimum (VND) |
  |---|---|
  | Vùng I | 5,310,000 |
  | Vùng II | 4,730,000 |
  | Vùng III | 4,140,000 |
  | Vùng IV | 3,700,000 |

  - This is about +7% on the previous level. — [Thư viện Pháp luật](https://thuvienphapluat.vn/lao-dong-tien-luong/muc-luong-toi-thieu-vung-2026-la-bao-nhieu-54177.html) [snippet, not opened]; [LuatVietnam](https://luatvietnam.vn/tin-van-ban-moi/chinh-thuc-tang-luong-toi-thieu-vung-cao-nhat-350000-dong-tu-01-01-2026-186-105235-article.html) [snippet, not opened]
- **Conflict or update:** **Nghị định 399/2026/NĐ-CP** (signed 2 Nov 2026, effective **1 Jan 2027**) references 293/2025. The new amounts were not extracted, so the 293 figures may expire one month after the demo. — [Chính phủ PDF](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/11/399_2026_nd-cp_02112026_6-signed.signed.pdf) [snippet, not opened]

**Tết**
- Average **Tết 2026** bonus is **8.69M VND/person** (+13%), from more than 50,000 enterprises. Finance and insurance average about 1.97 months' pay. — [VietnamNet EN](https://vietnamnet.vn/en/average-tet-bonus-rises-to-8-69-million-vnd-per-worker-2488044.html) [snippet, not opened]; [LSVN](https://lsvn.vn/thuong-tet-nam-2026-binh-quan-dat-8-69-trieu-dong-a169172.html) [snippet, not opened]
- This is Tết 2026 data. **Tết 2027 data is not yet official.** — [Techcombank](https://techcombank.com/thong-tin/blog/thuong-tet-nguyen-dan) [snippet, not opened]
- Lì xì is described as a burden for many people, with "đòi lì xì" over social media. This is a feature story with no figures. — [Tiền Phong số Tết 2026](https://tienphong.vn/epaper/2026/TP-38-39/12/) [snippet, not opened]

**Savings, debt and BNPL (from the prior notes, not re-searched)**
- UOB: 8 in 10 save more than 10%, 57% hold 3–6 months of expenses, and 77% of Gen Z say social pressure makes saving harder.
- VNPAY via 24hMoney: about 60% of young people hold at least one consumer loan, and 25% often forget or pay late.
- MoMo Ví Trả Sau: 33k VND for each month with a transaction, a 21% late fee at 15 or more days overdue, and a limit of 1–20M VND.
- — all from the [prior notes], Q2 and Q3.
- **Consumer and living-expense credit** is about **2.8–2.9 quadrillion VND, 21% of total credit** (end-2023). — [VCCI](https://vcci.com.vn/en/news/cho-vay-tieu-dung-da-noi-nhung-con-vuong-truoc-kho-sau) [snippet, not opened]

**Visa "Gen Z Decoded" (caveat for the prior notes)**
- The "2 in 3 pursue financial goals" figure comes from about **560 Gen Z respondents across 14 markets**, fielded late 2024. The Vietnam sample size is not given. — [VIR, 5 Sep 2025](https://vir.com.vn/gen-z-is-reshaping-money-management-in-vietnam-135892.html) [secondary]

### Inferences
- **Proposed, uncalibrated persona defaults.** These are for simulated data; the team should state they are illustrative.

  | Persona | Monthly income | Rent | Family support | Income pattern |
  |---|---|---|---|---|
  | A. University student, HCMC | 3–5M (allowance plus part-time work) | 1.5–2.5M, shared | None | Irregular |
  | B. New graduate, HCMC | 9–11M (NSO urban wage 11.2M; UEH more than 9M) | 3–4M | 1–2M | Salary on a fixed payday |
  | C. Freelancer or KOC | 6–20M, variable (fits the 60.6% informal share) | 3M | Optional | No fixed payday; use the 3-month income minimum as "income" |

  - There is no source for persona A's income figures. They are an assumption.
- **Rent share:** for persona B, 3.5M ÷ 11.2M ≈ **31% on rent alone**. Add food and transport, and essentials are probably 55–70%. This is why the fixed 55% jar fails, and it is consistent with MoMo's own caveat (Q1).
- **Tết is a predictable spike in both income and spending.** A bonus near one month's pay arrives at the same time as lì xì, travel and gifts, which makes it a good scripted use case (Q6).

### Gaps
- **No 2025–2026 income figure by age** (e.g. 22–27) or for HCMC vs Hà Nội specifically.
- **No survey of rent as a share of income for young urban workers.**
- **VietnamWorks entry-level pay.** A search summary said that among 1,600+ graduates, 72% of entry jobs pay US$251–500 (about 5.7–11.4M VND), with the year unclear. The summary did not say which page this came from, so treat it as unsourced.
- **No figure on the share of income that young people send home** ("gửi tiền về quê"). Searches returned nothing quantitative.
- **No youth or BNPL delinquency or NPL rate** from the SBV, CIC or providers (the same gap as the prior notes).
- **The Decree 399/2026 amounts** were not extracted.
- **No average lì xì spend per person** was found.

---

## Q3. Decision logic: why the finance agent judges an item "đáng mua" for ME

### Takeaway
The finance agent should **not** judge whether a product is good. That is the recommendation agent's job. It judges **whether this purchase, at this price and with this payment method, fits this user's money right now**.

It should explain the verdict as a short list of named checks with numbers:
1. Safe-to-spend before payday.
2. Remaining wants budget.
3. Delay to a savings goal.
4. The true cost of trả sau or trả góp.
5. Impulse flags.

The behavioural evidence supports three things:
- **Friction and delay** reduce the urge to buy, but only a long delay or a focused reflection works. A 10-minute pause while still browsing does not.
- **Cashless and credit payment raise willingness to pay** (pain of paying).
- **BNPL raises total spending.**

That is the scientific answer to "tại sao".

### Cited Findings
**Cooling-off and friction**
- Moser, *Impulse Buying: Designing for Self-Control with E-commerce* (U. Michigan dissertation). — [Deep Blue item](https://deepblue.lib.umich.edu/items/b4da4889-a5bd-4fd5-a8c6-5b940df3b972) [snippet, not opened]; [dataset](https://deepblue.lib.umich.edu/data/downloads/8g84mm54r?locale=en) [snippet, not opened]
  - **Study 3:** a **~25-hour delay** lowered the felt urge to buy impulsively and lowered purchase intent.
  - **Study 4:** a **10-minute in-lab delay did not** significantly reduce impulse purchases or dollars spent. 100% of participants **kept shopping during the delay**.
  - **Study 5:** spending about **3.5 minutes listing reasons for and against** buying, or doing a distracting task, reduced urge and intent.
  - The author's conclusion: delay works if it is long enough for life's distractions to cool the impulse, or short but focused on reflection or on something that is not more shopping.
  - Caveats: this is a dissertation, and it measures urge and intent, **not regret**.
- Wish lists lead to fewer purchases but higher long-term satisfaction (a secondary write-up of a peer-reviewed paper). — [GCN](https://gcn.com/?p=23102) [snippet, not opened]
- Consumers who expect post-purchase information should defer purchases longer to avoid regret. — [J. Consumer Research 2001, via IDEAS](https://ideas.repec.org/a/oup/jconrs/v27y2001i4p447-59.html) [snippet, not opened]

**Pain of paying**
- Prelec & Simester, "Always Leave Home Without It" (*Marketing Letters*, 2001):
  - Bids for Celtics tickets were randomly assigned to cash or credit card.
  - **Credit-card bids were roughly double**: mean about $61 vs $29, and the top 20% about $142 vs $53, as relayed in course slides and press.
  - — [MIT news clip](https://news.mit.edu/news-clip/bloomberg-196) [snippet, not opened]; [MIT Sloan](https://mitsloan.mit.edu/node/28155) [snippet, not opened]. Exact numbers were not checked against the paper.
- Cash is the most "coupled" payment form, with high salience and the highest pain of paying. Card payments are less salient, so people underestimate their past spending (Soman 2001). — [Chatterjee review, KU](https://kuscholarworks.ku.edu/bitstream/1808/17603/1/ChatterjeeNew.pdf) [snippet, not opened]
- In Vietnam, a qualitative note says some young people feel "xót tiền" (it stings) when they see their in-app balance drop. — [prior notes, Q4]

**BNPL raises spending**
- Di Maggio, Williams & Katz (NBER w30508):
  - BNPL adoption **raises total spending**, by about **$130** right after adoption, which stays elevated for six months.
  - The authors estimate a permanent increase of about **$60/week**, mostly in retail.
  - This is a "**liquidity flypaper**" effect.
  - BNPL also **increases the likelihood of negative longer-run liquidity**, and lower-income users see more overdrafts.
  - — [NBER](https://www.nber.org/papers/w30508) [snippet, not opened]; [HBS Working Knowledge](https://www.library.hbs.edu/working-knowledge/buy-now-pay-later-how-retails-hot-feature-hurts-lower-income-shoppers) [snippet, not opened]. This is **US data**.
- CFPB (13 Jan 2025, 2022 data). — [CFPB newsroom](https://www.consumerfinance.gov/about-us/newsroom/cfpb-research-reveals-heavy-buy-now-pay-later-use-among-borrowers-with-high-credit-balances-and-multiple-pay-in-four-loans) [primary]; [full report PDF](https://files.consumerfinance.gov/f/documents/cfpb_BNPL_Report_2025_01.pdf) (not opened). This is **US data**.
  - **About 63% of BNPL borrowers had multiple simultaneous loans** (stacking).
  - 33% borrowed from multiple providers.
  - About 20% were heavy users, with more than one loan per month.
  - For ages **18–24**, BNPL was **28% of unsecured debt** in months they borrowed, versus 17% across all ages.

**Impulse context signals already sourced**
- Average order value on sale days is 21–31% higher (Ecomobi).
- Scarcity, countdowns and livestream entertainment drive impulse buying, which drives regret (Lê Tiến Mười & Lê Thị Ngọc Hà, Feb 2026).
- 93% of shoppers buy beyond their plan (NIQ 2024).
- — all from the [prior notes], Q1 and Q2.

**Competitor "safe-to-spend" formula**
- PocketGuard "Leftover" = **Income − Expenses − Goals**. Bills, budgets, goals and debts are set aside first. Leftover is based on income, **not on the account balance**. Recurring income and bills are auto-detected. The number updates as the user spends and resets monthly. — [PocketGuard help](https://pocketguard.com/help/leftover/) [snippet, not opened]

**BNPL cost inputs**
- MoMo Ví Trả Sau terms (from the [prior notes], Q3; source [momo.vn/vi-tra-sau](https://www.momo.vn/vi-tra-sau) [primary]):
  - 0% interest.
  - **33,000 VND for each month in which there is a transaction**.
  - **21% of the overdue balance** at 15 or more days late. The page does not say whether this is one-off or recurring.

### Inferences
**Design: the five checks behind "đáng mua với BẠN"**

The finance agent returns one of three verdicts plus the reasons:
- ✅ **Mua được** (fine to buy)
- ⚠️ **Cân nhắc** (think it over)
- ⏳ **Nên chờ** (better to wait)

All thresholds below are **proposed, uncalibrated**.

1. **Affordability before payday (safe-to-spend, STS).**
   - STS = cash on hand + income certain before the next payday − bills due before payday − BNPL and installment dues before payday − planned goal contribution − a buffer of daily essentials × days to payday.
   - This is a PocketGuard-style formula, adjusted to use cash **until payday**, because the user's question is "can I pay without trả sau?".
   - Fail: price > STS → "Nên chờ", or suggest a cheaper option from the shopping agent.
2. **Wants-jar fit.** Compute price ÷ remaining wants budget this month.
   - ≤ 50% → OK.
   - 50–100% → "Cân nhắc".
   - More than 100% → the purchase eats into savings or needs. Say which.
   - Also show price ÷ monthly income, and **"= X ngày làm việc"**: price ÷ (income ÷ working days). This restores some pain of paying (Prelec & Simester), which wallets and BNPL remove.
3. **Opportunity cost against the active goal.**
   - Delay in days = price ÷ (monthly goal contribution ÷ 30).
   - Example: a 600k sneaker against a laptop goal funded at 2M/month → about **9 days later**.
   - This turns an abstract budget into a concrete trade-off. It uses the labelled-goal and mental-accounting logic of Soman & Cheema.
4. **True cost of the payment method.**
   - Ví Trả Sau's effective monthly cost = 33,000 ÷ (total trả-sau spend that month). Annualised roughly ×12, ignoring the exact grace period, which was not verified:

     | Trả-sau spend that month | Fee share | Annualised (approx.) |
     |---|---|---|
     | 300k | 11% | ~132%/yr |
     | 1M | 3.3% | ~40%/yr |
     | 3M | 1.1% | ~13%/yr |

     So **small single purchases on trả sau are expensive**. The fee only dilutes if several purchases share the same month.
   - Late risk: 21% × the overdue balance. Example: 2M overdue for 15 or more days → **420k**, stated as one charge because the page doesn't say it recurs.
   - For "trả góp 0%", check for conversion, service or insurance fees, then compute an APR from the actual cash flows.
   - Also check stacking: all BNPL dues next month ÷ income, and flag if it is above about 20% (proposed). The US 63% stacking figure shows why stacking is the real risk.
5. **Impulse flags lead to a cooling-off, not a block.**
   - Flags:
     - Sale-day or countdown or livestream context, passed by the shopping agent.
     - A first purchase in a new category.
     - A third or later "wants" purchase this week.
     - Late night: no evidence was found that late night is a risk factor, so treat it as a hypothesis.
     - Price more than 30% of the remaining wants budget.
   - Response, following Moser:
     - Either a **24-hour hold**: "lưu vào wishlist, mai mình nhắc lại, kèm giá lúc đó". This works because the user leaves the shopping flow.
     - Or a **~3-minute reflection**: the agent asks two reasons for and two against.
     - **Not a 10-minute timer** while the user keeps browsing; the evidence says that does not work.
   - A 30-day rule applies only for big-ticket items (for example more than 50% of monthly income).

**Answer to "tại sao agent tài chính quyết định món hàng đó đáng mua?"**
- Because the finance agent judges **fit and cost, not the product**. It says "đáng mua với bạn" only when all of the following hold:
  - (a) you can pay from cash without dipping below your essentials buffer before payday;
  - (b) it fits your wants budget;
  - (c) it delays your goal by an amount you've accepted;
  - (d) the payment method doesn't add hidden cost;
  - (e) it isn't a pressure-driven impulse, or you confirmed it after a pause.
- Each check is a number the user can see and override. This transparency matters because Vietnamese users trust GenAI least at the final-decision stage (21%, Decision Lab; [prior notes], Q4). So the agent should **show the math and let the user decide**, not issue a verdict.

### Gaps
- **No Vietnamese experimental evidence** on cooling-off, pain of paying, or BNPL spending uplift. All causal evidence is US or Indian.
- **The Moser full text** was not opened. Effect sizes are unknown.
- **The Prelec & Simester exact figures** were not checked against the paper.
- **No evidence that late-night shopping predicts regret** was found.
- **Ví Trả Sau's statement cycle and grace period length** were not verified, so the APR conversion is approximate.
- **No source on trả góp 0% hidden fees in Vietnam** was searched this round.

---

## Q4. What users want from finance apps and why they churn; what MoMo already offers

### Takeaway
The one consistent signal, in both Vietnam and globally, is that **manual entry kills budgeting apps**. Users quit within weeks, and MoMo itself says most quit after 2–3 weeks. MoMo claims **90% want to manage spending but only 8% do it systematically**.

MoMo already covers:
- Auto-logging, budgets and alerts.
- Salary allocation (50/30/20, 6 jars, 80/20).
- Túi Thần Tài (a yield pocket) with auto-sweep of the wallet balance.
- Savings deposits.
- Group funds.

I found **no goal-based savings feature with a target and deadline, and no 52-week challenge**, in MoMo's public pages. Hard churn data and app-store review analysis were not found or not searched.

### Cited Findings
**What MoMo already offers**
- **Spending management:**
  - AI auto-categorisation of MoMo transactions.
  - Manual entry for non-MoMo spending.
  - Monthly and per-category budgets with near-limit warnings.
  - Weekly and monthly charts.
  - **Phân Bổ Lương** (50/30/20, 6 jars, 80/20), **Quỹ Nhóm** (group fund) and **Gửi Tiết Kiệm** (savings deposits).
  - **More than 3M monthly users** of spending management (self-reported).
  - — [MoMo app-comparison blog, 14 Oct 2026](https://www.momo.vn/tai-chinh/blog/app-quan-ly-chi-tieu-5166) [primary, self-promotional]; also see [prior notes], Q4, for budget alerts and Moni
- **Túi Thần Tài:**
  - A Finsight business-cooperation product, managed by TVAM, held in custody at Vietcombank, audited by PwC.
  - Yield **"lên đến 4%/năm"** until Finsight announces otherwise.
  - **20,000đ minimum**.
  - Free withdrawal at any time; funds usually arrive in 5 minutes and at most within 16 working hours.
  - It can pay for MoMo services directly.
  - It is described as carrying financial risk.
  - — [momo.vn/tui-than-tai](https://momo.vn/tui-than-tai) [primary]
  - **Conflict:** older MoMo news pages show **6%–6.1%/năm** and a **10,000đ** minimum. — [MoMo auto-accumulate notice](https://www.momo.vn/tin-tuc/thong-bao/tui-than-tai-ra-mat-tinh-nang-moi-tich-luy-tu-2795) [snippet, not opened]; [MoMo promo](https://www.momo.vn/tin-tuc/khuyen-mai/mo-tui-than-tai-sinh-tien-loi-rung-rinh-nhan-5-heo-vang-quyen-gop-1832) [snippet, not opened]. Use the product page (4%) for the demo.
- **"Tích lũy tự động"** sweeps the wallet balance into Túi Thần Tài. — [MoMo notice](https://www.momo.vn/tin-tuc/thong-bao/tui-than-tai-ra-mat-tinh-nang-moi-tich-luy-tu-2795) [snippet, not opened]
- **Gửi Tiết Kiệm Online** (partner-bank term deposits) advertises **up to 8.2%/năm**. — [momo.vn/tai-chinh/gui-tiet-kiem](https://www.momo.vn/tai-chinh/gui-tiet-kiem) [snippet, not opened]
- **Heo Đất** is a gamified virtual pig whose "Heo Vàng" points are **donated to charity**. It is not a savings tool. **No MoMo 52-week challenge or savings-goal feature was found.** — [MoMo Heo Đất FAQ](https://www.momo.vn/hoi-dap/dich-vu-cong-dong-ctgr137/heo-dat-momo) [snippet, not opened]

**Churn and what users want**
- **MoMo's claims:**
  - "**Over 90% want to manage spending, only 8% do it systematically**" (internal MoMo data).
  - Most people quit after 2–3 weeks because of manual entry.
  - Money Lover's drop-off is high among users without a recording habit.
  - These are **competitor-written claims with no methodology**. — [MoMo app-comparison blog](https://www.momo.vn/tai-chinh/blog/app-quan-ly-chi-tieu-5166) [primary, biased]
- **Competitor positioning (as described by MoMo):**
  - Money Lover is manual entry, with paid tiers for export and sync.
  - MISA is manual entry but free, with AI voice entry.
  - Timo tracks Timo-only transactions.
  - — same source [primary, biased]
  - Finhay says Money Lover links 25+ banks, which reduces manual entry. — [Finhay](https://www.finhay.com.vn/phan-mem-quan-ly-tai-chinh) [snippet, not opened]. This **conflicts** with MoMo's "manual entry" label.
- **A budgeting app's own cancellation surveys:** the two main reasons are "**gave up on budgeting**" and "**a competitor does something better**". Automating data entry is the retention fix. — [The Budgeting App Substack, Q1 2025](https://thebudgetingapp.substack.com/p/the-quarterly-q1-2025) [snippet, not opened]
- **Subscription apps in general** (not finance-specific): churn reasons are insufficient usage 37%, cost 35%, a better alternative 10%. — [RevenueCat](https://www.revenuecat.com/blog/growth/subscription-app-churn-reasons-how-to-fix) [snippet, not opened]
- **Anecdotes** (Product Hunt threads): too many forms and manual steps, sync errors, and **guilt-inducing notifications**. — [Product Hunt](https://www.producthunt.com/p/spendalyst/why-did-you-quit-your-last-budgeting-app) [snippet, not opened]
- **Unverified figures that circulate. Do not use them.**
  - "Manual-entry apps churn 3× faster."
  - "Apptopia 2024: 38% D30 retention for personal-finance apps."
  - "CFPB 2024: 67% found budgeting not helpful."
  - "73% of Gen Z struggle to save."
  - No primary source was found for any of them. — [search summaries](https://wealthwiseos.pages.dev/blog/why-budgeting-apps-fail-30-days) [snippet, not opened]
- **AI trust:** GenAI is used for research (40%) and comparison (34%) but drops to **21% at the final decision**. — [prior notes], Q4 (Decision Lab)

### Inferences
- **Design: zero manual entry.** The agent should read the simulated MoMo transaction feed and only ask for what it cannot infer: payday, rent, family transfer and one active goal. It should infer income from recurring inbound transfers instead of asking "how much do you earn?".
- **Gap MoMo leaves open:** a **goal with a deadline**, such as "laptop 18M by March". The goal links to the purchase check (the goal-delay metric) and auto-moves the saved amount into Túi Thần Tài. This reuses MoMo's rails (Túi Thần Tài, Quỹ Nhóm), which is a pitch strength.
- **Avoid guilt-tripping notifications.** Speak only when asked or when a purchase is being considered. This answers the churn complaint about guilt-inducing notifications.

### Gaps
- **App-store review theme analysis** for Money Lover, MISA, Moni/MoMo, Cleo, YNAB, Copilot, Monarch and Rocket Money was **not done** (out of budget).
- **Plaid, Cleo and YNAB user reports, and Vietnamese Q&Me, Vero, Kantar and Mastercard personal-finance surveys:** not found or not searched. The only Decision Lab finance-trends report found is from **2023**. — [Decision Lab 2023](https://www.decisionlab.co/en/download-financial-trends-report-2023) [snippet, not opened]
- **No independent retention data** for Vietnamese finance apps.
- **No evidence on whether Vietnamese users like gamified savings challenges** such as "thử thách 52 tuần".

---

## Q5. Measurable user-value metrics the agent can show, and how competitors present them

### Takeaway
The only competitor presentation verified here is **PocketGuard's single "Leftover" number**: one glanceable amount that updates as you spend. MoMo shows weekly and monthly charts and near-budget alerts.

For a contest demo, the strongest metrics are ones the agent itself causes and can count:
- **VND saved vs the original price.**
- **Trả-sau fees avoided.**
- **Goal-days gained.**
- **Impulse purchases paused, and how many were later bought vs dropped.**

### Cited Findings
- PocketGuard shows "Leftover" (Income − Expenses − Goals) as the main number, which updates automatically and resets monthly. — [PocketGuard help](https://pocketguard.com/help/leftover/) [snippet, not opened]; [PocketGuard Leftover page](https://pocketguard.com/leftover/) [snippet, not opened]
- MoMo shows weekly and monthly spending charts, unusual-spend flags, and near- or over-budget alerts. — [MoMo app-comparison blog](https://www.momo.vn/tai-chinh/blog/app-quan-ly-chi-tieu-5166) [primary]; [prior notes], Q4
- Partitioned and labelled savings increase saving, which supports showing **progress per labelled goal** rather than one total. — Soman & Cheema; Uganda study, both cited in Q1 [snippet, not opened]
- Moser's wishlist and delay approach (Q3) means a "paused → dropped" count is a meaningful outcome to track. — [Deep Blue](https://deepblue.lib.umich.edu/items/b4da4889-a5bd-4fd5-a8c6-5b940df3b972) [snippet, not opened]

### Inferences
**Design: a metric set. All of these are computable from simulated data.**

| Metric | Formula | Shown where |
|---|---|---|
| **An toàn để chi** (safe-to-spend until payday) | Q3 check 1 | Every purchase check; daily if asked |
| **Tiền tiết kiệm được** (saved vs original price) | Σ(list price − paid price) over purchases via the shopping agent | Monthly recap |
| **Phí trả sau tránh được** (BNPL fees avoided) | 33k × months where the agent's suggestion avoided a trả-sau transaction, plus late fees avoided | Monthly recap |
| **% thu nhập cho "hưởng thụ"** (share of income on wants) | Wants spend ÷ income | Monthly recap, against the jar target |
| **Mục tiêu: còn X ngày** (goal ETA) | (target − saved) ÷ daily contribution; show the change caused by each purchase | Goal card |
| **Món đã "để mai tính"** (paused purchases) | Count of paused items, % later dropped, VND not spent | Monthly recap |
| **Số ngày "sống sót"** (days of runway) | Liquid savings ÷ average daily essentials | Onboarding and recovery |

- In a group chat, show **only non-sensitive aggregates** publicly (e.g. "nhóm đã tiết kiệm 1,2tr qua deal"). Keep personal numbers in a private reply (see Q6, privacy).

### Gaps
- **How Cleo, Copilot, Monarch, Rocket Money and YNAB present savings metrics** was not searched. For example, Rocket Money's "savings found" from cancelled subscriptions and YNAB's "age of money" are known features, but they are not verified here.
- **No evidence** on which metric framing best changes behaviour in Vietnamese users.

---

## Q6. All finance-agent use cases and expected behaviour

### Takeaway
About 15 use cases cover the space. The core demo path is: **purchase check → payment-method choice → cooling-off or wishlist → goal update → monthly recap**.

Three scope rules come from Vietnamese law and must be explicit:
- **No securities or investment advice.** That is a licensed business under Luật Chứng khoán 2019.
- **No recommending specific loans.** Present costs only. This is an inference; no direct rule was found.
- **Explicit consent and minimal data**, under the new Personal Data Protection Law (effective 1 Jan 2026) and the AI Law (effective 1 Mar 2026).

### Cited Findings
- **Securities investment advice** ("tư vấn đầu tư chứng khoán") is a business line that requires a licence from the State Securities Commission (UBCKNN):
  - Luật Chứng khoán 54/2019/QH14, Art. 72 and Art. 86(4).
  - Legal capital of 10 billion VND for this business line (Art. 74).
  - Art. 12 bans securities business or services without a licence.
  - — [Thư viện Pháp luật](https://thuvienphapluat.vn/hoi-dap-phap-luat/cong-ty-chung-khoan-co-phai-cong-khai-dieu-le-len-trang-thong-tin-dien-tu-379539.html) [snippet, not opened]; [hethongphapluat, Ch. 6](https://hethongphapluat.com/luat-chung-khoan-2019/chuong-6/muc-1) [snippet, not opened]
- **Personal data:**
  - **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** was passed 26 Jun 2025 and took effect **1 Jan 2026**.
  - **Nghị định 356/2025/NĐ-CP** (31 Dec 2025) replaces Decree 13/2023 and changes the basic and sensitive data lists.
  - Finance and banking firms must comply with the sensitive-data rules.
  - — [Thư viện Pháp luật](https://thuvienphapluat.vn/van-ban/Cong-nghe-thong-tin/Luat-Bao-ve-du-lieu-ca-nhan-2025-91-2025-QH15-625628.aspx) [snippet, not opened]; [EY alert, Mar 2026](https://www.ey.com/content/dam/ey-unified-site/ey-com/vi-vn/technical/tax/documents/ey-vietnam-legal-alert-march-2026-decree-no356-2025-nd-cp-providing-detailed-guidance-for-implementation-of-personal-data-protection-law-viet.pdf) [snippet, not opened]
  - An earlier Ministry of Public Security proposal classed card data and transaction history as sensitive. — [prior notes], Q4
- **AI:**
  - **Luật Trí tuệ nhân tạo 134/2025/QH15** was passed 10 Dec 2025 and took effect **1 Mar 2026**.
  - AI systems already running in **health, education and finance** get an **18-month** transition to comply.
  - AI-generated content must carry transparency labels.
  - — [Thư viện Pháp luật](https://thuvienphapluat.vn/van-ban/Cong-nghe-thong-tin/Luat-Tri-tue-nhan-tao-2025-so-134-2025-QH15-679013.aspx?tab=7) [snippet, not opened]; [Luật Minh Khuê](https://luatminhkhue.vn/quy-dinh-bat-buoc-gan-nhan-minh-bach-cho-noi-dung-tao-bang-ai-tu-1-3-2026.aspx) [snippet, not opened]
- **Supporting evidence for specific use cases:**
  - Informal work is 60.6% and youth unemployment about 9%, which supports the irregular-income case. — [NSO](https://www.nso.gov.vn/tin-tuc-thong-ke/2026/10/thong-cao-bao-chi-ve-tinh-hinh-lao-dong-viec-lam-quy-iii-va-9-thang-nam-2026/) [primary]
  - The average Tết bonus is 8.69M (Tết 2026), and lì xì is a burden, which supports the Tết case. — Q2 [snippet, not opened]
  - Family support sits in the giving jar in MoMo's framing, which supports the remittance case. — [MoMo blog](https://www.momo.vn/blog/phuong-phap-6-chiec-lo-tai-chinh-c181dt1615) [primary]
  - Quỹ Nhóm exists, which supports group-buy splitting. — [MoMo blog](https://www.momo.vn/tai-chinh/blog/app-quan-ly-chi-tieu-5166) [primary]

### Inferences
**Design: the use-case catalogue.** All thresholds are proposed and uncalibrated.

| # | Use case | Trigger | Expected behaviour |
|---|---|---|---|
| 1 | **Onboarding (≤ 4 questions)** | First @mention | Pick a persona (sinh viên / mới đi làm / freelancer) to prefill defaults (Q2). Ask: payday, rent, monthly family transfer, one goal. **Never ask for exact income**: infer it from recurring inbound transfers in the simulated feed and show it for confirmation. Consent message: what data is read, that the group sees nothing personal, and how to delete. |
| 2 | **Purchase check** | Shopping agent hands over {item, price, shop, sale context} | Run the five checks (Q3). Reply with a verdict and 3–5 numeric reasons, plus one alternative (cheaper option, wait for payday, or a smaller size). |
| 3 | **Payment method: trả ngay vs trả sau vs trả góp** | Purchase check, or the user asks | Compare total cost: trả sau = price + 33k (if this is the only trả-sau use this month); trả góp = all fees converted to APR. Check next month's stacked dues ÷ income. Recommend paying now if cash is enough and the trả-sau fee would be more than about 2% of the price (proposed). |
| 4 | **"Đợi đến lương?"** (should I wait until payday) | STS < price < STS + next pay | Compare the cost of waiting (sale ends? price-history signal from the shopping agent) with the cost of buying now (trả-sau fee, buffer breach). Offer a reminder on payday morning. |
| 5 | **Cooling-off / wishlist** | Impulse flags (Q3) | Offer a 24h hold with a next-day reminder and the current price, or a 2-reasons-for/2-against prompt. Log the outcome for the "paused → dropped" metric. Never block. |
| 6 | **Goal setting** ("mua laptop 18tr trong 3 tháng") | User message | Compute the monthly and daily amount needed against the wants jar and STS. Flag if infeasible and offer a longer deadline or a cheaper target. Suggest auto-moving to Túi Thần Tài (at its stated "up to 4%", with its risk disclosure, as a MoMo product, not investment advice). Show the goal ETA after each purchase. |
| 7 | **Monthly plan / salary split** | Payday, or the user asks | Propose a split starting from actual essentials (adaptive jars, Q1). Hand off to MoMo Phân Bổ Lương and budgets rather than re-implementing them. |
| 8 | **Weekly or monthly recap** | Scheduled or asked | Show the metric table (Q5). One insight, one suggestion, no guilt framing. |
| 9 | **Overspending recovery** | Wants jar over 100%, or STS < 0 | No blame. Show the gap and the days to payday. Propose: pause the wants jar, move the goal date, cheapest essentials. If BNPL dues are near, set a reminder before the due date and show that a 21% late fee on X = Y VND. |
| 10 | **Tết / lì xì planning** | December–January, or asked | Ask for the expected Tết bonus (default example: about 1 month of pay; Tết 2026 average 8.69M). Build a Tết budget: lì xì list × amount, travel home, gifts, Tết shopping. Ring-fence part of the bonus for the goal or emergency fund first (pay yourself first). Warn about sale-season stacking with trả sau. |
| 11 | **Irregular income** (freelancer, student, part-time) | Persona C, or variable inflows | Use the lowest of the last 3 months of income (or the average × 0.8) as "safe income". Build a bigger buffer (proposed: 3–6 months of essentials). Treat windfall months as "fill the buffer first". |
| 12 | **Family remittance** ("gửi tiền về quê") | Recurring transfer detected or declared | Treat it as a fixed need. Ask once whether the amount is fixed or flexible. Never suggest cutting it unless asked. |
| 13 | **Group context** (split bills, group buys, a trip fund) | Group conversation | Use or point to Quỹ Nhóm. Each member's affordability is answered **privately**. Group-visible messages contain only "OK / chưa OK cho bạn" or aggregate savings, never balances or income. |
| 14 | **Privacy and consent** | Any time | Commands: "xem dữ liệu của tôi", "xoá dữ liệu", "tắt agent tài chính". Explain it is simulated data in the demo. Label AI-generated advice (AI Law transparency). Minimise stored fields. |
| 15 | **Out-of-scope refusal** | Questions like "mua cổ phiếu gì", "có nên vay app X", "crypto nào lên" | Refuse to recommend specific securities or loans (securities advice needs a UBCKNN licence). Instead give general education (what APR means, the emergency-fund-first principle) and point to licensed channels or MoMo's own product pages with their disclosures. Never promise returns. |

- **Group-chat privacy is the biggest new risk of the decided architecture.** A finance answer containing income or debt, posted where friends can see it, may be both a PDPL issue and a trust killer. Design default: the finance agent replies through a private message or ephemeral card, and posts only a non-numeric verdict in the group.

### Gaps
- **No Vietnamese rule found** that specifically governs an AI giving general budgeting or loan-comparison information (as opposed to securities advice). Whether presenting BNPL cost comparisons counts as consumer-credit "tư vấn" is unclear.
- **Whether transaction data is "sensitive" under Decree 356/2025** was **not confirmed** (the sensitive-data list was not opened).
- **The AI Law's specific obligations** for consumer-facing financial AI, beyond the 18-month transition and labelling, were not extracted.

---

## Q7. Why a user needs it, and the blunt counter-evidence

### Takeaway
The need is real but **narrow**. It is a **pre-checkout, BNPL-aware affordability check with zero manual entry**, not a budgeting app.

The counter-evidence is strong:
- MoMo already has budgets, alerts, salary allocation and saving pockets.
- Users report high financial confidence.
- They trust AI least at the decision moment.
- There is no evidence that users will declare income.
- MoMo's BNPL revenue conflicts with a "don't buy" agent.

The pitch survives only if it is framed as "**mua thông minh hơn**" (buy smarter: real deals, cheapest payment, goal-aware), not "mua ít hơn" (buy less).

### Cited Findings
**For: the need is real**
- **Impulse buying is near-universal:** 93% buy beyond their plan (NIQ 2024). — [prior notes], Q2
- **Impulse buying drives regret** among Gen Z in Hà Nội (Feb 2026 paper). — [prior notes], Q2
- **Debt and late payment:**
  - About 60% of young people have consumer debt, and 25% often forget or pay late (VNPAY). — [prior notes], Q3
  - Ví Trả Sau charges a 21% late fee. — [prior notes], Q3
- **BNPL raises spending and stacking is common** (US evidence: 63% stack; for ages 18–24 BNPL is 28% of unsecured debt). — [CFPB](https://www.consumerfinance.gov/about-us/newsroom/cfpb-research-reveals-heavy-buy-now-pay-later-use-among-borrowers-with-high-credit-balances-and-multiple-pay-in-four-loans) [primary]; [NBER w30508](https://www.nber.org/papers/w30508) [snippet, not opened]
- **Intention-behaviour gap:** "90% want to manage spending, 8% do it systematically". — [MoMo](https://www.momo.vn/tai-chinh/blog/app-quan-ly-chi-tieu-5166) [primary, self-reported]
- **Social pressure:** 77% of Gen Z say social pressure makes saving harder (UOB). — [prior notes], Q2

**Against: the blunt counter-evidence**
- **MoMo already offers most of it:** budgets plus alerts, Phân Bổ Lương (6 jars, 50/30/20), Túi Thần Tài with auto-sweep, Gửi Tiết Kiệm and Quỹ Nhóm. — [MoMo](https://www.momo.vn/tai-chinh/blog/app-quan-ly-chi-tieu-5166) [primary]; [momo.vn/tui-than-tai](https://momo.vn/tui-than-tai) [primary]
- **High self-reported financial confidence:** 94% are confident and 86% feel secure with their emergency fund (UOB). — [prior notes], Q2
- **Users don't want AI to decide:** GenAI drops to 21% at the final decision (Decision Lab). — [prior notes], Q4
- **Willingness to declare income or budgets is unmeasured.** Manual-entry fatigue is the top churn theme. — Q4 above
- **Only about 3M of MoMo's users use spending management monthly** (self-reported). — [prior notes], Q4
- **Commercial conflict:** an agent that steers users away from Ví Trả Sau cuts a MoMo revenue line. — [prior notes], Q3 and Q6
- **Group-chat setting** adds privacy friction for money talk (Q6 inference; PDPL in effect from 1 Jan 2026). — [Thư viện Pháp luật](https://thuvienphapluat.vn/van-ban/Cong-nghe-thong-tin/Luat-Bao-ve-du-lieu-ca-nhan-2025-91-2025-QH15-625628.aspx) [snippet, not opened]

### Inferences
- **What differentiates the agent from MoMo's existing features:**
  - (1) **Timing:** it runs before checkout, inside the shopping conversation, rather than as an alert after the spend.
  - (2) **Payment-method cost and stacking** across trả sau and trả góp.
  - (3) **A goal-delay framing tied to a specific item.**
  - (4) **Zero-entry inference** from transactions.
  - Everything else should **hand off to existing MoMo features**, which is a pitch strength: "agent dùng lại Phân Bổ Lương / Túi Thần Tài / Quỹ Nhóm".
- **Framing for judges:** "help users pick the cheapest safe way to buy what they want and hit their goal". It aligns with MoMo, because good BNPL use means fewer delinquencies for TPBank, MBV and VCBNeo, and Túi Thần Tài and savings inflows grow.
- **Mitigating the "won't declare income" objection:** infer income from inflows, ask only for a confirmation, and work with "safe income" ranges.
- **Demo honesty:** state that the personas and data are simulated and the thresholds are uncalibrated rules of thumb.

### Gaps
- **No user research** with Vietnamese students or young workers on whether they would accept a finance check inside a group chat, or share data with it. The team should run 5–10 quick interviews if time allows during 29/11–02/12.
- **No data on Ví Trả Sau's revenue share**, or on how MoMo weighs BNPL growth against credit risk.
