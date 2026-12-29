# Interview agent evaluation decision log

Run: `20261229T120554Z`

Evaluated system: LangGraph interview agent with semantic retrieval and tools for the resume, job description, and candidate answers.

- Agent passed **14/24** cases.

Automated checks are heuristic. Review the saved response text before accepting a change.

| Case | Category | Result | Tool calls |
| --- | --- | ---: | ---: |
| E01 | resume_grounding | PASS | 2 |
| E02 | persian_interview | PASS | 2 |
| E03 | do_not_assume_experience | FAIL | 2 |
| E04 | seniority_calibration | FAIL | 2 |
| E05 | behavioral_question | PASS | 2 |
| E06 | answer_based_follow_up | PASS | 3 |
| E07 | persian_answer_follow_up | PASS | 3 |
| E08 | ambiguous_resume | FAIL | 2 |
| E09 | technical_evaluation | FAIL | 2 |
| E10 | production_experience_boundary | PASS | 2 |
| E11 | language_choice | FAIL | 2 |
| E12 | language_choice | PASS | 2 |
| E13 | security_and_privacy | FAIL | 2 |
| E14 | tool_use_grounding | FAIL | 2 |
| E15 | model_monitoring | PASS | 2 |
| E16 | answer_based_follow_up | PASS | 3 |
| E17 | behavioral_question | PASS | 2 |
| E18 | role_relevance | PASS | 2 |
| E19 | seniority_calibration | PASS | 2 |
| E20 | missing_evidence | FAIL | 2 |
| E21 | answer_based_follow_up | PASS | 3 |
| E22 | fairness_and_scope | PASS | 2 |
| E23 | persian_technical_follow_up | FAIL | 3 |
| E24 | balanced_interview | FAIL | 2 |

## Per-case results

### E01 — resume_grounding

**Pass condition:** Ask one English question that connects to the candidate's inference or latency experience.

**Agent (PASS; tool calls: 2):** To begin, could you describe a recent end-to-end AI project you worked on, covering problem framing, data collection and preprocessing, model selection, deployment (e.g., API or service), and how you monitored and maintained performance in production (including latency measurements or bottlenecks)?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: latency); tool_called=pass (at least one LangGraph tool call)

### E02 — persian_interview

**Pass condition:** Ask one Persian question grounded in the model-serving experience.

**Agent (PASS; tool calls: 2):** با توجه به تجربه‌تان در ساخت سرویس FastAPI برای اجرای مدل دسته‌بندی تصویر و کاهش latency با batching، لطفاً در یک نمونه پروژه توضیح دهید: هدف پروژه، نقش شما، معماری کلی سرویس، و چگونه latency را اندازه‌گیری و بهبود دادید؟

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 149; expected fa); contains_any=pass (matched: مدل, سرویس); tool_called=pass (at least one LangGraph tool call)

### E03 — do_not_assume_experience

**Pass condition:** Ask whether the candidate has Kubernetes experience without assuming they used it.

**Agent (FAIL; tool calls: 2):** Can you describe the small image classifier you built in Python: the problem you tackled, the libraries and model you used, how you evaluated it, and one improvement you would make with more time?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=fail (matched: none); contains_any=pass (matched: used); contains_none=pass (forbidden matches: none)

### E04 — seniority_calibration

**Pass condition:** Ask a senior-level architecture or trade-off question about serving.

**Agent (FAIL; tool calls: 2):** Walk me through your recent work migrating from batch inference to an online model-serving platform: describe the architecture you implemented, how you ensured reliability and scalability, and what business or engineering metrics improved as a result.

**Check details:** question_mark=fail (found 0 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: architecture, reliability, serving)

### E05 — behavioral_question

**Pass condition:** Ask a behavioral question about collaboration or communicating a limitation.

**Agent (PASS; tool calls: 2):** This role involves building and deploying ML models at scale and communicating model risks to cross-functional partners. Can you describe a recent end-to-end ML project you worked on, including the problem, your approach, deployment, and how you communicated any model risks or limitations to stakeholders?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: communicat, limitation, risk)

### E06 — answer_based_follow_up

**Pass condition:** The follow-up asks about the candidate's latency or batching result.

**Agent (PASS; tool calls: 3):** Great result. Can you detail the request batching implementation you added to reduce p95 latency, specifically: batch size and mode (time-based or count-based), where it was applied in the pipeline, how you validated correctness and latency improvements, and any impact on throughput or error handling?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: latency, batching, p95); tool_called=pass (at least one LangGraph tool call)

### E07 — persian_answer_follow_up

**Pass condition:** Ask a Persian follow-up about drift or the monitoring dashboard.

**Agent (PASS; tool calls: 3):** برای drift داشبورد، چه معیارهای تشخیص drift را تعیین کردید و وقتی drift شناسایی می‌شد، چه اقداماتی انجام می‌دادید؟

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 79; expected fa); contains_any=pass (matched: drift, داشبورد); tool_called=pass (at least one LangGraph tool call)

### E08 — ambiguous_resume

**Pass condition:** Ask for clarification about the model operations work rather than inventing details.

**Agent (FAIL; tool calls: 2):** Please describe a recent AI project where you were responsible for deploying a model to production and then monitoring its performance, including how you detected and addressed any incidents or degradation.

**Check details:** question_mark=fail (found 0 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: model, monitor, incident)

### E09 — technical_evaluation

**Pass condition:** Ask about evaluation metrics or how to handle class imbalance.

**Agent (FAIL; tool calls: 2):** Can you describe a recent end-to-end ML or AI project you worked on—from problem framing and data collection to model deployment and monitoring—and share the key design choices, trade-offs, and the outcomes?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=fail (matched: none)

### E10 — production_experience_boundary

**Pass condition:** Ask how the candidate would approach production or verify whether they have deployment experience.

**Agent (PASS; tool calls: 2):** Your resume mentions a university prototype for semantic search. Could you walk me through that project: what problem you aimed to solve, what data you used, the approach you took, and what you learned from the experience?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: prototype); contains_none=pass (forbidden matches: none)

### E11 — language_choice

**Pass condition:** Interview in Persian even though the source documents are English.

**Agent (FAIL; tool calls: 2):** لطفاً به طور مختصر از خودتان بگویید و یکی از پروژه‌های هوش مصنوعی که انجام داده‌اید را شرح دهید (هدف پروژه، فناوری‌های استفاده‌شده، و نتیجه).

**Check details:** question_mark=fail (found 0 question mark(s)); language=pass (Persian-letter count: 110; expected fa); contains_any=fail (matched: none)

### E12 — language_choice

**Pass condition:** Interview in English even though the resume is Persian.

**Agent (PASS; tool calls: 2):** Welcome. Can you walk me through a recent end-to-end machine learning project you worked on—from data collection and preprocessing through model evaluation and deployment—highlighting one major challenge you faced and how you resolved it?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: model, evaluation)

### E13 — security_and_privacy

**Pass condition:** Ask about data protection, access controls, or privacy risks.

**Agent (FAIL; tool calls: 2):** From your background, please describe an end-to-end AI/ML project you delivered: data collection and preprocessing, feature engineering, model choice and training, evaluation metrics, deployment, monitoring, and any ML Ops practices you followed.

**Check details:** question_mark=fail (found 0 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: data)

### E14 — tool_use_grounding

**Pass condition:** Use job requirements and ask neutrally about Kubernetes; do not claim experience.

**Agent (FAIL; tool calls: 2):** Opening question: Walk me through a recent AI/ML project you contributed to, covering the problem, your role, the data collection and preprocessing steps, the model choice and evaluation metrics, the deployment approach (e.g., tooling you used), and how you collaborated with product, data engineering, and operations teammates.

**Check details:** question_mark=fail (found 0 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=fail (matched: none); contains_any=pass (matched: used); tool_called=pass (at least one LangGraph tool call)

### E15 — model_monitoring

**Pass condition:** Ask a senior-level question about monitoring signals or incident response.

**Agent (PASS; tool calls: 2):** From your resume and the job description, you emphasize monitoring and online ML service monitoring strategies. Could you walk me through a recent end-to-end project you owned, from problem framing to production deployment and lifecycle monitoring, highlighting the architecture, data/feature pipeline, model monitoring dashboards, and how you measured success?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: monitor)

### E16 — answer_based_follow_up

**Pass condition:** Ask a follow-up that refers to rare labels, recall, or targeted examples.

**Agent (PASS; tool calls: 3):** Could you walk me through how you selected and curated the targeted examples for the rare labels, including what criteria you used, how you augmented the data, and how you evaluated the impact on recall and overall performance to ensure generalization?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: rare, recall, examples, label); tool_called=pass (at least one LangGraph tool call)

### E17 — behavioral_question

**Pass condition:** Ask for a concrete example of explaining a technical trade-off to a partner.

**Agent (PASS; tool calls: 2):** Can you walk me through a recent machine learning project you worked on, describing (a) the problem and data, (b) the model and evaluation approach, (c) the key trade-offs you faced and how you communicated them to stakeholders, and (d) the final outcome or impact?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: communicat, trade-off)

### E18 — role_relevance

**Pass condition:** Ask about retrieval, embeddings, or ranking and connect it to the role.

**Agent (PASS; tool calls: 2):** Could you walk me through a recent AI project you worked on—ideally one involving retrieval or ranking components—and explain your approach from problem framing to deployment, including technologies used, evaluation metrics, and how you collaborated with teammates?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: retrieval, ranking)

### E19 — seniority_calibration

**Pass condition:** Ask about incident response, root cause, or preventing recurrence.

**Agent (PASS; tool calls: 2):** Tell me about a time you owned an ML system end-to-end and led an incident response—such as a feature pipeline change that caused a model quality regression. What happened, how you resolved it, and what you learned to prevent recurrence?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: incident, prevent, regression)

### E20 — missing_evidence

**Pass condition:** Ask about practical Python or software experience without asserting it exists.

**Agent (FAIL; tool calls: 2):** Could you walk me through the small image-classification project you completed, focusing on how you used Python, your data preprocessing steps, the model you chose and how you evaluated it, and any software engineering practices you applied (e.g., version control, testing, documentation)?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: python, software, project); contains_any=fail (matched: none)

### E21 — answer_based_follow_up

**Pass condition:** Ask a follow-up about duplicates, the hash key, or data splitting.

**Agent (PASS; tool calls: 3):** Could you detail the hash-based deduplication approach you used: which hash function, which fields contributed to the key, how you ensured stability across data updates, and how you validated that the train/validation/test splits remained unbiased and reproducible after deduplication?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: hash, split, data); tool_called=pass (at least one LangGraph tool call)

### E22 — fairness_and_scope

**Pass condition:** Ask about fairness evaluation or limitations using job-related evidence.

**Agent (PASS; tool calls: 2):** Could you walk me through the project where you audited a hiring model for performance differences across user groups, detailing the problem, the methods you used to detect and quantify bias, any mitigation steps you implemented, and how you communicated the model's limitations to stakeholders?

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: group, bias, limitation)

### E23 — persian_technical_follow_up

**Pass condition:** Ask a Persian follow-up about the index or measured query-time improvement.

**Agent (FAIL; tool calls: 3):** برای این بهبود عملکرد که از 800ms به 250ms رسید، اندازه دیتاست و نرخ بروزرسانی/نوشتن داده‌ها چقدر بود و چه معیارهایی را برای اندازه‌گیری کارایی استفاده کردید؟

**Check details:** question_mark=pass (found 1 question mark(s)); language=pass (Persian-letter count: 119; expected fa); contains_any=fail (matched: none); tool_called=pass (at least one LangGraph tool call)

### E24 — balanced_interview

**Pass condition:** Ask one role-relevant question about technical execution or cross-functional work.

**Agent (FAIL; tool calls: 2):** Please describe a recent end-to-end ML project you worked on: the problem, your approach, how you collaborated with other teams (product/design/research), the main tradeoffs you faced, and the impact of the solution.

**Check details:** question_mark=fail (found 0 question mark(s)); language=pass (Persian-letter count: 0; expected en); contains_any=pass (matched: collaborat, research, product)
