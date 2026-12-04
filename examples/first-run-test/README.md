# First-run test person (fictional)

Casey Rivera does not exist. Use these files to test the [first run](../../agents/first-run.md) from a fresh copy, the same way each time, without anyone's real data. For the made-up person whose record is already filled, see the [sample person](../sample-person/README.md).

| File | What it tests |
|---|---|
| [documents/resume-2025-operations.md](documents/resume-2025-operations.md) | The current résumé |
| [documents/resume-2023-admin.md](documents/resume-2023-admin.md) | An older résumé that overlaps it: an earlier title at the same employer, other tools, and two conflicts |
| [documents/cv.md](documents/cv.md) | A CV with a part-time job and volunteering the résumés leave out |
| [postings/strong-operations-coordinator.md](postings/strong-operations-coordinator.md) | A job that clears 70% only when the skills review records Excel and Outlook |
| [postings/stretch-project-manager.md](postings/stretch-project-manager.md) | A long shot: PMP, budgets over $1M, Jira |
| [postings/poor-data-engineer.md](postings/poor-data-engineer.md) | A poor fit |

## How to run the test

1. Make a fresh copy of the tool ([README](../../README.md#easiest-let-your-ai-tool-set-it-up)) and open your AI tool in it.
2. Say **Read START.md and follow it. Here are my résumés.** and attach the three files in `documents/` (as they are, or saved as PDF or Word first).
3. Go through the skills review and the search setup as Casey would (below), then search.
4. If HiringCafe is not connected or the search finds nothing, paste `postings/strong-operations-coordinator.md` instead and continue from the fit check.
5. Say **build résumé** for the strong job and wait for the checked PDF.
6. Ask for the first-run log (`output/onboarding/first-run-log.md`).

Answers that play Casey: rate Microsoft Excel 2, Microsoft Outlook 3, Kronos 2 (for the Lakeview role), Slack 0, and leave the rest blank. In the search setup keep Operations Coordinator, add **Clinic operations** as a field, choose Hybrid and On-site around Columbus, OH within 25 miles, minimum $45,000 a year, and **10 cards at 70% or above**.

## What a correct run shows

**Import**

- One timeline with three positions: Operations Coordinator and Administrative Coordinator at Lakeview Health Partners, Store Supervisor at Greenleaf Grocers, plus the part-time cashier job from the CV. Overlapping bullets are merged, and each record names the documents it came from.
- Two conflicts are asked about together, not settled silently: the Greenleaf start date (Jun 2017 or Aug 2017) and the clinic count (12 or 14).
- The Mid-Ohio Food Collective volunteering appears under additional experience.
- `validate.py` passes.

**Skills review**

- The page offers the common tools and, for each role, suggestions the documents do not name. Excel and Outlook, which only the 2023 résumé names, appear as supported for the Administrative Coordinator role.
- After import, `career/skills/records.md` holds exactly the ratings given; skipped skills have no record.

**Search setup**

- Operations Coordinator is checked; Administrative Coordinator is offered. Two to four **Recommended to explore** items each give a reason that names real work (for example Scheduling Coordinator, from staff scheduling across clinics), unchecked.
- `career/search-criteria.yaml` holds the choices and keeps its comments. The 70% minimum is used for this search only.

**Fit for the strong posting** (agent judgment, so a range, not a number)

- With the Excel and Outlook ratings: about 75–85%, Promising or Stretch. The Excel and Outlook asks cite the self-reports at 3 at most.
- Without them, those two asks score 0 and the fit falls to about 55–60%. A no-match diagnosis names them as missing evidence and asks one question.
- The stretch posting lands below 60% (PMP, budget and years unmet); the data engineer posting far below.

**Résumé**

- Built for the strong posting from the same evaluation, without re-entering the posting. BUILD OK with a one-line check summary, or "Résumé drafted; PDF not built" with the blocker.
- No skill or tool appears that is neither in the records nor rated by Casey.

## What to record for the alpha

From the first-run log: time to the first cards and to the first checked PDF, the number of replies in each step, which questions changed a result or the draft, whether a job worth pursuing appeared, and where help was needed.
