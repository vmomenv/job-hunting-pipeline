# End-to-End Workflow

## 0. Workspace expectations

Run with `JOB_HOME` set to the job workspace root (defaults to current directory). The scripts expect this layout:

```text
<JOB_HOME>/
  config.json                       # optional overrides (copy config.example.json)
  岗位归档/
    _data/<YYYY-MM-DD>/
      <平台>.json                   # normalized raw jobs, one list per platform
      recommendations.json          # generated: enriched jobs + grades
    _applied/
      投递记录.json                 # generated/updated by apply_tracker.py
    <YYYY-MM-DD>/
      <平台>/<岗位类别>/岗位.md
      索引.md
      岗位推荐汇总.md
      投递日报.md
      dry-run.md
```

If your workspace uses a different archive directory name, keep `岗位归档` or adjust the path constants in `scripts/*.py` once.

## 1. Configure

```sh
cp config.example.json config.json
export JOB_HOME=/path/to/job-workspace
```

Set `cities`, `salary_floor` (K/month), `platforms`, `daily_apply_limit`, and search `queries` in `config.json`. The scoring rules live in `scripts/joblib.py` (categories, title filters, company signals, recommendation formula); edit them when your target roles change.

## 2. Collect raw jobs

Each platform's collector should produce a JSON list saved to `岗位归档/_data/<date>/<platform>.json`. Required fields:

```json
{
  "source": "BOSS直聘",
  "query": "FDE",
  "job_id": "...",
  "title": "...",
  "salary": "25-50K·15薪",
  "exp": "3-5年",
  "degree": "本科",
  "company": "Full Company Name",
  "location": "深圳·南山区",
  "city": "深圳",
  "url": "https://...",
  "welfare": ["五险一金", "双休"],
  "skills": ["..."],
  "stage": "已上市",
  "scale": "1000-9999人",
  "industry": "智能硬件",
  "posted": "2026-12-20"
}
```

Rules:
- Use **complete company names** when available. Do not rewrite to vague forms like “某国内××公司/某知名公司”；if the platform hides the employer, store `企业未公开` (keep the raw clue out of the display name if it contains “某”).
- For headhunter/agency jobs where the detail page reveals the agency, store `Company Name（猎头/代招）`.
- Normalize `city` to one of the configured target cities; drop other cities or mark them.
- See `references/platform-notes.md` for platform-specific collection patterns and throttling.

## 3. Build the dated archive and grades

```sh
python3 scripts/build_job_archive.py 2026-12-25
```

Outputs:
- `岗位归档/<date>/<platform>/<category>/岗位.md` — top `CAP` (default 12) per platform × category, sorted by fit then health.
- `岗位归档/<date>/索引.md` — platform × category counts, focus list, degree route, platform links.
- `岗位归档/<date>/岗位推荐汇总.md` — all archived jobs split into S/A/B/C tiers with flags.
- `岗位归档/_data/<date>/recommendations.json` — structured data for the application tracker.

Scoring summary (edit in `scripts/joblib.py`):
- **Hard filters**: target city, non-intern/entry-level, experience ≤5 years (reject 5–10/10+), degree not master/PhD-only, salary upper bound ≥ city floor, target category match, not Helpdesk/desktop/sales/support/outsourcing/management.
- **Category priority** in `recommend()`: FDE > AI 解决方案 > 信创/云 > DevRel > 大模型应用 > 嵌入式/虚拟化.
- **Grade S**: high score + health A/B + not anonymous + direct apply + notable company or A health.
- **Grade A**: strong fit with minor uncertainty (company/health/salary to verify).
- **Grade B**: fit but weaker signals, borderline salary, fallback direction, or needs referral.
- **Grade C**: anonymous employer, weak health, salary/location/seniority/language uncertainty, or low match.
- **Degree route**: a regular undergraduate (统招本科) is eligible for “统招本科” requirements; only explicit 985/211/双一流/名校 restrictions become “需内推冲刺”.
- Unknown salary on LinkedIn is allowed but flagged.

## 4. Build the application queue (includes prior un-applied days)

```sh
python3 scripts/apply_tracker.py pending --limit 10
```

`pending` scans every `岗位归档/_data/*/recommendations.json`, excludes `applied`/`submitted`/`skipped` keys, dedupes by `job_key`, and sorts:
1. `S-优先投递` before `A-重点推荐`
2. earlier `browse_date` first (so yesterday's leftovers are applied before today's new jobs)
3. higher `recommend_score` first

Record outcomes:

```sh
python3 scripts/apply_tracker.py mark "<job_key>" --status applied --note "BOSS 已发定制招呼"
python3 scripts/apply_tracker.py mark "<job_key>" --status failed  --note "登录失效"
python3 scripts/apply_tracker.py mark "<job_key>" --status skipped --note "薪资不达底线"
```

`applied`/`skipped` are terminal; `failed` may be retried on a later day.

## 5. Schedule (separate scan and apply)

Recommended: **07:00 scan** (no submission) and **10:00 apply** (from the shared queue). See `references/scheduling.md` for cron/prompt templates and dry-run gating.

## 6. Guarded application

Before enabling live submission:
1. Run **one-job-per-platform dry-run**: open the job page, record login state, visible action buttons, JD risks, resume choice, and a tailored greeting draft; **do not click submit**.
2. Review `dry-run.md`; fix broken links (especially Liepin jobKind URLs) and confirm platform actions.
3. Enable live apply only after confirmation. Use `references/safety-and-dry-run.md` for limits and stop conditions.

## 7. Daily report and commit

Each run should write `岗位归档/<date>/投递日报.md` with:
- scan counts per platform/category and grade distribution;
- pending queue total and S/A breakdown (including prior days);
- applied/failed/skipped detail;
- items needing human action (captcha, login, salary confirmation, external forms).

Commit the job workspace after each run.
