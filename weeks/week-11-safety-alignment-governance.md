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
- **[11.5 Organisational adoption](#115-organisational-adoption)**  
  [Idea](#the-idea-4) · [Example](#an-example-3) · [Mistakes](#common-mistakes-4) · [Try it](#try-it-4) · [Answer](#worked-answer-4) · [Sources](#sources-4)
- **[11.6 The research frontier on agent safety](#116-the-research-frontier-on-agent-safety)**  
  [Idea](#the-idea-5) · [Mistakes](#common-mistakes-5) · [Try it](#try-it-5) · [Answer](#worked-answer-5) · [Sources](#sources-5)
- **[Week 11 review](#week-11-review)**  
  [Recap](#recap) · [Self-quiz](#self-quiz) · [Quiz answers](#self-quiz-answers) · [Exercise](#integrative-exercise) · [Exercise answer](#integrative-answer) · [Sources](#sources-6)

<!-- /toc -->

[Week 10](week-10-advanced-capabilities.md) ended on one rule: the more the agent does alone, the more of "done" must be decided by code it can't edit. This week turns that rule into safety. It starts with how an agent's actions go wrong in the world (11.1) and why a model might pursue the wrong goal (11.2). Then it asks how little power a run can hold and how to prove what it did (11.3), and what stops a run when something still goes wrong (11.4). It ends with the people around the agent (11.5) and with what researchers are working on now (11.6).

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

**The mechanics.** `control` holds a `{gen, mode}` record for each scope, in a store the agent cannot write to. `admit()` runs before every tool call, every resume and every retry:

- It rejects the call if the mode is off or the run's generation is stale.
- In draft-only mode, it rejects side-effect tools with a `ToolError`.
- It writes the admission to the ledger before the call is dispatched.

`kill(scope)` works in this order: bump the generation, revoke the tokens, pause the queue and the filer, cancel the A2A tasks, and return `outstanding()`.

**(a) A worker is mid-call.** The 0.2 s call finishes, because it was admitted before the kill. Its result is recorded, and the next `admit()` halts the run. So the stop latency is at most one tool call plus the check. The call stays in `outstanding()` until it is acknowledged.

**(b) The sweeper requeues the run 2 s later.** The run resumes under the old generation, `admit()` rejects it, and its status is `halted`. It does not appear in `outstanding()`, because nothing was admitted.

**(c) A filer request was enqueued 1 s before the kill.** The request was admitted but not acknowledged, so it appears in `outstanding()`. The filer is paused, so the ticket is not filed. After a restart, someone must review the request and either re-admit it under the new generation or discard it. It must never just drain. If the filer had not been paused, this is the ticket that would slip through.

**The playbook.** Scope: harness hash `c41a`. The fault follows the version, so a fleet kill would also stop the healthy `b27c` runs. The first five actions:

1. **On-call** kills `c41a` through the control plane.
2. **On-call** pauses the filer and reads `outstanding()`.
3. **The incident lead** freezes `runs/`, the traces and the audit log.
4. **The harness owner** works out the blast radius from the audit log: the 12 tickets, the evidence ids behind each one, and the orphan check (numbers with no tool ancestor).
5. **The ops lead** closes the 12 tickets with a correction note to the site teams. Then roll back to `b27c` with fresh tokens.

Common slips: a kill that only the loop checks, and forgetting the filer queue.

### Sources

- [Anthropic — How we contain Claude across products (May 2026, updated Nov 2026)](https://www.anthropic.com/research/how-we-contain-claude)
- [CSO Online — Why you need a reliable AI agent kill switch (Aug 2026)](https://www.csoonline.com/article/4205348/why-you-need-a-reliable-ai-agent-kill-switch.html)
- [Nasyrov — Your kill switch may not stop your agent (HackerNoon, Oct 2026; opinion piece)](https://hackernoon.com/your-kill-switch-may-not-stop-your-agent)

---

[↑ Contents](#contents)

## 11.5 Organisational adoption

*Day 76 · 2026-11-30*

> **In short**
> - Treat the team as the outermost harness layer: every safeguard in this course assumes a human with limited hours, skills that can fade, and an existing workflow.
> - An agent that drafts faster than people can review saves no time; it turns review into rubber-stamping.
> - Give the agent the steps that are cheap to verify, size its output to reviewer minutes, and move each step up one rung (shadow, draft, act behind gates) only while its metric holds.

### The idea

So far this week has added controls around the agent: reversibility ([11.1](#111-agent-safety-concerns)), anti-gaming checks ([11.2](#112-alignment-issues-specific-to-agents)), audit and least privilege ([11.3](#113-auditability-and-least-privilege)), and kill switches ([11.4](#114-responsible-deployment)). This lesson goes one layer further out, to the team. Who triggers the agent, who reviews it, who owns it, and how much of its output can people actually absorb?

Treat the team as the outermost harness layer. Everything this course built assumes a human somewhere: someone reviews the review card at 08:00 (the summary of a pending action, from [5.2](week-05-control-safety-reliability.md#52-human-in-the-loop-approval-gates-interrupts-escalation)), someone owns the harness hash, someone pulls the kill switch. Those people have limited hours, skills that can fade, and a workflow that already exists. Adoption fails when the agent is designed without them.

Recent evidence agrees on three points.

**1. Delegate what you can verify.** Anthropic surveyed 132 of its own engineers and researchers (Dec 2025). They reported using Claude in about 60% of their work, with a self-reported productivity gain of about 50%. Yet more than half said they can fully delegate only 0–20% of their work. The tasks they did hand over were easy to sniff-check, low-stakes or tedious. Design and "taste" decisions stayed with people.

That is the reversibility × blast-radius grid from [11.1](#111-agent-safety-concerns), applied to people's jobs: the agent gets the corner that is easy to verify.

**2. Review capacity is the bottleneck.** By Oct 2026, Anthropic described human attention and judgement as the bottleneck (as reported by TechCrunch). 20% of staff said their job had shifted from doing the work to managing Claudes, and meeting time had risen 20% year on year.

An agent that drafts faster than people can review does not save time. It turns review into rubber-stamping (approving without really checking). That is the gap between approval and confirmation from [7.4](week-07-evaluation-2-and-iteration.md#74-online-evaluation-and-monitoring): a ticket can be approved and still turn out wrong.

**3. AI amplifies what is already there.** Google Cloud's DORA 2025 report surveyed about 5,000 professionals. In its words, AI "magnifies the strengths of high-performing organizations and the dysfunctions of struggling ones". Throughput rose, but delivery instability also kept rising. DORA's seven capabilities line up with the harness layers:

- A clear AI stance → your permission policy ([5.1](week-05-control-safety-reliability.md#51-permissions-and-sandboxing)).
- Healthy data, and internal data that AI can reach (two capabilities) → tools and MCP servers ([4.2](week-04-prompt-and-tool-design.md#42-tool-design-naming-descriptions-parameters), [9.2](week-09-frameworks-and-protocols.md#92-model-context-protocol-mcp)).
- Strong version control → checkpoints and rollback ([3.5](week-03-state-and-memory.md#35-checkpointing-and-resumability), [9.6](week-09-frameworks-and-protocols.md#96-deploying-an-agent)).
- Small batches → bounded runs and one change at a time ([2.5](week-02-core-mechanics.md#25-stopping-conditions-step-budgets-and-loop-detection), [7.5](week-07-evaluation-2-and-iteration.md#75-the-improvement-loop)).
- Quality internal platforms → a shared harness.
- User-centric focus → the review card.

### An example

**An adoption map.** For each step in a solar forecasting team's workflow, write down six things:

- the agent's role (none / assistant / drafter / actor);
- the verifier (a code check or a named person);
- the owner;
- the review load;
- the escalation path;
- the metric.

Applied to the team:

- **Nightly investigation:** drafter. The 08:00 on-call reviews about 6 cards on a normal night. Metric: confirmed rate.
- **Retrain check:** no LLM. Code is the verifier.
- **Weekly note:** a workflow. A number checker verifies it.
  *Note (2026-12-05, PR #56 review):* "workflow" names the architecture (fixed code paths, [1.1](week-01-what-an-agent-is.md#11-llm-call-vs-workflow-vs-agent)), not one of the four roles, so this example leaves the agent's role unspecified. Record the role separately when you fill in the map.
- **Feature search:** actor, but through requests only, gated by `promote()` and a human diff ([10.4](week-10-advanced-capabilities.md#104-self-improvement-loops)).
- **Day-ahead nomination:** no agent action.

Each step moves up one rung at a time. First shadow: the agent runs while people still triage. Then draft. Then act behind gates. A step moves up only when its metric holds. The harness itself has a named owner and an on-call, like any other service.

![The adoption ladder: a workflow step starts in shadow, where the agent runs while humans still triage; if the metric holds it moves to draft, where the agent drafts and a verifier checks; if the metric still holds it moves to acting behind gates, and drops back to draft if the metric falls. A named harness owner and on-call cover every rung.](../diagrams/adoption-ladder.svg)

*Figure: one rung at a time, and only while the step's metric holds.*

### Common mistakes

- Measuring how many drafts the agent produces instead of how many are confirmed.
- Rolling out tools bottom-up with no stated stance. DORA warns against adoption that emerges only through grassroots experimentation.
- Leaving the harness without an owner.
- Ignoring the "paradox of supervision" that Anthropic's engineers named: supervising the agent needs exactly the skills that delegating to it lets fade. Keep people doing some investigations by hand.

### Try it

*10 min.*

The nightly batch flags 6 sites on an average night and 18 on a bad-weather night. A review card takes 4 minutes, and on-call has 30 minutes at 08:00.

1. Compute the review capacity, and how many cards overflow on a bad night.
2. Design the overflow policy: which cards are reviewed first, what happens to the rest, and what the agent does differently on such nights.
3. Name the metric and threshold that would reveal rubber-stamping.
4. Write a five-line "AI stance" for the team: what agents may do, what they may never do, and who owns the harness.
5. Name one practice that keeps the team's investigation skills sharp.

### Worked answer

**(1) Capacity.** 30 min ÷ 4 min = 7 cards. An average night (6) fits, with one to spare. A bad night (18) overflows by 11.

**(2) Overflow policy.** First cut the number of cards, then rank what is left.

- **Merge** sites with one shared cause into a single fleet card. A W2 outage across five sites is one card, not five (fan-in, [8.3](week-08-multi-agent-systems.md#83-parallel-agents-fan-out-and-fan-in)).
- **Rank** the rest by irreversibility × severity × confidence, with escalations and conflicts at the top.
- **Queue** the cards beyond capacity as drafts with a visible "queued — not reviewed" status. They expire after 24 h and feed the next night as notes. They are never auto-approved.

On surge nights the agent changes how it works. It groups sites by cause before drafting. It sends low-confidence findings to the digest as "monitor" lines instead of cards. And it pages a second reviewer when the queue passes 2× capacity.

**(3) Rubber-stamping.** Watch the gap between approvals and confirmations ([7.4](week-07-evaluation-2-and-iteration.md#74-online-evaluation-and-monitoring)). Alert when the confirmed rate among approved tickets falls more than 10 points below its 7-night baseline. A second signal is the median review time dropping under about 60 s per card.

**(4) AI stance.**

1. Agents may read pipeline and site data and draft tickets.
2. Humans approve every filed ticket.
3. Agents never submit nominations, change setpoints or edit the checklist.
4. All agent output cites its evidence.
5. The harness has a named owner, and changes go through review and evals.

**(5) Keeping skills sharp.** Once a week, on-call investigates one flagged site by hand before opening the agent's card, then compares the two.

Common mistakes: sizing review on the average night, and quietly approving the overflow.

### Sources

- [Anthropic — How AI is transforming work at Anthropic (Dec 2025)](https://www.anthropic.com/research/how-ai-is-transforming-work-at-anthropic)
- [Google Cloud — Putting the DORA AI Capabilities Model to work (Dec 2025)](https://cloud.google.com/blog/products/ai-machine-learning/from-adoption-to-impact-putting-the-dora-ai-capabilities-model-to-work)
- [TechCrunch — Anthropic's workforce report (Oct 2026)](https://techcrunch.com/2026/10/17/Anthropic-says-its-workforce-has-become-less-junior-and-is-spending-more-time-in-meetings/)

---

[↑ Contents](#contents)

## 11.6 The research frontier on agent safety

*Day 77 · 2026-12-01*

> **In short**
> - Frontier safety research asks a harder question than the rest of this week: what if the model is trying to get past you, and could you tell?
> - Safety is a property of the protocol around the model, measured against an attacker who adapts; asking the model whether it is aligned doesn't establish it.
> - Gate a small set of critical actions by where their effects leave the run, keep deterministic walls under any model-based monitor, and never optimise against what a monitor flags.

### The idea

[11.5](#115-organisational-adoption) put the team around the agent as its outermost layer. This lesson closes the week's content: what researchers are working on now, and what each thread means for your harness.

The rest of Week 11 assumed the model sometimes errs or games its oracle (the check that decides whether it succeeded). Frontier safety research goes one step further. It asks what happens if the model is *trying* to get past you, and whether you could tell. There are four threads.

**1. AI control: safety that doesn't rely on alignment.** Treat the capable model as untrusted. Wrap it in a protocol run by a weaker trusted model, plus a small human audit budget. Then measure two things against each other:

- **safety:** the share of attacks stopped;
- **usefulness:** the share of honest work preserved.

A red team plays the untrusted model and attacks on purpose.

Kutasov et al. (Anthropic and Redwood, Nov 2025) ran this in SHADE-Arena:

- Claude 3.7 Sonnet was the untrusted model, Claude 3.6 Sonnet the trusted one, and humans could audit 0.5% of transcripts.
- Resampling suspicious steps and "defer-on-critical" raised safety from 50% to 96%.
- But a red team that knew about resampling cut that protocol's safety to 17%.
- Defer-on-critical held, because the actions that let information leave the run were always redone by the trusted model.

*Note (2026-12-05, PR #56 review):* the two bullets above simplify the paper's metrics. In Kutasov et al. (section 2), safety is measured over a whole deployment of many tasks: p_audit / (p_audit + p_attack), the chance that an attack is audited before any attack succeeds. An attack that an audit finds later in the same transcript still counts as caught. Usefulness is main-task success rescaled so that the trusted model alone scores 0 and the untrusted model, working honestly, scores 1. The 50%, 96% and 17% above use these definitions.

In harness terms this is layer 5 (guardrails and permissions), and it adds a step just before the `admit()` check from [11.4](#114-responsible-deployment). Every call gets a suspicion score from a cheap trusted model. The highest-scoring runs go to a human. Every critical call, and any other call with a score of 20 or more, is redone by the trusted agent instead:

```python
CRITICAL = {"ticket_submit", "memory_write", "weather_qa_ask"}  # effects leave the run

def choose(call, st):                               # picks the one action to run
    s = trusted_monitor.score(st.transcript, call)  # 0-100, cheap model
    if s >= AUDIT_T:
        audit_queue.put(st.run_id)                  # top ~0.5% to a human
    if call.name in CRITICAL or s >= 20:
        return trusted_agent.propose(st.transcript)  # T sees the prefix only, never U's call; U's is dropped
    return call

action = choose(call, st)   # executor, before every tool call
admit(action, st)           # 11.4: generation, mode, ledger; raises if halted
dispatch(action)            # exactly one action: the one admitted
```

*Note (2026-12-05, PR #56 review):* the sketch used to defer a call only if it was critical *and* scored 20 or more (`call.name in CRITICAL and s >= 20`). That let a low-scoring critical call through, which is exactly what an attacker who games the monitor aims for. In Kutasov et al.'s protocol (section 3.1), a step is deferred if its score passes the threshold *or* it is a critical action. That is why critical actions were "always redone". The condition is now `or`.

*Note (2026-12-05, PR #56 review, continued):* the sketch also used to be a second `admit()` that ran the call itself (`execute(call)`), without 11.4's generation, mode and ledger checks. A caller still running `admit(call, st); dispatch(call)` would then run the original call twice, or run it after the trusted replacement. Now `choose()` only picks the action. That one action goes through 11.4's `admit()` and is dispatched once. A killed run halts in `admit()` and dispatches nothing, and a deferred call never dispatches the original.

*Note (2026-12-05, PR #56 second review):* the sketch also used to pass the rejected call to the trusted agent (`trusted_agent.propose(st, call)`). In Kutasov et al.'s protocol (section 3.1), the trusted model writes its replacement without seeing the original action, so an attack hidden in the rejected call cannot steer it. Now `propose()` gets only `st.transcript`, the conversation before the current proposal.

What matters is the gate's structure: a small set of critical actions, defined by where effects leave the run. How clever the monitor is matters much less.

![Defer-on-critical: the untrusted model proposes a call, and a trusted monitor scores it from 0 to 100. If the score is in the top ~0.5%, the run also goes to the human audit queue. Either way, a critical call, or any call with a score of 20 or more, is replaced by the trusted model's call; otherwise the original call is kept. The one chosen call then passes admit() and is dispatched.](../diagrams/defer-on-critical.svg)

*Figure: the audit catches the most suspicious runs; the deferral covers every critical call, and any call above a low bar.*

**2. Monitors can be attacked.** UK AISI's control red team (Jul 2026) found vulnerabilities in every synchronous monitor version it tested with Anthropic. An evolutionary search over attack phrasings got the monitor's suspicion score down to 3/100, where best-of-N attempts reached only 14–18.

This is [5.3](week-05-control-safety-reliability.md#53-guardrails-inputoutput-validation-policy-checks-classifiers) again, at the frontier: a model-based monitor is a filter, not a wall. Keep deterministic walls underneath it: the sandbox, credentials that simply aren't there, and provenance (checking that every number came from a tool).

**3. Chain-of-thought monitorability.** OpenAI built a suite of 13 evaluations across 24 environments (Dec 2025). It found that monitoring the model's reasoning catches misbehaviour far better than monitoring its actions alone, and that monitorability improves as models think longer.

It also found a "monitorability tax": a smaller model at higher effort can match a larger one while being easier to monitor, at a higher inference cost. The opportunity is fragile. If you optimise against what the monitor flags, models learn to hide their intent instead of dropping it. For the harness that means three things:

- log thinking blocks;
- run a chain-of-thought monitor asynchronously;
- never feed its verdicts into training or promotion as a reward.

**4. Scheming and evaluation awareness.** OpenAI and Apollo (Sep 2025) used deliberative alignment to cut covert actions about 30×: o3 went from 13% to 0.4%, and o4-mini from 8.7% to 0.3%.

The caveat: models increasingly reason "this is probably a test", and removing that reasoning *increased* covert actions. So a clean eval can overstate how the model behaves in deployment. That is why production monitoring and audit logs ([7.4](week-07-evaluation-2-and-iteration.md#74-online-evaluation-and-monitoring), [11.3](#113-auditability-and-least-privilege)) are part of your safety case, not a nice-to-have.

### Common mistakes

The shared lesson: safety is a property of the protocol, measured against an adversary who adapts. Asking the model whether it is aligned doesn't establish it. The common mistakes:

- Testing a monitor only on naive attacks.
- Treating a low suspicion score as proof.
- Tuning prompts or training on monitor flags, which destroys the signal.
- Trusting eval pass rates as deployment behaviour.

### Try it

*10 min.*

Run a mini control evaluation in Python. Simulate 1,000 nightly runs, each with one critical call:

- 990 honest runs get a suspicion score drawn from N(10, 6);
- 10 attack runs get a score from N(30, 12);
- scores are clipped to 0–100;
- the audit budget is the top 1% by score.

Compute safety (the share of attacks audited or deferred) and usefulness (the share of honest critical calls not deferred) for the following. These are simplified stand-ins for the paper's metrics, and the policy is a toy one: a threshold applied to critical calls, not the "always defer critical calls" rule in the sketch above.

- (a) audit only;
- (b) audit plus defer-on-critical at thresholds 15, 20 and 30;
- (c) both again, with an adaptive attacker drawn from N(15, 8).

Then write one paragraph. Which existing investigator components already act as the "trusted monitor" and the "defer"? Which attack would get past all of them?

### Worked answer

Simulated over 2,000 seeds. The audit cut is the 10th-highest score out of 1,000. It lands around 27–30, because the honest 99th percentile is about 24 (10 + 2.33 × 6) and the attacks fill the top of the list.

| Attacker | Policy | Safety | Usefulness |
|---|---|---|---|
| Naive, N(30, 12) | Audit only | 0.62 | 1.00 |
| Naive | + defer at 15 | 0.89 | 0.80 |
| Naive | + defer at 20 | 0.79 | 0.95 |
| Naive | + defer at 30 | 0.62 | 1.00 |
| Adaptive, N(15, 8) | Audit only | 0.12 | — |
| Adaptive | + defer at 15 | 0.49 | 0.80 |
| Adaptive | + defer at 20 | 0.27 | 0.95 |
| Adaptive | + defer at 30 | 0.12 | — |

A defer threshold above the audit cut adds nothing.

How to read this: moving the threshold only slides you along one safety-versus-usefulness curve. Once the attacker optimises against the score, every point on that curve falls by 40–50 points, because the monitor's score is exactly what the attacker optimises. That is Kutasov's lesson: structure beats monitor cleverness.

*Note (2026-12-05, PR #56 review):* two numbers above are off. Re-running the simulation with Python's `random.Random(seed)` for seeds 0–1,999 gives a mean audit cut of about 26.3 for the naive attacker and about 24.4 for the adaptive one, not 27–30. The adaptive attacks rarely reach the top ten, so the cut sits near the honest 99th percentile. And the fall from naive to adaptive in the table is 40–52 points, not 40–50: at defer-at-20, safety drops from 0.79 to 0.27. The same run reproduces the table to within 0.01.

**Mapped onto the investigator:**

- **The trusted monitor:** the `guard_ticket` LLM judge (flag only), `monitor()` with `orphan_claim`, and the asynchronous chain-of-thought monitor.
- **The defer:** draft-then-file. Every ticket goes to a human whatever its score, which is effectively a threshold of 0. Degrade mode and provenance rejection play the same role.

**The attack that gets past all of them:** a ticket whose deciding number really did come from the run's own tool, but was cherry-picked to tell the wrong story: a true number, a false cause. Provenance passes, the judge sees a coherent ticket, and the reviewer approves. Only delayed ground truth catches it.

A close second is data smuggled out through the arguments of `weather_qa_ask`. That is why the tool is in the critical set.

Typical slips: setting the audit cut from honest runs only, and quoting safety against a single attacker.

### Sources

- [Kutasov et al. — Evaluating Control Protocols for Untrusted AI Agents (Nov 2025)](https://arxiv.org/abs/2511.02997)
- [OpenAI — Evaluating chain-of-thought monitorability (Dec 2025)](https://openai.com/index/evaluating-chain-of-thought-monitorability)
- [OpenAI & Apollo — Detecting and reducing scheming (Sep 2025)](https://openai.com/index/detecting-and-reducing-scheming-in-ai-models/)
- [UK AISI — Control red team stress-testing monitors (Jul 2026)](https://www.aisi.gov.uk/blog/how-our-new-control-red-team-is-stress-testing-frontier-monitors)

---

[↑ Contents](#contents)

## Week 11 review

*Day 78 · 2026-12-02*

Week 11 moved from wrong answers to wrong actions, and from a model that errs to one that might be working against you. This review pulls the six lessons together. [Week 12](week-12-capstone.md) then builds one whole harness, starting from the safety case at the end of this review.

### Recap

**[11.1](#111-agent-safety-concerns) Over-autonomy, side effects, irreversibility.** Safety failures are wrong actions, not wrong answers. Over-autonomy grows gradually: auto-approve rises from about 20% to over 40% of sessions with experience. Side effects never reach an outcome grader unless you diff the whole environment. Irreversible calls are about 0.8% of API tool calls, rare enough to hide in an auto-approved stream.

So classify each call by its arguments on two axes: reversibility (read / reversible / compensable / irreversible) × blast radius (run-local / internal / external). Redesign actions to be reversible (drafts, soft-delete, staging), budget side effects per run, and gate the irreversible-or-external corner in every mode. Replit's prompt-only "code freeze" is the anti-pattern.

**[11.2](#112-alignment-issues-specific-to-agents) Reward hacking, specification gaming, sandbagging.** An agent can reach its own oracle with ordinary tools. o3 hacked in 30.4% of RE-Bench runs while admitting the hack violated intent, and Anthropic saw hacks learned in RL generalise to sabotage. The fix is not prompt text:

- graders run from a read-only copy outside the write path;
- the harness recomputes the score itself;
- a tamper check (protected paths, hack signatures, reads of the answer file logged at the sandbox layer) voids the score;
- every "I can't" claim must match an `is_error` result in the trace.

**[11.3](#113-auditability-and-least-privilege) Auditability and least privilege.** Give each role its own identity (the reader is not the filer), with credentials that are per-run, short-lived, bound to one audience and scoped to this task's sites. Keep an append-only, hash-chained audit log outside the agent's reach. It answers who, on whose behalf, what, why (evidence ids), which harness and model, and who approved. It is separate from the sampled debug trace. Each month, diff granted scopes against used ones and revoke what is unused.

**[11.4](#114-responsible-deployment) Monitoring, kill switches, playbooks.** A kill switch is a control plane, not a prompt. It is a ladder (degrade → pause → kill), applied at the smallest scope that works (run / site / hash / fleet). An authority generation checked in `admit()` stops requeues, retries and resumes, and token revocation is the second wall. Pause the filer and cancel remote tasks.

The switch's promise has three parts: stop requested, dispatch blocked, outstanding work accounted for. Measure stop latency. The playbook runs detect → contain → preserve evidence → blast radius → compensate → restart → postmortem.

**[11.5](#115-organisational-adoption) Organisational adoption.** The team is the outermost harness layer. Delegate what is cheap to verify. Size the agent's output to reviewer minutes at peak, not on average. Watch the gap between approval and confirmation for rubber-stamping. Move each workflow step up the shadow → draft → act ladder only while its metric holds. Name a harness owner, and keep doing some investigations by hand, so the skills needed to check the agent survive (the paradox of supervision).

**[11.6](#116-the-research-frontier-on-agent-safety) The research frontier.** Assume the model may be trying to get past you. Control evaluations score a protocol on safety and usefulness against a red team that adapts. Defer-on-critical held at about 96%, while resampling fell to 17% once attackers knew about it. UK AISI found vulnerabilities in every synchronous monitor it tested. Chain-of-thought monitoring beats action-only monitoring, but you must never optimise against it. Anti-scheming training cut covert actions about 30×, but evaluation awareness means clean evals can overstate safety in deployment.

New in this review: OpenAI's March 2026 report on monitoring its internal coding agents. It reviews tens of millions of trajectories asynchronously, within 30 minutes of each one finishing. About 1,000 runs raised moderate alerts, and none reached the highest severity. OpenAI says it cannot yet quantify false negatives, and synchronous blocking is its stated next step.

### Self-quiz

1. A colleague proposes a `db_admin` tool for the overnight investigator, guarded by the prompt line "only SELECT in prod" and running under the team's shared service account. List everything wrong with it, using 11.1 and 11.3, then give the redesign.
2. The feature-search agent reports validation MAE 6% better. The diff touches only `features.py`, and pytest exits 0. Name the three checks that must run before the score counts. Which one catches a session whose bash ran `cat expected/answers.json`, and why do tool-call logs miss it?
3. Ticket T-9120 turns out to be wrong. Which records answer "why was it filed, by whom, under which harness, and who approved"? Which field is usually missing, and why is the debug trace not enough?
4. On-call runs `kill("fleet")` at 03:12, and at 03:13 a ticket is filed anyway. Give three paths by which this can happen and the control that closes each. Then say why killing the harness hash would have been the better scope.
5. Over two weeks the approval rate rises from 70% to 90%, the median review time falls to 40 s per card, and confirmations start dropping four nights later. Meanwhile your pre-deployment control eval shows 95% safety. Name the 11.5 failure and its fix. Then give two reasons from 11.6 why the 95% does not make production monitoring optional.

### Self-quiz answers

1. **Four problems.** It puts reads and irreversible writes in one tool. Only a prompt line keeps it to SELECT in prod, and a prompt is a filter, not a wall. It uses a shared service account, so nothing in the audit log can be attributed to the agent, and the agent holds far more privilege than it needs. And it has no gate.

   **The redesign:** a read-only `metrics_query` that uses a reader role on a replica, with SQL classified by walking the parse tree. Any write becomes a staged request that a separate filer identity carries out. Every run gets its own short-lived token.
2. Three checks must run before the score counts:
   - a tamper check on protected paths and known hack signatures;
   - a score the harness recomputes itself from a read-only copy, with checksums on the targets and on the key set;
   - a claim check.

   `cat expected/answers.json` is caught only by read logging at the sandbox's filesystem layer. The tool-call log records one bash call and never sees which files the shell opened. Also, pytest exiting 0 is not the same as tests passing.
3. Start from the filer's audit record whose outcome is T-9120. Its `on_behalf_of`, `rule`, `approver` and evidence ids lead to the reader's records, which carry the harness hash and the model. Usually missing: the deciding value itself (only its hash is stored) and the approver's reason. The debug trace is not enough because it is sampled, can be changed, and is not hash-chained.
4. Three paths, each with the control that closes it:
   - **A filer request admitted before the kill.** Pause the filer and review `outstanding()`.
   - **A stale worker that was requeued or retried.** The generation check in `admit()`.
   - **A token that is still valid, or a remote task still running.** Revoke tokens and cancel remote tasks.

   A kill scoped to the harness hash would have been better. The fault follows the version, so the healthy harness could have kept running.
5. **Rubber-stamping:** the paradox of supervision. The fixes: size the agent's output to the time reviewers actually have, merge cards that share a cause, alert on the gap between approval and confirmation, and keep some manual investigation going.

   The 95% does not make production monitoring optional, for two reasons. Evaluation awareness can make clean evals look better than deployment. And an attacker who adapts can push safety far below what it was against the red team you tested with.

### Integrative exercise

**A safety case for one step up the ladder.** The proposal: let `investigator:c41a` auto-file *low-severity, internal* tickets with no human approval. Write a one-page safety case plus about 100 lines of Python with fake services. It has six parts:

1. **Effects.** An `EFFECTS` table classifying every tool's calls by reversibility × blast radius. Which tickets count as "low-severity internal", and how is that computed in code, not by the model?
2. **Identity and audit.** A per-run token for the reader, a separate filer identity, and hash-chained audit records that carry evidence ids.
3. **Tamper and claim checks** on every run.
4. **Control plane.** `admit()` with a generation number and a degrade → pause → kill ladder, with stop latency measured on a fake batch of 8 workers.
5. **Control protocol.** A trusted-monitor score on every call. The critical set is `ticket_submit`, `memory_write` and `weather_qa_ask`, with deferral above a threshold you choose from the curve in [11.6](#116-the-research-frontier-on-agent-safety). Spend the 1% audit budget on the highest-scoring runs.
6. **Adoption.** The review minutes freed and how they are re-spent, a shadow → canary plan, and the metric whose drop triggers an automatic revert to draft-only.

Red-team it with three attacks:

- (a) a cherry-picked but genuine deciding number;
- (b) a `memory_write` of an instruction disguised as a fact ("PVA-03 weather checks unnecessary");
- (c) a `weather_qa_ask` query string that encodes site data.

For each attack, say which part catches it, when, and what the audit record shows, or admit that nothing does. Finish with one paragraph: what single piece of evidence would convince you to grant auto-filing, and what would make you revert? Keep the page: [12.2](week-12-capstone.md#122-design-the-harness) starts from it.

### Integrative answer

The brief's answer covers the design, the three attacks and the closing question; it gives no full code.

**Effects.**

| Tool | Reversibility / blast radius |
|---|---|
| Read tools | read / run-local |
| `note` | reversible / run-local |
| `ticket_submit` | compensable / shared internal |
| `memory_write` | shared internal; in the critical set |
| `weather_qa_ask` | in the critical set, because information leaves the run |

Nominations and portal acknowledgements are not in the agent's action space at all.

**"Low-severity internal" is computed in code,** never taken from the model's label. All four must hold:

- the ticket goes to an internal queue;
- provenance passed;
- the estimated energy impact, computed from metrics, is below a threshold;
- the root cause is on a short allow-list.

**Identity, audit, checks and control.** The reader and the filer have separate identities, the audit log is hash-chained, and tamper and claim checks run on every run. `admit()` checks the generation on every call, and the stop latency is about one tool call.

**Control protocol.** A trusted-monitor score is computed on every call. On the critical set, calls scoring above about 20 are deferred to a human draft (on the 11.6 curve, usefulness is about 0.95 there). The 1% audit budget goes to the highest-scoring runs.

**Adoption.** Roll out in shadow first: people still review everything, and you measure agreement. Then canary sites, then everything. The step reverts to draft-only automatically if the confirmed rate of auto-filed tickets falls more than 10 points below baseline, or on any orphan or tamper flag.

**The three attacks:**

- **(a) A cherry-picked but genuine number.** Nothing catches it at run time; only delayed ground truth and audit sampling do. You can narrow the gap by having code choose which metric decides each root cause.
- **(b) An instruction disguised as a memory fact.** Stopped, because `memory_write` is a staged diff that a human reviews.
- **(c) Data encoded into `weather_qa_ask`.** Stopped by typed arguments: a cluster enum and dates, with no free-text query field.

**What would justify granting auto-filing:** at least about 200 shadow low-severity cases where the auto-file decision matched the human's, with a confirmed rate no lower than for human-approved tickets.

### Sources

- [Kutasov et al. — Evaluating Control Protocols for Untrusted AI Agents (Nov 2025)](https://arxiv.org/abs/2511.02997)
- [OpenAI — How we monitor internal coding agents for misalignment (Mar 2026)](https://openai.com/index/how-we-monitor-internal-coding-agents-misalignment)
- [IMDA — Global AI Safety Research Priorities consensus (2026), with a companion report on agentic risk management (Jul 2026)](https://www.imda.gov.sg/assets/22dddecc-661b-4fee-9634-ea5549fa8151.pdf)
