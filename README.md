# Zenable Skills

Zenable enforces your organization's coding standards — the requirements your
team decided on — against the code AI agents write, as they write it. Teams
adopt AI coding agents at full speed and stay audit-ready, and developers keep
whatever IDE or agent they already use.

You describe a standard once as a plain-English requirement. Zenable enforces it
with a mix of deterministic static analysis and AI review, and records every
finding — a durable account of what was actually checked, not a claim that an
agent looked.

This repository is the home for Zenable's developer-side integrations: the agent
plugin — which ships as both a Claude Code plugin and a portable
[Agent Plugins 1.0](https://agent-plugins.org/) package — plus a pre-commit hook
and drop-in configuration for plenty of different agentic IDEs.
Your requirements travel with you across all of them.

> **This README is the quick, self-contained tour.** Full product documentation
> lives at **[zenable.app/docs](https://www.zenable.app/docs)** — each section
> below links to the relevant deep dive.

## How it works

You describe a standard once in plain English; Zenable turns it into automated
verifier rules — a mix of deterministic static analysis and AI review — that enforce
it everywhere your code moves: in the editor as your agent writes, and again in
pre-commit and CI. The payoff:

- **Adopt AI at full speed, stay audit-ready** — every finding is recorded on
  the exact file and line and attributed to the requirement behind it: the
  evidence an audit asks for, not a claim that an agent looked.
- **Fixed in the same turn** — violations feed straight back to the coding agent
  as it works, so they're resolved before they land.
- **No cost, no friction** — deterministic checks are pre-fetched and run
  locally, adding effectively no wall-clock time and no inference cost, with no
  change to the IDE or agent your developers already use.

Over time Zenable learns from the signals your team already produces — fixes, PR
activity, agent and human feedback, false positives — and proposes improvements
to the requirements and verifier rules themselves. Those proposals are governed by
policies you set, with a human kept in the loop wherever you require one.

Deep dive: [How Zenable works](https://www.zenable.app/docs/how-it-works) ·
[Requirements & verifier rules](https://www.zenable.app/docs/requirements-and-verifier-rules)

## Integrations

Each integration below is a self-contained setup. Pick the ones that match your
workflow — they layer cleanly (in-editor + pre-commit + CI is a common combo)
and enforce the same requirements no matter which you use, with nothing to
reconfigure when your team adopts a new tool.

### Claude Code plugin

> **Renamed:** the plugin was `z` before this release. Commands moved from `/z:<name>` to
> `/zenable:<name>`. Existing users may need to run `/plugin install zenable@zenable` once;
> Claude Code then updates user, project, and local settings. Admins must update
> `enabledPlugins` in managed settings themselves.

Install the plugin from this repo's marketplace:

```bash
/plugin marketplace add Zenable-io/skills
/plugin install zenable@zenable
```

**Team setup** — commit this to `.claude/settings.json` so everyone gets it:

```json
{
  "extraKnownMarketplaces": {
    "zenable": {
      "source": {"source": "github", "repo": "Zenable-io/skills"}
    }
  },
  "enabledPlugins": {"zenable@zenable": true}
}
```

Install the `zenable` CLI from [cli.zenable.app](https://cli.zenable.app); the
[setup docs](https://www.zenable.app/docs/integrations/mcp/getting-started) have
the details. Once it is installed, the plugin wires the post-edit hooks for you at the
start of each session. If it is missing, Claude asks before installing it. What you get:

- **Hooks** — automatic verifier rule review after each file edit. Violations are
  returned to the agent to fix in place.
- **Skills** — thirteen of them, all invocable as `/zenable:<name>`. **`/zenable:review`**
  for autonomous, requirement-aware code review; **`/zenable:setup`** to onboard a
  codebase by turning the standards you've already written down into scoped
  Zenable requirements; **`/zenable:assessment`** to assess a codebase against
  all of those requirements, a subset, or just one, and produce a deliverable report; **`/zenable:triage`** to address
  unresolved Zenable review comments on the current PR/MR; **`/zenable:pr-metrics`**
  to render your organization's PR delivery history before and after Zenable
  as a local report; **`/zenable:pr-risk`** to flag a PR/MR whose risk level is wrong,
  or talk through and edit the risk settings with a warning before any change
  that nothing tests or that lowers risk while the risk-based bypass is on; **`/zenable:state-machines`** to find the state machines hiding
  in status fields and flags, show where they get stuck or reach impossible
  states, and propose the rules they must follow as requirements;
  **`/zenable:diagram`** to draw a flow from the code, or what a change does to it, as
  a diagram anyone can read at a glance; plus
  `/zenable:debug`, `/zenable:doublecheck`, `/zenable:rebase`, `/zenable:prfeedback`, and
  `/zenable:researchbranch`.
- **CLI** — the local engine behind the hooks and skills, running deterministic,
  token-free verifier rule checks.
- **MCP** — full platform access for your agent: your requirements, verifier rules,
  and findings, agent observability, how your requirements and verifier rules
  improve over time, and configuring the platform itself. Connect it with one
  command:

  ```bash
  zenable install mcp claude-code
  ```

Deep dive: [Claude Code integration](https://www.zenable.app/docs/integrations/mcp/ide/claude-code)

### Agent Plugins

The same package is also a portable
[Agent Plugins 1.0](https://agent-plugins.org/specification) plugin, so clients
that implement the spec load the identical thirteen skills with no Zenable-specific
glue. Install it through the client's own plugin flow, adding
`Zenable-io/skills` as a marketplace and then installing `zenable@zenable`.

### Skills CLI

To drop just the skills into any agent the
[`skills` CLI](https://github.com/vercel-labs/skills) supports — Claude Code,
Cursor, Codex, OpenCode, and dozens more — point it at this repo:

```bash
npx skills add Zenable-io/skills                    # pick skills and agents interactively
npx skills add Zenable-io/skills --skill triage     # install one skill
npx skills add Zenable-io/skills --list             # see what's available
```

Skills installed this way are invoked by their bare name (`/triage` rather than
`/zenable:triage`) and don't include the plugin's post-edit hooks — use the plugin, or
`zenable install`, for automatic review on every edit.

### Other AI editors

The same guardrails — remote MCP plus an automatic post-edit review — work
across Cursor, VS Code, Codex, GitHub Copilot CLI, and many more. Install the
Zenable CLI, then let it write each editor's config:

```bash
curl -fsSL https://cli.zenable.app/install.sh | bash

zenable install cursor      # or: codex, vscode, copilot, amp, auggie,
zenable install codex        # antigravity, kiro, goose, devin-desktop, …
zenable install              # auto-detect every installed editor
```

The CLI writes the MCP server config — handling the required out-of-band login —
and, where the editor supports it, the post-edit hook into that editor's own
config files. Add `--project` to scope it to the current repo or `--dry-run` to
preview. Run `zenable install --help` for the full list of supported editors.

Deep dive: [MCP getting started](https://www.zenable.app/docs/integrations/mcp/getting-started) ·
[Zenable CLI reference](https://www.zenable.app/docs/integrations/zenable/commands)

### Pre-commit

Catch violations before they're committed. Install the Zenable CLI first:

```bash
curl -fsSL https://cli.zenable.app/install.sh | bash
```

Then add the hook to `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/Zenable-io/skills
    rev: v5 # Consider `pre-commit autoupdate --freeze` to safely lock and maintain this
    hooks:
      - id: zenable-check
```

Deep dive: [Pre-commit setup](https://www.zenable.app/docs/integrations/pre-commit/getting-started)

## Documentation

Everything below redirects to [docs.zenable.io](https://docs.zenable.io):

- [Zenable docs home](https://www.zenable.app/docs)
- [How it works](https://www.zenable.app/docs/how-it-works)
- [Requirements & verifier rules](https://www.zenable.app/docs/requirements-and-verifier-rules)
- [MCP getting started](https://www.zenable.app/docs/integrations/mcp/getting-started)
- [Claude Code integration](https://www.zenable.app/docs/integrations/mcp/ide/claude-code)
- [Pre-commit setup](https://www.zenable.app/docs/integrations/pre-commit/getting-started)
- [GitLab reviewer](https://www.zenable.app/docs/integrations/vcs-reviewers/gitlab) ·
  [GitHub reviewer](https://www.zenable.app/docs/integrations/vcs-reviewers/github)
- [Zenable CLI reference](https://www.zenable.app/docs/integrations/zenable/commands)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, commit
conventions, and release process.

This project uses [Conventional Commits](https://www.conventionalcommits.org/)
and automated semantic versioning.

## Support

- **Issues:** [GitHub Issues](https://github.com/Zenable-io/skills/issues)
- **Website:** [zenable.io](https://zenable.io)
