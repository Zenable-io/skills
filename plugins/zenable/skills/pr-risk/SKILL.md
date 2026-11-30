---
name: pr-risk
description: Work with Zenable's pull request (GitHub PR) or merge request (GitLab MR) risk levels — flag a PR/MR whose level is wrong and record it as an eval case so Zenable scores the settings and proposes a fix, or read the risk settings with the user and talk through edits (disable or reword a rubric dimension, add their own scenarios or context to it, change weights, floors or level thresholds), warning them before a change that nothing tests or that lowers risk while the risk-based bypass is on, and applying it only once they agree. Use this skill whenever the user disagrees with a PR or MR risk level, says something like "this merged as low, it should have been high", asks why a PR got its risk level, wants to set up, review or change the risk settings or rubric, is onboarding, says what level a kind of change should get, or invokes `/zenable:pr-risk`.
---

# PR risk

Help the user get risk levels they agree with. There are two paths:

- **Flag a PR/MR.** Explain why it got its level and record the user's
  feedback as an eval case. Zenable scores the current settings against every
  case on the profile, and when one weight or floor change fixes the feedback
  without breaking another case, puts a proposal in **Settings >
  Configuration**.
- **Edit the settings.** Read the profile's risk settings with the user, talk
  through what they want different, draft the edit, warn them about anything
  that could hurt them, and apply it once they say yes.

Your main job on either path is to stop the user from hurting themselves: say
plainly when a change is untested, moves levels they did not mean to move, or
lets risky PRs/MRs merge with less review.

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

- The user named a PR/MR, or disagrees with one: follow "Flag a PR/MR".
- The user wants to set up, review or change the risk settings, is onboarding,
  or says what level a kind of change should get: follow "Edit the settings".

## Flag a PR/MR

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

Show the user the latest assessment: its level, composite score, score for
each dimension, worst file, any floor that applied, and any merge the
risk-based bypass executed on it. Compare its commit with the PR/MR head. If
they differ, say which commit was assessed and that the newest commit has not
been. On GitHub, also report the `Zenable Risk Assessment` check from
`statusCheckRollup`.

If the user has not said which level they expected and why, ask now. If they
are happy with the level, stop here.

### 3. Explain

Call `get_pr_risk_eval_suite` with `repository_url`, `change_ref`, and
optionally `coverage_run_id` (default: the newest run). It costs 10 credits.
It returns the run's `recorded_grading` (rubric with weights, PR facts,
per-file scores, `floor_metric_values`) and the profile's eval suite (cases,
the latest scoring run, the latest comparison, and any pending proposal).

Show the user which file was worst, which dimensions scored highest in it, and
which weights and floors set the level. If the suite already holds feedback on
this run, or a pending proposal fixes it, say so and offer to accept that
proposal (see "Accept a proposal") instead of adding more.

### 4. Act on it

Offer the user both, and do what they choose:

- **Record feedback** (see "Record feedback"). Best when they are unsure which
  setting is wrong: Zenable searches for a change that breaks no other case.
- **Edit the settings** (see "Edit the settings"). Best when the fix is clear.
  Record the feedback as well, so this PR/MR keeps checking future changes.

## Edit the settings

### 1. Read them

1. **Find the profile.** For a PR/MR, use the profile its eval suite names,
   since that profile governed the run. Otherwise, or if it names none,
   resolve the profile a repository uses now:
   `zenable api config-profiles list-resolve --repo <owner/repo> --json` (omit
   `--repo` for the tenant default).
2. **Read it in full:** `zenable api config-profiles get --profile-id <id> --json`.
   The risk settings are `config.pr_reviews.risk`. Note the profile's
   `parent_id`.
3. **Find who it affects:**
   `zenable api config-profiles list-usage --profile-id <id> --json`. Every
   repository listed gets the change.
4. **Read the eval cases:**
   `zenable api pr-risk list-evals-cases --config-profile-parent-id <parent_id> --json`.
   The cases with strategy `feedback` are PRs/MRs someone said Zenable got
   wrong, with the level they expected and why. The others are generated
   variants of those.

### 2. Talk it through

Show the user the risk settings in plain terms:

- **Rubric:** each enabled dimension's name, weight, and one line on what it
  scores. `rubric_overrides` null means the built-in rubric is in use.
- **Level thresholds:** the composite score (0 to 10) where medium, high and
  critical start.
- **Floors:** each one's name, what it matches, and its minimum level.
- **Risk-based bypass:** `pr_risk_based_bypass.max_risk`. Anything other than
  `never` means the Zenable app merges a PR/MR at or below that level for its
  author when they signal they want it merged, without the usual merge rules.

Ask what they want different. Let them answer in their own words, including
changes no PR/MR has hit yet, such as "migrations should always be high" or
"we don't care about test coverage". Match each one to the setting that fits:

- A kind of file, a path, a size or a finding count that should never be
  below a level: a **floor**. Before drafting one for paths, list the tenant's
  sensitive file sets (`zenable api sensitive-file-sets list --json`); one may
  already cover them.
- A dimension they don't care about: **disable** it, or lower its weight.
- A dimension that misses what they care about: **reword** its description, or
  add their scenarios and context to it as examples. The description is the
  instruction Zenable's grader scores against, up to 4096 characters.
- A concern no dimension covers: **add** a dimension. At most six may be
  enabled, so disable one first if six are.
- One dimension that should count more or less than the others: a **weight**
  (1 to 100).
- Everything lands too high or too low: **level thresholds**. Suggest this
  last; it moves every level on every PR/MR.

### 3. Draft the edit

Change `config.pr_reviews.risk` only.

- **Floors:** copy the shape of an existing floor. A leaf (`"type": "rule"`)
  holds a `rule` with exactly one of `condition` (a `metric`, `operator` and
  `threshold`, for example `total_loc_changed` `at_least` `1000`), `scope` (for
  example `{"scope_type": "path_pattern", "values": ["db/migrations/**"]}`) or
  `sensitive_files` (a `sensitive_file_set_id`). Combine leaves with an
  `"type": "operation"` node whose `operator` is `and`, `or` or `not`. Give each
  new floor a short `name`. At most 20 floors.
- **Rubric:** `rubric_overrides` is the full list of dimensions, each with
  `name`, `description`, `weight` and `enabled`. Keep a disabled dimension in
  the list rather than deleting it, so it can be turned back on. Copy every
  dimension the user did not ask to change exactly as it is.
  - If `rubric_overrides` is null, editing any dimension means supplying all
    of them. Copy the built-in dimensions word for word from the
    `recorded_grading.rubric` of a recent run (`get_pr_risk_eval_suite`, 10
    credits), with `enabled: true`, then make the edit. Never write a built-in
    dimension from memory or paraphrase one.
  - Keep a dimension's `name` when you reword it. A new name is a new
    dimension.
- **Level thresholds:** `medium`, `high` and `critical`, ascending.
- Leave every other setting as it is.

### 4. Check for foot-guns

Before showing the draft, check each of these and say every one that applies,
in plain words:

- **Nothing tests it.** Compare the change with the feedback cases. If no case
  is a PR/MR this change is meant to fix, Zenable has no way to tell whether it
  works or what it breaks. Ask the user for an example PR/MR that Zenable got
  wrong in the way this change fixes. Offer to find one: search merged
  PRs/MRs (`gh pr list --state merged --search "<words>"` or
  `glab mr list --merged --search "<words>"`), then confirm Zenable assessed it
  (see "Read the record"). Record it as feedback first (see "Record
  feedback"), so every eval run checks it. If the example already gets the
  level the user wants, tell them; the change may not be needed. If they want
  to go ahead without an example, say the change is untested and continue
  only on their explicit yes.
- **It moves other cases.** For each feedback case, say whether the change
  could move it. A floor moves a case only if that PR/MR matches it; check the
  PR/MR's files with `gh` or `glab` when a path matters. Weight, rubric and
  threshold changes can move any case: say which ones might move, and don't
  guess their new levels.
- **It lowers risk while the bypass is on.** If `max_risk` is not `never`,
  anything that can lower a level (a lower weight, a disabled or narrowed
  dimension, a removed floor, a higher threshold) can let PRs/MRs that used to
  need review merge without it. Name the levels at risk.
- **It changes what the grader reads.** Rewording, adding or renaming a
  dimension changes the text Zenable scores every PR/MR against, so levels can
  shift on changes unrelated to the user's example. The next eval run grades
  the cases again with the new wording.
- **It reaches other repositories.** Name every repository from the profile's
  usage, not only the one the user asked about.

### 5. Show it and apply

Show the draft as a before and after of the risk settings only, with the
profile name, the repositories it affects, and every warning from step 4. Ask
for an explicit yes. Then:

1. Run `zenable auth can-i settings:manage` (see "Pre-flight").
2. The update replaces the whole `config`, so send the complete `config` you
   read with only your edit in it, never a fragment:

   ```bash
   zenable api config-profiles update --profile-id <id> --body-file <file> --json
   ```

   with `{"config": <the full config>}` in the file. Write the file outside the
   repository, and delete it afterwards.
3. Read the profile again and check that only the risk settings you drafted
   changed. If the response says the change is waiting for approval, report
   that instead and stop.

A validation error means the draft is wrong: show the user the error, fix the
draft, and ask again before retrying.

Tell the user that the change applies from the next assessment, and that the
next scheduled eval run scores the new settings against every case. They can
check the result later with
`zenable api pr-risk list-evals-summary --config-profile-parent-id <parent_id> --json`
or under **Evaluations > PR risk**.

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

## Caveats

Say these plainly when they apply:

- Only runs graded since Zenable started recording grading inputs can be
  read. Older runs return a capture error.
- A settings change applies from the next assessment; it does not change
  levels already published.
- Floors on finding counts only fire after a review has run; size and path
  floors apply from the diff alone.
- Zenable's own proposals change only weights, enabled dimensions and floors.
  Rewording, new dimensions and thresholds come only from edits like these.
