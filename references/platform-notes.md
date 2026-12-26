# Platform Notes and Known Pitfalls

These notes come from real collection runs; selectors and APIs change, so verify on the first run of a new date.

## 猎聘 (Liepin)

- Search pages are JS-heavy; direct curl usually returns a shell. Use a logged-in browser via `bsk` (`bsk open <search-url>` then `bsk get-html --out <file>`), or an equivalent browser tool.
- **Two detail URL patterns** — do not use one rule for all cards:
  - `jobKind=2` (normal employer job): card gives an 8-digit `jobId`; real URL is `https://www.liepin.com/job/19<8位id>.shtml` (e.g. `86456473` → `1986456473`).
  - `jobKind=1` (headhunter/agency): real URL is `https://www.liepin.com/a/<8位id>.shtml` (e.g. `82723023` → `/a/82723023.shtml`).
  - Parse `jobKind` from the URL-decoded `data-tlg-ext` attribute on the card; fall back to `/a/` when unknown.
- Search card company names for headhunter jobs are often hidden as “某上海人工智能公司” on the list page. The detail page may reveal the recruiter/agency name (e.g. “杭州互扬医药信息咨询有限公司”); display it as `完整名称（猎头/代招）`. End employer may still be hidden by the platform.
- Job page usually shows **「聊一聊」**, not “立即投递”; use the chat entry and attach the resume if the modal offers it.
- **Throttle hard**: ≥8–12 seconds per search page with random jitter; 50–60 pages max per run. If you see 「搜索过多」「安全中心」「验证码」「风险提示(短信验证)」, stop that platform immediately for the day and record it. Do not close/reopen sessions repeatedly to bypass.
- Detail page patterns may change; run a one-job dry-run before batch applying.

## BOSS直聘 (BOSS Zhipin)

- Browser page salaries may be private/garble; the search API returns clean values:
  `GET /wapi/zpgeek/search/joblist.json?scene=1&query=<kw>&city=<code>&page=1&pageSize=30`
- City codes used: 上海 `101020100`, 北京 `101010100`, 深圳 `101280600`, 杭州 `101210100`, 西安 `101110100`.
- After roughly 3 requests the API can return `{"code":37,"message":"您的环境存在异常."}`. Mitigation: fresh browser session per keyword (`bsk close` → `bsk open`), max 2 pages per session, ≥2.2s between calls.
- Some listings are proxy/hidden: page shows “客户公司：上海某大型咨询上市公司”. This is platform-hidden; store `企业未公开` rather than the vague “某…” string, and flag “确认实际雇主/合同方/是否驻场”.
- Job detail action: **「立即沟通」** (send tailored greeting) or resume upload if prompted.

## 智联招聘 (Zhaopin)

- Search SSR HTML contains `<script>__INITIAL_STATE__=...</script>` with `positionList`; fields include `positionURL`, `companyName`, `workCity`, `salary60`, `workingExp`, `education`, `jobSkillTags`, `publishTime`.
- City codes: 上海 `538`, 北京 `530`, 深圳 `765`, 杭州 `653`, 西安 `854`.
- URL: `https://www.zhaopin.com/jobs/?pageMode=search&jl=<code>&kw=<keyword>`.
- Rapid curl requests get redirected to a tiny homepage (~2KB). Fallback: use a logged-in browser page on zhaopin.com and `fetch(path, {credentials:"include"})` via `bsk evaluate --await-promise true`; parse the returned HTML the same way.
- Job detail action: **「立即投递」** or 「继续沟通」; confirm resume version if prompted.

## LinkedIn

- Direct curl often returns 0 bytes. Use a logged-in browser tab / guest API:
  `https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=...&location=...&start=0`
  fetched from an open LinkedIn page.
- Parse cards by `data-entity-urn="urn:li:jobPosting:<id>"`; filter locations by `job-search-card__location` to target cities (results may include non-target regions).
- LinkedIn list pages do not show salary or experience/degree. Keep them as “未公开-需确认底线” and “直接投（学历要求未标注）”; do not reject solely for missing salary.
- Job detail action: **「申请」**. Only automate if in-site Easy Apply is simple; skip external redirects, visa/English/salary long forms and record “需人工”.
- Foreign-company roles may need an English resume; prepare one.

## Company-name rule (all platforms)

- Never mask or shorten a full company name.
- If the source has a full name → write it as-is.
- Agency/headhunter detail name → write `Full Name（猎头/代招）`.
- Platform truly hides the employer → write `企业未公开`, and add risk note: “平台隐藏企业名称；投递前确认实际雇主、合同签约方与是否驻场”.
- Do not display “某国内×××公司 / 某上海×××公司 / 某知名公司” in archive Markdown.
