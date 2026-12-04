# First run: from résumés to a checked résumé

Part of the [agent guide](../AGENTS.md). **Load when:** a new user starts with an empty or partial record and wants to begin: they attach or paste résumés or a CV, say "quick start", "help me fill my record" on a first run, or continue the first run in a later session. **Also read:** [information update](information-update.md) and the [schema](../schema/experience-schema.md) before writing records, [Self-reported skills](evaluation.md#self-reported-skills) before the skills review, [search](job-search.md) before searching, and the Stage 2 modules ([Routing](../AGENTS.md#routing-read-the-modules-for-the-task)) before building.

The first run takes the user from a fresh copy to one checked résumé for a job they chose, in one sitting, starting from the documents they already have. Ask little, and carry every answer forward. The full chronological interview ([Filling the career record](../AGENTS.md#filling-the-career-record)) comes later and is optional; offer it once the first résumé is out.

| Step | The user | The agent |
|---|---|---|
| 1. Import | Attaches one résumé, or several and a CV | One reviewed career timeline in the record |
| 2. Skills review | Rates skills on the **Upload and validate** page | Imports the ratings, applies corrections |
| 3. Search setup | Chooses roles, fields, place and pay on the **Refine your search** page | Saves the search criteria |
| 4. Search | Names how many cards, and a minimum fit if they want one | Cards, or a plain explanation of why there are none |
| 5. Build | Picks one job | A tailored, checked résumé from the same evaluation |

**Authorization.** The user's request to start, or the documents they attach for it, is the request in words for an [information update](information-update.md) limited to career/, source-material/ and Curriculum-Vitae.md. The search-setup answers are the request to change `career/search-criteria.yaml` and the matching sections of `career/preferences.md`. Searching and building are application work and change no records.

**Bypass.** The user can say "search now" at any point. Then ask only for what the search cannot run without: one role, the ways of working, and a place when not remote only. Reuse anything already saved. Unrated skills simply earn no credit.

## 1. Import

1. Save each document unchanged as text: the CV as the [CV snapshot](../source-material/cv/README.md), each résumé under `source-material/documents/<YYYY-MM-DD>-imports/` with its original file name. Name these files in the records' `account_basis`.
2. Build **one** chronological timeline from all of them. One role record per position, whichever documents mention it. Where documents describe the same role, merge their bullets into one set of experience records, keep each distinct claim once, and name every document it came from in `account_basis`. Put tools a document names for a role in that role's `tools`. Add education and credentials. Fill `career/contact.json` from the résumé header.
3. **Material discrepancies** (different dates, titles, employers or numbers for the same thing) are never settled silently. Keep both versions in `evidence_notes` and list each as a correction for the review page, with the versions as options.
4. Run `python3 tools/validate.py` and fix every error.

## 2. Skills review

1. Write a draft JSON (in `output/onboarding/`) for the **Upload and validate** page:
   - `imported`: the file names.
   - `roles`: newest first, each with `id`, `title`, `organization`, `client` (if any), `dates`, two to four `bullets` from the records, `supported` (skills and tools the documents name for it), `suggested` (three to five skills or tools common in that kind of work that the documents do not name) and `more_suggested` (up to eight more).
   - `education`, and `corrections`: `[{"id", "question", "options"}]`.
   - Optionally `profile_suggested`: `{"Group name": [skills]}` for the user's field, beyond the built-in common tools (`onboarding.py catalog`).

   Suggestions are questions, not claims: name skills that are plausible for the work, never ones the user has already been asked about (the page marks earlier ratings).
2. Run `python3 tools/onboarding.py review-page DRAFT -o output/onboarding/review.html` and show it the way [cards are shown](job-search.md#showing-the-cards). Tell the user in two lines: rate what applies (0 never used · 1 with guidance · 2 independently · 3 advanced), leave the rest blank, and when done press **Copy my answers** (at the top or bottom of the page, available from the start) and paste them into the chat.
3. If the user cannot open the page, show one compact table per group in the chat and accept short replies such as "Excel 3, Word 2, SQL 0". Write the same answers JSON from them.
4. Save the pasted answers to a file and run `python3 tools/onboarding.py import-review FILE`. Then apply what it returns under `for_the_agent`: each correction as the user chose it (a dated clarification with their words, the other version kept in `evidence_notes`), and each role note as a dated clarification on that role. Run `validate.py`. Report in one line, for example "Saved 14 ratings, 2 corrections and 1 role note."

## 3. Search setup

1. Write a draft JSON for the **Refine your search** page:
   - `center`: from the contact details or the newest role, as "City, ST".
   - `roles`: titles from the record, newest first; check the one or two that match the user's latest work.
   - `fields`: industries or product areas from the record, unchecked unless the user said they want them.
   - `recommended`: two to four adjacent roles or fields under **Recommended to explore**, each `{"kind": "role" | "field", "name", "reason"}`. The reason is one line naming real work in the record ("Builds on your product demos and customer acceptance work"). Never recommend from a skill the record does not show.
   - `min_fit`: 70 on the first run (the user can clear it); otherwise leave it out. Anything the preferences already hold is prefilled by the script.
   - `tenure`: one or two suggestions for **Years of experience** under **About you**, each `{"field", "start": "YYYY-MM", "rule"}`: the field of the checked roles and the start month of the earliest record role in it, with a rule naming the roles that count ("Supply analyst at Brightway onward"). The page marks them as suggestions to check. Never suggest a field the record does not show. Work authorization, sponsorship, "U.S. person" and who they managed are never drafted: the user answers them, and blank stays unrecorded. What [career/facts.yaml](../career/facts.yaml) already holds is prefilled by the script and wins over a suggestion.
2. Run `python3 tools/onboarding.py search-page DRAFT -o output/onboarding/search.html`, show it, and ask for the pasted answers.
3. Save them and run `python3 tools/onboarding.py apply-search FILE --date DATE`. It also writes the **About you** answers to [career/facts.yaml](../career/facts.yaml); a blank answer leaves a recorded fact as it is. Record the same choices, in the user's terms, in the [preferences](../career/preferences.md) sections Location and working arrangement and What you want next. Run `validate.py`.
4. Build the capability profile ([search, Before the first search](job-search.md#before-the-first-search)). Self-reported skills may appear in it within their limits.

## 4. Search

Run the [search](job-search.md) with the run request `apply-search` returned: `pipeline.py plan --target N` plus `--min-fit P` when the user set a minimum. The minimum filters which cards count and show; it never changes a fit or a label.

When the run ends with fewer cards than asked, run `pipeline.py diagnose RUN` and explain the `bottleneck` in plain words before anything else:

- **discovery:** searches did not run (a connection or setup problem). Say so; never call it a search with no matches. Offer to retry, or to evaluate a posting the user pastes ([Stage 1](stage-1-evaluate.md)).
- **no results** or **thin results:** the titles, place or filters are too narrow. Offer one specific change.
- **conditions:** most jobs failed the user's own conditions; name which. Offer one specific change.
- **missing evidence:** the same ask kept scoring 0–1 (`common_evidence_gaps`). Ask one question about it, for example "Several jobs ask for SQL. Have you used it?" A yes is recorded in an information update, then the run is evaluated again; an unconfirmed skill never earns credit.
- **below threshold:** show the near matches as optional, each with what it misses.

Change a constraint or rerun only after the user agrees. Keep the threshold and hard conditions unless they change them.

## 5. Choose and build

The user picks one card ("build résumé for Acme", or Interested and update queue, then **Build résumé** on the board). Start [Stage 2](stage-2-resume.md) for that job from the run folder: take the posting text from the run, and build the files the build needs (the key, `scores.txt`, the plan) privately from the search evaluation, carrying over its scores and record IDs. The fit should match the card; if keying the posting again changes it, name the changed input. The user never re-enters the posting and is not asked again what the search already settled. Ask only for facts that would correct the draft or clearly improve it. Deliver the PDF with the one-line check summary and name the folder that holds the editable `resume.html`. If the PDF cannot be built, say "Résumé drafted; PDF not built", with the blocker and the fix.

Then offer the next step: another job from the cards, a cover letter, or the full career interview to strengthen the record.

The skills review is part of every first run. In regular use it comes back only for a new item the user adds ([Rating skills for a new item](information-update.md#rating-skills-for-a-new-item)).

## Measuring the first run

While testing with alpha users, keep a short log in `output/onboarding/first-run-log.md`: the clock time (from `date`) at the start, after import, after the skills review, at the first cards and at the first checked PDF; how many replies the user sent in each step; which questions changed a result or the draft; whether they found a role worth pursuing; and where they needed help. It stays outside the record.

## First-run footer

End each first-run reply that finishes a turn with the getting-started footer from [AGENTS.md](../AGENTS.md#getting-the-user-started), with the first-run progress line:

```
---

**Progress:** ✓ Import · ✓ Skills review · ○ Search setup · ○ Search · ○ Résumé  
**Next:** open the search page · search now  
**Also:** show my record · skip to a job posting  
**Session:** Information Update (career record) · Git 9f8b150  
Or reply in your own words.
```
