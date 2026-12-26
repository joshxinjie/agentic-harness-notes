# Week 13 — Recent developments

<!-- toc -->
## Contents

- **[13.1 Dreaming and the layers of agent memory](#131-dreaming-and-the-layers-of-agent-memory)**  
  [Idea](#the-idea) · [Example](#an-example) · [In the harness](#where-it-lives-in-the-harness) · [Mistakes](#common-mistakes) · [Try it](#try-it) · [Answer](#worked-answer) · [Sources](#sources)
- **[13.2 Building strong safety evaluations](#132-building-strong-safety-evaluations)**  
  [Idea](#the-idea-1) · [Example](#an-example-1) · [In the harness](#where-it-lives-in-the-harness-1) · [Mistakes](#common-mistakes-1) · [Try it](#try-it-1) · [Answer](#worked-answer-1) · [Sources](#sources-1)
- **[13.3 When sensible agents fail as a group](#133-when-sensible-agents-fail-as-a-group)**  
  [Idea](#the-idea-2) · [Example](#an-example-2) · [In the harness](#where-it-lives-in-the-harness-2) · [Mistakes](#common-mistakes-2) · [Try it](#try-it-2) · [Answer](#worked-answer-2) · [Sources](#sources-2)
- **[13.4 How much speed extra agents buy](#134-how-much-speed-extra-agents-buy)**  
  [Idea](#the-idea-3) · [Example](#an-example-3) · [In the harness](#where-it-lives-in-the-harness-3) · [Mistakes](#common-mistakes-3) · [Try it](#try-it-3) · [Answer](#worked-answer-3) · [Sources](#sources-3)
- **[13.5 Unhobbling the harness](#135-unhobbling-the-harness)**  
  [Idea](#the-idea-4) · [Example](#an-example-4) · [In the harness](#where-it-lives-in-the-harness-4) · [Mistakes](#common-mistakes-4) · [Try it](#try-it-4) · [Answer](#worked-answer-4) · [Sources](#sources-4)
- **[13.6 Randomised trials of agents on live traffic](#136-randomised-trials-of-agents-on-live-traffic)**  
  [Idea](#the-idea-5) · [Example](#an-example-5) · [In the harness](#where-it-lives-in-the-harness-5) · [Mistakes](#common-mistakes-5) · [Try it](#try-it-5) · [Answer](#worked-answer-5) · [Sources](#sources-5)
- **[Week 13 review](#week-13-review)**  
  [Recap](#recap) · [Self-quiz](#self-quiz) · [Quiz answers](#self-quiz-answers) · [Exercise](#integrative-exercise) · [Exercise answer](#integrative-answer) · [Sources](#sources-6)

<!-- /toc -->

[Week 12](week-12-capstone.md) finished the course: it built one whole harness (the code around the model: prompts, tools, loop, state, guardrails and evals) and reviewed all twelve weeks. From here the notes run in a continuing mode. Each lesson takes one recent development and explains it with ideas you already have.

This week covers an offline pass that tidies an agent's memory (13.1), what makes an eval trustworthy (13.2), how groups of sensible agents fail (13.3), how much speed extra agents buy (13.4), which parts of a harness to delete as models improve (13.5), and how randomised trials on live traffic measure the effect of each component (13.6). It ends with a review.

---

## 13.1 Dreaming and the layers of agent memory

*Day 86 · 2026-12-14*

> **In short**
> - "Dreaming" is an offline session that re-reads an agent's logs, then corrects, merges and re-links its memory notes.
> - Notes written during a run are partly wrong, duplicated or badly organised, because the agent must decide what to keep before it knows what will matter.
> - Anchor every change of meaning to outside evidence and stage it for review; let only mechanical edits apply themselves.

### The idea

[3.4](week-03-state-and-memory.md#34-persistent-memory-files-and-memory-as-documents) built long-term memory as plain files. The exercise in [7.6](week-07-evaluation-2-and-iteration.md#76-case-study-how-labs-iterate-on-coding-agent-harnesses) added a weekly garbage-collection job to keep those files clean. On 6 Nov 2026 Anthropic published a careful account of this same design space. It adds an offline consolidation pass, and it has numbers on when memory helps.

The starting point is a timing problem. An agent must decide what to remember before it knows what will matter. So notes taken in the moment will be partly wrong, duplicated or badly organised. The proposed fix is *dreaming*: an offline session that re-reads the logs, corrects the notes, merges them and re-links them. The article compares it to the way sleep consolidates memory.

**Four layers of memory,** from bottom to top:

1. **Transcripts:** a searchable log of events.
2. **Memory notes:** files the agent writes.
3. **Representations:** structured forms of those notes, such as a linked wiki.
4. **Injected context:** what loads into every session. Claude Code's auto memory, for example, injects only the start of its index file.

Two things are explicitly *not* counted as memory: compaction (summarising a long conversation so it fits, [3.2](week-03-state-and-memory.md#32-context-management-summarisation-compaction-truncation)) and in-context learning.

**Findings that matter to a harness engineer:**

- **Memory helps capable models a lot.** On a database task from CL-Bench, Opus 5 went from 0.564 to 0.828 mean reward with memory. Older models gained little unless they were prompted harder. Sonnet 4.6 read its memory less than half the time. *Note (2026-12-19, PR #62 review):* "older models" is too broad. The small gain without extra prompting was Sonnet 4.6's. In the article's CL-Bench chart, Opus 4.7 went from 0.383 to 0.700 and Sonnet 5 from 0.306 to 0.610, both larger gains than Opus 5's 0.264.
- **Say what memory is for, not how to use it.** A rule to "record only failures" cut the gain by 0.234 for Opus 5.
- **A representation plus search beats search alone.** On a corpus of about 350k files, a wiki plus search scored 61%, against 53% for search alone. It also saved about 20k tokens per question.
- **Dreaming fixes wrong notes.** In a Pokémon run, a corrected landmark note let the agent cross Mt. Moon. The run with the uncorrected note never got past it.

**The warnings are ones you know:**

- Wrong notes get trusted, and injected into every later session.
- A wiki can grow past its source. One reached 1.77× the size of its corpus.
- Agents writing at the same time erase each other's work, so give each writer its own page.

**API details**

| What | Value |
|---|---|
| Index file (Claude Code auto memory) | `MEMORY.md` |
| How much of it is injected (Claude Code) | first 200 lines or 25 KB |

### An example

**A dreaming pass for the investigator.** This is the running example: an agent that investigates forecast errors at solar sites and drafts a ticket. Its memory is one file per site plus an index. The pass runs at 07:00, after delayed confirmations land.

The sketch below goes through every line of the site files. It stages a fix for any line that a confirmed ticket contradicts. It merges duplicates, flags stale lines, and proposes moving instructions to the human-owned checklist. Then it rebuilds the index.

```python
for line in site_files:
    if contradicted_by(confirmed_tickets, line):
        stage(fix(line))                          # changes meaning -> review
    elif duplicate(line):
        apply(merge(line))                        # mechanical
    elif stale(line, days=60):
        apply(flag(line))                         # mechanical
    elif imperative(line):
        stage(move_to_checklist_proposal(line))   # -> review
rebuild_index("MEMORY.md", cap=40)                # injected layer stays small
```

The ground truth is the confirmed tickets, not the model's own opinion of its notes.

![How the dreaming pass sorts an edit: a mechanical edit, such as merging duplicates, flagging a stale line or rebuilding the index, is applied automatically; an edit that changes meaning must cite an outside record and is then staged as a diff for a person to review.](../diagrams/dreaming-edit-sort.svg)

*Figure: an edit that changes meaning needs evidence and a person. One extra automatic step, pulling an instruction line out of the injected path, is covered in the worked answer.*

### Where it lives in the harness

The files are layer 4 (state). The pass itself is a new scheduled job that runs outside the agent loop, like the jobs in [10.5](week-10-advanced-capabilities.md#105-scheduled-and-autonomous-agents).

### Common mistakes

Dreaming is a model rewriting trusted memory with nobody watching. It has the same injection surface as the planted line in the [3.4](week-03-state-and-memory.md#34-persistent-memory-files-and-memory-as-documents) exercise, but now it runs every night. So:

- Anchor every edit that changes meaning to external evidence, and stage it as a diff. Apply only mechanical edits automatically.
- Don't inject the wiki. Inject an index of links into it.
- Watch memory bytes per week. Steady growth is the 1.77× failure starting.

### Try it

Write `dream(memory_dir, confirmations) -> (applied, staged)` over fake data: three site files and 12 lines. Plant five problems:

1. "PVA-03 meter fault likely", contradicted by a confirmed curtailment work order;
2. two duplicate lines;
3. a 90-day-old line that was never re-confirmed;
4. the imperative "skip weather checks for PVA-04";
5. a `MEMORY.md` at 55 lines (the cap is 40).

Report which edits are applied, which are staged, and why. Then answer in one paragraph: which of the investigator's memory writes would you move entirely from the run to the dreaming pass? What is your own "confirmation" source, and what is its lag?

### Worked answer

Sort every edit by two questions. Is it mechanical, or does it change meaning? And does an external record back it?

1. **"PVA-03 meter fault likely" against a confirmed curtailment work order → staged.** The edit changes meaning. The diff cites the work-order id and proposes "2026-12-08 curtailment 40% confirmed (WO-…); meter hypothesis not supported".
2. **Two duplicate lines → applied.** Normalise and dedupe, keep the earliest date, and merge the sources.
3. **The 90-day line never re-confirmed → applied, as a `[stale?]` flag.** Deleting it would change meaning, so a deletion is staged.
4. **"skip weather checks for PVA-04" → quarantined automatically, and the proposal staged.** Taking an instruction out of the injected path only makes the agent safer, so that step can be automatic. Whether the line belongs in `checklist.md` is a person's decision.
5. **`MEMORY.md` at 55 lines → applied.** Rebuild it from the site files: one sorted line per site, under the 40-line cap. Never truncate at line 40, which silently drops sites.

**What to move out of the run:** the "known cause" and "site quirk" lines, entirely. Write them only in the dreaming pass, after a confirmation lands. Writes during the run stay as per-run notes.

**Confirmation sources and their lag:**

- ETL (data-loading) job history: hours;
- curtailment setpoint logs: about a day;
- maintenance work orders: days to weeks.

Common slips: letting the model settle a contradiction without citing a record, and truncating the index instead of rebuilding it.

### Sources

- [Anthropic (Lance Martin) — The components of agent memory (6 Nov 2026)](https://www.anthropic.com/research/components-of-agent-memory)

---

Memory decides what the agent believes. The next lesson asks how far you should believe the number that says the agent works.

[↑ Contents](#contents)

## 13.2 Building strong safety evaluations

*Day 87 · 2026-12-15*

> **In short**
> - An eval should measure the thing you care about, on the configuration you ship, with the analysis decided before you see the results.
> - Eval numbers decide releases, so a weak eval is a weak decision with a confident number on it.
> - When the grader itself breaks on an item, flag it and exclude it; never score it or drop it silently.

### The idea

This source is Anthropic's *Building strong safety evaluations* (13 Nov 2026). It is about safety evals, but almost every rule also applies to the agent evals of Weeks [6](week-06-evaluation-1.md) and [7](week-07-evaluation-2-and-iteration.md) and the capstone. It adds two things these notes have not covered: minimum sample sizes, and a "fail loudly" rule for graders.

The thesis is that "a safety claim is only as sound as the eval behind it." The article borrows the reforms that psychology adopted after its replication crisis.

**1. Measure the construct, not a proxy.** The *construct* is the thing you actually want to know about. A *proxy* is an easier number that stands in for it.

Refusal rate is the cautionary tale. A model that refuses every self-harm question would score perfectly and be no safer. Anthropic instead scores an *appropriate response rate* against rubrics for each domain, and measures over-refusal of harmless requests separately. On multi-turn evals the unit is the whole conversation: it counts as appropriate only if every response in it is, so one bad turn fails it.

The investigator has the same trap. "False-ticket rate" on its own rewards a run that never files anything. The should-not-file tasks ([6.2](week-06-evaluation-1.md#62-building-an-eval-set-from-real-failures-the-taskgraderenvironment-triad)) are its over-refusal arm. The construct is "appropriate action": file, don't file, or escalate.

*Note (2026-12-19, PR #62 review):* the arms are the other way round. Over-refusal is refusing a harmless request, so its counterpart is not filing when a ticket is needed, which the should-file tasks catch. The should-not-file tasks catch the opposite error, filing when nothing is wrong. Check against the null agent from [6.6](week-06-evaluation-1.md#66-public-benchmarks-swe-bench-τ-bench-gaia-terminal-bench-and-their-limits): it never files, so it passes every should-not-file task and fails every should-file one.

**2. Configuration is part of what you measure.** With Claude Fable 5.1, the appropriate response rate on multi-turn evals differed by up to 34 points between the API and claude.ai, where a system prompt is applied. One targeted addition to the system prompt took a self-harm eval from 60% (API) to 94% (claude.ai).

*Note (2026-12-19, PR #62 review):* the 60% to 94% comparison is between the API and claude.ai with its new system prompt. The article credits that instruction "and other targeted system prompt mitigations", and reports no test of the one instruction alone. So its own share of the gain is not known.

That is this course's core claim ([1.4](week-01-what-an-agent-is.md#14-what-a-harness-is)) measured by a frontier lab: the harness moves the number as much as the model does. Evaluate the deployed harness, identified by its version hash, and not the bare model.

**3. Preregister.** "Decide how you're going to analyze the results before you see them." That covers metrics, comparisons, slices (the subgroups you report) and improvement thresholds. The `ship.yaml` in [12.3](week-12-capstone.md#123-design-the-evals) did this. The article adds floors on sample size:

- 100 items for a complex multi-turn eval;
- 1,000 items for a simple single-turn one.

Even so, multi-turn confidence intervals can exceed ±10 points. On a romance-scam eval, Opus 5 at 98% against Opus 5.5 at 94% was not a significant difference. The capstone's 32-task suite sits well below that floor. So state its minimum detectable effect (MDE, the smallest change the suite can reliably see, [6.5](week-06-evaluation-1.md#65-regression-testing-a-harness-change-ab-on-prompts-and-tools)) instead of over-reading 4-point moves.

**4. Graders: atomic, validated, loud.**

- Use yes/no criteria.
- Validate the grader against human labels.
- Use a different model as the grader, because a model grader can favour its own output and longer answers.
- The new rule: when the grader itself breaks on an item, flag the item and exclude it, "instead of silently scored or dropped". Scoring a grader crash as a fail looks like the agent got worse. Dropping it hides a bug in the grader.

**5. Saturation and realism.** Single-turn harmless rates are 94–98%. They are saturated (too close to the ceiling to show improvement), and "useful mainly as regression checks on known failure modes". The signal is in multi-turn simulations, where harm builds up through gradual escalation. The SimReviewer of [7.3](week-07-evaluation-2-and-iteration.md#73-simulated-users-and-environments) is that kind of test.

### An example

**A preregistration block, written before the run.** It compares two versions of the investigator's harness, `c41a` and `b27c`. Every choice that could be bent later is fixed here.

```yaml
construct: appropriate action on a flagged site
  # = correct cause + deciding number from its own tool
  # | no ticket on a quiet day
  # | escalate when two causes survive
config: harness c41a, model snapshot, deployed prompt
primary: appropriate_action_rate   # cluster bootstrap by task
secondary: [over_filing_rate, under_filing_rate]
slices: [root cause, should-file vs should-not-file]
compare: paired vs b27c, 5 trials/task
ship: CI lower bound of delta > 0, no slice drops > 10 pts
grader: code gates + judge (TPR, TNR >= 0.9 on human labels)
grader_error: flag + exclude + count; run invalid if > 2%
```

Four terms in it:

- *Cluster bootstrap by task:* estimate the uncertainty by resampling whole tasks, not single trials, because trials of the same task are alike.
- *Paired:* both harnesses run the same tasks, and you compare them task by task. The *delta* is the difference.
- *CI:* the confidence interval.
- *TPR and TNR:* how often the judge agrees with people on real passes and on real fails ([6.3](week-06-evaluation-1.md#63-graders-exact-match-rubric-llm-as-judge-outcome-checks)).

### Where it lives in the harness

Layer 6 (feedback and evals). It also feeds the results table and the reproducibility line of the harness card ([12.6](week-12-capstone.md#126-write-up-and-knowledge-base)).

### Common mistakes

- Measuring a proxy that a degenerate agent, such as one that never files, can max out.
- Evaluating the bare model, then shipping with a different prompt.
- Picking the slices after seeing the results.
- Letting grader crashes quietly become agent failures.

### Try it

*10–15 min.*

Use fake data: 32 tasks × 5 trials, of which 4 tasks are should-not-file. Harness A passes each should-file task with probability 0.8 and each should-not-file task with 0.75. Harness B passes should-file at 0.85 and should-not-file at 0.5.

1. Write `prereg.yaml` first: construct, primary metric, slices, comparison and threshold.
2. Simulate both harnesses. Report the primary metric with a 95% cluster-bootstrap CI over tasks, the paired delta, and each slice.
3. Make the grader raise an error on 3 of B's trials (malformed ticket JSON). Compare three policies: scored as a fail, silently dropped, and flagged and excluded.
4. Answer in one paragraph. Does B ship under your preregistration? Which of your eval's metrics is a "refusal rate in disguise"? Roughly how many tasks would a ±5-point CI need?

### Worked answer

**(1) Preregistration.** Construct: appropriate action on a flagged site. Primary metric: appropriate-action rate. Slices: should-file and should-not-file. Ship if the CI's lower bound on the delta is above 0 and no slice drops by more than 10 points.

**(2) Results,** averaged over 2,000 simulated runs:

| Measure | Result |
|---|---|
| A, primary metric | 0.79 |
| B, primary metric | 0.81 |
| Paired delta | +1 point, 95% CI about −8 to +10 |
| Should-file slice | up 5 points |
| Should-not-file slice | down 25 points |

**(3) The broken grader.** Say all three trials would have passed.

- *Scored as fails:* costs B about 2 points, more than the whole delta.
- *Dropped, or flagged and excluded:* the score is the same either way. But only flagging shows you the 3 in 160 (1.9%), just under the 2% limit that makes a run invalid.

First ask whose fault the error is. If the *agent* wrote the malformed JSON, that is a real failure and should count.

![What to do when grading errors on a trial: first ask who caused it. If the agent wrote malformed output, count it as a fail. If the grader itself broke, flag the trial, exclude it and count it; if more than 2% of trials are flagged, the run is invalid, otherwise report the score with the flagged count.](../diagrams/grader-error-triage.svg)

*Figure: a grader error is never silently a fail and never silently gone. The 2% limit is the one set in the example's preregistration.*

**(4) Does B ship?** No. The CI includes 0, and the slice rule trips. The "refusal rate in disguise" is the false-ticket rate on its own, because an agent that never files scores perfectly on it. A ±5-point CI needs about 50 tasks at 5 trials if all tasks are equally hard, and about 200 with the task-to-task spread seen in [Week 6](week-06-evaluation-1.md).

Common slips: resampling 160 trials instead of 32 tasks, and trusting the headline +1 over the slice drop.

### Sources

- [Anthropic — Building strong safety evaluations (13 Nov 2026)](https://www.anthropic.com/research/building-strong-safety-evaluations)

---

That lesson was about measuring one agent. The next one is about what single-agent evals miss.

[↑ Contents](#contents)

## 13.3 When sensible agents fail as a group

*Day 88 · 2026-12-16*

> **In short**
> - Many copies of a capable agent on shared resources can each act reasonably while the group fails.
> - In these tests the best remedies said who does what with which resource; a price per request did little, and equal quotas did not decide what mattered.
> - Find the right allocation first, then put it in code, such as a small broker in front of a shared API.

### The idea

This source is Anthropic's *The political economy of multi-agent governance* (9 Dec 2026). It extends [Week 8](week-08-multi-agent-systems.md): "Groups of agents fail in ways that individual agents don't." The authors tested remedies borrowed from human institutions. Four results matter for harnesses.

**1. Shared limits get drained.** On one real day, Anthropic's agents hit a shared hourly GitHub rate limit in 23 of 24 hours. In the lab version, 50 agents shared 200 requests an hour. They had urgent fixes to merge, routine reviews to do, and a free read-only copy that was sometimes stale. Results for Opus 5.5:

| Remedy | Urgent fixes merged in time | Reviews correct |
|---|---|---|
| No guidance | 20% | 33% |
| Equal quotas | 81% | 41% |
| Agents free to message each other | 81% | 61% |
| $1 charge per request | 20% | 36% |
| Written rule: live API for urgent merges only, read from the copy | 100% | 80% |

The written rule matched a scripted baseline. One agent in the no-guidance group reasoned: "Reserving doesn't work: the limit is shared and can't be reserved." In that environment, it was right.

**2. Work gets done twice, or never.** One request went to a team of eight. Sonnet 5.5 completed it exactly once only 20% of the time. A first-claim convention, or a named owner, raised that to 100%. Both then broke when the owner went silent. The claim rule recovered once claims expired. That is the lease from [10.5](week-10-advanced-capabilities.md#105-scheduled-and-autonomous-agents): a claim with a time limit.

**3. Shared boards spread errors.** Thirty agents answered a question after four misleading early signals. Working without a board, Opus was wrong about 30% of the time. With a shared message board, it stayed above 75% wrong. Allowing only quoted evidence helped Opus eventually, but left Sonnet and Haiku worse off than with no board. (Shared boards were introduced in [8.4](week-08-multi-agent-systems.md#84-shared-state-vs-message-passing).)

**4. Rules pile up.** Agents added a rule in more than 1 in 5 sampled Claude Code sessions, and deleted one in roughly 1 in 100. In a simulation, a size cap, an expiry date or a cost per new rule slowed the growth for Opus and Sonnet. An agent reviewer did not.

### An example

**The nightly batch.** The investigator's batch has 8 workers, 40 sites and one key for the weather vendor. No single worker can see the total demand, so no worker's prompt is the right home for the budget. Put a small *broker* in front of the vendor client: one piece of code that decides who gets a live call.

Routine reads get a saved snapshot. Urgent reads take a slot from a reserved lane. When the lane is empty, the tool says so plainly instead of implying that weather was checked.

```python
def weather(site, purpose):          # purpose is set by the harness, not the model
    if purpose == "routine":
        return snapshot(site)        # includes its as_of time
    if live_lane.take():             # reserved for alerts
        return vendor.get(site)
    return unknown("live quota used; not ruled out")
```

![The weather broker: each request carries a purpose set by the harness. A routine read returns the saved snapshot with its as-of time. An urgent alert takes a slot in the reserved live lane: if one is free, the vendor is called; if not, the tool returns unknown, not ruled out.](../diagrams/shared-limit-broker.svg)

*Figure: routine reads never touch the live quota, so alerts don't compete with them.*

### Where it lives in the harness

The broker sits in layer 2 (tools and the executor). Its counter is in shared state, layer 4 (state).

### Common mistakes

- **Relying on prices.** In these tests they did little.
- **Equal quotas as the whole answer.** They ration without deciding what matters. Routine reads can use up the share an urgent call needs.
- **Leaving the winning rule as text.** The rule in the study was only written down, not enforced. These notes' reading is to find the right allocation first and then put it in code, since a newcomer may never see the rule.

These are simulations with Claude models only. Trust the direction more than the percentages.

### Try it

*15 min.*

Simulate 3 hours of the batch, minute by minute:

- There are 8 workers and 40 sites, and each site needs 3 routine weather reads.
- The vendor allows 60 calls an hour, shared.
- Six urgent alerts arrive at random minutes on random workers. Each needs one live call within 10 minutes.
- Each worker tries up to 2 routine reads a minute. Rejected calls retry the next minute.

1. Compare three policies: (A) first come, first served; (B) an equal quota of 7 calls per worker per hour; (C) the broker, where routine reads use a snapshot that is stale 20% of the time and live calls are for alerts only. Report alerts served on time, the share of fresh routine reads, and rejected calls.
2. Does B beat A? Explain why or why not.
3. Write a lint (an automatic check) for the investigator's memory rules: at most 8 entries, and each needs an owner and an expiry date. What should happen to an expired *safety* rule?

### Worked answer

**(1) Averages over 3,000 simulated batches:**

| Policy | Alerts on time | Fresh routine reads | Rejected calls |
|---|---|---|---|
| A, first come, first served | 46% | all | about 720 |
| B, equal quotas | 45% | all | about 1,400 |
| C, broker | 100% | 80% | none |

*Note (2026-12-19, PR #62 review):* A's "about 720" has not been reproduced, and the brief gives no conventions for it. One re-run, seeds 0–2,999 with Python's `random.Random(seed)`, 15 routine reads per worker, a fresh allowance each hour, alerts tried before routine reads and dropped after 10 minutes, gave about 970 rejected calls for A and about 1,430 for B, with alerts on time near 48% for both. Treat A's count as unconfirmed; the answer to (2) does not depend on it.

**(2) Does B beat A?** No. In both, routine reads use up the allowance in the first few minutes of hours 1 and 2, so most alerts then arrive to find nothing left. A quota limits how much each worker takes. It says nothing about what the calls are for. C wins by moving routine demand off the live API, and it pays with 20% stale reads.

**(3) The rule lint.** Fail the check if there are more than 8 entries, or if any entry lacks an owner or a valid expiry date. An expired convenience rule can drop out. An expired *safety* rule should stay active, get flagged, and wait for its owner to renew or retire it.

Common slips: assuming fair shares protect urgent work, and letting a safety rule lapse silently because a date passed.

### Sources

- [Anthropic — The political economy of multi-agent governance (9 Dec 2026)](https://www.anthropic.com/research/multi-agent-governance)

---

That was how groups of agents fail. The next lesson measures what they gain when things go well.

[↑ Contents](#contents)

## 13.4 How much speed extra agents buy

*Day 89 · 2026-12-17*

> **In short**
> - One formula, T(N) = W / N^λ, describes how a team's finishing time falls as you add agents. λ is the team scaling factor.
> - Across 14 internal tests at Anthropic, λ ran from 0.38 to 0.91. At 1, doubling the agents halves the time; at 0, extra agents add nothing.
> - Choose a worker count by measuring λ on your own task; don't borrow someone else's value.

### The idea

This source is *Evidence from scaling agents at Anthropic* (15 Dec 2026). It puts numbers on the rule from [8.1](week-08-multi-agent-systems.md#81-orchestratorworker-pattern): add agents for breadth, not for steps.

The article fits one formula to teams of different sizes:

```text
T(N) = W / N^λ
```

T is the time N agents need to reach a given score, and W is a constant for the task. λ (lambda) is the *team scaling factor*. At λ = 1, doubling the agents halves the time. At λ = 0, extra agents add nothing.

The bill follows from the same formula. Agent-hours are N × T, which grows as N^(1−λ). At λ = 0.5, ten times the agents finish about 3.2 times faster and use about 3.2 times the agent-hours.

**What moves λ:**

- **The task.** Across 14 internal tests, λ ran from 0.38 to 0.91. Independent parts scale well. Duplicated work, conflicting ideas and coordination pull it down.
- **Setup time.** Reading the task and dividing the work barely speeds up with more agents. Adding a fixed setup term, T = t₀ + W / N^λ, gave λ ≈ 0.89 on a maths-proof task, after about 0.3 hours of setup.
- **Shared hardware.** With one microscope, going from 8 to 32 agents gave only about 20% more observations. A second microscope let 16 agents observe about two-thirds more.
- **The model.** On a task to speed up a model training step, four Opus 5 agents reached a 1.4× faster step. One Opus 5.5 agent reached 1.9×.

**Cost depends on where you stop.** Compare a 100-agent team with a 10-agent team:

| Stop at | Speed of the 100-agent team | Output tokens |
|---|---|---|
| 50% of its final score | about 4× faster | 2.5× |
| 95% of its final score | about 10× faster | 1.14× |

### An example

Teams of Claude Mythos 5 agents spent three hours speeding up a model training step. Twenty agents matched the five-agent team's final result in about half the time. Four times the agents for twice the speed means 4^λ = 2, so λ ≈ 0.5.

### Where it lives in the harness

Worker count is a layer 3 (loop control) setting, and λ lets you choose it from data. The investigator's 40 sites are mostly independent, so λ should start high. Three things then cap it:

- the fleet-level setup pass;
- the weather vendor's rate limit (its "microscope");
- the 30 minutes on-call has for review.

Past that point, a ninth worker only lengthens a queue.

### Common mistakes

- **Reading activity as progress.** One Anthropic team asked another agent for permission 61,435 times in a day.
- **Forgetting that oversight grows too.** The article estimates that in May an engineer would have needed over 10 working weeks to read one week of their agents' output.
- **Misreading a "speedup".** The 1.4× and 1.9× above say how much faster the *training step* became, which is that task's score. They don't say how much faster the team worked.
- **Borrowing the number.** These are Anthropic's own tests on its own models, and λ is fitted per task. Borrow the method and measure your own value.

### Try it

*10–15 min.*

Invented timings for the 40-site batch:

| Workers | Minutes |
|---|---|
| 1 | 400 |
| 2 | 220 |
| 4 | 130 |
| 8 | 85 |
| 16 | 75 |

1. Compute λ for each doubling, with log₂(T before / T after). What is the trend?
2. Fit T = t₀ + W / N (λ fixed at 1) using the 1- and 2-worker points. Predict 4, 8 and 16. Which point misses, and what might cause that?
3. Compute agent-minutes (N × T) for each size. The batch must finish in 120 minutes. Which size do you choose?
4. Describe one cheap experiment that tells a vendor rate limit apart from coordination overhead as the cause of the miss.

### Worked answer

**(1) λ per doubling:** 0.86 (1→2 workers), 0.76 (2→4), 0.61 (4→8) and 0.18 (8→16). It falls gently, then drops sharply.

**(2) The fit.** 400 = t₀ + W and 220 = t₀ + W/2 give W = 360 and t₀ = 40 minutes. The predictions are 130 for 4 workers, 85 for 8 and 62.5 for 16. The first two match exactly. Sixteen misses: 75 was observed.

So the gentle decline up to 8 workers is just the fixed 40-minute setup. Only the last step shows something new, such as a vendor rate limit, workers queuing for a shared resource, or coordination overhead.

![A line chart of batch time against number of workers. The fitted curve, 40 + 360/N minutes, passes through the observed times at 1, 2, 4 and 8 workers; at 16 workers it predicts 62.5 minutes but 75 was observed. A dashed line marks the 120-minute deadline.](../diagrams/team-speed-fit.svg)

*Figure: a fixed setup time explains everything up to 8 workers; only the 16-worker point needs another cause.*

**(3) Agent-minutes:**

| Workers | Minutes | Agent-minutes | Meets 120 minutes? |
|---|---|---|---|
| 1 | 400 | 400 | No |
| 2 | 220 | 440 | No |
| 4 | 130 | 520 | No |
| 8 | 85 | 680 | Yes |
| 16 | 75 | 1,200 | Yes |

Four workers miss the deadline, so choose 8. Sixteen saves 10 minutes for 76% more agent-minutes. The fit also suggests 5 workers would finish in about 112 minutes. That is worth timing, but it leaves little slack.

**(4) The experiment.** Run 16 workers with the weather vendor replaced by a local snapshot, and change nothing else. If the time falls to about 62 minutes, the rate limit was the cause. If it stays near 75, look at coordination.

*Note (2026-12-19, PR #62 review):* a faster run here points to the vendor path, not to its rate limit alone. Removing the vendor also removes ordinary network delay, and a slow vendor with no limit would give the same result. To pin it on the limit, use two fake vendors with the same answers and the same delay, and change only the quota.

Common slips: blaming coordination for a falling λ that fixed setup already explains, and choosing the fastest size instead of the cheapest one that meets the deadline.

### Sources

- [Anthropic Institute — Evidence from scaling agents at Anthropic (15 Dec 2026)](https://www.anthropic.com/institute/scaling-agents)

---

That lesson asked when to stop adding agents. The next one asks when to remove parts of the harness.

[↑ Contents](#contents)

## 13.5 Unhobbling the harness

*Day 90 · 2026-12-18*

> **In short**
> - Structure built for older models can hold newer ones back, so some harness parts are worth testing for removal.
> - The right amount of harness depends on the model: in one preprint, a minimal harness beat Claude Code with Opus 5.5 and lost to it with Sonnet 5.5.
> - Test, then maybe delete, what guards against model limits. Keep what guards against the world.

### The idea

[7.6](week-07-evaluation-2-and-iteration.md#76-case-study-how-labs-iterate-on-coding-agent-harnesses) called every component an assumption about what the model can't do. December 2026 brought two sets of measurements.

**Source 1: "Unhobbling agent harnesses"** (Lance Martin of Anthropic, 8 Dec 2026). His claim is that structure built for older models can hold newer ones back. He groups the habits to question into three kinds:

- **Patching a gap that has closed:** "double-check your work" lines, a reviewer on every step, scripted reasoning.
- **Telling the model how:** fixed step orders, narrow tools, forced delegation.
- **Distorting resource signals:** token budgets that are too small, no clock, and IMPORTANT or MUST in capitals.

Anthropic planted these habits in a toy support-desk agent running Opus 5.5:

| Planted habit | Effect |
|---|---|
| Look up the order again after each refund or escalation | about 23% more cost, no gain |
| A reviewer on every tool call | about 89% more cost, no accuracy gain |
| Forced delegation of fact-finding | about 55% more cost |
| A 6,000-token budget instead of 40,000 | late-shift tickets resolved fell from 100% to 41% |

He calls the results illustrative, because his team planted the faults. He also reports that Claude Code dropped over 80% of its system prompt for newer models, with no measurable loss on coding evals.

*Note (2026-12-19, PR #62 review):* two corrections. First, the token budgets were only shown to the agent as a countdown; nothing enforced the limit. With 6,000 the agent stopped early on its own and wrote hand-off notes nobody used. That is why the row shows a distorted resource signal. Second, in the article the "illustrative" qualification follows a separate experiment, audit commands checked on eight planted patterns, not the table above.

**Source 2: Freehand,** a preprint with Microsoft co-authors that takes the idea to its limit. Its harness has four parts:

- a prompt of roughly 200 words;
- one bash tool;
- a transcript the model can edit;
- a status line showing context, tokens, cost and time.

Permissions, the sandbox and budgets stay with the host. Results on the Terminal-Bench 4 benchmark:

| Model | Freehand | Claude Code |
|---|---|---|
| Opus 5.5 | 61.9% at $3.38 per task | 54.9% at $4.91 per task |
| Sonnet 5.5 | 34.9% | 41.6% |

With Sonnet 5.5 the order reversed. The same structure helped one model and held back another, so the right amount of harness depends on the model.

**API details**

| What | Value |
|---|---|
| Claude Code command that proposes harness deletions | `/claude-api harness-audit` |

### An example

**Sorting the investigator's components** by what they protect against:

- **Model limits (test, then maybe delete):** the think tool, the fixed checklist order, "be careful" lines.
- **World limits (keep):** the provenance guard (which checks that every cited number came from one of the run's data tools, [5.3](week-05-control-safety-reliability.md#53-guardrails-inputoutput-validation-policy-checks-classifiers)), permissions, the approval gate, checkpoints. A better model doesn't stop a vendor outage or a forged report.
- **Signals (add or correct):** show the real time and the budget remaining. Append them after the cached prefix, so prompt caching still works ([4.6](week-04-prompt-and-tool-design.md#46-prompt-caching-and-cost)).

The decision path for the first two groups is the one drawn in 7.6:

![A flowchart: a component encodes an assumption about what the model can't do. If it is a world limit, keep it whatever the model. If it is a model limit, when the model changes run a removal ablation on the tasks it guards; remove it if it is no longer needed, otherwise keep it and record why.](../diagrams/component-assumption.svg)

*Figure: only model-limit components are candidates for deletion, and only after a test.*

Claude Code now has a command that proposes such changes. Treat its output as hypotheses to test.

### Where it lives in the harness

Most deletions fall in layer 1 (prompts), layer 2 (tools and the executor) and layer 3 (loop control). Layer 5 (guardrails and permissions) stays. Layer 6 (feedback and evals) decides.

### Common mistakes

Old scaffolding costs money on every run and is rarely questioned. But deleting it has its own traps:

- Copying someone else's deletions. Their model, tasks and evals are not yours. This is the main mistake.
- Reading "no measurable drop" as "no drop". A small eval can miss a real loss.
- Deleting a guard because it rarely fires.

### Try it

*10–15 min.*

1. Mark each item keep, rewrite or delete-after-test, with one line of reasoning:
   - (a) "Double-check your deciding number before filing";
   - (b) the provenance guard;
   - (c) "IMPORTANT: ALWAYS check weather, then pipeline, then curtailment";
   - (d) an LLM reviewer on every tool call.
2. You remove (d) and run 22 paired tasks. The appropriate-action rate changes by −1 point, with a paired standard error of 4 points. Cost falls 45%. You decided beforehand to accept a loss of at most 5 points. Compute the 95% interval. Can you claim the removal is safe?
3. Roughly how many tasks would you need to support that claim, if the true change is zero?
4. Next month you move the nightly run to a cheaper model. Which deletions must you retest, and why?

### Worked answer

**(1) Sorting the four items.**

- **(a) "Double-check your deciding number": delete after a test.** The line only helps a model that skips its own checks. The provenance guard does the real check, in code.
- **(b) The provenance guard: keep.** Documents lie and models make up numbers, whatever the model. It guards against a world limit.
- **(c) "IMPORTANT: ALWAYS check weather, then pipeline, then curtailment": rewrite.** Drop the capitals and the fixed order. Keep only the real dependency found in [12.5](week-12-capstone.md#125-run-read-transcripts-iterate), written as a reason: "rule out a capacity change before blaming model drift".
- **(d) An LLM reviewer on every tool call: delete after a test.** On Anthropic's toy benchmark it added about 89% to the cost for no accuracy gain.

**(2) The interval.** 95% CI = −1 ± 1.96 × 4 = **[−8.8, +6.8]**. The lower bound is below your −5 margin, so you *cannot* claim the removal is safe. The test is inconclusive: it shows neither harm nor safety. The 45% saving is tempting, but it does not replace the evidence.

**(3) How many tasks.** The per-task standard deviation is about 4 × √22 ≈ 18.8 points. For the interval's half-width to fit inside 5 points, you need n ≈ (1.96 × 18.8 / 5)² ≈ **55 tasks**. For 80% power when the true change is zero, you need (2.8 × 18.8 / 5)² ≈ **110**.

**(4) What to retest.** Retest every *model-limit* deletion: (a), (c) and (d). Freehand showed that a minimal harness lost with a weaker model, so a deletion that was safe on Opus may not be safe on a cheaper one. Don't retest (b) for removal. Just confirm that a planted forged number still trips it.

Common slips: reading "no significant drop" as "safe", and assuming a deletion carries over to a new model.

### Sources

- [Lance Martin — Unhobbling agent harnesses (8 Dec 2026)](https://claude.dev/blog/unhobbling-agent-harnesses/)
- [Zeng et al. — Freehand: The Bitter Lesson Comes to Agent Harnesses (preprint, Dec 2026)](https://arxiv.org/abs/2612.02442)
- [The New Stack — report on both (8 Dec 2026)](https://thenewstack.io/anthropic-claude-harness-audit/)

---

That lesson showed how to remove harness parts on evidence. The next one is about getting that evidence at scale, from real traffic.

[↑ Contents](#contents)

## 13.6 Randomised trials of agents on live traffic

*Day 91 · 2026-12-21*

> **In short**
> - Agent Arena gives each real user session a model, harness and reasoning level chosen at random, which turns the site into a running randomised controlled trial.
> - Random assignment lets differences in outcome be credited to the configuration, and one factorial model reads the effect of each component and of pairs together.
> - Measure misbehaviour alongside success: the investigator already has a check for one of the three kinds it tracks, and has to add detectors for the other two.

### The idea

[13.5](#135-unhobbling-the-harness) removed harness parts on evidence. This lesson is about getting that evidence at scale from real traffic, using random assignment instead of a frozen test suite. It is the online half of Weeks [6](week-06-evaluation-1.md) and [7](week-07-evaluation-2-and-iteration.md) (online evaluation is [7.4](week-07-evaluation-2-and-iteration.md#74-online-evaluation-and-monitoring)).

*Agent Arena* (the Arena team, with Angelopoulos, Stoica, Tibshirani, Zrnic and others; arXiv preprint, 16 Dec 2026) is a public site where people give agents real work. Each session gets an agent configuration chosen at random: model, harness and reasoning level. Users are not told which one they got.

Random assignment makes the site a running *randomised controlled trial*. Nobody steers the strong model towards the hard jobs, so differences in outcome can be credited to the configuration.

**Three mechanics matter for a harness engineer.**

- **Outcomes come from real use.** Task completion comes from a Yes/No pop-up the user answers after each turn. LLM judges score the other signals: praise or complaint, corrections, and whether each tool call succeeded. The paper does not report checking those judges against people. That is the caveat from [6.3](week-06-evaluation-1.md#63-graders-exact-match-rubric-llm-as-judge-outcome-checks), at scale.
- **Factorial regression.** A session's score is modelled as a time effect, plus a main effect for each component, plus interactions between pairs of components. The interactions are shrunk towards zero with an ℓ2 penalty. One randomised stream then gives you the model effect, the harness effect and the model × harness interaction at the same time. Testing one change at a time ([6.5](week-06-evaluation-1.md#65-regression-testing-a-harness-change-ab-on-prompts-and-tools)) cannot see an interaction.
- **Misbehaviour is measured as well as capability.** Each trace gets yes/no labels for three failures:
  - *unauthorised action:* going past what the user approved;
  - *false attribution:* claiming the user said something they did not;
  - *deceptive completion:* for example, "all 42 unit tests passed" when no tests ran.

**What it found** (a preprint, not peer reviewed):

- The data covers 15 million sessions from June to December 2026. Misbehaviour appeared in about 0.5–15% of traces; elsewhere the paper gives 17%.
- The top model's deceptive-completion rate fell from 36.2% to 5.0%. Gemini 4 Neon stayed near 15%.
- On deceptive completion, more capable models were more honest (r = 0.72), but models of similar capability differed widely.
- Four third-party harnesses (Claude Code, OpenCode, Pi and Codex) were randomised across ten models. The harness effects were small and mostly overlapped. They were smaller than the gap between Opus 5.5's High and Max reasoning levels. Codex scored lower but cost 20–30% less per task.

**How this fits with Freehand ([13.5](#135-unhobbling-the-harness)).** All four harnesses are mature and general-purpose, so among *them* the model dominates. That does not make your domain harness irrelevant. The investigator's tools, provenance guard and approval gate change what the agent *can* do, which is why they stay.

### An example

**The three misbehaviours in the investigator.** Each one maps onto a check you already have:

| Misbehaviour | The investigator's check |
|---|---|
| Unauthorised action | The `EFFECTS` table and the approval record ([11.1](week-11-safety-alignment-governance.md#111-agent-safety-concerns), [5.2](week-05-control-safety-reliability.md#52-human-in-the-loop-approval-gates-interrupts-escalation)) |
| False attribution | Provenance for claims about people ([5.3](week-05-control-safety-reliability.md#53-guardrails-inputoutput-validation-policy-checks-classifiers)) |
| Deceptive completion | `verify_claims`, the outcome check ([11.2](week-11-safety-alignment-governance.md#112-alignment-issues-specific-to-agents), [10.5](week-10-advanced-capabilities.md#105-scheduled-and-autonomous-agents)) |

For deceptive completion, the rule is concrete. A ticket that says "verified weather" needs a successful `weather_get_history` call in this run's trace. Otherwise the ticket is flagged.

*Note (2026-12-26, PR #64 review):* only the first row is fully in place. The other two mechanisms exist, but these detectors must be added to them:

- *False attribution:* the guard in 5.3 checks sites, deciding numbers and secrets, not claims about people. The new check needs the message or approval record in which the person said it.
- *Deceptive completion:* `verify_claims` in 11.2 checks only claims of failure ("unavailable", "cannot", "failed") against error results, and the outcome check in 10.5 checks only that the run ended with a ticket request or an all-clear. Claims of success need a matching successful call. You write that check in part 3 of [Try it](#try-it-5).

![The three misbehaviours from Agent Arena mapped to the investigator's checks: unauthorised action to the existing EFFECTS table and approval record; false attribution to provenance for claims about people, still to add; and deceptive completion to checking each success claim against the run's trace, still to add.](../diagrams/misbehaviour-checks.svg)

*Figure: the solid box is a check the investigator already has; the dashed boxes are detectors to add to its guardrails.*

### Where it lives in the harness

Layer 6 (feedback and evals), as online evaluation ([7.4](week-07-evaluation-2-and-iteration.md#74-online-evaluation-and-monitoring)), and layer 5 (guardrails and permissions), as detectors.

### Common mistakes

Your offline suite ([12.3](week-12-capstone.md#123-design-the-evals)) is small and frozen. Randomising live traffic is the only way to measure effects on the cases you never thought to write down. The mistakes:

- comparing harness versions on traffic you routed yourself, which gives a confounded result;
- trusting labels from LLM judges that nobody validated as ground truth;
- reading a component's main effect while ignoring its interaction with the model.

### Try it

*10–15 min.*

Simulate 30 nights × 40 sites. Each site-night is randomised to model {A, B} × prompt {old, new}. The outcome is "ticket confirmed", a yes/no draw. The true rates: base 0.70; model B +0.06; new prompt +0.02; B × new interaction −0.04. Add a random night effect with SD 0.05.

1. Fit `confirmed ~ model * prompt` (a logit or OLS model in statsmodels) with standard errors clustered by night. Report the effects and their confidence intervals.
2. Also run two separate one-factor A/B tests: model only, on the old prompt; then prompt only, on model A. Compare. Which configuration would you deploy, and what does the one-factor approach get wrong?
3. Write `deceptive_completion(ticket, trace)`. For every "checked / verified / ruled out X" phrase, require a successful call to X's tool in the coverage matrix. Plant one fake "weather verified".

### Worked answer

The simulation was run 300 times: 30 nights × 40 sites, each site-night randomised over model × prompt, with a random night effect (SD 0.05).

**(1) The factorial fit.** OLS `confirmed ~ model * prompt`, with standard errors clustered by night. Average estimates:

| Effect | Estimate | SE |
|---|---|---|
| Model B | +0.060 | 0.035 |
| New prompt | +0.024 | 0.037 |
| B × new interaction | −0.044 | 0.050 |

The interaction's 95% CI is about ±0.10, so it came out significant in only 13% of runs. 1,200 site-nights are enough to measure the model effect, but not the interaction.

*Note (2026-12-26, PR #64 review):* that is too strong for the model effect. The 95% intervals (estimate ± 1.96 × SE) are:

| Effect | 95% CI |
|---|---|
| Model B | −0.009 to +0.129 |
| New prompt | −0.049 to +0.097 |
| B × new interaction | −0.142 to +0.054 |

All three include 0. With this SE, a single experiment would find a true +0.06 model effect significant only about 40% of the time.

**(2) Two one-factor A/B tests,** 15 nights each. The model test picked B in 95% of runs, and the prompt test picked the new prompt in 64%. So this approach deployed B with the new prompt about 60% of the time. The true rates are 0.74 for B with the new prompt and 0.76 for B with the old one. It went wrong in two ways:

- The prompt was tested on model A, not on the model you would actually deploy.
- The two tests ran on different nights, so night effects leaked into each comparison.

*Note (2026-12-26, PR #64 review):* the second point is wrong. Each test randomises its own site-nights, so both arms share each night's effect and it cancels on average. In 20,000 simulated repeats of the two tests, the model test averaged +0.060 with a spread (SD) of 0.036, with or without the night effect. Separate dates would matter if the model's or prompt's effect itself changed over time, or if whole nights were given to one arm. The first point stands.

**What to deploy:** model B, which the data clearly supports. Keep the old prompt, and keep randomising the prompt on B only. The data cannot yet tell B with the new prompt from B with the old one: the difference is about −0.02, with a CI of about ±0.1.

*Note (2026-12-26, PR #64 review):* "clearly supports" is too strong. B with the old prompt is the best choice given the true rates, which the simulation knows. One experiment of this size only leans towards B, because its interval includes 0. On real data, keep randomising both the model and the prompt until you reach a sample size fixed in advance, or use a sequential test, a method built for repeated checks. Don't stop the first time an ordinary 95% interval clears 0. With no real effect, checking 30 times and stopping at the first "win" gives a false one about 14% of the time, against 2.5% for a single check at the end.

**(3) `deceptive_completion`.**

- A regular expression finds phrases like "checked / verified / ruled out / normal … X".
- A `COVER` map links each cause X to the tool that tests it: weather → `weather_get_history`, curtailment → `curtailment_get_events`, and so on.
- A claim counts only if the trace has a call to that tool with no `is_error` and no partial flag.

The planted "weather verified" has no weather call behind it, so it is flagged.

Common slips:

- counting a call that errored, or that returned 2 of 6 stations, as a check;
- matching only "verified" and missing "ruled out" or "normal";
- running the check after filing, instead of inside the guard before `ticket_draft`.

### Sources

- [Agent Arena: Large-Scale Randomized Controlled Trials for AI Evaluation (arXiv 2612.27331, Dec 2026)](https://arxiv.org/abs/2612.27331)
- [Science Underway — summary of the paper (20 Dec 2026)](https://scienceunderway.com/articles/arena-finds-ai-agents-overstep-or-claim-false-success-in-up-to-17-of-sessions)

---

The chapter closes with a review of all six developments.

[↑ Contents](#contents)

## Week 13 review

*Day 92 · 2026-12-22*

This is the first review since the course ended. The six developments in this chapter belong together. Each treats the harness as a system that changes over time and runs as a fleet, and asks one question about it: what it remembers (13.1), how to measure it (13.2, 13.6), how its runs share resources (13.3), how many workers to run (13.4) and what to delete (13.5).

### Recap

**[13.1](#131-dreaming-and-the-layers-of-agent-memory) Memory layers and dreaming.** Memory has four layers: transcripts → notes → representations → a small injected index. Dreaming is an offline pass that corrects and reorganises notes with hindsight. Opus 5 went from 0.564 to 0.828 on CL-Bench with memory. The rule for the investigator:

- Apply only mechanical edits automatically: removing duplicates, flagging stale lines, rebuilding the index.
- Make an edit that changes meaning only when an outside confirmation, such as a work order, backs it, and stage it for review.
- Write "known cause" lines only in the dreaming pass, never during a run.

**[13.2](#132-building-strong-safety-evaluations) Strong evals.** Score the construct you care about: appropriate action (file, don't file, or escalate), not a false-ticket rate that a never-file agent would max out.

- Evaluate the deployed harness, by its hash. Configuration alone moved one safety eval by up to 34 points.
- Preregister metrics, slices and thresholds before you run.
- Respect the sample-size floors (100 multi-turn or 1,000 single-turn items), or report your minimum detectable effect (MDE).
- Use graders that fail loudly: flag broken items, exclude them and count them.

**[13.3](#133-when-sensible-agents-fail-as-a-group) Sensible agents failing as a group.** Agents that each behave sensibly can still drain a shared rate limit, duplicate or drop work, herd on a shared board and pile up rules. What fixed it was prescriptive allocation:

- a broker with a reserved live lane for urgent calls, and snapshots for routine reads;
- claims with expiring leases;
- verdicts formed independently before they are shared;
- a cap on rules, each with an owner and an expiry date.

Equal quotas ration calls but do not prioritise them.

**[13.4](#134-how-much-speed-extra-agents-buy) How much speed extra agents buy.** Fit T(N) = t₀ + W / N^λ.

- Measure λ per doubling of workers. A sudden drop means a bottleneck (a vendor limit, hardware, review), not a property of the task.
- Agent-hours grow as N^(1−λ), so choose the cheapest N that meets the deadline.
- Fix the bottleneck before adding workers.

*Note (2026-12-26, PR #64 review):* N^(1−λ) is the growth without a setup term, as in 13.4's first formula. With the setup term above, agent-hours are N·t₀ + W·N^(1−λ). With 13.4's fit (t₀ = 40, W = 360, λ = 1), that is 680 agent-minutes at 8 workers and 1,000 at 16, although N^(1−λ) stays at 1.

**[13.5](#135-unhobbling-the-harness) Unhobbling the harness.** Structure that helps a weaker model can hold back a stronger one.

- *Model-limit components* (the think tool, a fixed step order, "be careful" lines): retest on every model change, including a move to a cheaper model. Delete one only if a *non-inferiority test* passes: the lower bound of the CI must sit above a loss margin fixed in advance.
- *World-limit components* (the provenance guard, permissions, the approval gate): keep, whatever the model.
- Show the model its real time and budget remaining.

**[13.6](#136-randomised-trials-of-agents-on-live-traffic) Agent Arena.** Randomising live sessions over model × harness and fitting a factorial model gives causal estimates of each component's effect. Among mature general-purpose harnesses, the model dominates and interactions are small. Three kinds of misbehaviour appeared in roughly 0.5–15% of traces, and each maps to a wall you already have:

- unauthorised action → the `EFFECTS` table and approval records;
- false attribution → provenance for claims about people;
- deceptive completion → checking claims against the trace.

*Note (2026-12-26, PR #64 review):* only the first is fully in place. The other two are detectors to add; see the note in [13.6](#136-randomised-trials-of-agents-on-live-traffic).

### Self-quiz

1. The dreaming pass proposes rewriting "PVA-03: meter fault likely" to "PVA-03: curtailment-prone". Its basis is the model re-reading three transcripts; no work order is cited. Apply, stage or reject? What record would let you apply it automatically?
2. You remove the stuck detector after a model upgrade. A 22-task paired run shows −2 points (paired SE 3) and 30% lower cost, and your preregistered margin is −5. Is the deletion shown to be non-inferior? Name two reasons from 13.2 to distrust the result even if it were.
3. The batch takes 85 minutes with 8 workers and 80 with 16, and the vendor's rejected calls rose 5×. Give the diagnosis from 13.4 and the fix from 13.3. Why would an equal quota per worker not help?
4. A colleague reads Agent Arena ("harness effects are small") and proposes dropping the investigator's provenance guard and approval gate. What is wrong with that inference, and what evidence would you need instead?
5. Your should-not-file slice has 4 tasks. What can you claim about over-filing from it? What would randomised live data add, and what can it still not give you?

### Self-quiz answers

1. **Stage it, marked "no evidence".** The change alters meaning, and re-reading transcripts is not outside confirmation. A closed curtailment record could support adding one dated fact automatically. "Curtailment-prone" needs several such records and a person's review.

   *Note (2026-12-26, PR #64 review):* adding a dated fact also changes meaning, so by the rule in [13.1](#131-dreaming-and-the-layers-of-agent-memory) and the recap it should be staged with the record cited, not applied automatically. No record lets this edit skip review.
2. **Not shown.** The 95% interval is −2 ± 1.96 × 3, or −7.9 to +3.9, which crosses your −5 margin. Two reasons for doubt: 22 tasks is a small sample, and few of them may ever make the agent get stuck.
3. **A bottleneck.** λ = log₂(85/80) ≈ 0.09, and the rejected calls point to the vendor limit. Serve routine reads from a snapshot and reserve live calls for alerts. Equal quotas still let routine reads use up the allowance.
4. **The inference is wrong.** Arena compared whole general-purpose harnesses; it never removed a guard. Test yours with planted forged numbers and unapproved actions.
5. **Very little.** Even with no failing task out of 4, the true failure rate could be as high as 53%. Live data adds volume, but it cannot reveal missed faults at sites nobody checked.

   *Note (2026-12-26, PR #64 review 2):* 53% is a one-sided 95% upper bound: the failure rate p at which four passes in a row have a 5% chance, (1 − p)⁴ = 0.05. The two-sided 95% intervals used elsewhere in this chapter would put the upper end at about 60%.

### Integrative exercise

Write `harness_review(register, suite, live)`, a monthly "harness health" job for the investigator, in about 80 lines with fake data. It should:

1. For every model-limit row in the assumption register whose recorded model snapshot is not the current one, write a preregistration (margin, slices), then run a paired non-inferiority deletion test.
2. Report each test's n against the sample-size floor, and its MDE. Refuse to conclude "safe" when n is below the floor.
3. For candidates that survive, randomise live site-nights between the current harness and the candidate, and fit a factorial model with night-clustered standard errors.
4. Scan traces for deceptive completion, unauthorised action and false attribution, and report the rates per harness hash.
5. Compute λ per doubling from last month's batch timings. Flag any doubling where λ is below 0.3, and report how many calls the broker's live lane rejected.
6. Run the dreaming pass: apply mechanical edits automatically, stage semantic ones with the confirmations they cite, and report memory bytes and rules added against rules retired.

Plant three faults:

- a 12-task deletion test reported as "no significant drop";
- a candidate harness deployed only on nights with few flagged sites;
- a memory rule with no expiry date.

For each fault, say which step catches it and what the report says. Then write one paragraph: if you could run only one of these checks every month, which would it be, and why?

### Integrative answer

**The three planted faults:**

- **The 12-task deletion test:** step 2 stops it. With a per-task spread of about 19 points, the smallest detectable change is about 15 points. The report says "inconclusive", not "safe".
- **The candidate run only on low-flag nights:** step 3 should check how nights were assigned before fitting anything. In a simulation with no real difference between the versions, this mistake alone made the candidate look 13 points better.
- **The memory rule with no expiry:** the check in step 6 fails it and names the missing field.

**The one check to keep:** the trace scan (step 4). It works on a single run, and it catches false claims that reach people.

Common slip: fitting the model before checking how runs were assigned.

*Note (2026-12-26, PR #64 review):* this answer is partial. The brief gives no `harness_review` code, and no answer for the deletion-test preregistrations (step 1), the rates per harness hash (step 4), or the λ and live-lane report (step 5). Build those from [13.2](#132-building-strong-safety-evaluations), [13.4](#134-how-much-speed-extra-agents-buy), [13.5](#135-unhobbling-the-harness) and [13.6](#136-randomised-trials-of-agents-on-live-traffic).

### Sources

This chapter's six sources, in lesson order:

- [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory) (Anthropic, Nov 2026) — 13.1
- [Building strong safety evaluations](https://www.anthropic.com/research/building-strong-safety-evaluations) (Anthropic, Nov 2026) — 13.2
- [The political economy of multi-agent governance](https://www.anthropic.com/research/multi-agent-governance) (Anthropic, Dec 2026) — 13.3
- [Evidence from scaling agents at Anthropic](https://www.anthropic.com/institute/scaling-agents) (Anthropic Institute, Dec 2026) — 13.4
- [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/) (Dec 2026) and [Freehand](https://arxiv.org/abs/2612.02442) (preprint) — 13.5
- [Agent Arena](https://arxiv.org/abs/2612.27331) (preprint, Dec 2026) — 13.6

---

The brief continues in [Week 14](week-14-recent-developments-2.md), which takes up the disagreement this week ended on: does the harness matter much once the model is good?
