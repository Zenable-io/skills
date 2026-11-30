---
name: pr-risk
description: Tune Zenable's pull request (GitHub PR) or merge request (GitLab MR) risk levels — explain why a PR/MR got its level, have the user rate real or described scenarios to calibrate the risk settings (including during onboarding, before any PR has hit the case), record disagreements as eval cases so Zenable scores the settings and proposes a fix, and draft a risk setting change (rubric weights, enabled dimensions, risk floors) that is applied only once the user agrees. Use this skill whenever the user disagrees with a PR or MR risk level, says something like "this merged as low, it should have been high", asks why a PR got its risk level or which setting would change it, wants to calibrate or set up risk levels, says what level a kind of change should get, or invokes `/zenable:pr-risk`.
---

# PR risk tuning

Help the user get risk levels they agree with. Show them assessments or
scenarios, collect their ratings, and turn each disagreement into a change:
feedback that Zenable scores, or a drafted setting change that you apply once
they agree.

Prefer real assessed PRs/MRs: they become eval cases that keep scoring every
future setting change. Accept scenarios the user describes too, such as "a PR
that edits CODEOWNERS should be at least high". A described scenario can't
become an eval case, because a case needs a recorded grading, but it is often
the quickest way to draft a floor, especially during onboarding.

A change lands in one of two ways:

- **Feedback.** `add_pr_risk_eval_case` stores a rating on a real run as a
  labelled case on the config profile that governed it. Zenable generates
  variants of the PR/MR, scores the current settings against every case on
  the profile, and when one weight or floor change fixes the feedback without
  breaking another case, puts a proposal in **Settings > Configuration**.
- **Direct change.** You draft the edit to the profile's risk settings, show
  it, and apply it once the user says yes (see "Apply a setting change").

Approval flows are never bypassed. Accepting a proposal goes through any flow
that covers it, and so does any write that one covers. If a write comes back
waiting for approval, report that and stop. Never route a change another way to
avoid an approval, and never approve on anyone's behalf.

## Pre-flight

zenable CLI location: run `which zenable 2>/dev/null || echo "NOT INSTALLED"`

zenable CLI version: run `zenable version 2>/dev/null || echo "unavailable"`

If the CLI is not installed, ask the user for permission before installing
anything. If they approve, get the current install command for their operating
system from https://cli.zenable.app and run it, then re-run `zenable version`.

Findings access: run `zenable auth can-i findings:read 2>/dev/null; echo "exit code $?"`

Continue only on exit code 0. Exit code 1 means the account cannot read
findings: the user's role lacks access, or their plan does not include it.
Tell the user that and point them to the
[Zenable docs](https://docs.zenable.io/?utm_source=skill&utm_medium=pr-risk). For
any other code, the user is probably not signed in: ask them to run
`zenable login`.

Authenticated account: run `zenable auth whoami 2>&1 || echo "NOT AUTHENTICATED"`

Changing settings needs the `settings:manage` permission. Check it only when
you are about to apply a change:
`zenable auth can-i settings:manage 2>/dev/null; echo "exit code $?"`. On exit
code 1, record feedback instead, and tell the user that someone with that
permission has to apply the change.

### Zenable MCP

This skill uses the Zenable MCP tools `get_pr_risk_assessments`,
`get_pr_risk_eval_suite` and `add_pr_risk_eval_case`. In Claude Code they surface
as `mcp__zenable__*`; in other IDEs they appear under whatever prefix that IDE
uses. If they are absent, ask the user for permission, then connect the server
with `zenable install mcp claude-code` (run `zenable install mcp -h` for other
IDEs), or point them to the
[MCP setup docs](https://docs.zenable.io/integrations/mcp/getting-started?utm_source=skill&utm_medium=pr-risk).
Each of these tools also has a CLI command under `zenable api pr-risk`; run it
with `-h` to find the flags.

## Choose the path

- **One PR/MR.** The user named a PR/MR, or disagrees with one: follow
  "Review one PR/MR".
- **Calibrate.** The user wants to set up or check risk levels in general, is
  onboarding, or describes what a kind of change should get: follow
  "Calibrate with scenarios".

## Review one PR/MR

### 1. Identify it

If the user named a PR/MR by number or URL, use that one. Otherwise, look for
one open on the current branch:

```bash
gh pr view --json url,number,title,state,headRefOid,statusCheckRollup
# GitLab
glab mr view -F json
```

When one is found, show the user its number, title and URL, and ask whether
that is the PR/MR they mean. Wait for their answer. If there is none, or it is
the wrong one, ask which PR/MR they mean, then resolve it:

```bash
gh pr view <number|url> --json url,number,title,state,headRefOid,statusCheckRollup
# GitLab
glab mr view <number|url> -F json
```

- `repository_url` is the **base** repository web URL, for example
  `https://github.com/org/repo`, not a fork. Take it from the PR URL without
  `/pull/<n>`, or the MR `web_url` without `/-/merge_requests/<n>`.
- `change_ref` is the PR/MR number as a string, for example `"42"`.

### 2. Read the record

Call `get_pr_risk_assessments` with `repository_url` and `change_ref`, or run:

```bash
zenable api pr-risk list --view run --repository-url <url> --change-ref <n> --json
```

The CLI list defaults to the trailing 30 days. For an older PR/MR, add
`--start-date YYYY-MM-DD` (windows are at most 366 days).

For each run, read the level, the dimension scores, composite, floor level,
worst file, level thresholds, any merge the risk-based bypass executed on it,
and any existing feedback.

Show the user the latest assessment before going further: its level, composite
score, score for each dimension, worst file, and any floor that applied.
Compare its commit with the PR/MR head. If they differ, say which commit was
assessed and that the newest commit has not been. On GitHub, also report the
`Zenable Risk Assessment` check from `statusCheckRollup`.

If the user has not said which level they expected and why, ask now. If they
are happy with the level, stop here.

### 3. Explain

Call `get_pr_risk_eval_suite` with `repository_url`, `change_ref`, and
optionally `coverage_run_id` (default: the newest run). It costs 10 credits.
It returns:

- `recorded_grading`: grader path and model, rubric with weights, PR facts,
  per-file scores, `floor_metric_values`.
- The profile's eval suite: the cases and their labels, the latest scoring run
  with its exact agreement, the latest comparison (fixed, regressed,
  unchanged), and any pending proposal with its status.

From `recorded_grading`, show the user which file was worst, which dimensions
scored highest in it, and which weights and floors set the level. Level
thresholds are fixed; only weights, enabled dimensions and floors can move a
level. A floor is often the honest lever: it sets a minimum level from facts
about the change (`floor_metric_values`) rather than overriding the grader's
judgment.

If the suite already holds feedback on this run, or a pending proposal fixes
it, tell the user and offer to accept that proposal (see "Accept a proposal")
instead of adding more.

### 4. Change it

Offer the user both, and do what they choose:

- **Record feedback** (see "Record feedback"). Best when they are unsure which
  setting is wrong: Zenable searches for a change that breaks no other case.
- **Draft a change** (see "Apply a setting change"). Best when the fix is
  clear, for example a floor for a kind of file. Offer to record feedback as
  well, so the case keeps checking future changes.

## Calibrate with scenarios

### 1. Gather scenarios

Ask which repositories matter, then build a short set, about six, covering
every level.

**Real PRs/MRs first.** List recent assessments, newest per PR/MR:

```bash
zenable api pr-risk list --repository-url <url> --start-date YYYY-MM-DD --json
```

Run `zenable api pr-risk list -h` for the `--view`, `--risk-level` and sorting
flags. Pick across levels, and include any that merged through the risk-based
bypass. If there are few or none yet, rely on described scenarios.

**Described scenarios.** Ask the user for the changes they care about, including
ones that haven't happened yet: files or paths touched, size, what the change
does, and the level they expect. Suggest common ones when they are unsure:
CODEOWNERS or CI pipeline edits, database migrations, authentication or
permission code, infrastructure, dependency bumps, documentation only, very
large changes. Before drafting a floor for paths, list the tenant's sensitive
file sets (`zenable api sensitive-file-sets list --json`); one may already
cover them.

### 2. Rate them

Show one scenario at a time:

- **Real:** title and link, assessed level, the dimensions that scored highest,
  worst file, and any floor that applied.
- **Described:** what would decide its level today. Say which existing floors
  would match it and the lowest level they guarantee. Without a recorded
  grading you cannot say what the grader would score, so say so rather than
  guess.

Ask for **right**, **should be <level>**, or **skip**, and a one-line reason for
any disagreement. Keep a running list of the answers.

### 3. Propose the changes

Group the disagreements and draft the fewest setting changes that fix them:

- A kind of file or path that should never be below a level: a **floor**.
- A size or finding count that should raise the level: a **floor** on a metric.
- A dimension the user thinks counts too much or too little across several
  real PRs: a **weight** change, or disabling the dimension.

Check each draft against every rated scenario, not only the ones it fixes, and
show the user any it would change for the worse. Then, with their agreement:

- Record each real disagreement as feedback (see "Record feedback"). Say the
  total cost first: 10 credits per case.
- Apply the drafted changes (see "Apply a setting change").

## Record feedback

Ask the user for consent, then call `add_pr_risk_eval_case` with:

- `repository_url` and `change_ref`
- `coverage_run_id` (optional; default the newest run)
- `expected_level`: must differ from the recorded level; the tool refuses
  feedback that agrees with it
- `rationale`: at most 1024 characters; the user's one-sentence reason, plus
  the setting they think should change

It costs 10 credits per call. Each person has one label per run; giving
feedback again updates it. The result says a scoring run was queued: quote that
to the user, and tell them a proposal, if one comes, appears in **Settings >
Configuration** on the profile, with the cases and scores under
**Evaluations > PR risk**.

Without the MCP server, use `zenable api pr-risk create-evals-cases`; run it
with `-h` for the body. If it is missing, ask the user to run
`zenable self update` first.

## Accept a proposal

When the eval suite shows a pending proposal the user wants, show what it
changes, then on their yes:

```bash
zenable api config-proposals accept --proposal-id <id> --json
```

If the response says it is waiting for approval, tell the user the change has
not been applied yet and that the approvers decide; do not apply it another
way.

## Apply a setting change

1. **Find the profile.** For a real PR/MR, use the profile its eval suite
   names, since that profile governed the run. Otherwise, or if it names none,
   resolve the profile a repository uses now:
   `zenable api config-profiles list-resolve --repo <owner/repo> --json` (omit
   `--repo` for the tenant default).
2. **Read it in full:** `zenable api config-profiles get --profile-id <id> --json`.
   Find which repositories use it
   (`zenable api config-profiles list-usage --profile-id <id> --json`), because
   the change applies to all of them.
3. **Draft** the edit to `config.pr_reviews.risk` only:
   - `floors`: add or edit entries, copying the shape of an existing floor. A
     leaf (`"type": "rule"`) holds a `rule` with exactly one of `condition` (a
     `metric`, `operator` and `threshold`, for example `total_loc_changed`
     `at_least` `1000`), `scope` (for example
     `{"scope_type": "path_pattern", "values": ["db/migrations/**"]}`) or
     `sensitive_files` (a `sensitive_file_set_id`). Combine leaves with an
     `"type": "operation"` node whose `operator` is `and`, `or` or `not`. Give
     each new floor a short `name`.
   - `rubric_overrides`: change a dimension's `weight` (1 to 100) or `enabled`.
     Keep every dimension's `name` and `description` exactly as they are. If
     `rubric_overrides` is null, the built-in rubric is in use; prefer a floor,
     because overriding means supplying every dimension.
   - Leave `level_thresholds` and every other setting unchanged.
4. **Show the draft** as a before and after of the risk settings only, with the
   profile name, the repositories it affects, and which rated scenarios it
   changes. Ask for an explicit yes.
5. **Apply** on that yes. The update replaces the whole `config`, so send the
   complete `config` you read with only your edit in it, never a fragment:

   ```bash
   zenable api config-profiles update --profile-id <id> --body-file <file> --json
   ```

   with `{"config": <the full config>}` in the file. Write the file outside the
   repository, and delete it afterwards.
6. **Confirm.** Read the profile again and check that only the risk settings
   you drafted changed. If the response says the change is waiting for
   approval, report that instead and stop.

A validation error means the draft is wrong: show the user the error, fix the
draft, and ask again before retrying.

## Caveats

Say these plainly when they apply:

- Only runs graded since Zenable started recording grading inputs can be
  read. Older runs return a capture error.
- Floors evaluate against the metric values recorded at review time, not the
  PR/MR as it is now. A new floor applies from the next assessment; it does not
  change levels already published.
- Floors on finding counts only fire after a review has run; size and path
  floors apply from the diff alone.
