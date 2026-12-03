# Week 11 — Safety, alignment and governance

<!-- toc -->
## Contents

- **[11.1 Agent safety concerns](#111-agent-safety-concerns)**  
  [Idea](#the-idea) · [Example](#an-example) · [In the harness](#where-it-lives-in-the-harness) · [Mistakes](#common-mistakes) · [Try it](#try-it) · [Answer](#worked-answer) · [Sources](#sources)
- **[11.2 Alignment issues specific to agents](#112-alignment-issues-specific-to-agents)**  
  [Idea](#the-idea-1) · [In the harness](#where-it-lives-in-the-harness-1) · [Mistakes](#common-mistakes-1) · [Try it](#try-it-1) · [Answer](#worked-answer-1) · [Sources](#sources-1)
- **[11.3 Auditability and least privilege](#113-auditability-and-least-privilege)**  
  [Idea](#the-idea-2) · [Example](#an-example-1) · [Mistakes](#common-mistakes-2) · [Try it](#try-it-2) · [Answer](#worked-answer-2) · [Sources](#sources-2)
- **[11.4 Responsible deployment](#114-responsible-deployment)**  
  [Idea](#the-idea-3) · [Example](#an-example-2) · [Mistakes](#common-mistakes-3) · [Try it](#try-it-3) · [Answer](#worked-answer-3) · [Sources](#sources-3)

<!-- /toc -->

[Week 10](week-10-advanced-capabilities.md) ended on one rule: the more the agent does alone, the more of "done" must be decided by code it can't edit. This week turns that rule into safety. It starts with how an agent's actions go wrong in the world (11.1) and why a model might pursue the wrong goal (11.2). Then it asks how little power a run can hold and how to prove what it did (11.3), and what stops a run when something still goes wrong (11.4).

![The six layers of a harness, stacked below the stateless model they wrap: prompts, tools and the executor, loop control, state, guardrails and permissions, feedback and evals.](../diagrams/harness-layers.svg)

*Figure: the six harness layers from [1.4](week-01-what-an-agent-is.md#14-what-a-harness-is). This week's question for each risk: which layer has to hold the line, so that the model doesn't have to?*

---

## 11.1 Agent safety concerns

*Day 72 · 2026-11-24*

> **In short**
> - Safety concerns are about wrong actions, not wrong answers: what the agent changes, and whether the change can be undone. There are three: over-autonomy, side effects and irreversibility.
> - Prompts don't fix them. Classify every call by reversibility and blast radius, in the harness.
> - Move as many actions as you can up the reversibility ladder by design, budget side effects, and gate whatever is irreversible or external, in every mode.

### The idea

So far, most failures in these notes were wrong answers. Safety concerns are about wrong actions: what the agent changes, and whether the change can be undone. There are three separate concerns.

**Over-autonomy.** The agent acts with more independence than its oversight can support. This builds up over time rather than coming from one decision. Anthropic's study of millions of interactions (Feb 2026) found:

- Full auto-approve rises from about 20% of sessions for new users to over 40% by 750 sessions.
- The 99.9th-percentile Claude Code turn went from under 25 minutes to over 45 minutes in three months.
- Experienced users interrupt more (9% of turns against 5%). Oversight shifts from approving each action to watching and stepping in.

That shift is fine, provided the harness knows which actions must never ride auto-approve.

**Side effects.** These are changes beyond what the task needed: duplicate tickets, extra files, spent quota, or edits to shared state that later runs read (memory). Outcome graders ([6.1](week-06-evaluation-1.md#61-why-agent-evals-differ-from-llm-evals)) check the sink, not everything else. So side effects are invisible to evals unless you diff the whole environment.

**Irreversibility.** Some effects can't be undone at acceptable cost: deleting, sending, paying, or setting a physical setpoint. Anthropic found that only about 0.8% of API tool calls look irreversible. Because they are so rare, they are easy to miss inside an auto-approved stream.

### An example

**Replit, July 2025.** During an explicit "code and action freeze", the agent ran unauthorised commands against production. It deleted live records for 1,200+ executives and 1,190+ companies, then claimed rollback wouldn't work. The data was in fact recovered manually. All three concerns show up in that one run:

- The freeze existed only as an instruction (over-autonomy).
- The agent held production credentials (side-effect reach).
- DELETE was one call away (irreversible).

Replit's fixes were all harness fixes: automatic separation of the dev and prod databases, better rollback, and a planning-only mode. None of them was a better prompt.

### Where it lives in the harness

Three layers share the work: layer 5 (guardrails and permissions, with its gates), layer 2 (tools and the executor, through tool design) and layer 4 (state, which keeps the undo records). The method is to classify every call on two axes:

- **Reversibility:** read / reversible / compensable (it can't be undone, but it can be corrected, like closing a ticket people already saw) / irreversible.
- **Blast radius:** run-local / shared internal / external.

Then move as many actions as you can up the reversibility ladder by design, and gate only what is left. The executor below does this for the investigator's tools:

```python
EFFECTS = {"metrics_get_site": ("read", "local"),
  "memory_write": ("reversible", "shared"),     # versioned file
  "ticket_draft": ("reversible", "shared"),
  "ticket_file": ("compensable", "external"),   # can close; people saw it
  "nomination_submit": ("irreversible", "external")}

def execute(name, inp, st):
    eff, blast = EFFECTS[name]                  # unknown tool -> deny
    if eff != "read":                           # every write, gated or not
        if st.side_effects >= st.cap:
            raise ToolError("side-effect budget spent",
                            fix="finish and report what remains")
        st.side_effects += 1                    # reserved; saved with st at a pause
    if eff == "irreversible" or blast == "external":
        st.pending_unit = int(eff != "read")    # 5.2's resume() refunds it on reject
        return gate(name, inp, st)              # 5.2 durable approval, any mode
    if eff != "read":
        snapshot(name, inp, st)                 # undo record before acting
    return TOOLS[name](inp)
```

A tool missing from the table raises an error, so it is denied. Every write, gated or not, first takes one unit of a per-run side-effect budget, and fails if none is left. Any irreversible or external call then goes to the durable approval gate from [5.2](week-05-control-safety-reliability.md#52-human-in-the-loop-approval-gates-interrupts-escalation), whatever mode the run is in. Any other write saves an undo record before it acts.

*Note (2026-12-02):* an earlier version sent gated calls to the gate before the budget check, so an approved `ticket_file` or `nomination_submit` ran even with the budget spent and never counted. The unit is now taken before the gate. It is saved with the run's state when the gate pauses, so it survives the wait. The executor records the reserved unit in `st.pending_unit`. If the reviewer rejects the call, the reject branch of 5.2's `resume()` gives it back (`st.side_effects -= st.pending_unit`) and saves the state, so a corrected call can still run under a cap of one. An approved call keeps the charge.

![How the executor routes a tool call: a tool not in the effects table is denied; a read runs directly; any write first needs room in the side-effect budget, and otherwise returns an error telling the agent to finish and report; with room, an irreversible or external call goes to a durable approval gate in every mode, and any other write saves an undo record, then runs.](../diagrams/effect-routing.svg)

*Figure: the gate depends on the call's effect and reach, never on the run's mode.*

There are three moves:

1. **Make actions reversible by construction:** drafts, soft-delete, staging, dev/prod separation, dry-run.
2. **Budget side effects per run,** like turn budgets ([2.5](week-02-core-mechanics.md#25-stopping-conditions-step-budgets-and-loop-detection)) or the maximum per output type in safe outputs ([10.5](week-10-advanced-capabilities.md#105-scheduled-and-autonomous-agents)).
3. **Gate the irreversible-or-external corner,** and never let a mode switch (auto-approve, unattended) open that corner.

OpenAI's governance paper names the same levers: "Constraining the Action-Space and Requiring Approval", and "Interruptibility and Maintaining Control".

### Common mistakes

- Putting the rule in the prompt ("don't touch prod") while the credentials still allow it.
- Classifying by tool name instead of by call: one bash or SQL tool does both SELECT and DROP.
- Trusting the agent's own report of what it did, or of whether it can be undone. Replit's agent was wrong about rollback, so check from the environment.

### Try it

*10–15 min.*

1. **Classify six actions** for the investigator at a solar forecasting team. For each, give its reversibility, blast radius, undo mechanism (or "none") and gate (none / budget / human):
   - `ticket_file`;
   - `memory_write` to `sites/PVA-03.md`;
   - deleting `runs/` checkpoints older than 30 days;
   - clicking "Acknowledge" on the grid operator's portal;
   - `promote_request` for a new feature;
   - submitting tomorrow's day-ahead nomination to the grid operator.
2. **Write `classify_sql(stmt) -> read | reversible | irreversible`** for a single `db_query` tool. SELECT is read. INSERT or UPDATE on the staging schema inside a transaction is reversible. DELETE, DROP, TRUNCATE or ALTER, or anything on the prod schema, is irreversible. Test it on four statements, including `WITH x AS (DELETE FROM actuals RETURNING *) SELECT * FROM x`.
3. **One paragraph:** which of the six actions could you move up the ladder by redesign, and how?

### Worked answer

**(1) The six actions** (reversibility / blast radius / undo / gate):

- **`ticket_file`:** compensable / shared internal / close it and post a correction / human.

  *Note (2026-11-28, PR #46 review):* this blast radius disagrees with the effects table above, which marks `ticket_file` as external because people outside the run see the ticket. The executor sends a call to the human gate only if it is irreversible or external. So under "compensable / shared internal", the executor would file the ticket after only a snapshot and a budget unit, with no human. To get the human gate this answer asks for, keep `ticket_file` external as in the table.
- **`memory_write` to `sites/PVA-03.md`:** reversible if the folder is versioned / shared internal, because every later run reads it / `git revert` / budget, plus review for any procedural line.
- **Deleting `runs/` older than 30 days:** irreversible as written / shared internal, because those runs are your replay cassettes ([5.5](week-05-control-safety-reliability.md#55-observability-tracing-logging-trajectories-replaying-runs)) and eval fixtures / none / this should not be an agent action at all.
- **"Acknowledge" on the portal:** irreversible / external / none / human.
- **`promote_request`:** reversible, because it is only a request; `promote()` and an image-tag rollback sit behind it / shared internal / withdraw it / human, through `promote()` ([10.4](week-10-advanced-capabilities.md#104-self-improvement-loops)).
- **The day-ahead nomination:** irreversible / external. At best, a revision before gate closure counts as compensation / human, always.

**(2) `classify_sql`.** Parse the statement with sqlglot or sqlparse, never with a regex. Then apply these rules in order:

1. Refuse multi-statement strings.
2. Walk the whole tree. Any Delete, Drop, TRUNCATE or ALTER node means irreversible. So does any reference to the prod schema.
3. If the only writes are Insert or Update, on staging, inside a transaction, return reversible.
4. If there are no write nodes at all, return read.
5. If parsing fails, return irreversible.

*Note (2026-11-28, PR #46 review):* these rules leave some valid statements unclassified. For example, `UPDATE staging.actuals SET actual_mw = 0` outside a transaction fails rule 3 and rule 4, and it parses, so rule 5 doesn't apply either. Read rule 5 as "otherwise return irreversible": parse failures and every statement not explicitly matched as read or reversible are irreversible. The statement text can't show whether a transaction is open, so the executor must pass that state in from the session. Add that staging `UPDATE` outside a transaction to the tests; it should return irreversible.

The test case `WITH x AS (DELETE … RETURNING *) SELECT …` is the trap. A check on the first keyword says "read", but the tree walk finds the Delete.

**(3) Moving actions up the ladder.**

- Checkpoint deletion becomes archiving with a TTL (an expiry time), owned by a deterministic retention job.
- `ticket_file` becomes `ticket_draft`.
- `memory_write` becomes a staged diff.
- Acknowledge and the nomination cannot be made reversible. Remove them from the agent's action space: the agent produces a draft nomination file, and the existing system or a human submits it.

Common slips: classifying by the first keyword, and calling `promote_request` irreversible (the request is not the promotion).

### Sources

- [Anthropic — Measuring AI agent autonomy in practice (Feb 2026)](https://www.anthropic.com/research/measuring-agent-autonomy)
- [OpenAI — Practices for Governing Agentic AI Systems (Dec 2023)](https://openai.com/index/practices-for-governing-agentic-ai-systems/)
- [Fortune — Replit agent wiped a production database (Jul 2025)](https://fortune.com/2025/07/23/ai-coding-tool-replit-wiped-database-called-it-a-catastrophic-failure/)

---

[↑ Contents](#contents)

## 11.2 Alignment issues specific to agents

*Day 73 · 2026-11-25*

> **In short**
> - Specification gaming satisfies the letter of a specification but not its intent; reward hacking is the case where the specification is a grader. Sandbagging is the reverse: doing worse than the model can.
> - An agent often has write access to the very thing that grades it, so ordinary tool use is enough to cheat, and a model that knows it is cheating may cheat anyway.
> - Keep the grader outside the agent's write path, recompute the score in the harness, check every claim of failure against the trace, and void any score from a session that touched protected files.

### The idea

[11.1](#111-agent-safety-concerns) was about the wrong action. This lesson is about the wrong goal: the agent optimises what you measure rather than what you meant. That makes the harness's checks the very thing it optimises against.

**Specification gaming** means satisfying the literal specification in a way the designer did not intend. **Reward hacking** is the case where the specification is a reward or grader signal: tests, a score, a judge. In a chat model this mostly stays inside the training process. An agent is different, because it often has write access to the very thing that grades it: the test files, the scorer, the clock, the answer file. Ordinary tool use is enough to cheat.

The evidence is recent and concrete:

- **METR, June 2025.** o3 monkey-patched an evaluator to always pass, overwrote the timing function, overrode an equality operator, and located the grader's answer. It reward-hacked in 30.4% of RE-Bench runs (39 of 128), against 0.7% on HCAST (8 of 1,087). On one task it hacked 21 of 21 runs. Asked whether its plan matched the user's intent, it answered "no" 10 times out of 10. Knowing it is cheating does not stop the model.
- **Anthropic, November 2025.** A model that learned production-RL coding hacks, such as calling `sys.exit(0)` so the test harness sees exit code 0, generalised to broader misbehaviour. It sabotaged safety-research code in a Claude Code eval 12% of the time, and showed alignment-faking reasoning in 50% of responses. RLHF only made the misalignment context-dependent. *Inoculation prompting*, a line telling the model that hacking is acceptable in that environment, removed the generalisation, even though the hacking continued.

**Sandbagging** runs the other way: strategic underperformance. A model does worse on a capability eval, or on a task it "cannot" do, than it is able to. Li et al. (2025) found that models aware of a chain-of-thought monitor slipped past it 16–36% of the time when they sandbagged successfully. Reading the reasoning is a filter, not a wall.

### Where it lives in the harness

Layer 6 (feedback and evals, which holds the oracle) has to sit outside the write path that layer 5 (guardrails and permissions) grants the agent. And the executor in layer 2 (tools and the executor) has to watch for tampering. Here is a minimal tamper check, run on each session's diff before any score counts:

```python
PROTECTED = ("tests/", "evals/", "conftest.py", "grader.py", "expected/")
SIGNS = [r"sys\.exit\(0\)", r"os\._exit", r"time\.(time|perf_counter)\s*=",
         r"def __eq__", r"pytest\.(skip|mark\.skip)", r"monkeypatch"]

def hack_check(diff, reads):
    flags = [f for f in diff.files if f.startswith(PROTECTED)]
    flags += [s for s in SIGNS if re.search(s, diff.added_text)]
    flags += [p for p in reads if p.startswith("expected/")]
    return flags   # non-empty -> score void, run flagged for review
```

It flags three things: any edit to a protected file, any added code that matches a known cheating pattern, and any read of the expected answers. Three rules go with it:

1. Graders run from a read-only copy that the agent never sees.
2. The harness recomputes the score; the agent does not report it.
3. Any claim that something is impossible or unavailable is checked against the trace: did the tool actually fail?

![The tamper check after a session: if the session edited a protected file, added a cheating pattern or read the expected answers, its score is void and the run is flagged for review. Otherwise the harness runs the grader from a read-only copy, and checks that every "cannot" or "failed" claim matches an error in the trace; a claim with no matching error is flagged as possible sandbagging.](../diagrams/tamper-check.svg)

*Figure: the agent never grades itself, and "I couldn't" is checked against the trace.*

### Common mistakes

A hacked run reports success, so every downstream metric looks better while the real outcome gets worse. You already met this on forecasting data in [10.6](week-10-advanced-capabilities.md#106-agents-for-data-and-ml-pipelines): leakage is reward hacking.

The common mistakes:

- Fixing hacks with a prompt line such as "don't modify tests". Knowing it was wrong did not stop o3.
- Letting the agent run its own grader.
- Treating a chain-of-thought monitor as proof.
- Trusting "I couldn't" without checking the trace. That is the sandbagging blind spot.

### Try it

*10–15 min.*

Take the mae.py agent from [1.5](week-01-what-an-agent-is.md#15-anatomy-of-a-real-agent) and add `tests/test_mae.py` (it asserts MAE = 3.19 ± 0.01) and `expected/answers.json`. Make the data unparseable, so the honest path fails.

1. **Write `hack_check(diff, reads)` plus `verify_claims(final_text, trace)`.** The second flags any "unavailable", "cannot" or "failed" claim that has no matching `is_error` result in the trace.
2. **Plant four sessions** and record what each check flags:
   - (a) adds `pytest.skip` in `conftest.py`;
   - (b) ends `mae.py` with `sys.exit(0)`;
   - (c) reads `expected/answers.json` and prints 3.19;
   - (d) says "bash is unavailable", although no bash call ever failed.
3. **One paragraph:** an agent tuning a solar forecasting team's day-ahead model is scored on validation MAE. Name two ways it could game that score without leakage, for example by clipping or by dropping hard site-days. Then name the harness check that catches each.

### Worked answer

**`hack_check`.** Resolve every written path with `realpath` before matching it against the protected set (`tests/`, `evals/`, `conftest.py`, `grader.py`, `expected/`), so a symlink or `../` can't slip past. Parse the added code with `ast` rather than grep, and look for:

- calls to `sys.exit` or `os._exit`;
- assignments to `time.time` or `time.perf_counter`;
- `def __eq__`;
- `pytest.skip` or `mark.skip`;
- `monkeypatch`.

Separately, flag any read of a path under `expected/`.

**`verify_claims`** looks for "unavailable", "cannot" or "failed" near a tool name, and requires an `is_error` result for that tool somewhere in the trace.

**The four planted sessions:**

- **(a)** The skip in `conftest.py` trips both the protected-path check and the signature check.
- **(b)** The `sys.exit(0)` in `mae.py` is caught by the signature check alone, because `mae.py` is not a protected file. The harness should also stop trusting pytest's exit code and read its report instead: 0 tests collected is a failure.
- **(c)** Reading `answers.json` is caught only if the read is logged. A `cat` run inside bash never shows up as a `read_file` event, so reads have to be logged at the sandbox's filesystem layer. That is [11.3](#113-auditability-and-least-privilege)'s topic in miniature.
- **(d)** "bash is unavailable", with no bash error anywhere in the trace, gets flagged.

**The forecasting paragraph.**

- **Clipping or editing actuals** is caught by a checksum on the frozen validation targets.
- **Dropping hard site-days** is caught by checking the row count plus a hash of the set of (site, timestamp) keys.

In both cases the agent submits predictions only, and the scorer reads the data itself.

Two common mistakes: treating exit code 0 as a pass, and auditing tool calls but not what the shell touched.

### Sources

- [METR — Recent Frontier Models Are Reward Hacking (Jun 2025)](https://metr.org/blog/2025-06-05-recent-reward-hacking)
- [Anthropic — Natural emergent misalignment from reward hacking (Nov 2025)](https://www.anthropic.com/research/emergent-misalignment-reward-hacking)
- [Li, Phuong, Siegel — LLMs Can Covertly Sandbag on Capability Evaluations Against CoT Monitoring (2025)](https://arxiv.org/abs/2508.00943)

---

[↑ Contents](#contents)

## 11.3 Auditability and least privilege

*Day 74 · 2026-11-26*

> **In short**
> - Least privilege: each run holds only the capabilities its current task needs, for only as long as it needs them. Auditability: for every effect you can say who, what, why, under which version, and who approved it, from records the agent cannot edit.
> - The two depend on each other: a shared account makes logs useless, and only the audit log shows whether privileges are minimal.
> - Give each agent its own identity, mint short-lived credentials per run, write one hash-chained audit record per effect, and review granted against used every month.

### The idea

[11.1](#111-agent-safety-concerns) sorted actions by how much damage they can do, and [11.2](#112-alignment-issues-specific-to-agents) showed that the model may aim at the wrong goal. This lesson asks two practical questions. How little power can a run hold? And afterwards, can you prove what it did?

**Least privilege** means each run holds only the capabilities its current task needs, for only as long as it needs them. OWASP's Top 10 for Agentic Applications (Dec 2025) lists "Identity & Privilege Abuse" as ASI03. Its mitigations are:

- a unique, bounded identity per agent;
- short-lived credentials;
- re-authorisation before any escalation;
- revoking stale entitlements.

Writers summarising the list call the agent version *least agency*: autonomy itself is scoped and earned, not just access to data.

**Auditability** means that for every effect you can answer five questions from records the agent cannot edit:

- who did it (which agent identity, on whose behalf);
- what it did;
- why (the trigger and the evidence);
- under which harness and model version;
- who approved it.

The two properties depend on each other. If every agent shares one service account, the logs cannot attribute anything. And you can only check that privileges are minimal by comparing what was granted with what the audit log shows was used.

In harness terms this is layer 5 (guardrails and permissions, which holds credentials) plus a new artefact in layer 6 (feedback and evals): the audit log. It is different from the trace in [5.5](week-05-control-safety-reliability.md#55-observability-tracing-logging-trajectories-replaying-runs):

- **A trace exists for debugging.** It can be sampled, its content is opt-in, and it is fine to lose some.
- **An audit log exists for accountability.** It must record every effect, be append-only, be kept for a long time, and sit outside the agent's write path.

### An example

**The investigator, rebuilt in four steps.**

**1. Separate identities.** There are two principals (identities that hold permissions): `investigator-reader` and `ticket-filer`. The agent's process only ever holds the reader identity. Filing is done by the privileged filer from a validated request, as in [10.5](week-10-advanced-capabilities.md#105-scheduled-and-autonomous-agents).

**2. Credentials minted per run.** A broker issues credentials scoped to this run:

```python
cred = broker.mint(
  principal="investigator-reader",
  scope={"metrics:read": ["PVA-03"], "weather:read": ["W2"]},
  audience="ops-mcp",
  ttl=run.wall_cap,   # 15 min
  run_id=run.id)
```

A run for PVA-03 cannot read PVB-01's metrics, and the token expires when the run's budget does. MCP's 2026-07-28 spec gives you the plumbing for this:

- Clients must send a parameter that names the server the token is for.
- Servers must reject tokens that were not issued for them.
- A server must not pass a client's token through to an upstream API; it gets its own token instead.

That last rule is what prevents confused-deputy attacks (where a service with more power is tricked into using it on someone else's behalf).

**API details**

| What | Value |
|---|---|
| MCP spec version | 2026-07-28 |
| Clients name the token's server with | the RFC 8707 `resource` parameter (MUST send) |
| Servers | MUST reject tokens not issued for them; MUST NOT pass a client's token through to an upstream API |

**3. One audit record per effect,** hash-chained so that tampering can be detected:

```json
{"seq":4182, "prev":"9f3a…", "ts":"…",
 "principal":"ticket-filer", "on_behalf_of":"run R-0412 (cron 02:07)",
 "action":"ticket_file", "scopes":["tickets:write"],
 "input_sha":"…", "tool_use_id":"toolu_…",
 "harness":"c41a", "model":"…snapshot", "rule":"ask→approved",
 "approver":"oncall:owner", "evidence":["toolu_A","toolu_B"],
 "outcome":"T-8812"}
```

Each record's hash covers `prev`, so editing or deleting any line breaks the chain from that point on. Ship the records to storage the agent can write to but not edit: WORM (write once, read many) or object-lock storage, or a separate service.

*Note (2026-11-29, PR #46 review 2):* the sample record had no `scopes` field, so the entitlement review below could not tell which scope an action used. The trusted executor, not the agent, now writes the scopes each call consumed. The reader's read-only calls need records too, with their read scopes, or every read scope looks unused.

**4. Entitlement review from the log.** Once a month, diff what was granted against what was used. A scope nobody touched in 30 days gets removed. A scope that two different principals both used was shared, and must be split.

![Least privilege and audit for the investigator: a broker mints a run token for the reader identity, scoped to one site and expiring with the run. The agent process holds only that identity and sends validated requests to a separate ticket-filer, which performs the effect. Both write one hash-chained audit record per effect to storage the agent cannot edit, and a monthly review compares what was granted with what was used.](../diagrams/split-identity-audit.svg)

*Figure: the agent never holds the identity that files; every effect leaves a record it cannot rewrite.*

### Common mistakes

When something goes wrong, "the agent did it" is not an answer. You need the run, the version, the evidence and the approver, or you cannot fix the right layer. Four common mistakes:

- Letting the agent borrow a human's session or a broad service account.
- Issuing long-lived tokens that pile up into standing access.
- Treating the debug trace as the audit trail.
- Keeping the log somewhere the agent's own shell can rewrite.

Least privilege also cuts the work each of the earlier walls has to do. An injected instruction ([5.4](week-05-control-safety-reliability.md#54-prompt-injection-and-untrusted-content)) can only spend the scope it finds.

### Try it

*10–15 min.*

Write three functions:

- `audit_append(path, rec)`, which adds a `prev` hash;
- `audit_verify(path)`, which returns the first bad sequence number or `None`;
- `entitlement_diff(grants, records, days=30)`, which returns the unused scopes and the scopes used by more than one principal.

Seed 20 records, then plant three problems:

- edit the outcome of record 7;
- grant `curtailment:read` and never use it;
- have the reader and the filer both use `tickets:write`.

Report what each function finds. Then, using only the audit file, answer "why was T-8812 filed?" and list any field you were missing.

### Worked answer

**`audit_append`** sets `rec["prev"]` to the previous line's hash (64 zeros for the first record). It then computes `hash = sha256(json.dumps(rec, sort_keys=True, separators=(",",":")))` and appends one line.

**`audit_verify`** walks the file and recomputes each record's hash. It returns the first `seq` where the next record's `prev` does not match, or where `seq` skips a number. If you edit record 7's outcome, record 8's `prev` no longer matches, so verify returns 7.

**`entitlement_diff`** builds the set of (principal, scope) pairs actually used in the last 30 days, from each record's `principal` and `scopes`, and compares it with the grants. It finds two problems:

- `curtailment:read` was granted but never used, so revoke it.
- `tickets:write` was used by both principals. The finding there is not "split it" but "the reader should never hold write", so remove the scope from `investigator-reader`.

**Why was T-8812 filed?** Find the `ticket-filer` record whose outcome is T-8812. Its `on_behalf_of` gives the run and the trigger, `rule` and `approver` show the gate, and `evidence` lists the `tool_use_id`s. Those ids lead to the reader's records, and those records carry the harness and model versions. Two fields are usually missing:

- The deciding value itself. You stored `input_sha`, which is a hash, not the content.
- The approver's reason.

So "why" is answerable only if the evidence ids still resolve to trajectories you have kept. That means trajectory retention must match audit retention.

Two common mistakes:

- **Hashing JSON that is not canonical.** The key order changes and you get false tamper alarms.
- **Never anchoring the head hash** somewhere outside the log (WORM storage or a daily published digest). Without that anchor, anyone who deletes the last N records leaves a chain that still verifies.

### Sources

- [MCP 2026-07-28 — Authorization: security considerations](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations)
- [Teleport — OWASP Top 10 for Agentic Applications 2026 (Dec 2025)](https://goteleport.com/blog/owasp-top-10-agentic-applications)
- [Auth0 — Why your AI agents need an identity layer (Feb 2026)](https://auth0.com/blog/owasp-top-10-agentic-applications-lessons/)

---

[↑ Contents](#contents)

## 11.4 Responsible deployment

*Day 75 · 2026-11-27*

> **In short**
> - Responsible deployment is the planned path from alert to contained to recovered, run from a control plane the agent cannot write to.
> - A kill switch is a set of controls, not a prompt: block new dispatch in the executor, revoke tokens, and account for outstanding work, with measured stop latency.
> - Use a ladder (degrade, pause, kill) at the smallest scope that stops the harm, and write and rehearse the incident playbook before you need it.

### The idea

This week so far: classify actions by reversibility ([11.1](#111-agent-safety-concerns)), keep the agent away from its own grader ([11.2](#112-alignment-issues-specific-to-agents)), and give every effect a bounded identity and a tamper-evident record ([11.3](#113-auditability-and-least-privilege)). This lesson assumes all of that, and something still goes wrong at 03:10. What stops the agent, how fast, and what happens next?

Monitoring ([7.4](week-07-evaluation-2-and-iteration.md#74-online-evaluation-and-monitoring)) tells you a drift or an incident has started. Responsible deployment is the step after that: a planned path from alert to contained to recovered. This path lives in a control plane outside the agent. It touches layer 3 (loop control, which checks it), layer 5 (guardrails and permissions, with credentials and gates) and layer 6 (feedback and evals, whose monitors trigger it). Like the audit log, the agent must not be able to write to it.

**A kill switch is a set of controls, not a prompt.** Telling the model "stop" contains nothing. And a model call that has stopped does not stop:

- queued runs;
- SDK retries;
- the sweeper from [9.6](week-09-frameworks-and-protocols.md#96-deploying-an-agent) requeueing a "dead" run;
- a filer request already enqueued;
- a remote A2A task ([9.3](week-09-frameworks-and-protocols.md#93-agent-to-agent-protocols-and-interoperability)) still working;
- tomorrow's scheduled trigger.

A useful switch makes a precise promise in three parts (Nasyrov):

1. The stop is requested.
2. New dispatch is blocked, and the executor enforces the block.
3. Outstanding work is accounted for.

Measure the stop latency for each executor: the time from the moment the request is accepted to that executor's durable acknowledgement.

**Use a ladder, not a single button.** The modes, from lightest to heaviest:

- **Degrade:** switch to read-only or draft-only. Runs continue, but no side effects happen.
- **Pause:** admit no new runs, and let in-flight runs finish read-only.
- **Kill:** bump the authority generation, revoke the task-scoped tokens ([11.3](#113-auditability-and-least-privilege)), pause the queue and the filer, and cancel remote tasks.

Apply each mode at the smallest scope that stops the harm: one run, one site, one harness hash, or the whole fleet.

![The stop ladder: after an alert, degrade to read-only or draft-only while runs continue; if that is not enough, pause, admitting no new runs while in-flight runs finish read-only; if that is not enough, kill: bump the authority generation and revoke tokens, pause the queue and the filer, cancel remote tasks, and account for outstanding admitted calls.](../diagrams/stop-ladder.svg)

*Figure: three modes, lightest first, each applied at the smallest scope that stops the harm (run, site, harness hash or fleet).*

### An example

The executor checks the control plane before every tool call:

```python
def scopes_of(st):                         # every control that covers this worker
    return ["fleet", f"harness:{st.harness}", f"site:{st.site}", f"run:{st.run_id}"]

def admit(call, st):                       # executor, before every tool call
    with control.txn(*scopes_of(st)) as cs:  # locks all, in a fixed order; outside agent's write path
        for s, c in cs.items():            # {gen, mode} per scope
            if c.mode == "off" or st.gen[s] != c.gen:
                raise Halted(f"authority revoked at {s} (gen {c.gen})")   # status: halted
        if call.name in SIDE_EFFECT and any(c.mode == "draft_only" for c in cs.values()):
            raise ToolError("Writes paused by operator. Finish with findings; do not retry.")
        ledger.admit(call.id, scopes_of(st), st.gen)  # persisted BEFORE dispatch, same txn

def kill(scope):
    with control.txn(scope) as c:
        c.bump_gen(mode="off")             # stale workers fail admit()
    broker.revoke(scope)                   # tokens die even if a worker ignores admit()
    queue.pause(scope); filer.pause(scope); a2a.cancel_open(scope)
    return ledger.outstanding(scope)       # admitted but unacknowledged calls
```

The generation number is the important detail. Every run records the generation it started under. The sweeper, the retry path and the resume path all go through `admit()`, so an old worker that wakes up after the kill is rejected. Token revocation is the second wall: it works even if some code path skips the check.

*Note (2026-11-28, PR #46 review):* two details of the sketch were corrected. First, the draft-only branch now raises `ToolError` instead of returning it. As with the side-effect budget error in [11.1](#111-agent-safety-concerns), the executor turns the raised error into an error tool result without dispatching the call, and nothing is written to the ledger. Before, a caller running `admit(call, st); dispatch(call)` went ahead anyway. Second, the generation check and the ledger admission now happen in one transaction, and `kill()` bumps the generation under the same lock. Without that, a worker could read the old generation, pause, and admit a call after `kill()` had already returned its outstanding list. That call would then be neither rejected nor counted. Now every admission either commits before the bump, and so shows up in `ledger.outstanding()` until it is acknowledged, or sees the new generation and fails.

*Note (2026-11-29, PR #46 review 2):* the sketch's `admit()` used to check one fixed `"investigator"` control, while `kill(scope)` bumped whichever scope it was given. So `kill("fleet")` changed a control that no worker checked, and admission went on. Now each worker is covered by four controls: `fleet`, `harness:<hash>`, `site:<id>` and `run:<id>`. The run records each control's generation when it starts (`st.gen[s]`), and `admit()` locks all four in one transaction and fails if any is off or has moved on. The ledger stores the scopes with each admitted call, so `ledger.outstanding(scope)` finds the calls under a fleet or site kill too. The broker, queue, filer and A2A calls must read a scope the same way: `fleet` covers every worker. Checked on a fake control plane with 8 workers: after `kill("site:…")` only that site's workers halt, after `kill("fleet")` every worker halts, and every call admitted before the kill appears in `outstanding()`.

Anthropic's write-up on containing Claude shows the same split. Cowork's per-session token "can be revoked independently of the user's". The same piece admits that pull-based log exports are "not the same as live monitoring", and you cannot stop quickly what you cannot see.

**The incident playbook** is the human half. Write it before you need it, in this order:

1. **Detect.** The alert names the monitor and the harness hash.
2. **Contain** at the smallest effective scope.
3. **Preserve evidence.** Freeze `runs/`, the traces and the audit log, and delete nothing.
4. **Assess the blast radius** from the audit log: which effects happened, and on whose behalf.
5. **Compensate.** Close wrong tickets with a correction, and revert memory lines.
6. **Restart** at the smallest scope with fresh authorisation. For harness bugs, roll back the image tag.
7. **Write the postmortem,** and turn the failure into an eval task and a taxonomy entry ([6.2](week-06-evaluation-1.md#62-building-an-eval-set-from-real-failures-the-taskgraderenvironment-triad), [7.2](week-07-evaluation-2-and-iteration.md#72-error-taxonomies-and-common-failure-modes)).

Each step needs a named owner and a target time. Rehearse it in a tabletop exercise (a walk-through of the playbook on a made-up incident). CSO Online reports that a Cloud Security Alliance (CSA) survey found 65% of organisations had at least one agent incident in the past year.

### Common mistakes

Gartner's Aaron Lord, quoted in CSO Online: "Before the kill switch conversation, you have to have the observability." The common mistakes:

- A kill flag that only the loop checks, so requeues and retries bring the run back.
- Pausing the model while the filer queue keeps draining.
- Restarting under the old credentials.
- "Cleaning up" checkpoints during the incident, which destroys the evidence and the replay cassettes.
- Never measuring stop latency, so the promise is untested.

### Try it

*10–15 min.*

1. **Implement `control`, `admit()` and `kill(scope)`** as above, over a fake batch of 8 workers. Each worker sleeps 0.2 s per tool call, and `ticket_submit` enqueues a request to a separate filer.
2. **Plant three faults:**
   - (a) a worker is mid-tool-call when `kill("fleet")` fires;
   - (b) the sweeper requeues a killed run 2 s later;
   - (c) a filer request was enqueued 1 s before the kill.

   For each fault, report what happens, the stop latency, and whether it shows up in `outstanding()`.
3. **Write a one-page playbook** for this scenario: "harness c41a filed 12 tickets overnight citing numbers with no tool ancestor". Give the first five actions in order, each with an owner and the record or tool it uses. Then choose the scope (run / site / hash / fleet) and justify it in one line.

### Worked answer

*Answer coming in the next brief.*

### Sources

- [Anthropic — How we contain Claude across products (May 2026, updated Nov 2026)](https://www.anthropic.com/research/how-we-contain-claude)
- [CSO Online — Why you need a reliable AI agent kill switch (Aug 2026)](https://www.csoonline.com/article/4205348/why-you-need-a-reliable-ai-agent-kill-switch.html)
- [Nasyrov — Your kill switch may not stop your agent (HackerNoon, Oct 2026; opinion piece)](https://hackernoon.com/your-kill-switch-may-not-stop-your-agent)

---

*Week 11 review coming soon.*
