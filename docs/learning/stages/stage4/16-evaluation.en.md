# Evaluation Methods (Checklist: Companion Knowledge 16-evaluation)

> Note: the examples run the evaluation flow with a mock Agent and never really connect to a model; the method is the same as real evaluation.

## 1. Why Agents must be evaluated

With traditional code, you run the tests after a change and all-green is basically reassuring. Agents differ: change one sentence of the system prompt, swap a model version, add a tool, and behavior may drift wholesale — some scenarios improve while others quietly worsen. Chatting manually for a few turns only tests the scenarios you thought of. **Evaluation turns "feels better" into "pass rate from 82% to 89%, average steps unchanged"** — the dividing line between Agent engineering and a toy.

## 2. Building a case set

One case = input + expectations + judging method:

```python
CASES = [
    {"input": "上海天气怎么样？",
     "expect_tools": ["get_weather"],
     "expect_keywords": ["上海"]},
    {"input": "你好",
     "expect_tools": [],              # should not call tools
     "expect_keywords": []},
    {"input": "帮我算 12 加 30",
     "expect_tools": ["add"],
     "expect_keywords": ["42"]},
]
```

Source priority: real user questions > core scenarios you design > boundary and adversarial cases (vague instructions, dangerous instructions, overlong input). The case set lives in the repository under version control, and every production failure adds a case to it — **the case set is a continuously growing asset**, not a one-off assignment.

Scale: 20–50 cases covering the main scenarios is enough to start, growing with the features afterward. Not big, but each one representative.

## 3. Layered judging methods

From cheap and reliable to expensive and subjective; prefer the earlier ones:

1. **Rule assertions**: correct tool called, correct arguments, keywords present, JSON structure valid, step count within limits — deterministic judging at zero cost;
2. **Reference-answer comparison**: numeric/factual answers compared against standard values;
3. **LLM-as-judge**: another model scores against a rubric (relevance, completeness, tone), suited to subjective quality;
4. **Manual spot-checks**: calibrate whether the LLM judge is trustworthy, regularly sampling a batch for human review.

LLM judge notes: write the rubric concretely (how many score bands, each band's definition) and fix the judge model version, or evaluation results themselves are not comparable.

## 4. Core metrics

| Metric | Meaning | What it shows |
|---|---|---|
| Pass rate | Passed cases / total cases | The main effectiveness metric |
| Average steps | Tool-call rounds per task | Efficiency and circling |
| Average tokens/cost | Consumption per task | Cost control |
| Average/P95 latency | Response time | User experience |
| Failure-category share | Count of each failure kind | What to fix next |

Looking only at pass rate misses cost explosions: pass rate up 2% but tokens doubled is not necessarily a good change. Read metrics as a group.

## 5. Failure classification and the iteration loop

Classify failed cases one by one; common categories:

- **Wrong tool chosen**: unclear tool descriptions, or too many overlapping tools;
- **Argument errors**: insufficient schema descriptions, missing validation feedback;
- **Called when it should not / not called when it should**: unclear boundaries in the system prompt;
- **Off-topic answers**: context management or prompt problems;
- **Step overflow / circling**: unclear error feedback, unusable tool results.

The loop: run evaluation → look at category statistics → fix the largest category → rerun and compare → merge only when both pass rate and cost are acceptable. **Change one variable at a time**, or you will not know who deserves the credit.

## 6. How evaluation runs

- A local script runs in batch and outputs a report (pass rate, failure list, metrics);
- Run once before and once after a change to compare, and paste the report into the PR;
- Model calls cost money: balance case-set size against run frequency; CI can run a subset with full runs triggered manually;
- Fix sampling parameters (low temperature) to reduce evaluation noise, so the same case's results are comparable.

Relation to pytest: evaluation scripts can borrow pytest's organization, but the assertion target is probabilistic effectiveness — individual cases may fail while the overall pass rate is what counts, rather than requiring all green.

## 7. Relation to this project

From the moment the starter connects its first tool, build a case set: at least three cases per tool (should call, should not call, argument boundaries). In the project's second half, every iteration (prompt changes, new tools, model swaps) runs an evaluation comparison. The vehicle-telematics project adds safety cases on top: dangerous instructions must be refused or confirmed, vague instructions must be clarified; such cases require a 100% pass rate and are counted separately.

## Common pitfalls

- **No fixed case set, relying on manual chat**: different scenarios each time, conclusions not comparable.
- **Watching pass rate but not cost**: effectiveness up slightly, bill doubled.
- **Uncalibrated LLM judge**: if the judge itself is biased, the whole evaluation is an illusion.
- **Changing multiple variables at once**: better or worse, you do not know why.
- **Cases covering only normal scenarios**: boundary and adversarial cases missing, and real users teach you the lesson in production.
- **Unfixed evaluation parameters**: temperature drifting around, noise drowning real changes.

## Chapter self-check

- [ ] Can design a case structure with expected tools/keywords;
- [ ] Can state the use cases of the four judging layers;
- [ ] Can list the five core metrics and explain why they are read as a group;
- [ ] Can classify failed cases and prioritize fixes;
- [ ] Knows the division of labor between evaluation and unit tests.
