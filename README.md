# AI SEO Tool 🪄📈

> An agentic content studio that researches keywords, writes SEO-tuned blogs, scores them, wires up internal links, and ships a fully hosted, sitemap-and-schema-ready website — all from one tidy dashboard.

Think of it as a little newsroom that never sleeps: a swarm of **18 focused AI agents** do the
research, drafting, optimizing and QA, while a Flask API and a clean admin UI keep everything
organized. It's built for **local SEO** (with first-class UAE region data baked in), but it happily
writes for any brand, niche, or language.

No database to install, no build step, no cloud lock-in. It runs on a folder of CSV files and a
single `python app.py`. Bring an LLM key when you want it to write; everything else works out of the box.

<p align="center"><img src="docs/media/dashboard.png" alt="AI SEO Tool dashboard: posts with live SEO scores, status and a generate button" width="880"></p>

---

## ✨ What's inside

**The agent swarm** (`agents/`) — each one does a single job well:

| Agent | What it does |
|---|---|
| 🔎 `keyword_researcher` | Finds primary, secondary, LSI and long-tail keywords |
| 🧭 `topical_authority` | Builds topical maps so you own a subject, not just a page |
| 🗂️ `outline_generator` | Turns a keyword into a heading structure |
| ✍️ `blog_writer` | Drafts the full article, on-brand and on-tone |
| 🏷️ `meta_generator` | Meta titles, descriptions, OG tags — length-aware |
| 📐 `seo_optimizer` | Tightens keyword density, readability, structure |
| ❓ `faq_generator` | Adds FAQ blocks (great for rich results) |
| 🧱 `schema_generator` | JSON-LD structured data (Article, FAQ, Local Business…) |
| 🔗 `internal_linker` | Suggests + repairs internal links across your library |
| 📍 `local_seo_agent` | NAP, geo-tags and city/emirate targeting |
| 🌐 `translation_agent` | Multi-language + hreflang |
| 🕵️ `competitor_analyzer` | Finds content gaps vs your rivals |
| 🖼️ `image_agent` | Image handling + alt text |
| 🧑‍⚖️ `audit_agent` | Scores content and flags what needs work |
| …and more | `headline_generator`, `content_rewriter` |

**The platform around them:**

- 🧩 **191 REST endpoints** across 23 route modules — brands, blogs, keywords, categories,
  locations, templates, campaigns, tags, authors, competitors, SEO tools, analytics, internal links,
  schema, redirects, schedules, A/B tests, webhooks, export/import, sitemap and hosting.
- 🗃️ **Zero-DB storage** — a hand-rolled CSV "database" with file locking. Back it up by copying a folder.
- 🖥️ **A real admin dashboard** — 20+ pages, keyboard `⌘K` quick actions, live SEO scoring, and a
  fully responsive layout that collapses gracefully onto your phone.
- 🌍 **Built-in hosting** — every published post gets a clean `/brand/slug` URL, an AMP variant, a
  category index, `sitemap.xml` and `robots.txt`. It's a CMS and a website in one.
- 🔁 **Campaigns & schedules** — generate content in bulk and let the APScheduler post it over time.
- 🔌 **Bring-your-own-LLM** — Anthropic, OpenAI, Groq and OpenRouter with automatic fallback, plus
  Firecrawl for turning pages into markdown.

## 📸 A look around

**The overview dashboard** — your whole content machine at a glance:

![Dashboard](docs/media/dashboard.png)

**Blogs** — every post with its live SEO score, status and word count:

![Blogs](docs/media/blogs.png)

**Keyword research** — volume, difficulty and search intent, tracked per brand:

![Keywords](docs/media/keywords.png)

**Analytics** — views, clicks and per-post performance:

![Analytics](docs/media/analytics.png)

**SEO tools** — audits, scoring and on-page checks:

![SEO Tools](docs/media/seo-tools.png)

**It fits in your pocket too** — the dashboard is fully responsive:

<p align="center">
  <img src="docs/media/mobile-dashboard.png" alt="Mobile dashboard" width="45%">
  &nbsp;&nbsp;
  <img src="docs/media/mobile-blogs.png" alt="Mobile blogs" width="45%">
</p>

---

## 🚀 Get it running (from absolute zero)

You'll be up in about five minutes. No prior Flask experience needed — just follow along.

### 1. Prerequisites

You need **Python 3.10 or newer** and **git**. Check what you have:

```bash
python3 --version   # should print 3.10.x or higher
git --version
```

Don't have Python? Grab it from [python.org/downloads](https://www.python.org/downloads/) (macOS/Windows)
or `sudo apt install python3 python3-venv` on Debian/Ubuntu.

### 2. Get the code

```bash
git clone https://github.com/waleedsworld/ai-seo-tool.git
cd ai-seo-tool
```

### 3. Make a clean, isolated environment

This keeps the project's packages from tangling with the rest of your system.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

You'll know it worked when your prompt shows `(.venv)`.

### 4. Install the dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Add your settings

```bash
cp .env.example .env
```

Open `.env` in your editor. **You can run the whole thing with no keys at all** — the dashboard,
hosting, sitemaps, analytics and every CRUD screen work immediately. Add an LLM key only when you want
the agents to *write*:

```env
# any one of these turns on content generation
ANTHROPIC_API_KEY=sk-...
# OPENAI_API_KEY=sk-...
# GROQ_API_KEY=...
# OPENROUTER_API_KEY=...

FLASK_PORT=8000
FLASK_DEBUG=false
BASE_URL=http://localhost:8000
```

### 6. Launch! 🎉

```bash
python app.py
```

Then open:

- **Dashboard** → <http://localhost:8000/admin/>
- **API index** → <http://localhost:8000/api>
- **Health check** → <http://localhost:8000/health>

That's it. Create a brand, add a few keywords, and start shipping content.

---

## 🧪 Running the tests

The project ships with a healthy test suite (unit tests plus a full API smoke test).

```bash
# fast unit tests
pip install pytest
python -m pytest tests -q --ignore=tests/e2e \
  --ignore=tests/test_selenium_full.py --ignore=tests/test_record_demo.py

# full end-to-end API flow against a running server
python app.py &                       # in one terminal
TEST_BASE_URL=http://localhost:8000 python tests/test_full_flow.py
```

The end-to-end script exercises **100+ endpoints** and prints a tidy pass/fail summary. (Blog and
meta *generation* checks need an LLM key — everything else runs key-free.)

---

## 🗂️ Project layout

```
ai-seo-tool/
├── app.py             # Flask app factory + root/health/API-index routes
├── config.py          # Env-driven configuration (LLM providers, ports, SEO defaults)
├── agents/            # The 18 AI agents (research → write → optimize → audit)
├── routes/            # 23 REST blueprints (191 endpoints)
├── models/            # 21 CSV-backed data models with file locking
├── services/          # Blog, campaign, analytics, sitemap, scheduler, webhook logic
├── utils/             # SEO helpers, text analysis, slugs, local-SEO data
├── templates/         # Jinja admin UI + public blog/AMP/category pages
├── static/            # Dashboard CSS + JS (vanilla, no framework build step)
└── tests/             # Unit + integration + e2e suites
```

---

## 🔐 A note on data & secrets

- Your content lives in `csv_db/` (created on first run) — it's gitignored, so nothing leaks.
- `.env` is gitignored too. Never commit real keys; `.env.example` is the safe template to share.
- Backups are a folder copy away: `POST /api/db/backup` snapshots every CSV for you.

---

## Run it as a pack

This repo carries a [LogicPacks](https://logicpacks.io) repo pack: `.logicpacks/` (Pack Protocol 1.1 manifest, rules and a
Super Skill) plus an `AGENTS.md` block, so any coding agent can run it and change it safely. No account needed.

```sh
uvx logicpacks@latest add github.com/waleedsworld/ai-seo-tool --clone
cd ai-seo-tool
./lp-mock.sh &        # local stateful mock for any LLM key you do not have
./lp-run.sh python3 app.py   # http://127.0.0.1:8000/admin
```

Keys (all optional): `GROQ_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY`, `FIRECRAWL_API_KEY`.
Without them every LLM call goes to the local mock, so you can click through the whole pipeline for free.

Or open [logicpacks.io/waleedsworld/ai-seo-tool](https://logicpacks.io/waleedsworld/ai-seo-tool) to see it as a pack.

---

## 📄 License

[MIT](LICENSE).

## 🛠️ Built with

Flask · Flask-CORS · pandas · APScheduler · BeautifulSoup · textstat · python-slugify ·
Tailwind (CDN) · Iconify · and a fondness for content that actually ranks.

---

Made with care (and a lot of keyword coffee ☕) by **Waleed Ajmal**.
