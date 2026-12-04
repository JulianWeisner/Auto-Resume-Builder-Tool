"""First-run pages and imports (tools/onboarding.py) and the record page (tools/record_page.py).

Run: python3 -B -m unittest discover -s tools -p 'test_*.py'
Works on a temporary copy of the fictional sample person's record (examples/sample-person) plus the
empty search criteria, never your own record.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SAMPLE = REPO / "examples" / "sample-person"
ROLE = "brightway-analyst-2016"


def ratings(*rows):
    return {"kind": "skills-review", "version": 1, "made_on": "2026-12-04", "next": "search",
            "ratings": [{"skill": s, "category": c, "role": r, "rating": n} for s, c, r, n in rows],
            "role_notes": {ROLE: "Team of three"}, "corrections": {"c1": "Jun 2016"}}


SEARCH = {"kind": "search-setup", "version": 1, "next": "search", "roles": ["Operations Manager"],
          "fields": ["Grocery"], "recommended": [{"kind": "role", "name": "Inventory Planner"}],
          "workplaces": ["remote", "hybrid"], "center": "Columbus, OH", "radius_miles": 40,
          "local_region": "Central Ohio", "remote_region": "United States", "minimum": 40, "target": None,
          "basis": "hour", "include_undisclosed": False, "exclude_employers": ["Acme"],
          "travel_percent_max": 25, "relocation": False, "cards": 10, "min_fit": 70}


class Onboarding(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        shutil.copytree(SAMPLE / "career", self.root / "career")
        shutil.copy2(REPO / "career/search-criteria.yaml", self.root / "career/search-criteria.yaml")
        shutil.copy2(REPO / "career/facts.yaml", self.root / "career/facts.yaml")  # the empty facts, as a new user has
        shutil.copytree(REPO / "tools", self.root / "tools", ignore=shutil.ignore_patterns("__pycache__", "test_*"))
        self.env = {**os.environ, "ARB_CAREER_REPO": str(self.root), "RESUME_TOOL_ENV": "off"}

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def run_tool(self, *args, ok=True, script="onboarding.py"):
        p = subprocess.run([sys.executable, "-B", str(self.root / "tools" / script), *args],
                           env=self.env, capture_output=True, text=True)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
        return p

    def answers(self, data, pasted=True):
        f = self.root / "answers.txt"
        f.write_text(("My answers, please import.\n" if pasted else "") + json.dumps(data) + ("\nthanks" if pasted else ""))
        return str(f)

    def reports(self):
        sys.path.insert(0, str(self.root / "tools"))
        import evaluation
        return evaluation.self_reports(self.root)

    def test_import_writes_ratings_keeps_zero_and_skips_blank(self):
        out = json.loads(self.run_tool("import-review", self.answers(ratings(
            ("Microsoft Excel", "Office and collaboration", None, 3), ("Slack", "Office and collaboration", None, 0),
            ("Tableau", "Role suggestion", ROLE, 1), ("Zoom", "Office and collaboration", None, None)))).stdout)
        self.assertEqual((out["added"], out["skipped_blank"]), (3, 1))
        self.assertEqual(out["for_the_agent"]["role_notes"], {ROLE: "Team of three"})
        self.assertEqual(self.reports(), {"SKILL-microsoft-excel": 3, "SKILL-slack": 0,
                                          f"SKILL-tableau-AT-{ROLE}": 1})
        text = (self.root / "career/skills/records.md").read_text()
        self.assertIn(f'associated_roles: ["{ROLE}"]', text)
        self.assertNotIn("Zoom", text)

    def test_rating_again_updates_one_record(self):
        self.run_tool("import-review", self.answers(ratings(("SQL", "Role suggestion", None, 1))))
        out = json.loads(self.run_tool("import-review", self.answers(ratings(("SQL", "Role suggestion", None, 3)))).stdout)
        self.assertEqual(out["updated"], ["SKILL-sql: 1 -> 3"])
        self.assertEqual(self.reports(), {"SKILL-sql": 3})

    def test_unknown_role_and_wrong_answers_are_refused(self):
        p = self.run_tool("import-review", self.answers(ratings(("SQL", "x", "no-such-role", 2))), ok=False)
        self.assertIn("no-such-role", p.stderr)
        p = self.run_tool("import-review", self.answers(SEARCH), ok=False)
        self.assertIn("not skills-review", p.stderr)
        self.assertFalse((self.root / "career/skills/records.md").exists())

    def test_records_are_valid_and_visible(self):
        self.run_tool("import-review", self.answers(ratings(("Microsoft Excel", "Office", None, 2),
                                                            ("Tableau", "Role suggestion", ROLE, 3))))
        view = self.run_tool("--index", script="current_view.py").stdout
        self.assertIn("SKILL-microsoft-excel | Microsoft Excel | self-report 2 (Independently) | profile", view)
        full = self.run_tool("--ids", f"SKILL-tableau-AT-{ROLE}", script="current_view.py").stdout
        self.assertIn("rating: 3", full)
        valid = self.run_tool(script="validate.py", ok=False)
        self.assertNotIn("SKILL-", valid.stdout)  # no error names a skill record

    def test_apply_search_writes_criteria_and_keeps_comments(self):
        import yaml
        out = json.loads(self.run_tool("apply-search", self.answers(SEARCH)).stdout)
        text = (self.root / "career/search-criteria.yaml").read_text()
        crit = yaml.safe_load(text)
        self.assertEqual(crit["conditions"]["center"], "Columbus, OH")
        self.assertEqual(crit["conditions"]["metro_aliases"], ["Central Ohio"])
        self.assertEqual(crit["compensation"], {"minimum_annual_usd": 83200, "target_annual_usd": None,
                                                "include_undisclosed_pay": False})
        self.assertEqual([f["tier"] for f in crit["search"]["role_families"]], ["core", "exploratory"])
        self.assertEqual(crit["search"]["exclude_employers"], ["Acme"])
        self.assertEqual(crit["search"]["target_cards"], 10)  # the run request is not saved as a default
        self.assertNotIn("min_fit", text)
        self.assertIn("# where you search from", text)
        self.assertEqual(out["this_search"]["plan"], "pipeline.py plan --target 10 --min-fit 70")
        again = json.loads(self.run_tool("apply-search", self.answers({**SEARCH, "roles": ["Buyer"],
                                                                        "recommended": []})).stdout)
        self.assertEqual(again["families"], ["buyer"])
        self.assertEqual(len(yaml.safe_load((self.root / "career/search-criteria.yaml").read_text())
                             ["search"]["role_families"]), 1)

    def test_apply_search_records_about_you_in_facts(self):
        import yaml
        about = {"authorized": "yes", "sponsorship": "no", "us_person": "",
                 "tenure": [{"field": "Operations", "start": "2016-06", "terms": ["supply chain"], "rule": "All operations roles"}],
                 "managed": "3 analysts"}
        out = json.loads(self.run_tool("apply-search", self.answers({**SEARCH, "facts": about}), "--date", "2026-12-04").stdout)
        self.assertEqual(out["facts"]["recorded"], ["work authorization", "people management", "years in Operations"])
        text = (self.root / "career/facts.yaml").read_text()
        facts = yaml.safe_load(text)
        auth = facts["work_authorization"]
        self.assertEqual((auth["us"], auth["sponsorship_needed"], auth["us_person"]),
                         ("Authorized to work in the US", False, None))  # blank stays unrecorded
        self.assertEqual(auth["source"], "You, search setup, 2026-12-04")
        self.assertEqual(facts["tenure"]["operations"]["terms"], ["operations", "supply chain"])
        self.assertEqual(facts["tenure"]["operations"]["start"], "2016-06")
        self.assertEqual(facts["people_management"]["rule"], "3 analysts")
        self.assertIn("# true passes export-control", text)  # comments survive
        # The plan computes the years from what the page recorded.
        sys.path.insert(0, str(REPO / "job-search" / "tools"))
        import pipeline
        self.assertEqual(pipeline.run_facts(facts, "2026-12-04")["years"]["operations"]["years"], 10.5)
        # Blank answers later never erase a recorded fact; the years list is replaced as shown.
        self.run_tool("apply-search", self.answers({**SEARCH, "facts": {"authorized": "", "tenure": []}}))
        facts = yaml.safe_load((self.root / "career/facts.yaml").read_text())
        self.assertEqual(facts["work_authorization"]["us"], "Authorized to work in the US")
        self.assertEqual(facts["tenure"], {})
        # The page shows what is recorded, and the agent's suggestions only for fields not yet recorded.
        self.run_tool("apply-search", self.answers({**SEARCH, "facts": about}))
        draft = self.root / "draft.json"
        draft.write_text(json.dumps({"roles": [], "tenure": [{"field": "operations", "start": "2015-01"},
                                                              {"field": "Logistics", "start": "2019-03"}]}))
        self.run_tool("search-page", str(draft), "-o", str(self.root / "search.html"))
        html = (self.root / "search.html").read_text()
        self.assertIn('"start": "2016-06", "terms": ["supply chain"]', html)
        self.assertNotIn("2015-01", html)
        self.assertIn('"field": "Logistics", "start": "2019-03", "suggested": true', html)

    def test_about_you_mistakes_stop_before_anything_is_written(self):
        before = {f: (self.root / "career" / f).read_text() for f in ("facts.yaml", "search-criteria.yaml")}
        for tenure, why in (([{"field": "Ops", "start": "2030-01"}], "past month"),
                            ([{"field": "Ops", "start": "2016-13"}], "past month"),
                            ([{"field": "Ops", "start": "2016-01"}, {"field": "ops", "start": "2017-01"}], "listed twice")):
            p = self.run_tool("apply-search", self.answers({**SEARCH, "facts": {"tenure": tenure}}), ok=False)
            self.assertIn(why, p.stderr)
        self.assertEqual(before, {f: (self.root / "career" / f).read_text() for f in before})

    def test_apply_search_needs_a_role_and_a_place(self):
        p = self.run_tool("apply-search", self.answers({**SEARCH, "roles": [], "recommended": []}), ok=False)
        self.assertIn("at least one role", p.stderr)
        p = self.run_tool("apply-search", self.answers({**SEARCH, "center": "", "workplaces": ["hybrid"]}), ok=False)
        self.assertIn("place to search from", p.stderr)

    def test_pages_render_with_their_data(self):
        draft = self.root / "draft.json"
        draft.write_text(json.dumps({"imported": ["resume.pdf"], "roles": [{"id": ROLE, "title": "Supply Analyst",
                                     "suggested": ["Tableau"]}], "corrections": []}))
        self.run_tool("import-review", self.answers(ratings(("Tableau", "Role suggestion", ROLE, 2))))
        self.run_tool("review-page", str(draft), "-o", str(self.root / "review.html"))
        html = (self.root / "review.html").read_text()
        self.assertNotIn("/*DATA*/", html)
        self.assertIn('"tableau|' + ROLE + '": 2', html)  # an earlier rating is shown, not asked again blind
        self.assertIn("Microsoft Excel", html)
        draft.write_text(json.dumps({"roles": [{"title": "Operations Manager", "checked": True}],
                                     "recommended": [{"kind": "role", "name": "Planner", "reason": "Builds on X"}]}))
        self.run_tool("search-page", str(draft), "-o", str(self.root / "search.html"))
        html = (self.root / "search.html").read_text()
        self.assertIn("Builds on X", html)
        self.assertNotIn("/*CSS*/", html)

    def test_record_page_shows_the_record_and_empty_hints(self):
        self.run_tool("import-review", self.answers(ratings(("Microsoft Excel", "Office", None, 3))))
        self.run_tool("-o", str(self.root / "record.html"), script="record_page.py")
        html = (self.root / "record.html").read_text()
        for text in ("Riley Example", "Supply Analyst", "Out-of-stock report", "Microsoft Excel",
                     "Nothing here yet", "Columbus"):
            self.assertIn(text, html)
        self.assertNotIn("{Your answers.}", html)
        self.assertNotIn("Question bank", html)


class EmptyRecordPage(unittest.TestCase):
    def test_empty_skeleton_shows_only_hints(self):
        out = Path(tempfile.mkdtemp()) / "r.html"
        env = {**os.environ, "ARB_CAREER_REPO": str(REPO), "RESUME_TOOL_ENV": "off"}
        subprocess.run([sys.executable, "-B", str(REPO / "tools/record_page.py"), "-o", str(out)], env=env, check=True,
                       capture_output=True)
        html = out.read_text()
        self.assertEqual(html.count("Nothing here yet"), 7)
        self.assertNotIn("Not recorded", html)
        shutil.rmtree(out.parent, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
