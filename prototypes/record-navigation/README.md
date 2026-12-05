# Record navigation prototypes (issue #91)

Throwaway prototypes, not part of the tool. Three ways to move around the same career record, so the user can
try each before one is built into `tools/record_page.py`. Remove this folder before the branch is merged.

| Prototype | Idea |
|---|---|
| A · Timeline (`timeline.html`) | Start from when things happened: employers as bars on a timeline; zoom into an employer to see its roles as bars, then a role's stories, then one story |
| B · Explorer (`explorer.html`) | A menu that stays on the left (career story, work › employer › role, education, other experience, skills, goals); the right side shows one item |
| C · Hub (`hub.html`) | Six topic tiles; each opens cards, each card opens the detail; "Back" goes up one level |

All three share `core.js`: the same screens, links between records that open the linked screen, browser Back,
and the "Correct this" tray. Lists show one line per item; full text appears only on an item's own screen.
Limits sit behind "What this does and doesn't claim".

Shown: the career record. Left out on purpose: tool settings (location and screening rules, pay, résumé
presentation, application answers, search criteria, standing facts), which are to get their own settings view.

    ARB_CAREER_REPO=/path/to/career-repo python3 prototypes/record-navigation/build.py

writes `output/prototypes/record-navigation/` in that career repository.
