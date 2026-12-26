# Week 14 — Recent developments II

<!-- toc -->
## Contents

- **[13.8 Analysis tools or a code sandbox](#138-analysis-tools-or-a-code-sandbox)**  
  [Idea](#the-idea) · [In the harness](#where-it-lives-in-the-harness) · [Mistakes](#common-mistakes) · [Try it](#try-it) · [Answer](#worked-answer) · [Sources](#sources)
- **[13.9 Test a harness edit where it acts](#139-test-a-harness-edit-where-it-acts)**  
  [Idea](#the-idea-1) · [Example](#an-example) · [In the harness](#where-it-lives-in-the-harness-1) · [Mistakes](#common-mistakes-1) · [Try it](#try-it-1) · [Answer](#worked-answer-1) · [Sources](#sources-1)
- **[13.10 How much the harness matters](#1310-how-much-the-harness-matters)**  
  [Idea](#the-idea-2) · [Example](#an-example-1) · [In the harness](#where-it-lives-in-the-harness-2) · [Mistakes](#common-mistakes-2) · [Try it](#try-it-2) · [Answer](#worked-answer-2) · [Sources](#sources-2)

<!-- /toc -->

[Week 13](week-13-recent-developments.md) began the continuing mode: each lesson takes one recent development and explains it with ideas from the course. That week ended with a disagreement: does the harness matter much once the model is good? This chapter takes the question up. The brief keeps numbering its lessons 13.x after the course, so this chapter's lessons start at 13.8 (13.7 was the [Week 13 review](week-13-recent-developments.md#week-13-review)).

This week covers whether the model or the tools should do the analysis (13.8), how to test a harness edit at the point where it acts (13.9), and what 231 studies say about how much harness changes buy (13.10).

---

## 13.8 Analysis tools or a code sandbox

*Day 93 · 2026-12-23*

> **In short**
> - An agent can turn raw data into evidence in two ways: the model writes the analysis itself in a code sandbox, or your tools compute it and the model judges the result.
> - In one preprint, analysis tools significantly beat a sandbox for 11 of 17 small local models, but cut one strong model from 84% to 52%, largely because it went along with the tool's wrong answers.
> - Treat "tools or sandbox" as a setting to test for each model, and keep a no-model baseline in your suite.

### The idea

Someone has to turn raw data into evidence. Either the model writes the analysis itself, or your tools compute it and the model judges the result. A new preprint tests this one harness choice on root-cause analysis, which is the investigator's job.

Researchers at SINTEF compared the two on 47 injected faults in microservice systems, using 30 models. The task, the core prompt, the agent loop and the 15-turn limit stayed the same. Only access to the data changed:

- **None:** no data at all.
- **Code:** a Python sandbox over the raw metrics.
- **Analysis:** three read-only tools built on a statistical ranking of the most abnormal metrics.

They also scored the ranking alone, with no language model. It named the right service 40% of the time.

**What they found:**

- **Smaller local models needed the tools.** Tools significantly beat code for 11 of 17 of them. The best, a 4.7B model, scored 66% with tools and 6% with code.
- **Some stronger models did better with code.** Three of the four 2026 OpenAI models reached 84–86% with it. One of them, gpt-5.4-mini, fell from 84% to 52% when given the tools.
- **Size and release date did not predict which.** Two OpenAI models released in the same month scored 12% and 63% with code.

**Why did good tools hurt a good model?** The ranking's top answer was wrong in 28 of the 47 cases. Over three repeats, that is 84 runs. gpt-5.4-mini went along with the wrong answer in 52 of them and corrected 17. The best local model corrected 12 of its 28 and never overturned a right answer.

*Note (2026-12-26, PR #64 review):* the two counts use different bases. [The paper](https://arxiv.org/html/2612.24182v1) ran hosted models such as gpt-5.4-mini three times per case and local models once. So gpt-5.4-mini corrected 17 of 84 runs (20%), and the local model corrected 12 of 28 (43%). Compare the rates, not the counts, and remember that the local figure rests on a single run per case.

So a tool that ranks causes passes its own mistakes on to the agent. Beating it means knowing when to disagree, and looking at the evidence was not enough. One model checked the data before all 26 of its overrides, and 20 of them were still wrong.

![What can happen when an agent sees a tool's ranked cause: if the ranking is right, the agent either agrees or overrides it, which does damage; if the ranking is wrong, the agent either corrects it, follows it and inherits the error, or picks a different wrong cause.](../diagrams/ranking-follow-or-correct.svg)

*Figure: an agent on top of a ranking earns its keep only through corrections, and pays for every bad override.*

### Where it lives in the harness

This choice sits in layer 2 (tools and the executor). The investigator is mostly the "analysis" design: `metrics_get_site` returns a ready-made ratio, not hourly rows ([12.2](week-12-capstone.md#122-design-the-harness)).

Three suggestions, which go beyond the paper:

- Add a **no-model baseline** to the test suite: the simplest rule that picks a cause. If the agent cannot beat it, the agent is not earning its cost.
- Have tools return measurements and how they were computed, not a verdict.
- Treat "tools or sandbox" as a setting to test for each model, and retest when the model changes, like the model-limit components of [13.5](week-13-recent-developments.md#135-unhobbling-the-harness).

### Common mistakes

A single accuracy score hides whether the agent reasoned or just repeated its tool. It can also hide harness bugs. The authors found and fixed 12. One accepted any JSON in a reply as the final answer, which held a model at 15%; after the fix it scored 55%. Read transcripts before blaming a model ([12.5](week-12-capstone.md#125-run-read-transcripts-iterate)).

The limits: this is a preprint, with 47 artificial faults, and the agent was told when the fault happened. The authors suggest combining tools and code, but did not test it.

### Try it

*10 min. Invented data.*

There are 40 past incidents. A simple rule picks the right cause in 24. Your agent sees the rule's ranking.

- When the rule is right, the agent agrees 22 times and wrongly overrides it twice.
- When the rule is wrong, the agent fixes it 5 times, follows the wrong answer 9 times, and picks a different wrong cause twice.

Part 2 uses a *sign test*. It looks only at the cases where two versions disagree, and asks whether the split could come from fair coin flips. Add up the chance of a split at least as lopsided as yours, then double it, because either version could have been ahead (that is what "two-sided" means).

1. Compute the agent's accuracy, its correction rate (fixes ÷ times the rule is wrong) and its damage rate (bad overrides ÷ times the rule is right). Is the agent worth running?
2. A sandbox version gets 30 of 40. It alone is right on 9 incidents, and the tools version alone is right on 6. Run a two-sided sign test on those 15. Do you switch?
3. Rewrite this tool output so the agent can question it: "Top cause: meter_fault (score 927)."
4. Name one investigator tool that should keep doing the calculation whatever the model, and one you would test against a sandbox.

### Worked answer

**(1) Accuracy and rates.** The agent is right 22 + 5 = 27 times out of 40 (67.5%). The simple rule gets 24 (60%).

- Correction rate: 5/16 = 31%.
- Damage rate: 2/24 = 8%.

The agent's lead comes from 5 fixes against 2 bad overrides, and a sign test on 5 against 2 gives p ≈ 0.45. It looks promising, but 40 incidents do not prove that it beats the rule.

**(2) The sign test.** With 15 fair coin flips, the chance of 9 or more heads is 9,949 / 32,768 ≈ 0.304. Doubled, 9 against 6 gives p ≈ 0.61. Don't switch. This doesn't show the two are equal, only that the test can't separate them.

**(3) A tool output the agent can question,** for example:

```text
Meter/inverter ratio 1.32 over 72 h (normal 0.9–1.1).
Ranking by size of deviation: meter 0.41, curtailment 0.38.
Not checked: curtailment orders.
```

It gives a measurement, the method, a close rival and a gap to check.

**(4) Keep or test.** Keep the error and ratio calculation in `metrics_get_site`: it is fixed arithmetic, and the provenance guard relies on it. Test the daily summary in `weather_get_history` against a sandbox, because a daily figure can hide a short burst of missing data.

Common slips: comparing 30 with 27 without looking at which incidents differ, and reporting the agent's accuracy without the rule's.

### Sources

- [Husom et al. — Harness Matters: Code Execution versus Analytical Tools for Agentic Root Cause Analysis (preprint, 15 Dec 2026)](https://arxiv.org/abs/2612.24182)

---

That test could not separate two versions on 40 incidents. The next lesson gets more evidence out of each run when you change the harness.

[↑ Contents](#contents)

## 13.9 Test a harness edit where it acts

*Day 94 · 2026-12-24*

> **In short**
> - Rerunning whole tasks is a noisy way to judge a harness edit: unchanged runs flip between pass and fail by themselves, and a pass may never reach the situation the edit was written for.
> - ASSAY writes each edit as a trigger plus an action, replays a run to the point where the trigger fires, and compares continuing with and without the edit.
> - Use it as a cheap step before the full suite, not instead of it.

### The idea

*ASSAY* is a December preprint by Meng and colleagues, researchers at the University of Chicago, MIT and Stanford. It targets a weak spot in the usual improvement loop: edit the harness, rerun the tasks, keep the edit if the score rises.

The trouble is that agents are random. When the authors reran an *unchanged* harness on two benchmarks, 24–29% of failing runs became passes and 18–21% of passing runs became failures. A rerun can also pass without ever reaching the situation your edit was written for, and the edit still gets the credit.

So ASSAY writes each edit as a *trigger* (when to act) plus an *action* (what to change), and then takes three steps:

1. **Locate.** Run each task several times. Find the step where passing and failing runs of the same task split. That is where to intervene.
2. **Test there.** Replay the log up to the step where the trigger fires. Continue once with the edit and once without. A run that fails without the edit and passes with it is a *rescue*; the reverse is a *regression*.
3. **Admit.** Repeat on tasks the edit's author never saw, in batches of five. Keep the edit if rescues clearly outnumber regressions.

You already have the main part. This is fork replay ([5.5](week-05-control-safety-reliability.md#55-observability-tracing-logging-trajectories-replaying-runs)) with a no-edit control, run on held-out tasks.

![ASSAY's three steps: locate the step where passing and failing runs of a task split; replay the log to where the edit's trigger fires and continue once with the edit and once without, counting rescues and regressions; then admit the edit only if, on unseen tasks in batches of five, rescues clearly outnumber regressions.](../diagrams/edit-test-at-trigger.svg)

*Figure: each comparison starts from the same saved state, so the noise from the part of the run before the trigger drops out.*

### An example

The investigator sometimes repeats a timed-out weather call until it is stopped. Suppose an edit fires in 30% of runs and lifts success there from 40% to 70%. Everywhere else, success stays at 80%.

Across all runs, that is only a 9-point gain. A simulation of both ways of testing it found:

| Test | How often the gain is detected |
|---|---|
| 20 full runs per version | about 15% |
| 20 on/off pairs from the trigger point | about 73% |
| 200 full runs per version | about 65% |

The full runs are mostly noise from cases the edit never touched. The paired test is not free of error: with these settings, it also accepts a useless edit about 9% of the time.

**What the paper found.** Across four benchmarks and two models, ASSAY beat the strongest rival method by 5.6 points on average, with the same limit on runs. In one comparison, its held-out test kept 27 of 31 edits that truly helped. Comparing scores before and after kept 12.

### Where it lives in the harness

Layer 6 (feedback and evals), and it needs layer 4 (state): you must be able to rebuild a run's state from its log. It adds a cheap step before the full suite, but does not replace it.

### Common mistakes

- **Treating admission as proof of value.** The same test also admitted 6 of 11 edits with no clear effect, so harmless clutter can build up.
- **Assuming accepted edits work together.** Edits accepted in the same round are not tested together.

Two limits: you must be able to rebuild the state from the log, and the paper is not peer reviewed. One entry in its reference list still contains a drafting note about an unconfirmed citation, so check its citations before relying on them.

### Try it

*10–15 min.*

1. For the repeated weather timeout, write `detect(prefix) -> bool` and the action, in a few lines. Name one healthy run where it must *not* fire.
2. The edit fires in 25% of runs and lifts success there from 30% to 70%. What is the gain across all runs?
3. Edit A has 5 rescues and 1 regression. Edit B has 6 and 3. Accept if P ≥ 0.9, where P is the chance of getting at most r heads in r + g + 1 fair coin flips (r = rescues, g = regressions). Which do you accept?
4. Name two investigator steps you cannot safely replay live, and say what you would do instead.
5. You rewrite the whole system prompt. Why does this method no longer save you much, and what do you run instead?

### Worked answer

**(1) Trigger and action.** Fire when the last two weather calls had identical arguments and both timed out:

```python
def detect(prefix):
    w = [c for c in prefix if c.tool == "weather_get_history"][-2:]
    return (len(w) == 2 and w[0].args == w[1].args
            and all(c.error == "timeout" for c in w))
```

The code keeps the last two weather calls in the run so far and checks that they match and both timed out.

*Action:* block the next identical call and return "Weather status UNKNOWN, not ruled out. Test another cause, or draft with weather unverified." It must not fire on a run where the first call timed out and the retry worked.

**(2) The overall gain.** 25% × 40 points = **10 points** across all runs.

**(3) A or B.** A, with 5 rescues and 1 regression, has P = 0.94, so accept it. B, with 6 and 3, has P = 0.83, so reject it. B has more rescues but weaker evidence.

**(4) Steps you cannot replay live.**

- Filing a ticket: write to a fake ticket store.
- Calling the live weather vendor: use a simulator, because the vendor's state has changed since the original run.

**(5) A whole new system prompt.** It acts from the first step, so there is no shared earlier part of the run to replay. Run the full paired suite.

Common slips: firing on any timeout, which punishes a normal retry, and quoting the 40-point local gain as the overall gain.

### Sources

- [Meng et al. — ASSAY: Testing Harness Edits Where the Agent Fails (preprint, 10 Dec 2026)](https://arxiv.org/abs/2612.17171)
- [Code linked from the paper](https://github.com/ymeng3/assay) — not run for these notes.

---

That lesson tested one harness edit where it acts. The next one steps back to ask how much harness changes buy across the published evidence.

[↑ Contents](#contents)

## 13.10 How much the harness matters

*Day 95 · 2026-12-25*

> **In short**
> - A review of 231 studies found a median gain of +12.2 points from a stronger model and +3.5 from a different harness, with a large gap between comparing existing harnesses (+0.2) and authors testing their own (+8.5).
> - Part of that gap can come from selection: try several versions, report the best, and the best looks better than it is.
> - Record model, harness, environment and evaluator with every score, compare at equal budget, and confirm a winner on tasks and trials that played no part in choosing it.

### The idea

A systematic review posted on 22 December (Radwan, Vasilakos and Raza; a preprint, not peer reviewed) covers 231 studies. It separates four things behind any agent score:

- the **model**;
- the **harness**;
- the **environment**;
- the **evaluator**.

For each type of change, it takes the median gain within each study, then the median across studies.

- **Stronger model, same harness:** +12.2 points.
- **Different harness, same model:** +3.5 points.

The +3.5 hides a split:

- existing harnesses compared with each other: **+0.2**;
- authors testing their own new harness against baselines: **+8.5**.

The authors warn that selection can inflate that second number: you try several versions and report the best.

![A bar chart of median gains in points: stronger model, same harness +12.2; different harness, same model +3.5; within that, existing harnesses compared with each other +0.2 and authors' own new harness against baselines +8.5.](../diagrams/harness-gain-medians.svg)

*Figure: unweighted medians over different benchmarks, so they show direction and typical size, not precise effects.*

**Is the model all that matters?** No. In 81 studies that varied both, the best model changed with the harness in 53%. That test is generous, since one reversal in any result column counts. On a stricter count, 19% of model pairs swapped places. "Which model is best?" has no full answer until you name the harness.

**Gains often cost money.** About 55% of the improvements came with a higher running cost. A harness that retries three times may be buying its score, not earning it.

**One pattern fits the course.** Checking work by running tests or code had a median gain of +5.9 points. Agents reviewing their own output had +0.1. These come from different studies, so read it as a hint, not a ranking.

### An example

**Picking the luckiest score.** In a simulation, take a baseline and eight prompt variants that are all exactly as good as it. Score each on 22 tasks, with 5 trials per task. On average, the best variant looks **5.6 points better**. Run that winner again on fresh trials and the gain is about zero. Nothing improved; you picked the luckiest score.

### Where it lives in the harness

Layer 6 (feedback and evals). It changes how you record and compare versions, not how the agent runs.

### Common mistakes

The review suggests three habits:

- Record all four factors with every score.
- Compare versions at equal budget.
- Confirm a winner on tasks and trials that played no part in choosing it.

The common mistake is reading "+3.5" as the value of your own harness work. These are unweighted medians over different benchmarks, and the authors say they show direction and typical size, not precise effects.

They also say little about safety: only 1 of the 42 studies that used sandboxing varied it. The investigator's provenance guard and approval step are there to stop bad tickets, which a success score may not show.

### Try it

*10–15 min. Invented numbers.*

1. Success rates: model X scores 62% on harness 1 and 66% on harness 2. Model Y scores 64% and 63%. Compute the average model effect, the average harness effect, and how much more X gains from harness 2 than Y does. Which model is "best"?
2. Your new harness scores 71% at $0.90 per run. The old one scores 66% at $0.40. Compute the cost per success for each. What fair comparison would you run next?
3. You tried eight prompt variants on 22 tasks, and the best gained 5 points. What do you conclude, and what is the next step?
4. Write a six-line record for the investigator's last evaluation: model, harness, environment, evaluator, protocol, results. Which line is hardest to fill in?
5. A forecasting team tests 20 feature sets on one validation year and reports the best. Which of this lesson's problems is this, and what is the fix?

### Worked answer

*Answer coming in the next brief.*

### Sources

- [Radwan, Vasilakos and Raza — Harness-Aware Evaluation of LLM Agents (preprint, version 2, Dec 2026)](https://www.preprints.org/manuscript/202609.2140)
- [Project page (Vector Institute)](https://vectorinstitute.github.io/harness-aware-evaluation/)

---

*Week 14 review coming soon.*
