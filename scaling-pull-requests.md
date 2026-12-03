# Playbook: scaling pull requests with coding agents

A short, living guide to getting more pull requests (PRs; GitLab calls them merge requests) merged when a team writes code with AI agents. It draws on what the frontier labs have published about their own work, and fits it to teams with tighter rules than theirs: client data the AI may not see, reviewers who are still learning, and results that go to outsiders.

> **In short**
> - Once a team uses coding agents, PRs are mostly slowed by waiting (for a review, or as drafts), not by writing.
> - The labs cut the wait by putting an AI review in front of every PR, so a person only reads code that's already in good shape.
> - Measure first, then take the cheap habits: an AI first pass by the author, evidence for agent-written code, and a weekly look at drafts.

## Contents

- [1. Measure first](#1-measure-first)
- [2. The practices](#2-the-practices)
- [3. Fit it to the team](#3-fit-it-to-the-team)
- [4. One PR, end to end](#4-one-pr-end-to-end)
- [5. Starter kit](#5-starter-kit)
- [6. Where it's been used](#6-where-its-been-used)
- [7. Keeping it alive](#7-keeping-it-alive)
- [Sources](#sources)

## 1. Measure first

Before changing a habit, find out where PR time goes. Five numbers are enough:

- **Time from opening to merge**, at the quarter, half, three-quarter and nine-in-ten marks. It shows whether most PRs are quick and a few are stuck, or all are slow.
- **PRs merged per month.** Is throughput rising, flat or falling?
- **Open PRs, and how many are drafts.** How much work is in flight.
- **Age of open PRs.** Whether work is piling up.
- **Days since each draft's newest commit.** Which drafts are still being worked on.

On GitHub, the `gh` command-line tool and a few lines of Python give the first two. Run it inside the repo. It reads every closed PR, page by page, and keeps the merged ones, so the counts aren't cut off at a limit; on a busy repo that takes a while:

```bash
gh api --paginate 'repos/{owner}/{repo}/pulls?state=closed&per_page=100' \
  --jq '.[] | select(.merged_at) | {createdAt: .created_at, mergedAt: .merged_at}' > merged.jsonl
python3 - <<'PY'
import json, datetime as dt
prs = [json.loads(line) for line in open("merged.jsonl") if line.strip()]
t = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
hrs = sorted((t(p["mergedAt"]) - t(p["createdAt"])).total_seconds() / 3600 for p in prs)
at = lambda f: round(hrs[int(len(hrs) * f)]) if hrs else "n/a"
print(len(prs), "merged; hours to merge at 25/50/75/90%:", at(.25), at(.5), at(.75), at(.9))
months = {}
for p in prs:
    months[p["mergedAt"][:7]] = months.get(p["mergedAt"][:7], 0) + 1
if months:  # every month from the first merge to the last, empty months as 0
    y, m = map(int, min(months).split("-"))
    while f"{y}-{m:02d}" <= max(months):
        print(f"{y}-{m:02d}", months.get(f"{y}-{m:02d}", 0))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
PY
```

The script reads the saved list and prints the four marks, then a count for every month from the first merge to the last, with empty months as 0. With no merged PRs yet, the marks read "n/a".

On GitLab, the same numbers come from the API. Open any page of the project while signed in, open the browser console, set `PATH` to the project's path, and paste this. It uses your own session, reads every page of results, and changes nothing:

```javascript
const PATH = 'group/subgroup/project';  // the project's path, as in its URL
const P = '/api/v4/projects/' + encodeURIComponent(PATH);
const get = u => fetch(P + u).then(r => r.json());
const getAll = async u => {  // follows the pages until one comes back short
  let all = [];
  for (let p = 1; ; p++) {
    const page = await get(u + '&per_page=100&page=' + p);
    all = all.concat(page);
    if (page.length < 100) return all;
  }
};
const merged = await getAll('/merge_requests?state=merged');
const hrs = merged.map(m => (new Date(m.merged_at) - new Date(m.created_at)) / 36e5).sort((a, b) => a - b);
const at = f => hrs.length ? Math.round(hrs[Math.floor(hrs.length * f)]) : 'n/a';
const byMonth = {};
merged.forEach(m => { const k = m.merged_at.slice(0, 7); byMonth[k] = (byMonth[k] || 0) + 1; });
const keys = Object.keys(byMonth).sort(), months = {};  // every month from the first merge to the last, empty months as 0
if (keys.length) {
  for (let d = new Date(keys[0] + '-01T00:00:00Z'); d.toISOString().slice(0, 7) <= keys.at(-1); d.setUTCMonth(d.getUTCMonth() + 1)) {
    months[d.toISOString().slice(0, 7)] = byMonth[d.toISOString().slice(0, 7)] || 0;
  }
}
const open = await getAll('/merge_requests?state=opened');
const drafts = [];
for (const m of open.filter(m => m.draft)) {
  const c = await get('/merge_requests/' + m.iid + '/commits?per_page=1');
  drafts.push({ mr: '!' + m.iid, daysSinceCommit: c.length ? Math.round((Date.now() - new Date(c[0].committed_date)) / 864e5) : null });
}
console.table({ merged: merged.length, quarterHrs: at(.25), halfHrs: at(.5), threeQuartersHrs: at(.75), nineInTenHrs: at(.9), open: open.length, drafts: drafts.length });
console.table(months);
console.table(drafts.sort((a, b) => b.daysSinceCommit - a.daysSinceCommit));
```

**Read it with care.** Time to merge includes time spent as a draft, so it doesn't separate "waiting for a reviewer" from "not finished yet". If that split matters, read each PR's events. Run it again a sprint after any change. With fewer than about 100 PRs, the comparison is a rough guide, not proof.

## 2. The practices

Eight practices come up again and again in what the labs have published. The first three are often in place already. Four to six are the cheap wins. Seven is each person's choice. Eight depends on the checks in [section 3](#3-fit-it-to-the-team).

| # | Practice | What to do | Why it helps |
|---|---|---|---|
| 1 | Plan before code | Explore and plan with the agent before it edits anything; keep the plan on the issue | An agent that jumps straight to code can solve the wrong problem |
| 2 | A short instructions file | A `CLAUDE.md` or `AGENTS.md` of about 100 lines: the hard rules, the commands, links to fuller docs | One long file crowds out the agent's context and goes stale |
| 3 | Checks that block and teach | Lint, type check and fast tests in CI, failing the pipeline; error messages that say how to fix the problem | Agents and new people fix their own mistakes before review |
| 4 | **An AI first pass by the author** | The author runs an AI review on their own branch before requesting review, then fixes, checks or answers each finding. People still review | Reviewers spend their time on judgment, not slips |
| 5 | **Evidence, not claims** | A PR with agent-written code shows the commands the agent ran and their output | The reviewer checks evidence instead of re-running everything |
| 6 | **Small PRs; drafts that don't linger** | About 400 changed lines at most, one change per PR; a weekly sweep of stale drafts | Small PRs get reviewed sooner and conflict less |
| 7 | Several agents in parallel | One task per agent, each in its own git worktree (a second checkout of the same repo, on its own branch) | More work in flight per person |
| 8 | Agents take over review and cleanup | Scheduled agents open small fix-up PRs; agents review each other; in the extreme, agents merge their own PRs | Fewer people needed per PR |

Where each one comes from:

- **1 and 5:** Anthropic's best-practices guide recommends exploring and planning before code, and asking the agent for evidence (test output, commands, screenshots) rather than a claim of success.
- **2, 3 and 8:** OpenAI's harness-engineering team keeps its agent instructions to about 100 lines that point to a docs folder, writes linter errors that explain the fix, and has moved most review to agent-to-agent.
- **4:** OpenAI reviews every PR automatically, and many of its engineers run a review command before they push. Boris Cherny, who created Claude Code, describes the result: by the time a person reads a PR, the code is already in good shape.
- **7:** Cherny runs about five local sessions, each in its own worktree, plus more on the web.

## 3. Fit it to the team

The labs' examples assume a team that owns its data, reviews only to ship, and answers to itself. Answer these four questions at the start of a project, and again when an answer changes.

| Question | If yes | Practices it limits |
|---|---|---|
| **Is there data the AI may not see?** Client data, a licence, personal data, a region it must stay in | AI tools read the git checkout only, from a machine with no data mounted or staged. Agents check their work on fake paths or invented inputs; real runs stay with people. Check that nothing committed (a data folder, notebook outputs) comes from that data | 4, 5 and 8 allowed on code only |
| **Do reviewers learn by reviewing?** Trainees, new joiners, a rotation | Keep the human reviews. The AI first pass helps the author; it doesn't replace the reviewer. The last reviewer reads the diff, not just the AI's notes | 8: no agent-only review |
| **Do results go to outsiders?** Scores, reports, a delivered model | A person who can defend each claim reviews what it rests on. Route those paths to an owner with CODEOWNERS | 8: no agent self-merge there |
| **Is there less than about a month left?** | Take only habits 4–6. Write the rest into the handover as advice | 8, and AI review in CI |

**AI review in CI** (practice 4, run automatically on every PR) is the next step once the habit works by hand. Before adding it, settle three things: where the model runs and whether that meets the data rules; how the job gets the API key; and that the CI runner's checkout holds none of the restricted data.

The key needs care on GitLab. A protected variable reaches a merge request pipeline only when both its branches are protected, both are in the same project, the person who starts it can push or merge to the target branch, and a project setting allows it. Pipelines from forks never get it.

Ordinary feature branches aren't protected, so a review job on them can't read a protected key. Choose where the key lives as part of choosing the job: a job that runs only where the key is safe, or none. Where no such job exists, keep the AI first pass by hand.

**API details**

| What | Value |
|---|---|
| GitLab setting | Settings > CI/CD > Variables > "Allow merge request pipelines to access protected variables and runners" (Maintainer or Owner) |
| Conditions | Source and target branches protected; same project; the person starting the pipeline has push or merge access to the target branch; never from forks |

## 4. One PR, end to end

![A PR's eight steps, top to bottom: issue, plan, agent codes with checks and evidence, AI first pass on your own branch, open the PR, first review, second review, merge on green CI. Owner review joins from step 5 for owner paths only.](diagrams/pr-flow-ai-first-pass.svg)

*Figure: only step 4, and the evidence in step 3, are new on most teams. Drop step 6 where one review is the rule.*

1. **Issue.** The task is on an issue. Branch off `main`, or one worktree per agent if you run several.
2. **Plan.** The agent reads the code, tests and decision records without editing anything. You check its plan against the issue and note it there.
3. **Agent codes.** It makes the change, runs the checks, and keeps the commands and output for the PR. A run that needs real data is done by a person.
4. **AI first pass.** Run the AI review on your own branch. Fix each finding you can confirm, check each one you can't, and answer in the PR any you disagree with.
5. **Open the PR.** Fill the template. Open it with no reviewers, so code-owner assignment can add the owner where it's set up ([section 5](#5-starter-kit)); otherwise add the owner yourself. Then add your reviewer.
6. **First review.** A peer reads it and verifies any AI notes they rely on.
7. **Second review.** The second reviewer reads the diff and approves.
8. **Merge** on green CI. A PR on an owner path waits for the owner's review first.

## 5. Starter kit

Copy these into a new project and adjust the commands.

**`CLAUDE.md`, under "Before opening a PR":**

```markdown
- Run the AI review on your own branch, from a machine with no restricted data, before you
  request review. Fix each finding you can confirm, check each one you can't, and answer in the
  PR any you disagree with. It is a first pass for you, not the review: people still review.
- Code an agent wrote or changed: paste its evidence under **Testing** in the PR, meaning the
  commands it ran and their output (the checks, plus a fake path or tests on invented inputs).
  Real runs on restricted data are done by a person.
```

**The PR template:**

```markdown
## Testing

- [ ] Checks green locally
- [ ] Code an agent wrote or changed: the commands it ran and their output are pasted here
      (fake paths or invented inputs only)

## Checklist

- [ ] **AI first pass on your own branch**: run before requesting review; each finding
      fixed, checked, or answered in this PR
- [ ] Reviewers: open the PR with no reviewer first, so code-owner assignment can add the owner;
      if it isn't set up, add the owner yourself
```

**The AI review itself.** A review skill or prompt that drafts comments a person must verify. Each finding gives its place (`path:line`), the claim in one sentence, the evidence, and whether it was checked or still needs checking. On a team with restricted data, it refuses to run where that data is mounted or staged. Give it a short "reviewing your own branch" mode: the reader is the author, and nothing is posted.

**`CODEOWNERS`: routing, not gating.** List the paths that need an owner's eye: dependencies, CI, shared config, decision records, the agent's own instructions and skills. Leave "require code-owner approval" off, so no path is blocked while the owner is away.

On GitLab, a `CODEOWNERS` file alone doesn't add owners as reviewers. A Maintainer has to turn on automatic code-owner assignment in the project's merge request settings, and only some plans and versions have it (below). Once it's on, GitLab adds the matching owners when a PR is opened ready, or a draft is marked ready, but skips it if the PR already has a reviewer.

So open the PR with no reviewer first. Where the setting isn't available, the author adds the owner by hand.

**API details**

| What | Value |
|---|---|
| GitLab setting | Settings > Merge requests > Automatic reviewer assignment > "Automatically assign all code owners as reviewers" (Maintainer or Owner) |
| Plans | Premium and Ultimate, on GitLab.com, Self-Managed and Dedicated |
| Versions | 18.10 behind the `auto_assign_code_owner_reviewers` feature flag (off by default); generally available in 19.1 |
| Skipped when | The PR is a draft; it already has a reviewer; no owner matches the changed files; the author can't set merge request metadata |

**The weekly draft sweep.** Each Monday, list drafts whose newest commit is 7 or more days old (the GitLab snippet in [section 1](#1-measure-first) does this). Ask each author to merge, close, or add one line saying why it waits. Write the rule down where the team plans its work, so it isn't a surprise.

## 6. Where it's been used

Add a row when a team takes up these habits, and fill in the result a sprint later.

| Team | Started | Habits | Result | Notes |
|---|---|---|---|---|
| A machine-learning project with client data that must stay in one region, trainee reviewers and a client handover | December 2026 | 4, 5, 6 | Due a sprint later | Two human reviews kept; AI review in CI and cleanup agents left as handover advice |

## 7. Keeping it alive

- **After a sprint on a team that uses it:** measure again and fill in the result above.
- **When a habit doesn't work:** say why in the Notes column. A habit dropped with a reason is worth as much as one that worked.
- **When the labs publish something new:** add it to the sources. Change a practice only if the new source shows something a team can test.
- **Twice a year:** reread [section 3](#3-fit-it-to-the-team). Tools and data rules change.

## Sources

- OpenAI, [Harness engineering](https://openai.com/index/harness-engineering/): the loop from prompt to merge, agent-to-agent review, the repo layout.
- OpenAI, [Scaling code verification](https://alignment.openai.com/scaling-code-verification/): every PR reviewed automatically; a review command before push.
- Anthropic, [Claude Code best practices](https://code.claude.com/docs/en/best-practices): explore, plan, code, commit; ask for evidence, not claims.
- Anthropic, [Understand Claude Code's impact with contribution metrics](https://claude.com/blog/contribution-metrics): 67% more PRs merged per engineer per day as adoption grew.
- InfoQ, [Inside the development workflow of Claude Code's creator](https://www.infoq.com/news/2026/01/claude-code-creator-workflow): Boris Cherny's parallel sessions, verification, and code in good shape before review.
- GitLab, [Automatic reviewer assignment](https://docs.gitlab.com/user/project/merge_requests/reviews/automatic_reviewer_assignment/): the code-owner setting, its plans, versions and skip conditions.
- GitLab, [Merge request pipelines](https://docs.gitlab.com/ci/pipelines/merge_request_pipelines/): when these pipelines can use protected variables.
- Mitchell Hashimoto, [Vibing a non-trivial Ghostty feature](https://mitchellh.com/writing/non-trivial-vibing): a session-by-session worked example, from plan to cleanup.
