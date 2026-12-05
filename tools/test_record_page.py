"""Regression checks for the record page (tools/record_page.py).

Run: python3 -B -m unittest discover -s tools -p 'test_*.py'
Builds pages from a small made-up record and from the fictional sample person (examples/sample-person),
never from your own record.
"""
import collections
import re
import shutil
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
import record_page  # noqa: E402

# An organization folder as the template writes it: records carry only the code, the employer's name is in
# the collection heading. One story belongs to two roles, one has no title, one cites another by ID, one
# belongs to no role; a project groups them, and one result is linked only from the project.
ROLES = """\
---
record_type: "role_collection"
organization_id: "ACM"
---

# Acme Widgets roles

```yaml
id: "ACM-ROLE-001"
record_type: "role"
organization_id: "ACM"
title: "Analyst"
start: "2018-01"
end: "2020-06"
associated_experiences: ["ACM-EXP-001", "ACM-EXP-002"]
```

```yaml
id: "ACM-ROLE-002"
record_type: "role"
organization_id: "ACM"
title: "Lead Analyst"
start: "2020-06"
end: "2022-03"
associated_experiences: ["ACM-EXP-002", "ACM-EXP-003"]
```
"""
EXPERIENCES = """\
---
record_type: "experience_collection"
organization_id: "ACM"
---

# Acme Widgets experiences

```yaml
id: "ACM-EXP-001"
record_type: "experience"
organization_id: "ACM"
title: "Pricing model"
current_account: "Built the pricing model the sales team used."
capabilities: ["CAP-pricing"]
tools: ["Excel"]
outcomes: ["ACM-OUT-001"]
```

```yaml
id: "ACM-EXP-002"
record_type: "experience"
organization_id: "ACM"
current_account: "Ran the weekly forecast review with finance and operations leads, building on ACM-EXP-001."
outcomes: ["ACM-OUT-001"]
```

```yaml
id: "ACM-EXP-003"
record_type: "experience"
organization_id: "ACM"
title: "Vendor onboarding"
current_account: "Onboarded twelve vendors."
capabilities: ["CAP-pricing"]
```

```yaml
id: "ACM-EXP-004"
record_type: "experience"
organization_id: "ACM"
title: "Office move"
current_account: "Planned the office move."
```

```yaml
id: "ACM-OUT-001"
record_type: "outcome"
title: "Forecast accuracy"
current_interpretation: "Forecast error fell over two quarters."
```

```yaml
id: "ACM-OUT-002"
record_type: "outcome"
title: "Vendor count"
current_interpretation: "Twelve vendors onboarded."
```
"""
PROJECTS = """\
---
record_type: "project_collection"
organization_id: "ACM"
---

# Acme Widgets projects

```yaml
id: "ACM-PROJ-PLAN"
record_type: "project"
organization_id: "ACM"
title: "Planning overhaul"
date: null
date_note: "2019-2021"
associated_experiences: ["ACM-EXP-001", "ACM-EXP-002"]
outcomes: ["ACM-OUT-001", "ACM-OUT-002"]
```
"""
OTHER = """\
# Earlier work

```yaml
id: "beta-clerk-2015"
record_type: "role"
organization: "Beta Stores"
title: "Clerk"
start: "2015-01"
end: "2017-12"
associated_experiences: ["beta-clerk-2015-EXP-001"]
```

```yaml
id: "beta-clerk-2015-EXP-001"
record_type: "experience"
title: "Stock counts"
current_account: "Ran monthly stock counts."
```
"""
EDUCATION = """\
# Education

```yaml
id: "state-ba-2014"
record_type: "education"
organization: "State University"
title: "Bachelor of Arts"
start: "2010-09"
end: "2014-05"
associated_experiences: ["state-ba-2014-EXP-001"]
```

```yaml
id: "state-ba-2014-EXP-001"
record_type: "experience"
title: "Thesis"
current_account: "Wrote a thesis on retail logistics."
```
"""
SKILLS = """\
# Skills review

```yaml
id: "SKILL-excel"
record_type: "skill_report"
title: "excel"
rating: 3
rating_label: "Advanced"
associated_roles: []
```

```yaml
id: "SKILL-python"
record_type: "skill_report"
title: "Python"
rating: 1
rating_label: "With guidance"
```
"""
VOCABULARY = """\
# Vocabulary

- **CAP-pricing** — Pricing Analysis
"""
PREFERENCES = """\
# Preferences

## What you want next

> Keep building forecasting tools, as in [ACM-EXP-002](acme/experiences.md#acm-exp-002).
"""


def visible_text(page):
    page = re.sub(r'<span class="rid">.*?</span>', "", page, flags=re.S)
    return re.sub(r"<[^>]+>", " ", page)


class MadeUpRecord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp())
        files = {"career/acme/roles.md": ROLES, "career/acme/experiences.md": EXPERIENCES,
                 "career/acme/projects.md": PROJECTS, "career/experience/records.md": OTHER,
                 "career/education/records.md": EDUCATION, "career/preferences.md": PREFERENCES,
                 "career/skills/records.md": SKILLS, "career/vocabulary.md": VOCABULARY}
        for rel, text in files.items():
            (cls.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (cls.root / rel).write_text(textwrap.dedent(text), encoding="utf-8")
        cls.page = record_page.build(cls.root)
        cls.text = visible_text(cls.page)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root)

    def test_organization_code_resolves_to_employer_name(self):
        self.assertIn("<summary>Acme Widgets</summary>", self.page)
        self.assertNotIn("<summary>Other</summary>", self.page)
        self.assertNotIn("<summary>ACM</summary>", self.page)

    def test_newest_employer_first(self):
        self.assertLess(self.page.index("<summary>Acme Widgets"), self.page.index("<summary>Beta Stores"))

    def test_each_story_and_result_written_once(self):
        ids = collections.Counter(re.findall(r' id="([^"]+)"', self.page))
        self.assertEqual([i for i, n in ids.items() if n > 1], [])
        for rid in ("acm-exp-001", "acm-exp-002", "acm-exp-003", "acm-exp-004", "acm-out-001", "acm-out-002",
                    "acm-proj-plan", "state-ba-2014-exp-001", "beta-clerk-2015-exp-001"):
            self.assertEqual(ids[rid], 1, rid)
        self.assertIn("Also in this role:", self.page)

    def test_every_link_lands_on_the_page(self):
        ids = set(re.findall(r' id="([^"]+)"', self.page))
        self.assertEqual(set(re.findall(r'href="#([^"]+)"', self.page)) - ids, set())

    def test_no_empty_headings_and_untitled_story_is_named_by_its_words(self):
        self.assertNotRegex(self.page, r"<h[1-6]>\s*</h[1-6]>")
        self.assertIn(">Ran the weekly forecast review with finance and…</a>", self.page)

    def test_ids_in_text_and_preferences_become_named_links(self):
        self.assertNotRegex(self.text, r"\bACM-(EXP|OUT|PROJ|ROLE)-")
        self.assertIn('href="#acm-exp-001">Pricing model</a>', self.page)
        self.assertIn("Keep building forecasting tools", self.page)

    def test_project_shows_its_stories_and_unlinked_results(self):
        project = self.page[self.page.index('id="acm-proj-plan"'):]
        self.assertIn("Planning overhaul", project)
        self.assertIn("Stories:", project)
        self.assertIn("Twelve vendors onboarded.", project)  # linked from no story, so written out here

    def test_story_without_a_role_stays_with_its_employer(self):
        acme = self.page[self.page.index("<summary>Acme Widgets"):self.page.index("<summary>Beta Stores")]
        self.assertIn("Not linked to a role yet", acme)
        self.assertIn("Planned the office move.", acme)

    def test_education_shows_its_stories(self):
        edu = self.page[self.page.index('id="education"'):]
        self.assertIn("Wrote a thesis on retail logistics.", edu)


    def skill_row(self, name):
        rows = re.findall(r"<tr><td>([^<]*?) <button.*?</td>(.*?)</tr>", self.page[self.page.index('id="skills"'):], re.S)
        return {n: rest for n, rest in rows}.get(name)

    def test_skills_merge_rating_tags_and_tools(self):
        evidence = {s["name"]: s for s in record_page.skill_evidence(*self.loaded())}
        pricing = evidence["Pricing Analysis"]  # the tag shows by its vocabulary name
        self.assertEqual(pricing["stories"], ["ACM-EXP-001", "ACM-EXP-003"])
        self.assertEqual(pricing["roles"], ["ACM-ROLE-001", "ACM-ROLE-002"])
        excel = evidence["excel"]  # the rating and the story's tool are one skill, whatever the case
        self.assertEqual([r["id"] for r in excel["ratings"]], ["SKILL-excel"])
        self.assertEqual(excel["stories"], ["ACM-EXP-001"])
        self.assertNotIn("Excel", evidence)

    def test_skills_table_keeps_rating_apart_from_evidence(self):
        self.assertIn("3 · Advanced", self.skill_row("excel"))
        self.assertIn('href="#acm-exp-001">Pricing model</a>', self.skill_row("excel"))
        self.assertIn("No story yet", self.skill_row("Python"))
        self.assertIn("Not rated", self.skill_row("Pricing Analysis"))
        self.assertIn("3 skills and tools · 2 shown by stories · 2 rated by you · 1 rated with no story yet", self.page)

    def loaded(self):
        recs, _ = record_page.load_records(self.root)
        return recs, record_page.vocabulary_labels(self.root)


    def test_every_item_has_a_correct_this_button_naming_it(self):
        buttons = re.findall(r'<button class="fix" type="button" data-fix="([^"]*)">', self.page)
        self.assertIn("Story &quot;Pricing model&quot; [ACM-EXP-001 · career/acme/experiences.md]", buttons)
        self.assertIn("Role &quot;Lead Analyst&quot; [ACM-ROLE-002 · career/acme/roles.md]", buttons)
        self.assertIn("Result &quot;Forecast accuracy&quot; [ACM-OUT-001 · career/acme/experiences.md]", buttons)
        self.assertIn("Project &quot;Planning overhaul&quot; [ACM-PROJ-PLAN · career/acme/projects.md]", buttons)
        self.assertIn("Skill or tool &quot;Python&quot;", buttons)
        self.assertIn("The &quot;Work experience&quot; section: something to correct or add", buttons)
        for rid in ("ACM-EXP-001", "ACM-EXP-002", "ACM-EXP-003", "ACM-EXP-004", "ACM-OUT-001", "ACM-OUT-002",
                    "ACM-ROLE-001", "state-ba-2014", "state-ba-2014-EXP-001", "beta-clerk-2015"):
            self.assertEqual(sum(f"[{rid} · " in b for b in buttons), 1, rid)

    def test_page_carries_the_hand_over_script(self):
        self.assertIn("function handBar(", self.page)
        self.assertNotIn("/*ANSWERS_JS*/", self.page)
        self.assertIn("Please update my career record with these corrections.", self.page)


class SamplePerson(unittest.TestCase):
    def test_sample_page_builds_without_visible_ids(self):
        page = record_page.build(REPO / "examples" / "sample-person")
        self.assertIn("Northwind Logistics", page)
        self.assertNotRegex(visible_text(page), r"\b[A-Z]{2,4}-(EXP|OUT|PROJ|ROLE)-\d")
        ids = set(re.findall(r' id="([^"]+)"', page))
        self.assertEqual(set(re.findall(r'href="#([^"]+)"', page)) - ids, set())


if __name__ == "__main__":
    unittest.main()
