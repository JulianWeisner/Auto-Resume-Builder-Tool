# Self-reported skill: blank block

Copy into [career/skills/records.md](../skills/records.md). Normally `tools/onboarding.py import-review` writes these for you from the skills review. One record per skill, plus one per role when you rated a skill for a specific role.

<a id="skill-{skill-slug}"></a>
```yaml
id: "SKILL-{skill-slug}"            # SKILL-<skill>; add -AT-<role-id> for a rating given for one role
record_type: "skill_report"
title: "{Skill or tool, as the user names it}"
category: "{Office and collaboration | Everyday work skills | Role suggestion | Your own addition}"
rating: {0-3}                       # 0 never used · 1 with guidance · 2 independently · 3 advanced
rating_label: "{Never used | With guidance | Independently | Advanced}"
associated_roles: []                # only when the user rated it for that role or a record places it there
years_of_use: null                  # only when the user stated it
user_note: null                     # the user's own words, if any
recorded_on: "{YYYY-MM-DD}"
account_basis: "user self-report in the skills review"
verification: "user self-report"
```
