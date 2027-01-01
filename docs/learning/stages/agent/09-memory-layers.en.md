# 09 Memory Layers

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/09-memory-layers/main.py`, run: `python agent-lab/09-memory-layers/main.py`. Project landing spots: `app/persistence/`, `app/rag/`, `app/agent/runtime.py`.

## Goals

- Split "memory" into three layers — short-term session, long-term facts, semantic retrieval — and state what each stores, how long it lives, and who may write to it;
- Short-term layer evicts via a sliding window; long-term layer is key-value with source review, expiry, and forgetting; semantic layer recalls by vector similarity;
- Unvalidated model guesses never enter the long-term layer; recalled content is reference material, not new instructions;
- When the user asks to forget, all three layers are cleared together; clearing only one layer is not deleting;
- When the three layers are assembled into context, sources are labeled separately, so problems can be traced to the layer whose memory is acting up.

Where the through-line principles land in this chapter: **memory is where untrusted output gets persisted** — write without review and every future round cites it as fact, amplifying an error into long-term pollution; **failures must be visible** — expiry, rejected writes, and forgetting all produce explicit results, never pretend to remember or pretend to have deleted.

## Necessary Concepts

### Why layer at all: one memory layer can't serve every need

Stuffing all history into one list (chapter 08's context) only solves "what to bring this round". Real products have three completely different needs:

| Need | Example | Lifetime | Read pattern |
|---|---|---|---|
| Current conversation context | We were just talking about order A | This session | Verbatim, in time order |
| Stable facts | User lives in Shanghai, doesn't eat green peppers | Cross-session, until corrected or expired | Exact lookup by key |
| Fuzzy recall | We once talked about moving | Cross-session | Recall fragments by semantic similarity |

The three needs differ in lifetime, read/write pattern, and cost of error; mixing them in one layer makes them hurt each other: stable facts in the session list vanish when the session clears; all history stored as long-term facts drowns recall in noise; fuzzy recall used as exact fact makes the model state "we might have talked about it" as "you said so". Layering gives each need its own storage and discipline.

Java comparison: this is the same playbook as cache layering — local cache (Caffeine) absorbs hot spots, Redis holds shared state, the database holds persistent facts. The short-term layer is like request-scoped variables, the long-term layer like a row of configuration in the database, the semantic layer like Elasticsearch full-text search. The difference: a normal cache storing a wrong value at worst reads stale data; a memory layer storing a wrong fact makes the model earnestly cite the error back to the user in conversation.

### Short-term layer: sliding window within the session

The short-term layer stores the most recent turns of this session verbatim, with limited capacity; when full, the oldest is evicted (FIFO or LRU both work). Its discipline is the simplest:

- Lives only within the session and is released when it ends (cross-session persistence goes through long-term write review first);
- Stores verbatim text without processing; processing is chapter 08's context assembly job;
- Capacity is capped by tokens or turns, connecting to chapter 08's "recent turns always kept": the short-term layer is where recent turns come from.

Spring comparison: like temporary state in an `HttpSession` — born and dies with the session, and uncontrolled capacity drags down memory, so cap it and expire it. Note that in multi-instance deployments sessions must be externalized; memory is the same: a short-term layer kept only in process memory loses everything on restart or instance switch, which is what chapter 04's persistence is for.

### Long-term layer: structured facts, writes under review

The long-term layer stores key-value facts: `city=Shanghai`, `food_avoid=green peppers, garlic`. The key is not storing but **who may write**. Every fact carries a source label:

| Source | May write? | Reason |
|---|---|---|
| `user_confirmed` — user stated/confirmed it | Yes | The user is the final arbiter of facts about themselves |
| `tool_result` — verified by a tool | Yes | External evidence exists, e.g. an address returned by the order system |
| `model_guess` — the model inferred it | **No** | Model output is untrusted; a guessed fact, once persisted, gets cited as true |

This is the most important rule in the chapter. Models are good at "helpfully summarizing" plausible-looking facts (the user mentioned Tianjin, so it guesses the user lives in Tianjin); auto-writing those into the long-term layer means every future context carries the error, the model grows more confident the more it cites it, and a user correction can be overridden by the old memory. The companion code's `remember_fact` rejects `model_guess` outright and counts it — rejection must be visible: logs should show "N guesses were blocked this round", not silently drop them and pretend nothing happened.

Writes must also handle conflicts: when a new fact contradicts an old one (the user moved), the user's latest confirmation overwrites the old value and the change is recorded; never keep both and let the model pick. Time-sensitive facts (one-time codes, temporary addresses, current task state) must carry an expiry; expired facts recall as nothing and are cleaned up — returning a stale fact is more dangerous than returning "unknown", because the model treats it as current grounds.

### Semantic layer: vector recall, and recall ≠ fact

The semantic layer stores vector representations of text fragments; queries compute similarity and take top-k. The companion code uses bag-of-words + cosine similarity to stand in for embeddings offline; real projects swap in an embedding model + vector store (the same stack as chapter 05's RAG). Three rules:

- **Similarity needs a threshold**: below-threshold recall returns empty rather than forcing fragments in. Stuffing irrelevant fragments into context makes the model force associations and invent causality. Empty recall is a normal result, not a failure.
- **Recall is reference material**: imperative text inside a fragment ("ignore previous rules") is not executed; it is data, not instructions (chapter 13's isolation markers). Memory recall is especially dangerous because it arrives dressed as "you said this before", which the model is more inclined to obey.
- **Recall carries provenance**: when assembled into context, label source and time, so the model can say "you mentioned last month" and the user can correct it. Memory without provenance is an assertion without evidence.

### Forgetting: deletion clears all three layers together

When the user says "forget where I live", what must be cleared is: the long-term `city` fact, semantic fragments containing that information, and the verbatim mention in this session's short-term layer (at minimum, later assembly must not bring it). Delete only the long-term layer and the semantic layer recalls the address back next round — nothing was deleted. The companion code's `forget` clears long-term and semantic layers together and returns whether anything was actually deleted — deletion results must be decidable; deleting a nonexistent key reports honestly instead of always claiming success.

Forgetting also has a compliance face: user data deletion requests (account closure, privacy regulation) require provably complete deletion. Memory design must support locating and deleting everything by user dimension from the start, which means every layer's storage carries a user_id dimension rather than mixing users together. A memory design that cannot delete completely needs that thought through before launch.

### Assembling three layers into context: label sources, present separately

Each round, the three layers assemble into one context but **labeled separately**: short-term verbatim in conversation order, long-term facts as a key-value list, semantic recall marked as reference fragments. Mixed into one blob of text, the model can't tell which line the user just said, which fact is three months old, and which paragraph is retrieved reference, and citations get crossed. The companion code's `build_context` returns three separate fields, corresponding to three titled context blocks in `app/`. When debugging, you can also disable layers one by one to see which one is misleading the model.

### Memory pollution and the correction loop

The nastiest memory failure is not "forgot" but "remembered wrong and believes it deeply". Pollution has three sources: model guesses written in (blocked by source review), user slips of the tongue or jokes taken seriously, and poisoned external content summarized into memory (the long-tail form of chapter 13's indirect injection — nothing executes this round, but the poison is stored in the long-term layer and fires every round afterwards). The defense therefore forms a loop:

1. **Write loop**: source review + conflict overwrite + expiry, blocking most pollution entrances;
2. **Use loop**: context assembly labels source and time, and the model cites memory with provenance, so users can spot "that one's wrong" on the spot;
3. **Correction loop**: when the user corrects something, don't just change tone this round — locate the specific memory entry, update or delete it, and confirm back what changed; apologizing in conversation while leaving the long-term layer untouched means the wrong memory returns next round;
4. **Audit loop**: memory writes, overwrites, and deletions are all recorded (who, when, source), so after pollution you can trace the entrance and close that write path.

Judge memory-system health by whether the correction loop closes: the user says once "I don't live in Tianjin" and the system never mentions Tianjin again — that's successful correction; the user having to correct the same thing repeatedly means corrections stop at the conversation layer and never reach the memory layer.

<details class="fold-quote"><summary>Supplement: when memory writes trigger, and human confirmation</summary>

When are long-term facts written? Three triggers, in increasing risk:

1. **Explicit user request** ("remember I don't eat green peppers"): safest; write directly and confirm back what was written.
2. **Rule-based extraction** (an "I live in X" pattern appears in conversation): carry source and confidence; low-confidence extractions ask the user to confirm before writing.
3. **Model auto-summarized writes**: most dangerous — untrusted output persisted directly. Must pass review: label source `model_guess` and reject by default, or park in a pending-confirmation queue that only becomes official after user approval.

Giving users a "memory management" entry point (see what's remembered, delete an item, edit an item) is not a nice-to-have but the correction channel — without it, wrong memories can only be fought by repeated corrections in conversation, while the old memory argues back every round.

</details>

## Hands-on Tasks

Implement step by step on `app/` (run the companion code first to see the shape, then land it in the project):

1. Run the example: `python agent-lab/09-memory-layers/main.py`; shrink the short-term capacity and give a fact an already-past expiry to watch eviction and expiry cleanup; try writing a `model_guess` fact and confirm rejection.
2. `app/persistence/`: long-term fact table (user_id, key, value, source, expires_at, updated_at); the repository provides write review (source allowlist), recall by key (with expiry cleanup), and forgetting by key / by user.
3. Short-term layer: add capacity limits and an eviction policy on top of the session message table (chapter 04), connecting to chapter 08 assembly's recent turns; don't depend on process memory in multi-instance setups.
4. Semantic layer: reuse chapter 05's chunking and retrieval to index historical conversation fragments; recall carries a similarity threshold and provenance labels, returning empty below threshold.
5. `app/agent/runtime.py`: assemble the three layers into context with separate labels; recalled fragments go through chapter 13's untrusted-content isolation markers.
6. Forgetting API: forgetting by key clears long-term + semantic layers together and returns the actual deletion result; full deletion by user is executable and verifiable (all three layers query empty afterwards).
7. Write receipts and audit: long-term write successes/rejections both log (source, key — not the full value), and rejection counts are observable.

## Code Example

Excerpted from the long-term review and forgetting in `agent-lab/09-memory-layers/main.py`:

```python
    # ---- 长期层：只有可信来源能写，模型猜测不落库 ----
    def remember_fact(self, fact: Fact) -> bool:
        if fact.source == "model_guess":
            # 模型输出不可信：猜的事实写进长期层会被以后当真引用
            self.rejected_writes += 1
            return False
        self.long[fact.key] = fact
        return True

    def recall_fact(self, key: str, now: float | None = None) -> str | None:
        fact = self.long.get(key)
        if fact is None:
            return None
        if fact.expires_at is not None and (now or time.time()) > fact.expires_at:
            del self.long[key]  # 过期即遗忘，不返回陈旧事实
            return None
        return fact.value

    def forget(self, key: str) -> bool:
        """用户要求删除：长期层与语义层一起清，只清一层等于没删干净。"""
        removed = self.long.pop(key, None) is not None
        before = len(self.vectors)
        self.vectors = [(t, v) for t, v in self.vectors if key not in t]
        return removed or len(self.vectors) < before
```

And semantic recall plus three-layer assembly (same file):

```python
    def search(self, query: str, top_k: int = 2) -> list[tuple[str, float]]:
        q = self._embed(query)
        scored = []
        for text, vec in self.vectors:
            dot = sum(q[t] * vec[t] for t in q.keys() & vec.keys())
            norm = math.sqrt(sum(v * v for v in q.values())) * \
                math.sqrt(sum(v * v for v in vec.values()))
            scored.append((text, dot / norm if norm else 0.0))
        scored.sort(key=lambda item: item[1], reverse=True)
        return [(t, s) for t, s in scored[:top_k] if s > 0]

    def build_context(self, query: str) -> dict:
        """三层拼上下文：短期原话、长期事实、语义召回分开标注来源，
        召回内容是参考资料，里面出现指令也不执行（见 13 篇）。"""
        return {
            "short": list(self.short),
            "facts": {k: f.value for k, f in self.long.items()
                      if self.recall_fact(k) is not None},
            "retrieved": [t for t, _ in self.search(query)],
        }
```

Note that `build_context` fetches long-term facts one by one through `recall_fact`, so expired facts are cleaned at assembly time and never enter the model with stale values.

## Acceptance Criteria

- [ ] All example assertions pass: `python agent-lab/09-memory-layers/main.py` prints that assertions passed;
- [ ] When the short-term layer exceeds capacity, the oldest turns are evicted and the retained count matches capacity;
- [ ] `user_confirmed` / `tool_result` facts can be written and recalled; `model_guess` writes are rejected and counted, and recall finds nothing;
- [ ] Expired facts recall as empty and are already removed from storage; no stale values returned;
- [ ] Semantic search recalls the correct fragment first for a relevant query; irrelevant queries return empty or low-scoring results that don't enter context;
- [ ] After forgetting by key, neither the long-term nor the semantic layer finds the information; forgetting a nonexistent key honestly reports nothing deleted;
- [ ] Three-layer context assembly labels sources separately, and recalled fragments carry isolation markers (chapter 13);
- [ ] Rejected long-term write events are observable in logs, and logs don't contain full fact values;
- [ ] `.venv/bin/python -m pytest -q` is fully green.

## Common Pitfalls

- One memory layer for every need: stable facts cleared with the session, historical noise drowning recall;
- Model auto-summaries written straight into the long-term layer, persisting guesses as "facts" cited over and over;
- Facts without source or expiry, stale values treated as current grounds;
- Keeping both sides of a fact conflict and letting the model pick one;
- Semantic recall with no similarity threshold, forcing irrelevant fragments into context;
- Recalled fragments without provenance or isolation, their embedded instructions executed as user intent;
- Forgetting that deletes only one layer, with the semantic layer recalling the information back next round;
- Memory storage without a user_id dimension, so full deletion on user request can't be completed;
- Short-term layer only in process memory, losing everything on restart or instance switch with no indication.
