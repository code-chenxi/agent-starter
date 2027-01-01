# 12 Cost and Token Budgets

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/12-cost-budget/main.py`, run: `python agent-lab/12-cost-budget/main.py`. Project landing spots: `app/agent/runtime.py`, `app/models/`, `app/observability/metrics.py`.

## Goals

- Accumulate input/output cost by model unit price, with no round's usage lost and accounts that add up;
- Pre-call estimation and interception: calls that don't fit the budget are never sent, instead of regretting them afterwards;
- As the budget runs low, degrade to a cheaper model; the task continues and the degradation is recorded;
- Over-limit circuit breaking with visible failure: never silently swap in a fake model to impersonate success, never silently swallow requests;
- Unknown models whose cost can't be computed fail closed; they are not treated as free.

Where the through-line principles land in this chapter: **failures must be visible** — budget exhaustion is an explicit error and observable event, not the model suddenly getting dumber or requests vanishing silently; **validate before use** — unit prices and usage come from config and provider responses, not from the model's self-report.

## Necessary Concepts

### The agent cost structure: every round burns money, longer chats burn more

Ordinary API calls have fixed cost; agents don't: each loop round resends the entire context (chapter 08), longer sessions mean larger per-round input, tool result backfill pushes the next round higher, and the model's "thinking" output tokens often cost several times the input unit price. A runaway loop (chapter 02's step limit guards against exactly this) can burn a normal user's weekly allowance in minutes. So cost control is not a finance-report concern; it's a runtime safety mechanism on par with step limits and timeouts.

The cost formula itself is simple:

```text
single-call cost = (input tokens × input price + output tokens × output price) / pricing unit
cumulative cost  = Σ single-call cost per round (aggregated by run/user/day dimensions)
```

The hard parts are three: where usage comes from so it's trustworthy, how unit prices are maintained, and what happens when the budget is exceeded. Taken in turn below.

### Usage accounting: provider response is authoritative, accumulated per round

Each model response carries usage (input/output token counts); that is the accounting basis. Rules:

- **Accumulate per round**, not just the last round (chapter 02's `add_usage` stressed this); a 6-round tool loop is 6 ledger entries;
- When usage is missing (provider didn't return it, streaming interrupted before the final frame), account by estimate and label it as estimated — never record 0; recording 0 is free passage and makes the budget decorative;
- Accounting dimension at minimum per run; production adds user/day dimensions for quotas; the ledger is persisted or fed into the metrics system (chapter 14), not just accumulated in memory — a budget that resets on restart is no budget.

Java comparison: this is the same playbook as API rate-limit counting and SMS credit deduction — counting must be persistent, deduction atomic. The difference: what's deducted here is money, and errors show up directly on the bill; the provider bill is the final reconciliation basis, and when the local ledger disagrees with the bill, the bill wins and the difference gets investigated (cache-hit discounts, batch discounts, etc. all cause gaps; the price table must be able to express them).

### Price table: config-injected, with price-check dates

Hard-coding unit prices in code is an incident incubator: provider price changes, new models, discount campaigns all need a code change and release to take effect, with wrong accounts in between. Rules:

- Unit prices live in config (next to `app/models/` model config): input/output prices, pricing unit, currency, and **price-check date**;
- A new model gets its price configured before it receives traffic; a model missing from the price table **fails closed**: the call is refused with a visible error, not passed through at 0 cost. The companion code's `Usage.cost` raising `UNKNOWN_MODEL_PRICE` for unknown models is this rule;
- The cheap model in the degradation chain needs a price too; degradation is not free.

### Pre-call estimation: intercept before sending

Accounting only after the call means overruns are discovered after the fact. Estimate before calling: input tokens are exactly computable (known once chapter 08 assembly finishes), output tokens are estimated at the cap (`max_tokens` or historical average). When the estimate doesn't fit the remaining budget, try in order:

1. **Degrade**: switch to the cheap model and re-estimate; if it fits, run on the cheap model and record the degradation;
2. **Shrink**: compress context (chapter 08) or lower the output cap, then re-estimate;
3. **Circuit-break**: if nothing fits, refuse the call with a visible `COST_BUDGET_EXCEEDED` error and send no request.

Estimation is inherently imprecise (output length unknown), so pre-call interception and post-call accounting work together: estimation prevents large overruns, accounting keeps the cumulative total exact, and actual overruns open the circuit breaker too. The companion code's `choose_model` is this decision order.

### Degradation: swap the model, not the semantics; leave a trace

Degrade proactively to the cheap model when budget usage hits a waterline (80% in the companion code) instead of waiting to hit the wall. Degradation rules:

- **Swap only the model, not task semantics**: system prompt, tool list, and validation discipline all stay; the cheap model is weaker, so the validation layer backstops it (tool allowlist, argument schema, approval — none may be dropped);
- **Degradation leaves a trace**: logs and metrics record "this round degraded due to budget", so quality drops can be explained instead of users feeling "it suddenly got dumber" with nothing to investigate;
- The degradation chain is defined in advance (strong → cheap → refuse), not improvised; rounds involving dangerous tools degrade more cautiously — weaker models are more easily swayed by injection phrasing (chapter 13), and such rounds may skip degradation and circuit-break for a human instead.

### Circuit breaking: once open, refuse everything until reset

Budget exhaustion opens the circuit breaker; subsequent calls are refused immediately with `COST_CIRCUIT_OPEN` until periodic reset (daily quota refills on schedule) or human intervention (top-up, budget adjustment). The Java comparison is Resilience4j/Sentinel circuit breakers: open state fails fast, protects the downstream (here, the wallet), half-open probes recovery. The difference: the recovery condition isn't "downstream is healthy again" but "budget is replenished", so the reset policy binds to the quota cycle and is fixed in config.

Design how circuit breaking surfaces: for users, a clear message ("today's quota is used up" style copy, per product); for the system, an error code + metrics + alerting. The worst option is silently degrading to a fake model / cached answer impersonating normal service — users think they're using the real model while receiving a brush-off answer; that's an integrity problem, not just a technical one. The mock model is for offline development only (chapter 01); production paths never auto-switch to mock after circuit breaking.

### Cost attribution: where the money went must be decomposable

A reconciled total is only the baseline; operations and optimization need attribution: by model (how much the strong model takes), by feature (summary-compression calls from chapter 08, memory recall, main conversation), by user (who the cost heavyweights are — legitimate heavy use or scripted volume). Attribution data comes from dimension labels attached at accounting time; unlabeled at that moment means never decomposable afterwards. Direct uses of attribution: tuning the degradation chain (which call types degrade without quality loss), verifying context-compression payoff (money saved by compression vs. money spent on summary calls), and spotting anomalous users. Without attribution, cost optimization is just guessing which model to cut.

<details class="fold-quote"><summary>Supplement: how to slice budget dimensions — per run, per user, global</summary>

Three budget layers guard against different incidents; production should have at least two:

- **Per-run budget**: guards against a single task's runaway loop burning money, double insurance with the step limit (chapter 02); over-limit stops this run and returns the completed portion.
- **User/tenant quota**: guards against single-user abuse or scripted volume; resets daily/monthly, circuit breaking affects only that user.
- **Global budget**: guards against overall bill explosion (campaign traffic, attacks); when triggered, site-wide degradation or circuit breaking with alerting for human intervention.

Each layer accounts and circuit-breaks independently; any layer tripping errors visibly and names which layer, so debugging doesn't guess. Finer dimensions raise the bar for ledger storage and atomic deduction; start with per-run + global, add the user layer as needed.

</details>

### Interaction with step and timeout limits

The cost budget, chapter 02's step limit, and per-round timeouts are three independent gates; any one tripping stops the run: steps guard against loop-count runaway, timeouts against single-round hangs, budget against burning through money. Every gate trip surfaces visibly naming which gate stopped it, returning the completed portion rather than voiding the whole run. Tune the three together: loosening the step limit requires checking whether the budget withstands the worst-case cost of a full-step run (steps × max per-round cost); if not, adjust the budget or degradation chain first instead of discovering contradictory config through frequent circuit breaks.

## Hands-on Tasks

Implement step by step on `app/` (run the companion code first to see the shape, then land it in the project):

1. Run the example: `python agent-lab/12-cost-budget/main.py`; shrink the budget and watch the degradation/circuit-break trigger order; verify unknown models fail closed.
2. `app/models/`: price config (model name, input/output unit prices, pricing unit, currency, price-check date); validate at startup that every model in use has a price, failing startup visibly if missing.
3. `app/agent/runtime.py`: per-round accounting (provider usage authoritative, estimated and labeled when missing), accumulated per run; the ledger is queryable (what this round/run cost).
4. Pre-call estimation: after context assembly, estimate cost; over remaining budget, decide in degrade → shrink → circuit-break order; degradation facts go to logs and metrics.
5. Circuit breaker: opens on budget exhaustion, subsequent calls fail fast, resets on the quota cycle; circuit-break events alert (at minimum, metric counts).
6. User messaging: circuit breaking/degradation have a clear user-facing copy path; never silently switch to mock or impersonate a normal answer.
7. Reconciliation: export the local ledger and reconcile against the provider bill once; record difference causes (cache discounts, etc.) in the price config comments.

## Code Example

Excerpted from the guard decision in `agent-lab/12-cost-budget/main.py`:

```python
    def choose_model(self, wanted: str, est_input: int,
                     est_output: int) -> str:
        """调用前决策：先预估再放行，超了就熔断，临界就降级。

        返回实际要用的模型名；熔断时抛错显形，不静默换免费假模型
        冒充成功。降级只换模型不换任务语义，调用方要记录降级事实。
        """
        if self.circuit_open:
            self.blocked_calls += 1
            raise RuntimeError("COST_CIRCUIT_OPEN: 预算熔断已打开")
        estimate = Usage(wanted, est_input, est_output).cost
        if estimate > self.remaining:
            # 强模型装不下：先试降级，降级也装不下才熔断
            if wanted != "cheap" and \
                    Usage("cheap", est_input, est_output).cost <= self.remaining:
                self.degraded_calls += 1
                return "cheap"
            self.circuit_open = True
            self.blocked_calls += 1
            raise RuntimeError("COST_BUDGET_EXCEEDED: 预估成本超预算")
        if self.spent >= self.budget_yuan * self.degrade_at \
                and wanted == "strong":
            self.degraded_calls += 1
            return "cheap"
        return wanted
```

Unit prices and unknown-model handling (same file):

```python
# 单价：元 / 千 token（演示数字，真实值走配置并标注核价日期）
PRICES: dict[str, tuple[float, float]] = {
    "strong": (0.010, 0.030),   # (输入, 输出)
    "cheap": (0.001, 0.002),
    "mock": (0.0, 0.0),
}

    @property
    def cost(self) -> float:
        if self.model not in PRICES:
            # 未知模型算不出钱：fail-closed，不能当免费放行
            raise KeyError(f"UNKNOWN_MODEL_PRICE: {self.model}")
        in_price, out_price = PRICES[self.model]
        return (self.input_tokens * in_price
                + self.output_tokens * out_price) / 1000
```

Note that degradation and circuit breaking are both counted (`degraded_calls`/`blocked_calls`); the report shows how many degradations and blocks happened this cycle — the budget mechanism itself must be observable.

## Acceptance Criteria

- [ ] All example assertions pass: `python agent-lab/12-cost-budget/main.py` prints that assertions passed;
- [ ] Unit-price math is correct: strong at 1000 input + 1000 output costs the sum of the configured unit prices;
- [ ] Unknown-model calls are refused (fail-closed), producing no free calls;
- [ ] Per-round accounting accumulates correctly; a multi-round tool loop's bill equals the sum of rounds, not just the last round;
- [ ] Missing usage is accounted by estimate and labeled, never recorded as 0;
- [ ] After budget usage hits the waterline, calls auto-degrade to the cheap model, with degradation facts in logs/report;
- [ ] When the estimate exceeds budget and degradation doesn't fit either, circuit breaking surfaces visibly and no request is sent (proven by call counts);
- [ ] After the circuit opens, subsequent calls are refused fast, recovering on quota-cycle reset or manual reset;
- [ ] On circuit breaking, users get a clear message; production paths never silently switch to mock to impersonate an answer;
- [ ] `.venv/bin/python -m pytest -q` is fully green.

## Common Pitfalls

- Recording only the last round's usage, undercounting tool-loop bills by a wide margin;
- Unit prices hard-coded with no price-check date, wrong accounts long after provider price changes;
- Unknown models passed through at 0 cost; a new model launched without price config runs free;
- Post-call accounting only, no pre-call interception, so one large call blows through the budget;
- Degradation without a trace: users feel the model got dumber, with no explanation or debugging path;
- Silently switching to mock/cached answers after circuit breaking, impersonating normal service — integrity and quality both lost;
- Budget ledger only in memory, reset on restart, circuit breaking decorative;
- Missing usage recorded as 0, making every streaming-interrupted call free;
- Degrading validation along with the model: weak model + loose validation swayed by injection (chapter 13).
