# Scheduling and Automation

## Recommended two-stage schedule

Run inside the job workspace with a capable browser agent (`bsk` / equivalent) and logged-in browser sessions.

| Stage | Time (Asia/Shanghai) | Does | Must not |
|---|---|---|---|
| Scan & archive | **07:00 daily** | Collect today's jobs from all platforms; build archive, summary, `recommendations.json`; compute pending queue | Apply or message anyone |
| Apply | **10:00 daily** | Pull S/A queue including prior un-applied days; apply max 10 (S first); write daily report | Re-scan heavily or bypass verification |

Cron expressions:
- scan: `0 7 * * *`, timezone `Asia/Shanghai`
- apply: `0 10 * * *`, timezone `Asia/Shanghai`

## Scan-stage prompt template

```text
Execute the "Scan & Archive" stage only (no applications):
1. Read SKILL.md, references/workflow.md, references/platform-notes.md, and the workspace profile/config.
2. Collect today's suitable jobs for configured target cities from all platforms.
   - If today's archive is missing, collect and run: python3 scripts/build_job_archive.py <today>
   - On anti-bot/login failure, record the reason and continue other platforms.
3. Generate archive, index, recommendation summary, and 岗位归档/_data/<today>/recommendations.json.
4. Run: python3 scripts/apply_tracker.py pending
   Record queue total and S/A distribution (including previous days) in 岗位归档/<today>/投递日报.md.
5. Commit: git add -A && git commit -m "每日岗位扫描与归档 <today>" || true.
6. Reply with scan counts, platform/category distribution, S/A/B/C distribution, pending total, failed platforms / human actions. Do not apply.
```

## Apply-stage prompt template

```text
Execute the "Apply" stage only:
1. Read SKILL.md, references/workflow.md, references/safety-and-dry-run.md.
2. Run: python3 scripts/apply_tracker.py pending --limit <daily_apply_limit>
   Queue includes today's new jobs and previous un-applied days; older and S jobs first.
3. Use the logged-in browser to process up to <daily_apply_limit> jobs.
   - Pick resume version by category (FDE/AI delivery/solutions vs DevRel).
   - Read JD, generate a tailored greeting using ONLY verified profile facts.
   - Skip anonymous (企业未公开), referral-only, part-time/remote, unclear salary/location.
   - On login failure, captcha, SMS/face verification, risk prompt, or manual external form:
     stop that platform immediately, keep remaining jobs un-applied, record the blocker.
4. Record each attempt:
   python3 scripts/apply_tracker.py mark "<job_key>" --status applied|failed|skipped --note "..."
5. Update 岗位归档/<today>/投递日报.md and commit:
   git add -A && git commit -m "每日岗位精准投递 <today>" || true.
6. Never claim an application succeeded unless recorded as applied.
```

## Dry-run gate

Before the first live apply (or after any platform UI/anti-bot change):
1. Pause the live apply automation.
2. Select **one pending job per platform**.
3. Open each job page, read JD/buttons/login state, draft greeting and resume choice; do not click submit/send.
4. Write `岗位归档/<today>/dry-run.md`.
5. Fix issues (broken URLs, external forms, language/experience gaps).
6. Resume automation only after human confirmation.

## Queue and backfill semantics

- `apply_tracker.py pending` reads all dates under `岗位归档/_data/*/recommendations.json`.
- Dedupe by `job_key` (`platform:job_id_or_url`).
- Sort: grade S → A, older `browse_date` first, higher score first.
- `applied` / `skipped` are terminal; `failed` can retry next day.
- Daily cap counts only successful/attempted applications; backlog stays in queue.

## Safety

- Automated application may violate platform ToS or trigger account restrictions. Keep volume modest (≤10/day), randomize pacing, stop on verification, and never bypass captcha.
- Keep a `dry-run` and human confirmation gate for new platforms.
- See `references/safety-and-dry-run.md`.
