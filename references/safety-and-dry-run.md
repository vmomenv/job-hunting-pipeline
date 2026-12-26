# Safety, Privacy, and Dry-run

## Hard rules

- **No fabricated facts**: every resume bullet, greeting, metric, or title must come from the candidate's verified profile file. Missing numbers go to “待确认”.
- **No hidden company names**: use the full name when the source provides it; write `企业未公开` only when the platform truly hides it. Headhunter detail-page names → `Full Name（猎头/代招）`.
- **No silent auto-apply on first run**: run one-job-per-platform dry-run, review, then enable live apply.
- **No bypassing verification**: on captcha, SMS/face verification, login expiry, or “搜索过多/风险提示”, stop that platform and keep jobs pending.
- **No inflated claims**: if the click fails or the form requires manual input, mark `failed` or `skipped`, never `applied`.
- **Privacy**: profile/workspace may contain real name, phone, email, client details. Keep local; do not post to public services or third parties. Respect NDAs; use safe descriptions (e.g. “~1,000 terminals” instead of internal architecture).
- **ToS and account risk**: automated applying can trigger platform restrictions; keep a low daily cap, human-like pacing, and expect verification stops.

## Dry-run checklist (one job per platform)

For each platform:
1. Choose one pending job (prefer S/A, not anonymous).
2. Open the detail page with the logged-in browser; do **not** click submit/send.
3. Record:
   - final URL and page title; whether login state is valid
   - visible action buttons (`立即沟通` / `聊一聊` / `立即投递` / `申请`)
   - whether the flow requires external redirect, form questions, visa/English/salary fields
   - JD risks vs candidate profile (years, degree, language, location, domain)
   - resume version to use and a tailored greeting draft
4. Save `岗位归档/<date>/dry-run.md`.
5. Fix broken links or flow issues before live apply.

## Live-apply guardrails

- Daily cap: default **10** (configurable; safer to start at 5).
- Priority: S then A; older un-applied days before new days.
- Max 2 jobs per company per day.
- Skip: `企业未公开`, referral-only/degree-restricted, part-time/remote/non-full-time, salary or location clearly below/outside floor, already applied/skipped.
- Resume selection by category:
  - FDE / AI application delivery / AI solutions / Xinchuang & cloud / LLM app dev → FDE/technical resume
  - DevRel / developer ecosystem / technical evangelism → DevRel resume
- Tailored greeting: 1–3 sentences, JD keywords + 2 most relevant verified achievements; no keyword stuffing.
- After each attempt, immediately call `apply_tracker.py mark`.
- Stop conditions: login loss, captcha, SMS/face verification, risk-control banner, paywall/extra info, unexpected page structure. Do not retry the same platform in the same run.

## Reporting

Daily report must clearly separate:
- applied (with company/title/city/platform/time/note)
- failed (reason)
- skipped (reason)
- remaining pending
- human-action items

Never report “done” for an unverified application.
