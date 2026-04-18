# SEO Automation Suite 🦞

> An OpenClaw skill bundle that turns a domain URL into a month of health-compliant SEO articles, published as WordPress drafts for your review.

**Optimized for**: Taiwan B2C health content (health management / fitness / mind-body-spirit) without medical certifications.

---

## What this does

Paste a domain URL, get:

1. **Ahrefs analysis** — pulls existing rankings, Quick Wins, competitor gaps
2. **30-article plan** — prioritized topics for the next 30 days
3. **Daily auto-publish** — produces one 2,500-word Traditional Chinese article per day
4. **Taiwan health compliance audit** — hard-blocks any article with banned phrases
5. **WordPress draft** — publishes as draft for your 10-minute review before going live

All triggered by talking to OpenClaw.

---

## Quick install

### 1. Install via OpenClaw

```bash
# From OpenClaw chat:
"Install this skill: https://github.com/YOUR_USERNAME/seo-automation-suite"

# Or manually:
git clone https://github.com/YOUR_USERNAME/seo-automation-suite.git \
  ~/.openclaw/workspace/skills/seo-automation-suite
openclaw gateway restart
```

### 2. Install Python dependencies

```bash
cd ~/.openclaw/workspace/skills/seo-automation-suite
pip install -r requirements.txt
```

### 3. Configure

```bash
cp .env.example .env        # Fill in your API tokens
cp config/site.example.yaml config/site.yaml   # Fill in client info
```

### 4. Talk to OpenClaw

```
"Use seo-automation-suite to analyze example.com.tw and plan 30 articles"
```

---

## Architecture

```
seo-automation-suite/
├── SKILL.md                          ← OpenClaw entry point
├── config/
│   └── site.example.yaml             ← Client config template
└── skills/
    ├── seo-master-orchestrator/      ← Coordinates the other 5 skills
    ├── seo-keyword-research/         ← Ahrefs API v3 + fallback paths
    ├── seo-article-writer/           ← Industry-specific prompts
    ├── seo-health-compliance-auditor/← Hard-blocks regulatory violations
    └── seo-wordpress-publisher/      ← REST API publishing
```

Each sub-skill has its own `SKILL.md` with execution details.

---

## Three-phase safety strategy

**Default: Phase 1** — articles publish as WordPress `draft`, not `publish`.

| Phase | WP Status | When |
|-------|-----------|------|
| Phase 1 | `draft` | Default. Human reviews before going live. |
| Phase 2 | `draft` + tuned rules | After 15 articles of audit data collected. |
| Phase 3 | `publish` | After 10 consecutive clean articles. Must manually edit `config/site.yaml`. |

**The orchestrator cannot self-upgrade phases.** This is by design — health content violations in Taiwan carry fines up to NT$4 million.

---

## Taiwan health compliance

Built-in audit against these regulations:

- 食品安全衛生管理法 §28 (Food Act)
- 健康食品管理法 (Health Food Act)
- 醫療法 (Medical Care Act)
- 營養師法 / 藥師法 / 心理師法 (Professional licensure)
- 化粧品衛生安全管理法 (Cosmetics Act)

39 banned-phrase rules (治療、療效、最有效、X天瘦X公斤、燃脂、治療失眠、作為營養師 …) plus 14 rules for mainland China terminology (視頻、軟件、簡體字) that break Taiwan reader trust.

Run standalone:

```bash
python skills/seo-health-compliance-auditor/scripts/audit.py \
  --article content/drafts/my-article.md \
  --rules-dir skills/seo-health-compliance-auditor/rules/ \
  --output audit_reports/
```

Exit 0 = PASS, Exit 1 = FAIL. Publisher respects this.

---

## LLM provider

**Default**: Kimi K2.5 (via OpenRouter or Moonshot official). ~5× cheaper than Claude, acceptable quality with audit compensating for weaker Traditional Chinese nuances.

| Provider | Quality | Cost / 30 articles |
|----------|---------|-------------------|
| Claude Sonnet 4.6 | Best | NT$400-600 |
| **Kimi K2.5** | **Good** | **NT$70-150** |
| GPT-4o | Good | NT$250-400 |
| Gemini / Llama / Qwen | Poor | Not recommended |

---

## Required credentials

- **Ahrefs** Standard plan ($166+/mo gives API v3) → `AHREFS_API_TOKEN`
- **WordPress** Application Password (not your login password) → `WP_USERNAME`, `WP_APP_PASSWORD`
- **LLM API key** → configured through OpenClaw
- **Discord webhook** (optional) → `DISCORD_WEBHOOK_URL`

See [`.env.example`](.env.example) for the full list.

---

## Typical workflow

```
Day 0 (you):
  "Analyze hsuanlin.com.tw and plan 30 articles"
  → orchestrator runs Ahrefs, picks 30 topics, saves to topics-30.yaml

Day 1-30 (cron/schedule, 09:00):
  orchestrator:
    1. Reads today's topic from topics-30.yaml
    2. Writes 2,500-word article (Kimi K2.5)
    3. Runs audit.py
       └─ FAIL → auto-rewrite up to 3 times → stop if still failing
    4. Publishes as WordPress draft
    5. Sends Discord notification with edit URL
  
  You:
    Open WordPress backend, review, publish (≈10 min)
```

---

## What's NOT in this repo

- **API tokens** — your `.env` stays local
- **Client-specific config** — `config/site.yaml` stays local
- **Generated content** — `content/drafts/`, `content/published/`, `logs/` stay local
- **Customer data** — all client output stays on your machine

See [`.gitignore`](.gitignore) for the full exclusion list.

---

## License

MIT. Use, fork, modify, commercial use all OK.

---

## Issues & contributions

- Found a missing banned phrase? Open an issue with the phrase and Taiwan regulation reference.
- Industry prompt for a different sector (finance, legal, ecommerce)? PRs welcome.
- OpenClaw integration bugs? Include `openclaw doctor` output.

---

## Status

**v0.5.0** — first public release. Orchestrator workflows defined, audit regex battle-tested, Ahrefs client implemented. Not yet run end-to-end through OpenClaw — if you're the first person to try it, expect small friction and please open issues.
