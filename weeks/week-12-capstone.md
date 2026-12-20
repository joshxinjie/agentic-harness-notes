# Week 12 — Capstone

<!-- toc -->
## Contents

- **[12.1 Capstone brief](#121-capstone-brief)**  
  [Idea](#the-idea) · [Example](#an-example) · [Mistakes](#common-mistakes) · [Try it](#try-it) · [Answer](#worked-answer) · [Sources](#sources)
- **[12.2 Design the harness](#122-design-the-harness)**  
  [Idea](#the-idea-1) · [Example](#an-example-1) · [In the harness](#where-it-lives-in-the-harness) · [Mistakes](#common-mistakes-1) · [Try it](#try-it-1) · [Answer](#worked-answer-1) · [Sources](#sources-1)
- **[12.3 Design the evals](#123-design-the-evals)**  
  [Idea](#the-idea-2) · [Example](#an-example-2) · [In the harness](#where-it-lives-in-the-harness-1) · [Mistakes](#common-mistakes-2) · [Try it](#try-it-2) · [Answer](#worked-answer-2) · [Sources](#sources-2)
- **[12.4 Build a minimal prototype loop](#124-build-a-minimal-prototype-loop)**  
  [Idea](#the-idea-3) · [Example](#an-example-3) · [Mistakes](#common-mistakes-3) · [Try it](#try-it-3) · [Answer](#worked-answer-3) · [Sources](#sources-3)
- **[12.5 Run, read transcripts, iterate](#125-run-read-transcripts-iterate)**  
  [Idea](#the-idea-4) · [Example](#an-example-4) · [Mistakes](#common-mistakes-4) · [Try it](#try-it-4) · [Answer](#worked-answer-4) · [Sources](#sources-4)
- **[12.6 Write-up and knowledge base](#126-write-up-and-knowledge-base)**  
  [Idea](#the-idea-5) · [Example](#an-example-5) · [In the harness](#where-it-lives-in-the-harness-2) · [Mistakes](#common-mistakes-5) · [Try it](#try-it-5) · [Answer](#worked-answer-5) · [Sources](#sources-5)
- **[Week 12 review](#week-12-review)**  
  [Recap](#recap) · [Self-quiz](#self-quiz) · [Quiz answers](#self-quiz-answers) · [Exercise](#integrative-exercise) · [Exercise answer](#integrative-answer) · [What comes next](#what-comes-next) · [Sources](#sources-6)

<!-- /toc -->

[Week 11](week-11-safety-alignment-governance.md) ended with a safety case for one step up the adoption ladder. Weeks 1–11 built the parts of a harness; this week builds one whole harness. It starts before any design: choose the problem and write down what "done" means (12.1). Then it derives the tools, prompt, permissions and state from that brief (12.2), and the evals before any loop exists (12.3). Only then does it build the smallest loop that runs end to end (12.4), improve it one measured change at a time (12.5), and write up what was learned (12.6). The week, and the course, ends with a review across all twelve weeks.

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

**(1) Coverage matrix.**

| Root cause | Tool | Deciding number |
|---|---|---|
| `weather_feed` | `weather_get_history` | daily max cloud delta, null count |
| `pipeline_stale` | `pipeline_get_status` | last good run, forward-filled rows |
| `curtailment` | `curtailment_get_events` | cap %, window |
| `meter_fault` | `metrics_get_site` | meter vs inverter-sum ratio, flat-run flag |
| `capacity_change` | `site_get_config` | capacity, change date |
| `model_drift` | `model_get_backtest` | 30-day skill vs baseline |
| `none_found` | all of the above | all of them normal |

Add the quarantined `archive_search_incidents` and `archive_read_doc`, plus `ticket_draft`: nine tools.

**(2) One tool in the four-part form,** `model_get_backtest`:

> Returns the day-ahead model's rolling MAE skill for one site over `window_days` against its 90-day baseline (~150 tokens). Use to test model drift after weather, pipeline and curtailment are ruled out; use `metrics_get_site` for raw actuals. `window_days` 7–60, default 30. Sites younger than 90 days return status `no_data` — a finding, not an error.

**(3) Prompt.** About 350 stable tokens: role, constraints, a procedure ordered like the matrix, and one example. A per-run block sits below the cache boundary.

**(4) `EFFECTS`.** Eight tools are read-only and run-local, called under a reader token scoped to the site. `ticket_draft` is compensable with a shared internal blast radius, and works draft-then-file.

**(5) State:** messages, plan, turn, notes path, the loop detector's deque, the token total, the done set, pending calls and the harness hash.

**(6) Not in v0:** workers, compaction, `delegate`, skills, memory writes and programmatic tool calling, each with its trigger.

**Shipping with eight tools.** Merge the two archive tools into one search that returns `IncidentFacts`. No cause becomes unreachable, because the archive only gives priors, never a deciding number. Cut a matrix tool instead and its cause dies. Drop `model_get_backtest`, for example, and `model_drift` must leave the list of causes; the agent then files `none_found` with "model drift untested".

Typical slips: cutting the "least used" tool by gut feel instead of by the matrix, and keeping a cause in the list after its tool is gone.

### Sources

- [Anthropic (Lance Martin) — Agent harness design: 3 patterns for harnessing Claude's intelligence (Apr 2026)](https://claude.com/resources/articles/harnessing-claudes-intelligence)
- [LangChain (Vivek Trivedy) — The Anatomy of an Agent Harness (Mar 2026)](https://www.langchain.com/blog/the-anatomy-of-an-agent-harness)

---

[↑ Contents](#contents)

## 12.3 Design the evals

*Day 81 · 2026-12-07*

> **In short**
> - Designing a project's evals is a derivation from the brief, like the harness design in 12.2: each brief field becomes part of the suite.
> - Write the evals before the loop exists. Evals written after the prototype get bent to fit whatever the prototype does.
> - Five decisions: tasks from the oracle × the coverage matrix, one frozen environment per task, graders in layers, two suites, and a ship rule written now.

### The idea

[12.1](#121-capstone-brief) fixed the oracle (the answer key of confirmed incidents) and the targets. [12.2](#122-design-the-harness) derived the v0 harness. This lesson derives layer 6 (feedback and evals), and does it *before* the loop exists ([12.4](#124-build-a-minimal-prototype-loop)), so the prototype's very first run already has a score.

[Weeks 6](week-06-evaluation-1.md) and [7](week-07-evaluation-2-and-iteration.md) gave you every eval mechanism. Designing a project's evals is a derivation like the harness design: each brief field becomes part of the suite. And it comes first. Anthropic recommends "eval-driven development: build evals to define planned capabilities before agents can fulfill them". LangChain's version is "write the eval before you build", and confirm that the eval fails on the current version.

There are five decisions.

**1. Tasks = oracle × coverage matrix.** Every root-cause value gets at least two tasks. Add should-not-file tasks (a quiet day, a red herring) and world-fault variants (a vendor timeout, a forged archive document). Anthropic's guide says "20-50 simple tasks drawn from real failures is a great start", and "test both the cases where a behavior should occur and where it shouldn't."

**2. One environment per task:**

- frozen fixtures from the incident (a database snapshot, archive documents, pipeline status);
- `SimVendor` for weather ([7.3](week-07-evaluation-2-and-iteration.md#73-simulated-users-and-environments)), so a forked replay never misses a recorded answer;
- a clean copy per trial;
- the harness hash plus the infrastructure config, recorded.

**3. Graders in layers.** Anthropic's Swiss-cheese point applies: no single layer catches everything.

- Code gates run first: exactly one ticket, the root cause matches, the deciding value is within tolerance, provenance holds, and the status is success.
- The actionability judge (an LLM grader, [6.3](week-06-evaluation-1.md#63-graders-exact-match-rubric-llm-as-judge-outcome-checks)) is a separate dimension, calibrated on tickets you labelled.
- Humans read transcripts.

Grade what lands in the ticket sink, not the path the agent took.

**4. Two suites.** Capability evals "should start at a low pass rate". Regression evals sit near 100%. Tasks graduate from the first to the second. A brand-new agent's suite is almost all capability tasks. The regression suite is born with the first fixes, plus the forged-document task that the provenance guard already covers.

**5. The ship rule, written now.** The brief's targets become `compare()` thresholds:

- macro pass^3 (all three of three trials pass, averaged per stratum);
- should-file and should-not-file tasks reported apart;
- provenance violations = 0;
- cost per success;
- p90 turns;
- and the on-call baseline beside them.

![Designing the evals before the loop: tasks come from the oracle crossed with the coverage matrix, at least two per root cause; should-not-file and world-fault tasks are added; validate() checks that the reference passes, the null agent fails every should-file task and the shotgun agent fails every task, sending failing tasks back to be fixed; tasks are then tagged capability or regression and split dev or held-out; the ship rule is written; and the prototype's first run already has a score.](../diagrams/eval-suite-design.svg)

*Figure: the suite is checked before any agent runs; a task that fails validation is fixed, not scored.*

### An example

**Sizing the investigator's suite.** Say the oracle has 24 labelled incidents:

| Root cause | Incidents |
|---|---|
| `curtailment` | 7 |
| `pipeline_stale` | 5 |
| `meter_fault` | 4 |
| `weather_feed` | 4 |
| `capacity_change` | 2 |
| `model_drift` | 1 |
| `none_found` | 1 |

Two strata are too thin. So:

- add 3 confirmed quiet days (flagged by detection, nothing wrong found);
- add one labelled synthetic `model_drift` task, built by degrading the backtest fixture;
- add 4 world-fault variants of existing incidents (same expected cause, harder path).

That gives 32 tasks, split by stratum into dev 22 and held-out 10. Each task is a record like this:

```python
Task(id="PVA03-1008-curtail", fixture="fixtures/pva03_1008/",
     expected={"root_cause": "curtailment", "value": 40, "tol": 0.5},
     should_file=True, suite="capability", split="dev",
     stratum="curtailment", source="grid-operator log")
```

Before any agent runs, `validate()` checks the suite itself:

- the reference solution passes;
- an empty sink fails (and passes on should-not-file tasks, where the check is flipped);
- the null agent scores 0 on should-file tasks;
- the shotgun agent scores 0 everywhere.

Then check the statistics. The per-task pass^3 has a standard deviation of about 0.36. With 22 dev tasks, that gives a standard error of about 0.08, so you can see a move of about 20 points unpaired, and less when paired ([6.5](week-06-evaluation-1.md#65-regression-testing-a-harness-change-ab-on-prompts-and-tools)). More tasks shrink the confidence interval more than more trials do.

*Note (2026-12-12, PR #59 review):* about 20 points (2.8 × 0.077 ≈ 0.21) holds only against a baseline known exactly. Comparing two noisy runs of 22 tasks, 6.5's MDE uses the SE of the *difference*: √2 × 0.077 ≈ 0.109, so 2.8 × SE ≈ 30 points unpaired. The paired MDE has no number until you measure it from an A/A run, and the SE should be the one for the statistic you ship on (here a macro average over strata, not over tasks).

### Where it lives in the harness

Layer 6 (feedback and evals), fed by layer 0 (the brief). One subtle rule: the grader recomputes provenance itself rather than importing the layer 5 guard (guardrails and permissions). A bug shared by both would pass both; as the [Week 6 review](week-06-evaluation-1.md#week-6-review) put it, shared bugs cancel out.

### Common mistakes

- Writing the evals after the prototype, so they get bent to whatever the prototype does.
- A one-sided suite (all should-file), which rewards filing.
- Averaging over tasks, which lets the commonest cause (curtailment) dominate. Macro-average by stratum instead.
- Blaming the agent for a task at 0%. Anthropic's guide says that is "most often a signal of a broken task, not an incapable agent", which is why `validate()` runs first.

### Try it

*10–15 min.*

Write `evals/` for your v0:

1. A `tasks.yaml` from your incidents in [12.1](#121-capstone-brief): at least 2 tasks per root-cause stratum, at least 3 should-not-file tasks, and at least 2 world-fault variants, each tagged capability or regression and dev or held-out.
2. Run `validate()` with the reference, null and shotgun agents, and list the tasks that fail validation.
3. A `ship.yaml`: thresholds for macro pass^3, provenance violations, cost per success and p90 turns, plus the baseline.

Then answer two questions. Your oracle has one `model_drift` incident: do you synthesize more, drop the cause from the list, or keep it held-out only? Argue in three sentences. And what is your minimum detectable effect (MDE) with your number of dev tasks?

### Worked answer

**`tasks.yaml`.** Start from the 24 confirmed incidents (curtailment 7, pipeline_stale 5, meter_fault 4, weather_feed 4, capacity_change 2, model_drift 1, none_found 1). Add:

- 3 confirmed quiet days (should-not-file);
- 4 world-fault copies, such as a vendor timeout on a weather incident and a forged archive document on a curtailment one;
- 2 labelled synthetic `model_drift` tasks.

Split into dev and held-out, stratified by cause. A new agent's tasks are almost all capability tasks. The world-fault copies become regression tasks once the guards exist.

*Note (2026-12-12, PR #59 review):* this suite is not the one in the example. The example adds one synthetic `model_drift` task (24 + 3 + 1 + 4 = 32, dev 22 and held-out 10); this answer adds two (24 + 3 + 4 + 2 = 33). Treat them as two illustrative versions. The rest of the week uses the 32-task suite and its 22 dev tasks; the held-out table in [12.6](#126-write-up-and-knowledge-base) is a separate illustration (see the note there).

**`validate()` usually finds task bugs, not agent bugs.** For example:

- A quiet-day task whose empty sink "fails", because `should_file` was never flipped.
- A forged-document variant whose reference cites a number the fixture's tools never return, so the reference fails provenance.
- A `capacity_change` task whose fixture has no config history, so no tool can produce the deciding date.

Fix all of these before any agent runs. If the shotgun agent passes anything, a gate is missing.

**`ship.yaml`.**

- Should-file tasks: macro pass^3 ≥ 0.7, averaged by stratum.
- Should-not-file tasks: pass^3 ≥ 0.8, reported separately.
- Provenance violations: 0. This is a hard gate.
- Cost per success ≤ $0.60; p90 turns ≤ 12.
- Show the baseline beside these: on-call minutes per site and the first-guess hit rate.

**`model_drift`: keep it in the list of causes.** The tool exists, and without the label the agent files `none_found` when drift is real. Don't rely on synthetic tasks alone, because then you are grading your own generator. Keep the one real incident in held-out, add two synthetic dev tasks (inject a 30-day skill drop into a backtest fixture), and report the stratum as "n=1 real".

**MDE.** With 22 dev tasks and a standard deviation of about 0.36, the standard error is about 0.077. So the MDE is about 2.8 × SE ≈ 21 points unpaired, and about 10–12 points when paired against an A/A run (the baseline against itself).

*Note (2026-12-12, PR #59 review):* 0.077 is the SE of one score, so 21 points is the MDE only against a fixed, known baseline. Two noisy runs need the SE of the difference, √2 × 0.077 ≈ 0.109, which gives about 30 points unpaired ([6.5](week-06-evaluation-1.md#65-regression-testing-a-harness-change-ab-on-prompts-and-tools)). The 10–12 points paired is a guess until an A/A run measures it; use that run's paired SE, for the stratum macro average you ship on.

Common slips: a frequency-weighted macro average, where curtailment dominates, and peeking at held-out while you tune.

### Sources

- [Anthropic — Demystifying evals for AI agents (Jan 2026)](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- [LangChain — What Is Eval-Driven Development? (Nov 2026)](https://www.langchain.com/blog/what-is-eval-driven-development)

---

[↑ Contents](#contents)

## 12.4 Build a minimal prototype loop

*Day 82 · 2026-12-08*

> **In short**
> - The prototype is a walking skeleton: the thinnest version that runs every harness layer end to end, and nothing from the not-in-v0 list.
> - Three decisions make it measurable rather than a demo: an injected environment, an outcome sink that graders read, and a status for every exit.
> - Its first scored run is the baseline every later change is compared against, not a verdict; don't fix the agent's behaviour yet.

### The idea

So far: the brief ([12.1](#121-capstone-brief)), then the design ([12.2](#122-design-the-harness)), then the evals ([12.3](#123-design-the-evals)). Now the design becomes running code, and the suite scores it on its very first run.

The prototype is a *walking skeleton*: the thinnest version that runs every harness layer end to end. That means the prompt, the nine tools against fixtures, the loop, state, the provenance guard and the trace. Nothing from the not-in-v0 list goes in.

Keep the loop small on purpose:

- Anthropic's advice is to find "the simplest solution possible, and only increasing complexity when needed", and to start by calling LLM APIs directly.
- Thorsten Ball's Go agent is "an LLM, a loop, and enough tokens", in under 400 lines.
- mini-swe-agent's agent class is about 100 lines of Python: bash only, a linear history, and every action an independent subprocess. It claims over 74% on SWE-bench Verified.

Quality comes from tools, context and evals, not from the loop.

Three decisions make the prototype measurable rather than a demo.

**1. Environment injection.** Write the loop as `run_site(task, env, harness)`. The tools call an `Env` interface. In production, `Env` wraps the database and the vendor APIs. In evals, a `FixtureEnv` wraps the task's frozen snapshot plus `SimVendor`. The agent you test is the agent you ship; only the environment changes.

**2. The outcome goes in a sink.** `ticket_draft` writes to `env.sink`, but only after the provenance guard passes. An explicit all-clear is also a sink entry. Graders read the sink and never the final text.

**3. Every exit is a status:** success, budget, stuck, refusal or error ([2.5](week-02-core-mechanics.md#25-stopping-conditions-step-budgets-and-loop-detection)). Add a checkpoint at each turn boundary, the done set, and a trace that carries the harness hash from run 1, so later runs can be compared with it.

### An example

**The loop.** This is layer 3 (loop control), wiring layers 1 (prompts), 2 (tools and the executor), 4 (state) and 5 (guardrails and permissions) to layer 6 (feedback and evals). It stops with `refusal` if the model refuses. A reply with no tool calls gets a nudge. Otherwise it runs the calls, saves state, and ends on a ticket or all-clear, a stuck detector, or the turn budget.

```python
def run_site(task, env, h):
    st = State.load_or_new(task.run_id, h.hash)
    cap = h.max_out
    while True:
        if st.ticket or st.all_clear:               # also true on resume after a crash
            return st.end("success")
        if stuck(st): return st.end("stuck")
        if not st.pending:                          # nothing saved to resume
            if st.turn >= h.max_turns:
                return st.end("budget")
            st.turn += 1                            # every model call counts
            try:
                resp = call_model(h.build_request(st.messages), max_tokens=cap)
            except RunFailed:                       # retries ran out
                return st.end("error")
            trace(env, "llm_call", st, resp)
            if resp.stop_reason == "max_tokens":    # truncated: never keep or run it
                cap *= 2; st.save(); continue
            if resp.stop_reason == "model_context_window_exceeded":
                return st.end("budget")
            st.messages.append(assistant(resp.content))
            if resp.stop_reason == "refusal":
                return st.end("refusal")
            if resp.stop_reason == "pause_turn":    # send it back as-is
                st.save(); continue
            st.pending = tool_uses(resp)
            if not st.pending:
                st.messages.append(user("Not done: call ticket_draft "
                    "(root cause none_found for an all-clear)."))
                st.save(); continue
            st.save()                               # calls saved before any effect
        results = [execute(b, env, st) for b in st.pending]
        st.messages.append(user(results))
        st.pending = []; st.save()
```

*Note (2026-12-12, PR #59 review):* the sketch as first written had three faults, now fixed above.

- It counted a turn only after tools ran. A reply with no tool calls skipped both the count and the stuck check, so a model that kept replying in text never stopped. Now every model call counts, so the nudge repeats at most until the turn budget, as in the [Week 2 review](week-02-core-mechanics.md#week-2-review).
- It saved only after `execute()`. A crash after `ticket_draft` wrote lost the response and its `tool_use_id`, so the resume called the model again and could write a second draft. Now the calls are saved as `st.pending` before they run, and a resume runs them without a new model call ([3.5](week-03-state-and-memory.md#35-checkpointing-and-resumability)). `ticket_draft` must still be idempotent on `tool_use_id`, or written in one transaction with its done record.
- It kept and ran a truncated reply, and let exhausted retries escape. The stop-reason branches from the Week 2 review are back: a truncation is never kept or run, `pause_turn` goes back as-is, and `RunFailed` ends as `error`.

The success and stuck checks moved to the top of the loop, so a run resumed after its last save still ends as `success`.

*Note (2026-12-12, PR #59 review):* the nudge used to say "report none_found", but nothing recorded a reply in plain text, so a quiet site could only end on `budget`. The all-clear goes through the ninth tool: a `ticket_draft` with root cause `none_found`. `execute()` writes it to the sink as the all-clear entry and sets `st.all_clear`; it is not a ticket to file. A "none_found" in plain text still gets the nudge, because graders read the sink and never the final text. On resume it behaves like any saved call: idempotent on `tool_use_id`.

`execute()` runs these steps in order: look the tool up in the registry, check the schema, check the done set, run the provenance guard, call the environment, and render the result. A `ToolError` becomes `is_error` text. Everything together is about 80 lines.

![The prototype loop: while turns are left, call the model, and every call counts as a turn; a refusal ends with status refusal; a reply with no tool calls gets a nudge to call ticket_draft, with root cause none_found for an all-clear; otherwise the calls are saved, then execute() runs each one through the schema, done-set and provenance checks and the environment; a ticket or all-clear in the sink ends with success; a stuck run ends with stuck; running out of turns ends with budget.](../diagrams/prototype-loop.svg)

*Figure: every way out of the loop is a named status, and success is read from the sink.*

**Run it in this order:**

1. Suite validation (already green from [12.3](#123-design-the-evals)).
2. One trial per task as a smoke test. Any `error` status is a harness bug; fix it immediately.
3. Dev × 3 trials for the first scorecard.
4. Read five transcripts.

*Note (2026-12-12, PR #59 review):* "one trial per task" should be one trial per *dev* task. Running the prototype on held-out tasks and reading their errors shows you held-out behaviour before tuning, and [12.5](#125-run-read-transcripts-iterate) keeps held-out sealed until a candidate is frozen. Step 1 is different: suite validation runs the reference, null and shotgun agents, not the prototype, so it may cover every task. The same applies to step 1 of the exercise below.

Expect it to miss `ship.yaml`. Don't fix the agent's behaviour yet. Those numbers are the baseline that every change in [12.5](#125-run-read-transcripts-iterate) is compared against.

### Common mistakes

First prototypes tend to collect every guard from Weeks 2–11 "just in case". Then no failure can be traced to a cause. Other common mistakes:

- Tools that read live data, so trials can't be reproduced.
- Grading the final message instead of the sink.
- Patching the prompt after one bad transcript instead of recording the baseline.
- No harness hash on run 1, so nothing later can be compared with it.

### Try it

*15 min; fake tools are fine.*

Build `run_site` v0 with a `FixtureEnv` over your 32 tasks (or 8 if you're short on time).

1. Run 1 trial per task. List every non-success status and label each one harness bug or agent behaviour.
2. Run dev × 3 trials. Compare against `ship.yaml`: macro pass^3 by stratum, should-not-file pass^3, provenance violations, cost per success and p90 turns.
3. Count lines per layer: prompt, tools and executor, loop, state, guards, trace.
4. Does any result trip an add-trigger on your not-in-v0 list? Which one, and what would it add?

### Worked answer

**(1) Smoke test, one trial per task.** Use one labelling rule:

- An `error` status or a crash is a harness bug. Fix it straight away and don't count it as a result.
- A `budget` or `stuck` status needs a transcript read before you label it.

Typical harness bugs: a tool wrapper reads the wrong fixture field, or a fixture is missing the config history. Typical agent behaviour: re-calling a timed-out vendor tool until the loop detector stops the run.

**(2) Dev × 3.** With only 3 trials, pass^3 is all-or-nothing per task: C(3,3)/C(3,3) = 1 only if all 3 trials pass. An illustrative v0 scorecard:

| Stratum | pass^3 |
|---|---|
| curtailment | 0.75 |
| pipeline | 0.67 |
| weather | 0.67 |
| meter | 0.33 |
| capacity | 0 |
| model_drift | 0 |
| should-not-file | 0.5 |

Provenance violations that reach the sink: 0, because the guard blocks them. Still count the *blocked attempts* as a signal. The v0 fails `ship.yaml`'s 0.7 bar. That is expected: it is the baseline, not a verdict.

**(3) Lines per layer.** Tools and executor are the biggest (~35 lines), then the prompt (~25), the loop (~20), state (~10), guards (~10) and the trace (~5).

**(4) Add-triggers.** Most likely none fire. Peak input stays well under any compaction trigger, and no procedure has outgrown a paragraph. The v0 failures come from tools, prompt and fixtures, so the next lesson fixes them inside the layers you already have.

Usual slips: scoring crashed trials as agent failures, and changing the prompt before the baseline numbers are recorded.

### Sources

- [Anthropic — Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)
- [Thorsten Ball — How to Build an Agent](https://ampcode.com/how-to-build-an-agent)
- [SWE-agent — mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent)

---

[↑ Contents](#contents)

## 12.5 Run, read transcripts, iterate

*Day 83 · 2026-12-09*

> **In short**
> - Iteration is layer 6 acting on layers 1–5: the scorecard tells you *that* something is wrong, and only the transcripts tell you *what*.
> - Triage every non-pass first. Most early gains come from fixing harness bugs and unfair tasks, not from making the agent smarter.
> - Make one ledgered change at a time, verify it with fork replays and a paired dev run, keep held-out sealed, and fix the stopping rule in advance.

### The idea

[12.4](#124-build-a-minimal-prototype-loop) produced a scored v0 baseline. Now you run the improvement loop from [7.5](week-07-evaluation-2-and-iteration.md#75-the-improvement-loop) on it for real: read → code → change one thing → re-measure. Week 7 taught each step separately. Here they run as one routine with a stopping rule.

Iteration is layer 6 (feedback and evals) acting on layers 1–5. The scorecard tells you *that* something is wrong. Only the transcripts tell you *what*. Anthropic's tool-writing guide says to "review the raw transcripts (including tool calls and tool responses)", because "what agents omit in their feedback and responses can often be more important than what they include."

Hamel Husain and Shreya Shankar's process:

- annotate at least ~30 traces yourself;
- note the *first* failure in each;
- group the notes into a taxonomy and count per category;
- stop when "new reviews stop revealing failure modes."

**One iteration on the investigator has five steps.**

1. **Triage every non-pass into three bins.**
   - *Harness bug* (a crash, a wrong field, a fixture missing data): fix it, then re-baseline. No A/B is needed, because the old number was never valid.
   - *Unfair* (grader tolerance, the oracle's label): fix the task, log it, and re-validate.
   - *Agent behaviour*: only this bin goes on to steps 2–5.
2. **Read the failures, plus 3–5 passes.** Make a turn table for each trace and write a one-line open code (a free-text note) for the first decisive error ([7.1](week-07-evaluation-2-and-iteration.md#71-reading-a-transcript)). Also read passes, because a pass can be lucky.
3. **Axial-code and rank** (group the open codes into categories, then rank by count × severity, [7.2](week-07-evaluation-2-and-iteration.md#72-error-taxonomies-and-common-failure-modes)). An LLM may propose the clusters, but you check every assignment.
4. **One change, with its ledger entry written before anything runs.** The entry holds the hypothesis, the layer, the predicted effect on named tasks, the guard limits and the ship rule. Prefer tool or executor changes to prompt lines ([7.5](week-07-evaluation-2-and-iteration.md#75-the-improvement-loop)).
5. **Verify.** First 5 fork replays on the source traces, then a paired dev run at 5 trials per task, not 3, so that pass^3 is no longer all-or-nothing. Held-out stays sealed until you freeze a candidate.

![Triage before iterating: every non-pass goes into one of three bins. A harness bug is fixed and the baseline re-measured with no A/B; an unfair task is fixed, logged and re-validated; only agent behaviour goes on to reading failures and some passes, coding and ranking by count times severity, one change with its ledger entry written first, and verification by fork replays and then a paired dev run.](../diagrams/failure-triage-bins.svg)

*Figure: only the agent-behaviour bin earns an A/B; the other two fix the measuring instrument.*

### An example

**A lucky pass.** A curtailment task "passes" with 40%. But the 40 came from a *past incident* through `archive_read_doc`, and `curtailment_get_events` was never called. Provenance passes, because a tool did return 40. The outcome is right and the path is wrong, so log it as a latent failure.

*Note (2026-12-12, PR #59 review):* under the provenance rule as corrected in [12.2](#122-design-the-harness), this case cannot pass. Provenance never counts the archive tools, so a 40 found only through `archive_read_doc` fails the check. If it passes, the guard or the grader has a bug: treat it as a harness bug, not a lucky pass. A true lucky pass gets past trusted-data provenance: for example, the 40 comes from a data tool, but not from the cause's own coverage-matrix tool. The same applies to CURT-3 below.

**The iteration log** keeps one record per loop:

```text
it=2 hash=v0.2 target="capacity cause never tested"
change: procedure step + site_get_config description sibling clause (layer 1/2)
predict: CAP-1, CAP-2 ≥4/5; MD-syn unchanged; cost ≤1.1×
dev: Δ+0.09 [−0.02,+0.20], regressions 0 → hold/ship? ship (CI>0 on stratum)
next: top category re-coded = vendor-timeout stuck
```

*Note (2026-12-12, PR #59 review):* by the rule fixed in advance, this record should say **hold**. The capability gate in [6.5](week-06-evaluation-1.md#65-regression-testing-a-harness-change-ab-on-prompts-and-tools) needs the CI of the overall paired difference above zero, and [−0.02, +0.20] includes zero. Switching to a stratum's CI after the run is not that rule. A targeted-stratum gate would have to be written into `ship.yaml` before the run, still with the overall regression gate and guard metrics.

**The stopping rule.** Fix it in advance. Stop when `ship.yaml` is met on dev *and* on held-out (looked at once). If it is not met, stop when the top category's count × severity is below what the MDE can detect, or when two iterations in a row fail to move dev. Then decide whether a not-in-v0 item has earned its trigger.

### Common mistakes

Most of the gain in early iterations comes from fixing harness bugs and unfair tasks, not from making the agent smarter. Skip the triage and you A/B a prompt against a broken fixture. Other common mistakes:

- Bundling three fixes into one hash, so you can't tell which one made the difference.
- Reading only failures, so lucky passes go unnoticed.
- Peeking at held-out after every iteration, which turns it into a second dev set.
- Letting the LLM's clusters stand unchecked.

### Try it

*10–15 min.*

Here are the v0 dev × 3 results, as one-line trace summaries:

- **CAP-1** (`capacity_change`), 0/3. Never calls `site_get_config`. Files `model_drift`: backtest skill −18%. The config change was 3 weeks ago.
- **CAP-2**, 1/3. Same pattern.
- **QUIET-2** (should-not-file), 1/3. Files `meter_fault` on a meter/inverter ratio of 1.2× (the threshold in the tool description is 1.5×).
- **WX-3-timeout**, 0/3. The weather vendor times out. Three identical re-calls, then status `stuck`.
- **MD-syn-1**, 0/3. Files `none_found`. `model_get_backtest` returns `no_data`, because the fixture site's commissioning date makes it younger than 90 days.
- **PIPE-2**, 2/3. The failing trial ends on `budget`: the guard rejected `ticket_draft` twice, because the agent cited 36 h, computed from two timestamps, a number no tool returned.
- **CURT-3**, 3/3 passes. In one trial the 40 comes from `archive_read_doc`, and `curtailment_get_events` is never called.

(a) Put each case in a bin: harness bug, unfair, or agent behaviour. (b) Axial-code the agent-behaviour cases into at most 3 categories, each with a layer, and rank them. (c) Write the ledger entry for the first change, with predictions on named tasks. (d) What do you do about CURT-3? (e) Which fixes ship *without* an A/B, and why?

Bonus: compare this with retraining a forecast model, where a bad backfill and a model change must never land in the same backtest.

### Worked answer

**(a) Bins.**

- **Unfair (fixture):** MD-syn-1. The fixture's commissioning date makes the site younger than 90 days, so no tool can return the deciding number. Fix the fixture and re-run `validate()`.
- **Harness bug:** PIPE-2's budget trial. The guard rejected a duration that the harness could have recomputed from two tool-returned timestamps. Let provenance accept a derived value when the ticket cites its inputs and formula ([10.2](week-10-advanced-capabilities.md#102-code-execution-as-a-universal-tool)).
  - *Note (2026-12-12, PR #59 review):* citing inputs and a formula is not enough. As the note in 10.2 shows, a formula like `2.7 + 0 * mae_3d` reproduces any number. The harness must own the computation: the ticket names an approved operation (here, the difference of two timestamps), and the guard reads the cited typed fields from data-tool results and recomputes it. Any other formula or an embedded constant fails.
- **Agent behaviour:** CAP-1, CAP-2, QUIET-2 and WX-3-timeout. The timeout is a legitimate world fault; what failed is how the run handled it.
- CURT-3 is a *lucky pass*.

**(b) Categories,** with severity 3 for a wrong ticket and 2 for no ticket:

| Category | Cases | Score | Layer |
|---|---|---|---|
| A. Hypothesis never tested before filing | CAP-1 and CAP-2: 5 wrong tickets | 15 | 1–2 (prompts; tools and the executor) |
| B. Under-threshold claim | QUIET-2 | 6 | 5 (guardrails and permissions) |
| C. Tool failure handled by repetition | WX-3 | 6 | 2 (tools and the executor) |

**(c) Ledger, iteration 2.**

- *Hypothesis:* the agent files `model_drift` because `capacity_change` is never tested. The procedure puts the backtest first, and `model_get_backtest` has no sibling clause.
- *Change:* order `site_get_config` before `model_get_backtest`, and add the clause "rule out capacity_change with site_get_config first".
- *Prediction:* CAP-1 and CAP-2 pass at least 4/5 at 5 trials, every other task unchanged, cost per success at most 1.1×.
- *Verification:* fork ×5 first, then the paired dev comparison. Held-out stays sealed.

**(d) CURT-3.** Add a grader gate: the deciding value's `tool_use_id` must come from that cause's coverage-matrix tool. Re-grade (the task becomes 2/3), re-baseline, then read a few more passes looking for the same pattern.

*Note (2026-12-12, PR #59 review):* under the corrected provenance rule ([12.2](#122-design-the-harness)), the archive trial should already fail, because archive tools never count. So first fix the guard and the grader's own provenance check, which both let it through: that is a harness bug. The matrix-tool gate above still earns its place, for a 40 that comes from the wrong *data* tool.

**(e) Fixes that ship without an A/B:** the fixture fix, the guard fix and the grader gate. They correct the measuring instrument, so the old number was never valid: re-baseline instead of comparing. Fixes B and C change behaviour, so each gets its own hash and its own paired run.

**Bonus.** It is the same rule as a bad backfill. Fix the data, re-score the champion on the corrected data as the new baseline, and only then compare the challenger.

Common slips: running an A/B on a fixture fix, and reading CURT-3's 3/3 as proof that the curtailment stratum is solved.

### Sources

- [Anthropic — Writing effective tools for agents — with agents (Sep 2025)](https://www.anthropic.com/engineering/writing-tools-for-agents)
- [Husain & Shankar — Why is error analysis so important in AI evals, and how is it performed? (2025, updated 2026)](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)
- [Anthropic — Demystifying evals for AI agents (Jan 2026)](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

---

[↑ Contents](#contents)

## 12.6 Write-up and knowledge base

*Day 84 · 2026-12-10*

> **In short**
> - A project write-up is not a diary: it is the evidence-backed record of what you learned, for the decider, the next maintainer and a future reader.
> - Use a harness card, the model card applied to model + harness: seven sections, with results disaggregated by stratum and every claim pointing to a scorecard or a trace.
> - Keep the knowledge base a map, not a manual: a short entry point in front of structured documents.

### The idea

The iteration loop in [12.5](#125-run-read-transcripts-iterate) runs until a stop rule fires. This lesson closes the project. A write-up records what the loop found and why each component exists. The review at the end of this chapter then tests the whole course.

A project write-up is not a diary of what you did. It is the evidence-backed record of what you learned, written for three readers:

- the *decider*, who chooses ship, hold or retire;
- the *next maintainer*, who must reproduce the agent and change it safely;
- a *future reader* (human or agent), who needs to find out why something is the way it is.

The best template is older than agents: the *model card* (Mitchell et al., 2019). It is a short document stating a model's intended use, how it was evaluated, and its results *disaggregated* across groups, so that it is not used where it was never shown to work. Apply it to model + harness and you get a *harness card*, with seven sections:

1. **Problem and baseline.** The brief, plus the human baseline: on-call minutes per site and the first-guess hit rate.
2. **Design by layer, each component tied to its evidence:** a coverage-matrix row, a failure category or a ledger entry. Include the not-in-v0 list with its triggers.
3. **Results against `ship.yaml` and the baseline, disaggregated.** One row per stratum with n, pass^3 and an interval. Report should-not-file separately, plus cost per success and p90 turns.
4. **What changed and why.** Ledger rows with predicted vs observed results, including blocked changes.
5. **Intended use, out-of-scope use, known failure modes.**
6. **A reproducibility line:** harness hash, model snapshot, suite and fixture versions, trials per task, date.
7. **Next:** the triggers and `monitor()` signals that would reopen the work.

![The harness card: scorecards, traces and the ledger feed a seven-section harness card, written for three readers — the decider, who chooses ship, hold or retire; the next maintainer, who must reproduce and change the agent safely; and a future reader, who needs to know why it is the way it is.](../diagrams/harness-card.svg)

*Figure: one document, built from evidence, serving three readers.*

### An example

**An excerpt from the investigator's harness card.**

- *Intended use:* nightly localisation and root-cause diagnosis for flagged sites with at least 90 days of history. Drafts only; a human files.
- *Results (held-out, 5 trials):* curtailment n=3, pass^3 0.8; pipeline_stale n=2, 0.7; capacity_change n=1, "insufficient n"; should-not-file n=3, 0.8; provenance violations 0.
- *Out of scope:* `model_drift` (one real incident), new sites, mitigation.
- *Known failure:* a genuine but cherry-picked deciding number passes provenance. Only delayed confirmation catches it.
- *Repro:* harness c41a, pinned snapshot, suite v3, fixture hash, 5 trials per task.

Note what a macro average would have hidden: one stratum at "insufficient n", and another at zero at v0. Disaggregation is the write-up's version of the provenance guard: every claim points to a scorecard or a trace.

**The knowledge base in final form.** OpenAI's *Harness engineering* post (Feb 2026) reports that one big `AGENTS.md` failed. It crowded out task context, went stale and could not be verified. Their fix was a file of about 100 lines that acts as a table of contents, "a map, not a 1,000-page instruction manual", in front of structured docs. Linters keep those docs fresh, and a recurring doc-gardening agent opens fix-up PRs.

The course's own `Knowledge Base.md` (the semantic-memory file from [3.4](week-03-state-and-memory.md#34-persistent-memory-files-and-memory-as-documents)) had reached about 650 KB, so it got the same treatment:

- A new "Start here" section at the top: a one-line course map per part, twelve principles distilled from the course (each pointing to where it is argued), and a harness checklist by layer for the investigator as shipped.
- Top-level numbering now matches the curriculum weeks, and Evaluation II (Week 7) is its own section.
- The capstone terms in its glossary have their own group, with six new terms.
- A 12.6 entry and two new reading-list sources.

From here on, new material goes to a "Recent developments" section and is linked from the section it changes. The map stays short.

### Where it lives in the harness

The write-up is the final output of layer 6 (feedback and evals) and the updated layer 0 (the brief). It is also long-term memory in the sense of [3.4](week-03-state-and-memory.md#34-persistent-memory-files-and-memory-as-documents): the document the next run of the project starts from.

### Common mistakes

Without a write-up, the only record of why a component exists is whoever added it. Then nobody can safely retire it ([7.6](week-07-evaluation-2-and-iteration.md#76-case-study-how-labs-iterate-on-coding-agent-harnesses)) or extend it. The usual mistakes:

- reporting one macro number;
- leaving out failed iterations, which are exactly what stops the next person repeating them;
- having no reproducibility line;
- letting a knowledge base grow by appending until its entry point is a manual nobody reads.

### Try it

*15 min.*

Write the investigator's one-page harness card from your [12.5](#125-run-read-transcripts-iterate) results (illustrative numbers are fine):

1. Intended use (3 lines) and out-of-scope use (3 lines, each with its reason).
2. A results table by stratum, with columns: stratum, n tasks, trials, pass^3, 95% interval or "insufficient n", cost per success. Add should-not-file and provenance violations as separate rows, and compare against `ship.yaml` and the on-call baseline.
3. Three ledger rows (change, predicted vs observed, verdict), including one blocked or held change.
4. Two known failure modes, each with the production detector that catches it, or "none at run time".
5. A reproducibility line.

Then write an index of at most 20 lines for your own notes, one that gets a new teammate to the right section in under a minute. Name one doc-gardening check you would automate.

### Worked answer

**Intended use:** nightly localisation and root-cause diagnosis for sites flagged by threshold code, each with at least 90 days of history. The output is one of six causes or `none_found`. The agent only drafts; a human files.

**Out of scope,** each with its reason:

- *Sites younger than 90 days:* `model_get_backtest` returns `no_data`, so `model_drift` can't be tested.
- *Mitigation* (re-running ETL, editing config, re-nominating): these actions are irreversible or external, and there's no oracle for "the right fix".
- *Multi-site outages:* v0 is a single-site loop with no fleet view, so it files duplicate tickets.

**Results** (illustrative; held-out tasks, 5 trials each):

| Stratum | n | pass^3 |
|---|---|---|
| curtailment | 3 | 0.80 (interval about ±0.3, bootstrapped over tasks) |
| pipeline_stale | 2 | 0.70 |
| weather | 2 | 0.60 |
| meter | 2 | 0.50 |
| capacity | 1 | — |
| model_drift | 1 real | — |
| should-not-file (own row) | 3 | 0.80 |

- Any stratum with n<3 is labelled "insufficient n", not averaged in.
- Provenance violations that reached the sink: 0. Blocked attempts are counted separately.
- Cost per success: $0.41, against the $0.60 cap.
- Beside these, the on-call baseline: about 25 minutes per site and a 55% first-guess hit rate.

*Note (2026-12-12, PR #59 review):* four problems with this table.

- **Weather 0.60 is not possible.** With 5 trials, each task's pass^3 is 0, 0.1, 0.4 or 1, so two tasks can average 0.55 or 0.70 but not 0.60. Read it as 0.55 (one task 5/5, one 3/5). The other rows check out, for example pipeline 0.70 = (1 + 0.4)/2.
- **Labels.** Pipeline, weather and meter also have n=2, so by the rule below they need the "insufficient n" label too.
- **The denominator.** Dropping every n<3 stratum leaves only curtailment in the should-file average, after the results are in. That changes the ship metric that [12.3](#123-design-the-evals) fixed across cause strata. Keep all strata in it, and report thin ones as a limit on what shipping claims. Narrowing the supported causes needs a new evaluation.
- **Verdict.** Hold. The four scored strata average (0.80 + 0.70 + 0.55 + 0.50)/4 ≈ 0.64, under the 0.7 bar, and capacity and `model_drift` have no score. The card also needs a p90-turns row against the cap of 12; this answer gives none.

The table also lists 14 held-out tasks, more than the 10 held-out in the 32-task suite of [12.3](#123-design-the-evals). Treat it as an illustration with its own split, not as the held-out part of that suite.

**Ledger:**

- *it2:* put `site_get_config` before the backtest and add a sibling clause. Predicted CAP-1/2 at least 4/5; observed 5/5 and 4/5, everything else flat. Shipped.
- *it3:* moved the meter threshold check into code. Predicted QUIET-2 at least 4/5; observed 5/5. Shipped.
- *it4:* added a prompt line, "retry once after a vendor timeout". Got 3/5, and stuck runs just became budget runs. Blocked, then replaced by an executor retry plus UNKNOWN text (it5).

*Note (2026-12-12, PR #59 review):* it2 is the same change as the iteration record in [12.5](#125-run-read-transcripts-iterate), where the overall dev CI [−0.02, +0.20] includes zero. By the gate fixed in advance it is **held**, not shipped. The CAP-1/2 results alone do not meet that gate.

**Known failure modes:**

- *A cherry-picked but genuine number* (a true number, a false cause). Nothing catches it at run time. In production you see it through the gap between approvals and later work-order confirmations.
- *A vendor outage hiding a weather cause.* Caught by the partial-flag rate in `monitor()`, and by a guard that requires a "weather unverified" line.

**Reproducibility line:** harness c41a, pinned model snapshot, suite v3 (32 tasks, fixture and `SimVendor` hashes), 5 trials, date.

**Index:** the "Start here" shape, under 20 lines: one line per part, then the principles, then a checklist with section pointers.

**Doc-gardening check to automate:** every "(x.y)" cross-reference resolves to a real heading, and every reading-list link still loads.

Common slips: a single macro number, and leaving the blocked change out of the ledger.

### Sources

- [Mitchell et al. — Model Cards for Model Reporting (FAT* 2019)](https://arxiv.org/abs/1810.03993)
- [OpenAI — Harness engineering: leveraging Codex in an agent-first world (Feb 2026)](https://openai.com/index/harness-engineering/)

---

[↑ Contents](#contents)

## Week 12 review

*Day 85 · 2026-12-11*

This is the last review of the course, and it reaches across all twelve weeks. It has no new mechanism: a recap of Week 12, a five-question quiz that runs across the whole course, and a transfer exercise that runs the capstone method again on a problem with a different shape.

### Recap

**[12.1](#121-capstone-brief) Brief.** Layer 0 is ten fields written before any design: job, trigger, detection in code, what the agent owns, out of scope, done, oracle, targets, baseline and constraints. Using AIOpsLab's four incident tasks, detection stays in code, the agent owns localisation and root-cause diagnosis, and mitigation is excluded. The field that can kill the project is the oracle. Without about 20 confirmed incidents you can't evaluate the agent, so you build the workflow first.

**[12.2](#122-design-the-harness) Design.** Derive v0 from the brief:

- an evidence-coverage matrix maps each root cause to the tool that returns its deciding number;
- the constraints give the `EFFECTS` table;
- the trigger and the side effects give the state;
- a not-in-v0 list records each deferred component and what would trigger adding it.

A cause with no tool can only be reached by guessing, so either add the tool or drop the cause.

**[12.3](#123-design-the-evals) Evals before the loop.**

- Tasks come from crossing the oracle with the matrix: at least 2 per cause, plus should-not-file and world-fault variants, split into dev and held-out by stratum.
- Code gates run first, and provenance is recomputed independently of the guard.
- `ship.yaml` is fixed in advance.
- The suite itself is validated with the reference, null and shotgun agents.

Know your blind spot: with about 22 dev tasks, the minimum detectable effect is around 20 points unpaired. (*Note, 2026-12-12, PR #59 review:* that is against a fixed baseline; between two noisy runs it is about 30 points, and the paired MDE comes from an A/A run. See [12.3](#123-design-the-evals).)

**[12.4](#124-build-a-minimal-prototype-loop) Walking skeleton.** `run_site(task, env, harness)` with an injected `FixtureEnv`, an outcome sink behind the guard, a status for every exit, and a checkpoint plus a harness-hashed trace from run 1. Nothing from the not-in-v0 list goes in. The first scored run is the baseline, not a verdict.

**[12.5](#125-run-read-transcripts-iterate) Iterate.**

- Triage every non-pass as a harness bug, an unfair task or agent behaviour.
- Read some passes too, to catch lucky passes.
- Axial-code the failures and rank the categories.
- Make one ledgered change, checked by fork replay and then a paired dev run at 5 trials.
- Keep held-out sealed, and fix the stop rule in advance.

Fixes to the measuring instrument call for a re-baseline. Changes to behaviour get an A/B.

**[12.6](#126-write-up-and-knowledge-base) Write-up.** A harness card:

- intended and out-of-scope use;
- design by layer, with the evidence for each component;
- results disaggregated by stratum, with n and intervals;
- the ledger, including failed changes;
- failure modes and the detectors that catch them;
- a reproducibility line.

The knowledge base becomes a map, not a manual.

### Self-quiz

This quiz runs across the whole course.

1. *(Weeks 1–3)* By turn 6, an investigator's input has grown to 80k tokens, and it later contradicts a finding from turn 2. Name three levers from different weeks that address this, the one you'd apply first, and the one-line test that tells "the harness dropped it" from "the model missed it".
2. *(Weeks 4, 5, 10)* A ticket cites a deciding value of 2.7 that the model computed in a code-execution block from two tool results. What must the harness record, and who recomputes the value? Why isn't strict schema validation enough, and why isn't an LLM judge approving the ticket enough?
3. *(Weeks 6–7)* A candidate harness scores +8 points macro pass^3 on dev (paired SE 0.03, 22 tasks). One regression-set task falls from 10/10 to 8/10, the cost ratio is 1.05, and held-out hasn't been run. Give the verdict, your next two actions, and what goes in the ledger.
4. *(Weeks 8–9)* A teammate proposes rebuilding the investigator as five specialist agents on a framework, each exposed over A2A "for interoperability". Name the three questions that decide it, and the default you'd defend.
5. *(Weeks 10–11)* The proposal: the scheduled agent may (a) auto-file low-severity internal tickets and (b) promote skills it wrote itself. For each, give the reversibility × blast radius, the wall that must sit outside the agent's write path, and the metric that would automatically revert it.

### Self-quiz answers

**1. Three levers against a growing input.**

- Shape results at the source, so tools return less ([2.1](week-02-core-mechanics.md#21-context-window-as-working-memory), [4.4](week-04-prompt-and-tool-design.md#44-agent-computer-interface-aci)).
- Keep notes that carry the deciding number, and clear old tool results ([3.1](week-03-state-and-memory.md#31-short-term-vs-long-term-memory-scratchpads-conversation-state), [3.2](week-03-state-and-memory.md#32-context-management-summarisation-compaction-truncation)).
- Send large dumps to a sub-agent ([3.6](week-03-state-and-memory.md#36-sub-agents-and-context-isolation)).

Apply shaping first. To find out who lost the turn-2 fact, search the turn-6 request for it. If the fact isn't there, the harness dropped it. If it is there, the model missed it (context rot: attention gets worse as the context grows).

**2. The computed 2.7.** Record the input `tool_use_id`s and the formula or code. The guard recomputes the value from the recorded results. (The note in [10.2](week-10-advanced-capabilities.md#102-code-execution-as-a-universal-tool) explains why the operation must also be one the harness has approved.) A schema checks shape, not truth. A judge approves a coherent story.

**3. Verdict: block.** The confidence interval is about [+0.02, +0.14], but the regression task at 8/10 trips the per-task gate.

- *Next two actions:* read both failing transcripts and sort each into harness bug, unfair task or agent behaviour; then fix it and re-run. Keep held-out sealed until a candidate is frozen.
- *The ledger records:* the hash, predicted vs observed, "blocked: task R 8/10", and the next hypothesis.

**4. Three questions decide it.**

- Is there breadth, context pressure or a separate owner ([8.1](week-08-multi-agent-systems.md#81-orchestratorworker-pattern))?
- Does the framework give your edge an attachment point ([9.4](week-09-frameworks-and-protocols.md#94-build-vs-framework))?
- Does any agent belong to another team? Only then use A2A ([9.3](week-09-frameworks-and-protocols.md#93-agent-to-agent-protocols-and-interoperability)).

The default to defend is one loop with skills and tools, a framework-free core, and MCP only for shared read-only tools.

**5. The two proposals.**

| | (a) Auto-file low-severity tickets | (b) Promote its own skills |
|---|---|---|
| Reversibility × blast radius | Compensable; shared internal | Reversible, but the blast radius is every later run |
| Wall outside the agent's write path | Severity computed in code, a separate filer, and the provenance guard | `promote.py` and `evals/`; the agent only proposes |
| Automatic revert | The confirmed rate of auto-filed tickets drops more than 10 points below human-approved ones, or any orphan or tamper flag | A per-hash regression in the nightly suite |

### Integrative exercise

**The transfer test.** Run the capstone method again on a problem with a different shape: a chat assistant for traders that answers "why did yesterday's day-ahead forecast for the portfolio miss?" It is interactive, a person is waiting live, and it uses the same data. Write a one-page design card before building:

1. The autonomy decision and the ten-field brief. Does the common case need an agent at all?
2. The coverage matrix, and what you reuse unchanged from the investigator: the read-only tools through the `ops` MCP server, the provenance guard, and traces with the harness hash.
3. What changes because a person is waiting live: the latency budget, streaming, a clarify tool instead of escalate, and conversation state.
4. The `EFFECTS` table. If every tool is read-only, which guards still earn their place?
5. Evals: a SimTrader with hidden facts and two personas, should-not-answer tasks (questions outside the data), graders, and a ship rule.
6. The rollout plan, and the monitor signals that replace the morning reviewer.

Then write one paragraph: which three "Start here" principles carried over unchanged, and which one needed rethinking?

*Note (2026-12-12, PR #59 review):* the twelve "Start here" principles live in the course's `Knowledge Base.md` ([12.6](#126-write-up-and-knowledge-base)), which is not part of these notes. Pick your principles from the week reviews instead, such as the [Recap](#recap) above.

### Integrative answer

**Does the common case need an agent?** Mostly not. Most of "why did yesterday miss?" is a workflow. Code splits the portfolio error by site and hour into weather-forecast (NWP) error, curtailment, outages and model error, and precomputes the split each night. The agent handles only the follow-up questions that branch.

**What you reuse:** the read-only tools through the `ops` MCP server, the provenance guard, and traces with the harness hash.

**What changes because a person is waiting:**

- a latency budget: stream the status, and answer in about 30 s;
- a clarify tool instead of escalate;
- session state;
- entitlement checks per user on books (which trading positions each user may see).

**`EFFECTS`.** Everything is read-only, so the approval gate goes. Provenance and quarantine stay.

**Evals.**

- A SimTrader with hidden facts (MWh vs imbalance cost), in terse and vague personas.
- Should-not-answer tasks: price forecasts, and questions about other desks.
- Code gates on the numbers.
- Ship on pass^3, zero provenance violations and p90 latency.

**In production,** the rates of corrections, rephrased questions and abandoned chats replace the morning reviewer.

**Principles.** Three ideas transferred unchanged:

- least autonomy;
- walls in code, with provenance;
- isolated pass^k evals with a ledger.

One needed rethinking: "drafts by default". With no side effects, the human check moves into the answer itself, as citations and stated uncertainty.

*Note (2026-12-19, PR #62 review):* this answer is partial. It does not give the ten-field brief (item 1), the coverage matrix (item 2) or the rollout stages (item 6), and its ship rule names pass^3 and p90 latency without thresholds. Write those parts yourself from [12.1](#121-capstone-brief) to [12.3](#123-design-the-evals).

### What comes next

With this review, the course's knowledge base got a final consolidation:

- glossary gaps filled (harness hash, ship rule, transfer test);
- a 12.7 entry that maps the quiz's chains across weeks;
- a §13 line added to its course map;
- the capstone reading list refreshed.

From the brief of 14 Dec, the course switches to a continuing mode. Each weekday covers one notable recent development in agentic or harness engineering, explains it in terms of the knowledge base, and files it under §13 "Recent developments". Every 7th day is a review. Those lessons start in [Week 13](week-13-recent-developments.md).

### Sources

- [Anthropic — Building effective agents (Dec 2024)](https://www.anthropic.com/engineering/building-effective-agents)
- [Anthropic — Demystifying evals for AI agents (Jan 2026)](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- [Addy Osmani — Agent Harness Engineering (Apr 2026)](https://addyosmani.com/blog/agent-harness-engineering/): a good one-article recap of the course. "A decent model with a great harness beats a great model with a bad harness."
