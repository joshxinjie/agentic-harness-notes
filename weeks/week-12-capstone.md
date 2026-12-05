# Week 12 — Capstone

<!-- toc -->
## Contents

- **[12.1 Capstone brief](#121-capstone-brief)**  
  [Idea](#the-idea) · [Example](#an-example) · [Mistakes](#common-mistakes) · [Try it](#try-it) · [Answer](#worked-answer) · [Sources](#sources)
- **[12.2 Design the harness](#122-design-the-harness)**  
  [Idea](#the-idea-1) · [Example](#an-example-1) · [In the harness](#where-it-lives-in-the-harness) · [Mistakes](#common-mistakes-1) · [Try it](#try-it-1) · [Answer](#worked-answer-1) · [Sources](#sources-1)

<!-- /toc -->

[Week 11](week-11-safety-alignment-governance.md) ended with a safety case for one step up the adoption ladder. Weeks 1–11 built the parts of a harness; this week builds one whole harness. It starts before any design: choose the problem and write down what "done" means (12.1). Then it derives the tools, prompt, permissions and state from that brief (12.2).

![The six layers of a harness, stacked below the stateless model they wrap: prompts, tools and the executor, loop control, state, guardrails and permissions, feedback and evals.](../diagrams/harness-layers.svg)

*Figure: the six harness layers from [1.4](week-01-what-an-agent-is.md#14-what-a-harness-is). This week adds a "layer 0" beneath them: the brief that every layer serves.*

---

## 12.1 Capstone brief

*Day 79 · 2026-12-03*

> **In short**
> - A capstone brief is the specification the harness serves, a "layer 0": it fixes the completion signal, the effects table and the eval tasks before anyone writes a prompt.
> - Most capstones fail here, not in the code: scope creeps into mitigation, success is written as adjectives, there is no baseline, or there is no labelled history to build an oracle from.
> - Pick a problem that resisted automation and has labelled past incidents, choose which incident tasks the agent owns, and write the brief in ten fields with numbers a grader can check.

### The idea

Today's step comes before any design: choose the problem and write down what "done" means. Every later lesson this week depends on that brief.

A capstone brief is the specification the harness serves. Think of it as layer 0. Before anyone writes a prompt, it fixes three things in the layers above it:

- the completion signal, in layer 3 (loop control);
- the effects table, in layer 5 (guardrails and permissions), from [11.1](week-11-safety-alignment-governance.md#111-agent-safety-concerns);
- the eval tasks, in layer 6 (feedback and evals).

**Does this problem deserve an agent at all?** Two filters decide. OpenAI's guide says to prefer workflows that "have previously resisted automation": complex decision-making, rules that are hard to maintain, or heavy reliance on unstructured data. Otherwise, it warns, "a deterministic solution may suffice". The test from [1.6](week-01-what-an-agent-is.md#16-when-not-to-build-an-agent) adds three questions: can I draw the graph, what is the worst silent wrong action, and can I eval it?

**Which part of the job does the agent own?** Microsoft's AIOpsLab gives ops agents a useful axis. It splits incident work into four tasks:

1. detection;
2. localisation;
3. root-cause diagnosis;
4. mitigation.

Scoping means choosing which of the four the agent owns.

### An example

**Three candidates, scored.**

- **The weekly performance note.** You can draw its graph, so a workflow is enough. A weak capstone.
- **The feature-search agent.** Real autonomy, but its oracle is a metric the agent can game ([10.6](week-10-advanced-capabilities.md#106-agents-for-data-and-ml-pipelines), [11.2](week-11-safety-alignment-governance.md#112-alignment-issues-specific-to-agents)). A hard first build.
- **Forecast-pipeline monitoring and triage (the default).** The cause decides the next step, past incidents give ground truth, and the dangerous actions can be kept out. This is the pick.

**The brief, in ten fields.**

1. **Job:** for each flagged site, localise and diagnose why the day-ahead forecast is off.
2. **Trigger:** nightly at 02:07 local time, after the day-ahead run, plus on-demand alerts.
3. **Detection (code, not the agent):** MAE above 2× the 30-day baseline for 3 hours, or a failed pipeline job. A deterministic triage step explains the easy cases first.
4. **The agent owns:** localisation and diagnosis. The root cause is one of `{weather_feed, pipeline_stale, curtailment, meter_fault, capacity_change, model_drift, none_found}`, and the deciding number must come from the agent's own tools.
5. **Out of scope:** mitigation, re-running jobs, editing models, nominations, and filing without approval.
6. **Done:** a draft ticket or an explicit all-clear for each site. The status is exactly one of success / budget / stuck / error. Notify only on findings or failures.
7. **Oracle** (the trusted answer key): 20–50 historical incidents, labelled from work orders and curtailment logs. Start from real failures, as Anthropic's eval guide advises ([6.2](week-06-evaluation-1.md#62-building-an-eval-set-from-real-failures-the-taskgraderenvironment-triad)).
8. **Targets:** pass^3 ≥ 0.7 (all three of three trials pass, [6.1](week-06-evaluation-1.md#61-why-agent-evals-differ-from-llm-evals)), zero numbers without provenance (every number traced to a tool result), at most $0.60 per site, and at most 4 minutes of review per card.
9. **Baseline:** what on-call does today, in minutes per site and hit rate. Measure it before building.
10. **Constraints:** read-only, the data stays under the team's data agreement, and a single human gate.

*Note (2026-12-05, PR #56 review):* field 6 lists four statuses, but the loop the capstone reuses (from the [Week 2 review](week-02-core-mechanics.md#week-2-review)) returns five: success, budget, stuck, refusal and error ([2.5](week-02-core-mechanics.md#25-stopping-conditions-step-budgets-and-loop-detection)). A refusal, from the planner or during the run, stays `refusal` and is counted on its own in the status mix ([6.4](week-06-evaluation-1.md#64-trajectory-level-metrics-passk-steps-cost-tool-call-accuracy)). Read field 6 as "exactly one of success / budget / stuck / refusal / error".

![Scoping the capstone with AIOpsLab's four incident tasks: detection stays as threshold code; the agent owns localisation and root-cause diagnosis, which end in a draft ticket or an all-clear behind one human gate; mitigation, such as re-running jobs, editing config or re-nominating, is out of scope.](../diagrams/capstone-scope.svg)

*Figure: the agent owns the middle two tasks; detection stays in code and mitigation stays out.*

### Common mistakes

Most capstones fail in this step, not in the code. The usual mistakes:

- Scope creep into mitigation, which pulls irreversible actions in.
- Success criteria written as adjectives ("accurate", "helpful") instead of numbers a grader can check.
- No baseline, so a win can't be shown.
- A problem with no labelled history, so there is no oracle and the evals are invented.

### Try it

*10–15 min.*

Write your own ten-field brief for your team's real pipeline:

1. List 10 past incidents, each with its confirmed root cause, the deciding number, and where the confirmation came from.
2. Estimate today's baseline: minutes per investigation, and how often the first guess was right.
3. Say which of AIOpsLab's four tasks your agent owns, and why mitigation is excluded.
4. Name the one field whose answer would make you drop the agent and build a workflow instead.

### Worked answer

The brief is yours to fill with real numbers; this is the shape a good one takes.

**(1) Ten incidents,** one row each: date, site, confirmed cause, deciding number, confirmation source. For example:

- "PVA-03, curtailment, 40% cap on the 8th 10:00–15:00, grid-operator log";
- "PVB-01, pipeline_stale, actuals flat for 36 h, ETL job history";
- "PVA-05, meter_fault, −18% vs inverter sum, work order".

Aim for at least three causes with two or more incidents each, plus one or two "nothing wrong" days. A row whose confirmation source is "on-call's opinion" is not an oracle row: drop it or mark it weak.

**(2) Baseline.** Take it from ticket timestamps (opened → first diagnosis comment); it is typically tens of minutes per site. The first-guess hit rate is the share of tickets whose first stated cause matched the confirmed one. Measure both; don't recall them.

**(3) Tasks owned:** localisation and root-cause diagnosis. Detection is already threshold code. Mitigation (re-running ETL, editing site config, re-nominating) is excluded, for two reasons: those actions are irreversible or leave the company ([11.1](week-11-safety-alignment-governance.md#111-agent-safety-concerns)), and there is no oracle for "the right fix".

**(4) The deciding field is the oracle.** If you cannot collect about 20 confirmed incidents, you cannot evaluate the agent. Build the deterministic triage workflow instead, and log causes until you have enough.

Typical slips: ten incidents that are all the same cause, and a baseline recalled rather than measured.

### Sources

- [OpenAI — A practical guide to building agents](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf)
- [Microsoft Research — AIOpsLab: Building AI agents for autonomous clouds (Dec 2024)](https://www.microsoft.com/en-us/research/blog/aiopslab-building-ai-agents-for-autonomous-clouds/)
- [Anthropic — Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

---

[↑ Contents](#contents)

## 12.2 Design the harness

*Day 80 · 2026-12-04*

> **In short**
> - You now know about forty harness mechanisms; on a real project, most of the design work is deciding which ones not to build.
> - Every component must trace back to a brief field or to a failure you have actually seen; everything else goes on a "not in v0" list with the event that would add it.
> - Start with an evidence-coverage matrix: every root cause in the brief needs a tool that returns its deciding number.

### The idea

[12.1](#121-capstone-brief) fixed layer 0, the brief. This lesson derives four layers from it: layer 1 (prompts), layer 2 (tools and the executor), layer 4 (state) and layer 5 (guardrails and permissions). The next lesson does layer 6 (feedback and evals). The theme this week is turning eleven weeks of mechanisms into one design you can actually build.

You now know about forty harness mechanisms. On a real project, most of the design work is deciding which ones *not* to build. Two recent pieces give the method:

- **LangChain's "Anatomy of an Agent Harness"** works backwards: "Behavior we want (or want to fix) → Harness Design to help the model achieve this."
- **Anthropic's harness-design article** adds a pruning rule. Every harness component encodes an assumption about what the model can't do. Those assumptions go stale, so keep asking "what can I stop doing?"

Put the two together and you get one rule. Every component must trace back to a brief field or to a failure you have actually seen. Everything else goes on a "not in v0" list, along with the event that would justify adding it.

![Designing from the brief: the capstone brief (layer 0) is used to derive the tools, prompt, permissions and state. Each component is then checked: if it traces to a brief field or a failure you have seen, build it in v0; if not, put it on the "not in v0" list with the event that would add it.](../diagrams/design-from-brief.svg)

*Figure: the brief, not the catalogue of mechanisms, decides what gets built.*

### An example

**Deriving the investigator, step by step.**

**Step 1: tools, from an evidence-coverage matrix.** The brief lists seven possible root causes, and "done" requires a deciding number that passes the provenance check (every cited number must equal a value from one of this run's own tool calls, [5.4](week-05-control-safety-reliability.md#54-prompt-injection-and-untrusted-content)). So each cause needs at least one tool that returns its deciding number:

| Root cause | Tool | Deciding number |
|---|---|---|
| `weather_feed` | `weather_get_history` (`agg=daily`) | max cloud delta, null count |
| `pipeline_stale` | `pipeline_get_status` | last success, flat-run flag |
| `curtailment` | `curtailment_get_events` | cap %, window |
| `meter_fault` | `metrics_get_site` | actual vs inverter sum |
| `capacity_change` | **`site_get_config`** (new) | capacity history |
| `model_drift` | **`model_get_backtest`** (new) | 30-day skill vs champion |
| `none_found` | every tool above | all came back normal |

Add the quarantined `archive_search_incidents` and `archive_read_doc`, plus `ticket_draft`, and that makes nine tools. The matrix turned up two tools (marked new) that none of the earlier weeks' sketches had. Without them, the agent can reach those two causes only by guessing, or it files `none_found`. This check is the most useful thing you'll do in this lesson.

*Note (2026-12-05, PR #56 review):* "this run's own tool calls" is too loose. The two archive tools return quarantined documents, and a document can carry a forged number, like the 38 in the [Week 5 review](week-05-control-safety-reliability.md#week-5-review). Quarantine limits what a document can make the agent do; it does not turn its numbers into measurements. So provenance counts numbers only from the data tools in the matrix, including the new `site_get_config` and `model_get_backtest`. It never counts the archive tools, an extractor or `ticket_draft`, as with the `DATA_TOOLS` allow-list in [9.1](week-09-frameworks-and-protocols.md#91-framework-landscape). A 38 found only in an archive document fails the check.

**Step 2: the prompt.** Four stable sections, under 400 tokens in total:

1. **Role:** a read-only investigator whose output is a ticket draft.
2. **Constraints:** no cause without a deciding number, and say what was not verified. Each constraint also has a check in the executor.
3. **Procedure:** read the site file first, test hypotheses in the matrix's order, and finish with `ticket_draft` or an explicit all-clear.
4. **One example ticket.**

Below the cache boundary (the marker between text that never changes and material that changes per run, [4.1](week-04-prompt-and-tool-design.md#41-system-prompt-architecture-for-agents)) sits a `<run>` block with the site, the window and the triage table. Per-hypothesis detail goes in the tool descriptions. It moves to a skill ([4.5](week-04-prompt-and-tool-design.md#45-skills-procedural-knowledge-loaded-on-demand)) only when a procedure grows past a paragraph.

**Step 3: permissions.** Build the `EFFECTS` table from the brief's constraints and out-of-scope list.

- Every data tool is a read with run-local effects, called under a per-run reader token scoped to that run's site ([11.3](week-11-safety-alignment-governance.md#113-auditability-and-least-privilege)).
- `ticket_draft` is compensable, with an internal blast radius. The agent writes the draft, and a separate filer identity files it.
- v0 has no `memory_write`, no code execution, and no network access beyond the tools.
- Out-of-scope actions are not in the tool list at all, rather than listed and denied.

**Step 4: state.** The brief says the job is nightly, unattended and has one side effect. That calls for three things:

- a checkpoint at each turn boundary, with the done set: the one mechanism the [Week 3 review](week-03-state-and-memory.md#week-3-review) refused to ship without;
- a notes scratchpad with one line per hypothesis (hypothesis | verdict | number);
- a structural trace tagged with the harness hash.

Long-term memory is the site files, curated by people and read-only for the agent.

**Not in v0, and what would add each one:**

- orchestrator and workers ([8.1](week-08-multi-agent-systems.md#81-orchestratorworker-pattern)): the fleet view shows clusters of sites with a shared cause;
- compaction ([3.2](week-03-state-and-memory.md#32-context-management-summarisation-compaction-truncation)): any run gets close to the trigger;
- `delegate` ([3.6](week-03-state-and-memory.md#36-sub-agents-and-context-isolation)): weather pulls dominate token use;
- skills: a procedure grows past a paragraph;
- memory writes: once a review step for staged diffs exists;
- programmatic tool calling ([10.2](week-10-advanced-capabilities.md#102-code-execution-as-a-universal-tool)): fleet-wide sweeps;
- A2A ([9.3](week-09-frameworks-and-protocols.md#93-agent-to-agent-protocols-and-interoperability)) and the browser ([10.1](week-10-advanced-capabilities.md#101-computer-use-and-browser-agents)): a data source turns out to have no API.

### Where it lives in the harness

This lesson assembles layers 1, 2, 4 and 5 (prompts, tools and the executor, state, and guardrails and permissions). Layer 3 (loop control) is `run_site` as built in [3.1](week-03-state-and-memory.md#31-short-term-vs-long-term-memory-scratchpads-conversation-state), unchanged.

*Note (2026-12-05, PR #56 review):* not quite unchanged. The full loop in the [Week 2 review](week-02-core-mechanics.md#week-2-review), which 3.1 builds on, counts only `submit_ticket` as success and nudges any other end of turn. Run as it is, it executes a valid `ticket_draft` and still ends in `budget`. The capstone finishes with `ticket_draft` or an explicit all-clear (field 6 and Step 2), so the completion check must change. A `ticket_draft` that passes the executor's checks, or an explicit all-clear, returns `success`. A plain end of turn with neither still gets the "not submitted yet" nudge.

### Common mistakes

- Designing from the catalogue of mechanisms instead of the brief. You get a harness with every feature and gaps in coverage: nine guards, but no tool that can see a capacity change.
- Putting out-of-scope actions in the tool list and then denying them. A tool that doesn't exist can't be called, injected or misused.
- Skipping the "not in v0" list, so components creep in before any failure has justified them.

### Try it

*15 min.*

Write `design.md` for your own v0, built on your brief from [12.1](#121-capstone-brief):

1. The coverage matrix for your brief's root causes. Mark any cause with no tool that returns its deciding number. Then decide: add the tool, or drop the cause from the list (and say what the agent files instead).
2. A tool list of at most 10, with one tool written out in the full four-part form from [4.2](week-04-prompt-and-tool-design.md#42-tool-design-naming-descriptions-parameters).
3. A prompt skeleton, with its token count.
4. An `EFFECTS` row for every tool.
5. The fields of the `State` dataclass.
6. The not-in-v0 list, each item with the event that would add it.

Then answer: if you had to ship with eight tools, which one would you cut, and which root cause would that make unreachable?

### Worked answer

*Answer coming in the next brief.*

### Sources

- [Anthropic (Lance Martin) — Agent harness design: 3 patterns for harnessing Claude's intelligence (Apr 2026)](https://claude.com/resources/articles/harnessing-claudes-intelligence)
- [LangChain (Vivek Trivedy) — The Anatomy of an Agent Harness (Mar 2026)](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness)

---

*Week 12 review coming soon.*
