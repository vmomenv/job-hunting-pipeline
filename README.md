# job-hunting-pipeline

A portable skill for multi-platform job scanning, daily archiving, recommendation grading, queued applications, and dry-run verification.

## Install / reuse

This is a standard `SKILL.md` skill folder. Copy or symlink it into your harness's skills directory. Set `SKILL_REPO` to this repo path, for example:

```sh
# Cross-runtime agents that read ~/.agents/skills
ln -s "$SKILL_REPO" ~/.agents/skills/job-hunting-pipeline
# Claude Code
ln -s "$SKILL_REPO" ~/.claude/skills/job-hunting-pipeline
# OpenCode / WorkBuddy: copy or symlink into the harness's configured skills directory
```

Then ask the agent to use the `job-hunting-pipeline` skill. The skill is deliberately self-contained and contains no personal profile data.

## Usage in a job workspace

```sh
export JOB_HOME=/path/to/job-workspace
export JOB_TMP=/tmp/job-scan
cp "$SKILL_REPO/config.example.json" "$JOB_HOME/config.json"
python3 scripts/build_job_archive.py <YYYY-MM-DD>
python3 scripts/apply_tracker.py pending --limit 10
python3 scripts/apply_tracker.py mark "<job_key>" --status applied --note "..."
```

## What is inside

- `SKILL.md` — entry point and when-to-use.
- `references/` — workflow, platform quirks/throttling, scheduling, safety/dry-run.
- `scripts/` — config-aware archive builder, scoring/grading rules, application tracker, and platform collector adapters.
- `templates/` — English resume, daily report, dry-run report.
- `config.example.json` — cities, salary floors, platforms, query keywords, daily limit.

## Quality checks

```sh
python3 tests/smoke_test.py
```

The smoke test uses a temporary workspace (no network, no personal data) to check:
- skill frontmatter / no PII;
- build archive + grades + anonymous-company display + degree route;
- pending queue, mark applied, dedupe, stats;
- Liepin `/a/` vs `/job/19...` URL mapping.

## Boundaries

- No personal data, phone/email, or candidate facts are stored here.
- Automated applying must stay behind a one-job-per-platform dry-run and human confirmation; stop on captcha/risk/login failures.
- Platform selectors and APIs change; always re-verify with a dry-run for a new date/platform.
