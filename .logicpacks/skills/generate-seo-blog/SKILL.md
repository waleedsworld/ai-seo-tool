---
name: generate-seo-blog
description: Generate, score and publish an SEO blog post with the AI SEO Tool's agent pipeline, with real LLM keys or local mocks, and where each step lives in the code.
---
# Generate an SEO blog

- Run it: `uvx logicpacks@latest add github.com/waleedsworld/ai-seo-tool --clone`, then `./lp-mock.sh &` and
  `./lp-run.sh python3 app.py`. With no keys every LLM call goes to the local stateful mock.
- Admin UI: http://127.0.0.1:8000/admin . Health: `/health`.
- API: `POST /api/blogs/generate {"target_keyword": "...", "brand_id": "...", "word_count": 1200}`
  (`routes/blogs.py`, `generate_blog`) -> `BlogService.generate_blog` -> agents (outline, writer, meta, FAQ, schema, SEO score).
- LLM calls: `agents/base_agent.py` `LLMProvider.call` tries the configured providers in order with fallback
  (Groq, OpenRouter, OpenAI, Anthropic-compatible). Base URLs come from `*_BASE_URL` env vars.
- Published posts are served at `/<brand>/<slug>` with an AMP variant, `sitemap.xml` and `robots.txt`.
- Data is a folder of CSV files (`csv_db/`, gitignored). Back it up by copying the folder.
