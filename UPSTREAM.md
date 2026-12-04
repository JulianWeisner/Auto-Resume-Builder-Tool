# Upstream port log

Features in this tool are ported from a private personal project where they are first used on real applications. This log records what was ported, from which upstream revision, and how it changed. Personal data is never ported: only structure, rules, scripts and templates, rewritten in a person-neutral form.

Each entry lists: date · upstream revision (short SHA) · what was ported · what was generalized · what was deliberately left out.

## 2026-11-09 · upstream 01bfec7 · career-record skeleton

**Ported as structure (empty pages with guidance):**

| Here | Upstream source | Changes |
|---|---|---|
| career/README.md | career index | Generic collections (experience, education, additional); empty locator table |
| career/story.md | career story | Section pattern only |
| career/preferences.md | goals and preferences | Section headings, recording pattern, upstream roadmap's preference prompts broken into single short questions per topic; application-answer table with every answer "Not recorded" |
| career/vocabulary.md | vocabulary section of the schema | Moved to its own page; empty; one vocabulary from the start |
| career/contact.json | resume contact defaults | Moved from templates/ into the user's data area; all values empty |
| career/{experience,education,additional}/records.md | grouped collections | Empty, with guidance |
| career/_templates/ | record formats in grouped and organization collections | Blank YAML for role, experience, outcome, education, project, formal and functional roles |
| schema/experience-schema.md | experience schema | Rewritten as a general reference; organization-specific IDs, merge history and import counts removed |
| source-material/ | source index, CV snapshot, journal, document extracts | Empty, with conventions |
| applications/README.md | archive conventions | Generic; updates.md reply logging made explicit |
| AGENTS.md | AGENTS.md core sections | Authority, evidence and truthful writing kept; upstream's application and maintenance modes become application and information update sessions (the product has no maintenance of the tool from inside a user's copy); interviewing rule: one bite-sized question at a time; workflow stages, footer and routing deferred to phase 2; new "Filling the career record" section from the roadmap's onboarding notes |
| START.md | START.md | Rewritten for a new user: fill the record first; application flow marked as coming |

**Not ported yet:** agents/ modules, tools/ scripts, résumé and cover-letter templates, evaluations procedure (templates and scripts followed on 2026-11-10, below).

**Never ported:** career records, source material, applications, the CV, contact values, preferences content, evaluations results.

## 2026-11-10 · upstream 01bfec7 · documents, writing guides and scripts

| Here | Upstream source | Changes |
|---|---|---|
| templates/resume/ | templates/resume/ (v9 layout) | HTML layout unchanged; personal signature made optional with placeholder labels; style guide generalized (consulting presentation via `presentation_note`, contact from career/contact.json, A4 noted, screening-software safety rules grouped); PDF and preview re-rendered from placeholders |
| templates/cover-letter/ | templates/cover-letter/ | Name and signature replaced with placeholders; opening draws on preferences' Motivation section; PDF and preview re-rendered |
| templates/custom/README.md | new | Agent prompt for building a template from the user's example résumés: design criteria, information hierarchy, screening-software risks, build and test |
| templates/README.md | new | Index; which template is used; tool versus user files |
| agents/writing/plain-language.md | same | Name removed; short explanation of ASD-STE100; inflated-word examples added |
| agents/writing/claim-wording.md | same | Personal consulting-name rule replaced by `presentation_note`; employer-specific example made generic; weak/strong bullet table added |
| agents/screening-check.md | Stage 1 job-description key step and Stage 2 "Requirement coverage" and "Automatic check before delivery" | Extracted into one standalone module so the check works before the full workflow is ported; folded back into agents/stage-2-resume.md on 2026-11-10 (second entry) |
| AGENTS.md | distinct-value test, routing, scripts | Routing table limited to modules that exist here |
| career/preferences.md | — | New "Documents" section: template, page length, paper size, optional signature |
| tools/jd_key.py | same | Unchanged |
| tools/resume_check.py | same | Contact read from career/contact.json |
| tools/current_view.py | same | Collections discovered automatically under career/; organization-specific note removed |
| tools/validate.py | same | Organization-specific navigation checks generalized to "## ID — Title" headings; CV snapshot found by revision; new checks for anchors, unfinished placeholders and unregistered vocabulary tags; empty skeleton passes |
| tools/agent_bundle.py | same | Task names read from the routing table instead of a fixed list |
| tools/README.md | new | Setup and script overview |

**Not ported yet:** Stage 1, Stage 2 and Stage 3 modules, handoff, archive, footer, evaluations procedure (ported below, except evaluations).

## 2026-11-10 (second) · upstream 01bfec7 · application workflow modules

Module names, section headings and stage, extra and footer structure match upstream, so later ports can be compared file for file.

| Here | Upstream source | Changes |
|---|---|---|
| agents/stage-1-evaluate.md | same | Scoring, weights (condition tags excluded; About and trait tags at half weight), fit bands (80 / 70 / 60), ±5-point judgment, verdict card, asks-and-stories table, storyboard and review before build kept word for word. Name replaced by "the user"; employer-specific examples replaced with generic ones; current_view.py named as the first read |
| agents/stage-2-resume.md | same | Kept, with the screening-software explanation and resume_check's part 1 checks from agents/screening-check.md folded into "Automatic check before delivery"; custom template style guide allowed; benchmark section removed |
| agents/stage-3-copy.md | same | Name removed; salary left blank unless the user records or gives a figure; custom cover-letter template allowed |
| agents/handoff.md | same | "Repository update" becomes "record update"; applying a handoff is an information update |
| agents/archive.md | same | Git steps conditional on the user's copy using Git; new "Logging replies" section for the archive-analysis idea |
| agents/information-update.md | agents/maintenance.md (extra G) | Renamed extra U; scope limited to the user's data, never tool files; organization-specific provenance and validator notes generalized |
| AGENTS.md | Application mode, Tracking new details, Application workflow (stages, extras, source continuity, transitions, footer, casing, handoff offer), Routing, Working style | Ported; agent names become session names (Application, Information Update); footer label "Tool Mode" becomes "Session"; source continuity works with or without Git; routing adds the custom-template task |
| tools/agent_bundle.py | same | Task names taken from the routing table (stage-1, stage-2, stage-3, d, h, a, u, template), matching upstream's |
| START.md | START.md | Upstream's three-reply journey, reasoning view, "things you can say" table and two kinds of session, adapted |

**Not ported:** evaluations/ (benchmark procedure for developing the tool; not needed by users).

## 2026-11-13 · upstream 29e0121 (PRs #13–#21) · build, reports, conditions and setup

| Here | Upstream source | Changes |
|---|---|---|
| tools/build_resume.py | new | One-command render, layout measurement, check and snapshot; `--setup` and `--check-setup`. Contact read from career/contact.json; the readiness test uses placeholders while that file is empty; the approval prompt asks "the user" |
| tools/resume_check.py | same | Python PDF reader fallback and the shared tool environment; header-only date check; stricter term alternatives. Contact path changed; employer example replaced |
| tools/proof_report.py | new | Name removed |
| tools/current_view.py | same | Upstream `--search`, `--index` and `--ids … --related` merged into the product's automatic collection discovery; result cue words generalized; roles with start/end fields show dates in the index |
| tools/jd_key.py | same | Unchanged: conditions take pass, fail or unknown |
| tools/agent_bundle.py | same | `d <stage>` added to the product's routing-table task names |
| tools/test_build_resume.py, tools/test_current_view.py | same | Rewritten to run on a temporary copy of the new sample person instead of upstream's own records; a test that the sample validates |
| examples/sample-person/ | new | A made-up career (grouped and organization collections, limits, outcomes, a title progression, conditions in preferences) and a sample posting |
| tools/validate.py | same | Runs without AGENTS.md (for the tests) |
| tools/check_skeleton.py | — | Allows the fictional 555-01xx phone range used by the sample |
| agents/stage-1-evaluate.md, agents/stage-1-full-evaluation.md | same | Re-ported: conditions as a pass/fail filter with a Conditions line on the card; 1.2–1.4 split into their own module. Name and personal examples replaced |
| agents/stage-2-resume.md | same | Re-ported: plan.md, build and check, when the build cannot run, build snapshot as the private record, reasoning and proof reports. Screening-software explanation kept; custom template allowed; benchmark removed |
| agents/archive.md, applications/README.md, agents/writing/plain-language.md | same | Snapshot and reports archived; two plain-language bullets |
| agents/information-update.md | maintenance.md product-agent footer | The information update footer moves here, as upstream moved its product-agent footer |
| AGENTS.md | same | Tool kit without a local copy, one build path, PDF-pending footer state, reasoning and proof report options, aliases, read only the current step's modules, `d <stage>` bundles, current_view helpers |
| templates/resume/ | style-guide.md, layout-reference.md, resume.html, README.md | Style guide split into guide and layout reference; `.keep` class; title progression and presentation preferences, generalized |
| career/preferences.md, schema/experience-schema.md | upstream's personal Résumé presentation preferences and its employer roles guidance | Generalized into a "Résumé presentation" question bank (title progression, credentials always or by relevance, years-of-experience counted from a stored start date and never stored as a number) and a schema rule for title progression |
| START.md, README.md, tools/README.md | START.md, README.md | Setup section, conditions on the card, the two reports, aliases; tests and sample documented |

**Not ported:** evaluations/ (timing baseline, story-index comparison); upstream's README rewritten as a personal map; record, journal and source-coverage changes.

## 2026-11-16 · Phase 3 proof runs · changes made here first

Two independent agents ran the product on the made-up sample person in throwaway copies: one filled the record from the blank skeleton using Riley's CV and a script of answers, and one took the filled record from posting to fit check, BUILD OK and proof report. Both followed only the written instructions. Their gap reports led to the changes below.

**Shared with upstream (upstream may want these too):**

| Change | Where |
|---|---|
| Reading-order check split right-aligned date spans from heading text; before, every employer heading of five or more words raised a WARN on the default template | tools/resume_check.py |
| Question example no longer shows scores ("from 2 to 3"), which contradicted "scores never appear in chat" | agents/stage-1-evaluate.md |
| Condition tags need a shorthand; conditions the posting never mentions are not tagged | agents/stage-1-evaluate.md |
| The fit check is saved as `fit-check.md` in the application's output folder, the name Stage 2's snapshot command expects | agents/stage-1-evaluate.md |
| `--max-pages` comes from the page-length preference; the documented command used the 2-page default | agents/stage-2-resume.md |
| `plan.md` names requirements by tag in plain text; nothing expanded `{…}` placeholders there | agents/stage-2-resume.md |
| WARN decisions go into `plan.md` before the final build; a decision-file-only change after BUILD OK needs one rebuild to refresh the snapshot | agents/stage-2-resume.md |
| `sources.md`: one résumé line per line, `->` or `→`, no headings; the proof report skips headings | agents/stage-2-resume.md, tools/proof_report.py |
| Rule for a formal role that continues after the last functional window: show the formal title, flag it, ask | agents/stage-2-resume.md |
| A proof report that exposes a decision-file defect: fix, rebuild, tell the user | agents/stage-2-resume.md |
| Proof report: "Review before build and titles" (not "confirmations"), the plan's check decisions, the page target; untitled records show the start of their account | tools/proof_report.py, tools/build_resume.py |
| The career view lists collections with no records yet, so "empty" is not mistaken for "not scanned" | tools/current_view.py |
| The fit card's questions and Stage 2's open questions are the stated exception to one question at a time; a module read in full need not be reread in the same session | AGENTS.md |

**Product only (onboarding):** CV snapshots named by import date, not commit; the import step covers education, the summary and skills lines, metrics and contact details; default depth and order; preferences in two passes and a skip rule; tags registered on first use and confirmed at the end; per-employer review during the interview; a short footer during interviews; a functional-title block in the grouped template; an experience `title` field; the sample's Operations Lead window now runs to the present.

**Open decisions for the upstream owner (fit scoring; not changed here):**

- Nice-to-have tags count at full weight, the same as requirements.
- One record can satisfy two tags (for example a tool named in both a Want and a Nice bullet), counting twice.
- The 0–4 key does not say how to score a compound ask that is half met ("returns and reverse logistics") or a verb shift (the record shows measuring, the posting asks to improve).
- The terms check has no state between covered and unsupported, so partial evidence reads as "no evidence".

## 2026-11-18 · upstream 682eb59 (PRs #22–#24 and the Stage 1 parts of later PRs) · shared evaluation standard

Upstream made one scoring standard for its batch job search and Stage 1. This port brings the standard and the Stage 1 changes; search, the tracker and the application queue follow separately.

| Here | Upstream source | Changes |
|---|---|---|
| agents/evaluation.md | same | Rubric, classifying asks, restatement groups, the `shared-2` calculation, requirements met and the Promising / Stretch / Deprioritize label kept. Name and personal examples removed. Search-only fields (coverage hashes, deferred tags, L1, calibration set) left out until search is ported. Conditions are judged against the user's preferences instead of upstream's fixed location rules and checker. Pay is shown, not gated. The source guard (`jd_ingest.py`) left out; the key is built with `jd_key.py` as before |
| tools/evaluation.py | same | Docstring generalized; `career_ids` skips career/_templates/, whose placeholder IDs are not records |
| tools/jd_key.py | same | Unchanged apart from the docstring: sample-person record IDs, "older than three weeks" for `--stale` |
| tools/current_view.py | same | Whole-word search, and a line saying when nothing matches |
| tools/test_evaluation.py | same | Command-line checks run on a temporary copy of the sample person; a check that the shipped skeleton holds no record IDs |
| agents/stage-1-evaluate.md | same | Tags classified by the shared rules; step 2 becomes "Shared evaluation" (record IDs on every score above 0, groups, assessment.json); the verdict shows baseline, adjustment, requirements met and the computed label; comparisons use "Label". The product's own Phase 3 changes (condition shorthands, no scores in questions, fit-check.md) kept |
| agents/stage-1-full-evaluation.md | same | Score key from the shared rubric; required / responsibility labels; one rating per competency |
| AGENTS.md, START.md, README.md, tools/README.md | same | Routing reads agents/evaluation.md for Stages 1 and 2; tool kit adds evaluation.py and the career files; labels renamed |

**Changed for users:** fits move. Nice-to-haves now count at half weight, restatements count once, and the bands are 75 / 60 instead of 80 / 70 / 60. "Pursue" becomes "Promising". Earlier fit checks are not recalculated.

**Settled upstream from the 2026-11-16 open decisions:** nice-to-haves at half weight; one record satisfying two tags counts once when the tags are grouped as restatements. Still open: half-met compound asks and verb shifts, and partial evidence in the terms check.

**Confident figures, made a choice:** upstream states recalled working figures (team size, durations, counts) without "about" for its owner. Here it is a question in the preferences' Résumé presentation section ("Recalled working figures"); claim wording, AGENTS.md and the Stage 2 report apply it only when the user chooses it, and the default keeps the record's qualifiers. Dropped qualifiers are listed in `plan.md`, not `sources.md`, because every `sources.md` line is read as a résumé line.

**Not ported:** the rule that test material is never career evidence waits for the search tests.

## 2026-11-18 · upstream 682eb59 (PRs #33, #34, #36, #38) · application tracker

Upstream's tracker follows every job from queue to last reply, one event file per event. This port brings the tracker for archived applications and their replies. The queue side (board rows, Build résumé and Drop, `update-queue`, `import-queue`) is ported as code but waits for career informed search.

| Here | Upstream source | Changes |
|---|---|---|
| tools/tracker.py | same | Event types, the one-file-per-event store, derived status, validation, `add-archive`, `add-event`, `save-email`, `status`, `board` and the queue commands kept. Name removed; the `julian` source becomes `user`. Dates use the computer's local time zone, or `TRACKER_TZ`, instead of New York. PyYAML falls back to the setup environment like the other scripts. Staleness defaults to 21 days when there are no search criteria. The board's buttons tell "your assistant", not Claude. Without search, the board explains the empty queue and `update-queue` stops with a clear message |
| tracker/README.md | same | Rewritten for a user: what is theirs, rules, event schema, what to say in a conversation, commands, a `save-email` path for pasted emails and other mail services, email scope. The queue board described as coming with search |
| tracker/events/README.md | new | Marks the folder as the user's data, empty until they apply |
| tools/test_tracker.py | same | Runs on a temporary copy of the sample person's archive and tracker instead of upstream's own events; queue tests use made-up queued entries; new checks for the empty-queue message, the 21-day default, `update-queue` without search and the sample email's hash |
| examples/sample-person/applications/, examples/sample-person/tracker/events/ | new | Riley's made-up application to the sample posting, an acknowledgment email saved by `save-email`, and three events made by the tool |
| agents/archive.md | same | `add-archive` after archiving; the product's "Logging replies" section now writes tracker events (`save-email` for an email, `add-event` for a reply the user reports); updates.md kept as a mirror |
| applications/README.md | same | Correspondence section; updates.md mirrors the tracker |
| AGENTS.md | same | Tracker events are the user's data; the application session may log replies; routing row T; scripts table |
| tools/check_skeleton.py | — | tracker/events/ is a data area; only its README may ship |
| .gitignore, README.md, START.md, tools/README.md | same | Board page ignored; tracker in the status list, the data table and the update command; "show my applications" and pasted replies in START.md |

**Not ported yet:** the search-side tracker steps in agents/job-search.md ("update queue", Drop authorization) and the queue routing row; they come with career informed search.

## 2026-11-18 · upstream d80925b (PRs #22–#40, search parts) · career informed search, the application queue and HiringCafe

The search toolkit, its shared conditions, the queue's local board server and the shortcuts for each AI tool. HiringCafe is the first job source, with setup steps for each AI tool.

| Here | Upstream source | Changes |
|---|---|---|
| agents/job-search.md | same | Rewritten for any user and any AI tool: a "Before the first search" check (HiringCafe connected, search criteria filled through an information update, capability profile built), "Showing the cards" for chat, local and cloud sessions, the footer's Session label. Commands and run discipline kept |
| job-search/ tools, schemas, scoring.md, jd-ingestion.md, README.md, runs/README.md | same | Name removed. `pipeline.py` searches from the criteria's `center` and radius instead of New York, stops with a message while the criteria are empty, and reads the capability profile from career/. `career_ids` is shared with Stage 1 |
| job-search/hiringcafe-setup.md, .mcp.json, .gemini/settings.json | new | HiringCafe's connector (`https://hiringcafe.com/api/mcp`, no account) for Claude Code, Claude apps, Codex and ChatGPT, Gemini CLI and other tools; Claude Code and Gemini CLI find it in the folder's own settings |
| tools/conditions.py | same | Measures from the user's `center` ("City, ST" or coordinates) anywhere in the US, not Midtown. Upstream's New York aliases become the user's `metro_aliases` and `partly_inside`. A bare state fails only when every place in it is beyond the radius. New: a workplace type the user does not accept fails |
| tools/us-places.json.gz, tools/build_us_places.py | tools/metro-places.json, build_metro_places.py | Every US place (39,548 names, ZIP-code centroids from the zipcodes package, MIT) instead of NY, NJ and CT distances from Midtown; 416 KB compressed |
| tools/evaluation.py | same | `career_repo()`: `ARB_CAREER_REPO` points every tool at another career folder (the tests use the sample person) |
| career/search-criteria.yaml, career/_templates/capability-profile.yaml | career/search-criteria.yaml, job-search/capability-profile.yaml | An empty criteria file with guidance; a profile template. Both are the user's data. The profile moves into career/ |
| examples/sample-person/career/search-criteria.yaml, capability-profile.yaml | new | Riley's search in Columbus, Ohio, and a profile built from the sample records |
| job-search/tests/ | same | Run on the sample person's records and profile and on a made-up New York searcher (fixtures/criteria-nyc.yaml, only the families the tests name). Record IDs renamed to the sample's. The regression set's five public postings kept for intake and L1 |
| tools/tracker.py, tracker_server.py, tests | same (PRs #39, #40) | As in the tracker port, plus: **changed here first** (upstream may want these): the server answers only requests addressed to 127.0.0.1 or localhost (DNS rebinding); a busy port moves to the next free one with a clear message; the shortcut test skips without `tomllib` (Python before 3.11). Server tests use the synthetic fixture run |
| .claude/skills, .agents/skills, .gemini/commands, GEMINI.md | same | Name and time zone removed; Git steps only where the copy uses Git. **Changed here first:** a third way to show the queue for cloud sessions (send `board.html`; a 127.0.0.1 address would point at the cloud machine), and Codex's shortcuts written `$queue` (Codex mentions skills with `$`) |
| agents/evaluation.md, agents/stage-1-evaluate.md | same | The search parts of the standard, the shared conditions checker and the Stage 1 source guard (`jd_ingest.py`) restored |
| tracker/README.md, AGENTS.md, START.md, README.md, tools/README.md, tools/check_skeleton.py | same | Queue routine, local board and shortcut table; search and queue routing rows; job-search/runs/ and the criteria are user data; Step 3 in START.md; the update command adds job-search and the shortcut folders. The skeleton guard lets verbatim public postings in test fixtures keep the employer's published email address |

**Not ported:** upstream's calibration set (real postings scored against the owner's records and estimates) and the regression set's saved judgments (they cite the owner's records); the agent half of the regression cases is not tested here. Upstream's search criteria and capability profile (personal).

## 2026-12-04 · product first (no upstream) · first run, self-reported skills and the record page

Built here first, from the first alpha user's run (Resume issues #93 and #91). Upstream may want the self-report rule, the minimum fit, `diagnose` and the lead-title fix.

| Here | Changes |
|---|---|
| agents/first-run.md, START.md, AGENTS.md | New first run: import résumés or a CV into one timeline (conflicts asked together), skills review, search setup with **Recommended to explore**, a search with an optional minimum fit, then Stage 2 from the same evaluation. The chronological interview becomes "Go deeper". Getting started offers the first run for an empty record |
| tools/onboarding.py, tools/pages/ | The skills-review and search-setup pages, built from an agent draft; answers come back by **Copy my answers** in any AI tool. `import-review` writes ratings; `apply-search` writes the criteria and keeps the file's comments |
| career/skills/records.md, career/_templates/skill-report.md, schema | New `skill_report` record: the user's own 0–3 rating, profile-level or for one role. Blank earns nothing; 0 is kept |
| agents/evaluation.md, tools/evaluation.py, tools/jd_key.py, job-search/tools/pipeline.py | **Self-reported skills:** a rating can back a plain tool-use ask without a story. It is a ceiling, not a score: 2 or 3 supports at most 3, 1 at most 1, never 4. Both scorers reject a score above the ceiling when every cited record is a self-report |
| job-search/tools/pipeline.py, cards.html, agents/job-search.md | `plan --min-fit P` ("10 cards at 70%+"): only cards at P% or above count and show; labels unchanged. `diagnose RUN` explains a short run: discovery problem, no results, conditions, missing evidence or below threshold, with near matches. `include_undisclosed_pay: false` excludes postings without pay. Domain searches pair each field with the user's lead title instead of a fixed "product manager" |
| tools/record_page.py | One page showing the whole record, with empty parts explained; IDs behind a switch |
| examples/first-run-test/ | Casey Rivera (fictional): two résumés, a CV and three postings, with what a correct first run shows |

## 2026-12-04 · upstream 7ecc98f and c9ce4e5 · the card number is a goal

A first run asked for 10 cards at 70% or above and stopped silently at the 30-posting fetch limit with 1 card. It looked like only one job existed.

| Here | Upstream source | Changes |
|---|---|---|
| job-search/tools/pipeline.py | same (`card_progress`, `top_up`, `findings`, `funnel`, `missing_records`, `stop_reason`, `top-up --more`) | At the fetch limit `top-up` pauses (`ask`) with the reason, a funnel from searches to cards, findings and options (keep going, broaden, a career interview when 40%+ of scored asks are gaps with no record). `--more` (the user said keep going) lifts the limit until the cards are reached: batches are sized from the card rate so far, and the run pauses again only for a new finding. The minimum fit is this copy's own `plan --min-fit` and `is_card` (built here first, above); upstream's version of it was dropped in the merge. Upstream's history filter and multi-source parts left out |
| agents/job-search.md, job-search/README.md | same | The number is a goal; the delivery's first line says why a short run stopped and how far it looked; a career interview is the "record more" option |
| job-search/tests/test_card_targets.py | same | The exhausted-pool test now checks the reason and funnel; new tests for the fetch-limit question and the minimum fit |

**Not ported yet:** upstream's per-run facts (`career/facts.yaml` computed into the plan, and `result` refusing drafts that contradict them), Indeed and the multi-source search, the field-search and source-budget changes of the same day.

## 2026-12-04 (second) · upstream 3a3c6b2, 721949d, a94fcb1, 02ff124 and c9ce4e5 · facts, empty searches and plan options

| Here | Upstream source | Changes |
|---|---|---|
| job-search/tools/intake.py, hiringcafe.py | `EMPTY_REPLIES`, `search_log` | HiringCafe's own "No jobs matched" reply is an empty search (`hiringcafe-empty`, its words under `empty_reply`), not an unrecognized response that stops the run. The funnel already names empty searches. Indeed's reply left out |
| job-search/tools/jd_ingest.py | `write_artifact` | Re-running extract (as a top-up does) keeps the requirement map already rendered for the same posting text; changed text never keeps it |
| job-search/tools/pipeline.py, career/search-criteria.yaml | `domain_searches`, `no_repeats`, per-family `sources` and `filters`, the source's `results_per_query` | One field search per domain was already the rule here (no family × field pairings). Added `domain_title` (or `false`), per-family `sources` (others listed in `not_planned`) and `filters` (for example `max_years_experience`), HiringCafe's `results_per_query` as the `limit` argument (template default 25), and a refusal of two identical searches. Upstream's Director family stays upstream |
| career/facts.yaml, job-search/tools/pipeline.py | `load_facts`, `run_facts`, `fact_errors` | One empty facts file: work authorization, the fields the user counts years in, people management, degrees. `plan --run-date` computes years per field into `facts.years`; `result` refuses an authorization ask left unknown once recorded, or a note more than a year off the computed years. Generalized from upstream's fixed "years in product" to each field's own `terms`. Unrecorded facts are left out of the plan, so nothing is checked until the user records them |
| tools/check_skeleton.py | — | `career/facts.yaml` joins the skeleton and must stay empty (checked line by line, no YAML library) |
| career/preferences.md, career/README.md, agents/job-search.md, agents/evaluation.md, agents/stage-3-copy.md | same | Authorization, sponsorship and the years count point to the facts file; evaluators copy `facts` from plan.json instead of counting |
| examples/sample-person/career/facts.yaml | — | Made-up facts for the sample person, used by the tests |

**Not ported yet:** Indeed and the multi-source search (source budgets, pacing, `search_first`, the daily-limit rule), held until a real Indeed run works upstream.

**Never ported:** the upstream user's facts, Director family, search titles and fields.

## 2026-12-04 (third) · product first (no upstream) · About you on the search setup page, and the link check

| Here | Changes |
|---|---|
| tools/onboarding.py, tools/pages/search.html, base.css | **About you** on the search setup page: authorized to work in the US, sponsorship, "U.S. person", years of experience per field (start month, other names postings use, what counts) and who the user has managed. `apply-search` writes them to `career/facts.yaml` before the criteria, so a wrong month stops both; a blank answer never erases a recorded fact. The agent may suggest fields and start months from the record; recorded facts win |
| agents/first-run.md | The draft's `tenure` suggestions; authorization and management are never drafted |
| tools/validate.py | Links inside code (inline spans and code blocks) are not checked; ```yaml blocks, which hold records, still are. `output/` and `out/` (local drafts, git-ignored) are skipped. The code part went upstream the same day |

Upstream may want About you for its own onboarding and the link-check fix.
