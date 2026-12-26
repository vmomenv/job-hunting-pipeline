---
name: job-hunting-pipeline
description: Use when needing to scan multiple job platforms on a schedule, archive and rank job posts, track applications, or run guarded daily job applications with dry-run checks.
---

# Job Hunting Pipeline

## Overview

A repeatable workflow for turning multi-platform job search results into a dated archive, transparent recommendation tiers, a persistent application queue, and guarded daily application runs.

Core principle: **scan first, archive deterministically, grade transparently, apply from a deduplicated queue, and verify with dry-run before enabling live submission.**

## When to Use

- Building or running a daily job scan across multiple platforms (Liepin, BOSS直聘, 智联招聘, LinkedIn, or similar).
- Archiving job posts by `date / platform / category` with salary, experience, company signals, and source URLs.
- Ranking jobs into actionable tiers (S/A/B/C) and tracking what was applied, skipped, or failed.
- Running a scheduled 07:00 scan and 10:00 apply job, including backfilling yesterday's un-applied queue.
- Preparing a browser/general-purpose agent to apply safely with a dry-run gate.

## Quick Reference

| Goal | Entry point |
|---|---|
| Configure paths, cities, salary floors | `config.example.json` → copy to `config.json` |
| Archive + grade jobs | `python3 scripts/build_job_archive.py <YYYY-MM-DD>` |
| Build/application queue from all dates | `python3 scripts/apply_tracker.py pending --limit 10` |
| Record an application result | `python3 scripts/apply_tracker.py mark <job_key> --status applied --note "..."` |
| Collection adapters | `scripts/collectors/` |
| Platform quirks and scheduling | `references/workflow.md`, `references/platform-notes.md`, `references/scheduling.md` |
| Safety, privacy, and dry-run | `references/safety-and-dry-run.md` |
| Resume/report templates | `templates/` |

## Minimal Workflow

1. Read `references/workflow.md` and copy `config.example.json` to `config.json`; set `JOB_HOME` or run from the job workspace root.
2. Collect today's posts into `<JOB_HOME>/岗位归档/_data/<date>/<platform>.json` using adapters or equivalent browser automation. Throttle platforms and stop on captcha / risk prompts.
3. Run `python3 scripts/build_job_archive.py <date>` to produce dated archives, recommendation summary, and `recommendations.json`.
4. Run `python3 scripts/apply_tracker.py pending --limit 10` to get S/A jobs across today and previous un-applied days.
5. Before live applying, run a **one-job-per-platform dry-run** and record page/button/login findings.
6. Only after confirmation, run guarded applications: daily cap, prioritized S, one platform stop on verification/captcha, and mark every attempt.
7. Write the daily report and commit the workspace state.

See `references/workflow.md` for full details and exact commands.
