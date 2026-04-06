# EdTech Author — Course & Book Writing Platform

Windows desktop application (CustomTkinter + Python 3.11) for ed-tech content authoring.
Combines Apify-style Actor background task system with Grammarly-style writing analysis
and Google Gemini AI to generate courses and books across 6 domains.

## Project layout

```
app/                    # Desktop app layer (DO NOT modify src/)
├── main.py             # Entry point — DPI awareness + AppWindow
├── requirements_app.txt
├── actors/             # Apify-style background task system
│   ├── base_actor.py          # BaseActor ABC with cancellation + progress
│   ├── actor_registry.py      # ThreadPoolExecutor(max_workers=4) singleton
│   ├── web_research_actor.py  # Scrapes domain seed URLs + user URLs
│   ├── course_builder_actor.py
│   ├── book_writer_actor.py
│   ├── grammar_check_actor.py
│   └── export_actor.py
├── ai/                 # Gemini AI layer
│   ├── gemini_client.py       # google-generativeai wrapper + AI cache
│   ├── course_ai.py           # CourseAI: outline → module content
│   └── book_ai.py             # BookAI: outline → chapter content
├── core/
│   ├── event_bus.py           # Thread-safe pub/sub (ACTOR_*, PROJECT_*)
│   ├── database.py            # Thread-local SQLite connection pools
│   ├── settings.py            # Key/value settings in SQLite
│   └── app_state.py           # Global singleton: current_project, dirty, etc.
├── domains/            # 6 domain definitions (CS, Mech, Elec, Mgmt, LSS, PMP)
├── export/             # python-docx + reportlab exporters
├── grammar/            # Grammarly-style rule/style/domain checker
├── storage/            # SQLite project store + content cache
├── ui/
│   ├── app_window.py          # Root CTk window — 3-column layout
│   ├── theme.py               # FONTS, SEVERITY_COLORS, DOMAIN_COLORS
│   ├── views/                 # Full-page views (home, course_builder, etc.)
│   └── widgets/               # Sidebar, ProgressPanel, GrammarPanel
└── utils/
    ├── thread_utils.py        # run_on_main, run_in_thread, Debouncer
    └── text_utils.py          # word_count, reading_time, sanitize_filename

src/                    # Existing SME engine — DO NOT MODIFY
run_app.bat             # Double-click launcher (auto-detects Python 3.11)
```

## Running the app

```bash
# From project root (Windows)
run_app.bat

# Or directly
"C:/Users/Shankar R/AppData/Local/Programs/Python/Python311/python.exe" app/main.py
```

## Key patterns

- **Actor pattern**: All background tasks extend `BaseActor`, are submitted via `registry.submit()`,
  publish EventBus events, and are cancellable via `self.is_cancelled` checks in loops.
- **Thread safety**: ALL EventBus callbacks from bg threads call `root.after(0, fn)` to marshal
  to the main thread. Never update CTk widgets from a background thread directly.
- **Debouncer**: `self._app_root` (not `self._root` — that shadows tkinter's Misc._root() method).
  Always use `bind_app_root()` / `self._app_root`.
- **AI cache**: SHA-256 keyed, 30-day TTL in `cache.db`. `GeminiClient.generate_json()` checks
  cache first before calling Gemini API.
- **No mocking DB in tests** — use real SQLite connections (in-memory `:memory:` is fine).

## Install dependencies

```bash
pip install -r app/requirements_app.txt
pip install -r requirements.txt
```

## gstack workflow integration

gstack skills are installed at `.claude/skills/gstack/`. Use these at each phase:

| Phase | Skill | When |
|-------|-------|------|
| Planning a new feature | `/plan-eng-review` | Before writing code |
| Architecture decisions | `/office-hours` | When unsure about approach |
| After writing code | `/review` | Before any commit |
| Testing the running app | `/qa` | After launching `run_app.bat` |
| Debugging errors | `/debug` | When stuck on a bug |
| Auditing UI design | `/design-review` | After UI changes |
| Ready to ship | `/ship` | Before tagging a release |
| Post-release docs | `/document-release` | After shipping |

### QA testing the desktop app

Since this is a desktop app (not a web URL), use gstack QA for the exported content:

```bash
# Test that exported .docx/.pdf files open correctly
# Test the research view by scraping known URLs
# Grammar check API via LanguageTool server (localhost:8081 when running)
$B goto http://localhost:8081
$B text
```

Or use `/qa` to generate Python unit tests and integration tests for the actor system.
