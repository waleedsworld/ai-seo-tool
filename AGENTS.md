# AGENTS.md

AI SEO Tool: a Flask app where 18 small AI agents research keywords, write, score and interlink SEO posts, with an
admin dashboard and built-in hosting (`/<brand>/<slug>`, AMP, sitemap). Storage is a folder of CSV files.

<!-- logicpacks:start -->
## LogicPacks: how to run and change this repo
Run: `uvx logicpacks@latest add github.com/waleedsworld/ai-seo-tool --clone`, then `./lp-mock.sh &` and
`./lp-run.sh python3 app.py` (no account; real keys or local stateful mocks). Rules: `.logicpacks/rules.yaml`.
- Keys (names only): GROQ_API_KEY, OPENAI_API_KEY, OPENROUTER_API_KEY, ANTHROPIC_API_KEY, FIRECRAWL_API_KEY. All optional.
- Protected: `csv_db/**` (no-touch, runtime data). Maintainer review: `agents/base_agent.py`.
- Super Skill `generate-seo-blog`: `.logicpacks/skills/generate-seo-blog/SKILL.md`
- Before you finish: the `unit` check in `.logicpacks/rules.yaml` (pytest without the browser/e2e files).
<!-- logicpacks:end -->
