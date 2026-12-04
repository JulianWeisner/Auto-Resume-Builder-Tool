"""First run: a minimum fit per search, the no-match diagnosis, self-report limits, undisclosed pay and
domain searches that follow the user's own lead title."""
import sample_env  # noqa: F401  (must come before the tools: sample person and test criteria)
import atexit
import copy
import shutil
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pipeline as P  # noqa: E402
import evaluation  # noqa: E402

SEARCH = {"title_stopwords": [], "max_posting_age_days": 30, "first_batch_multiplier": 1.5,
          "max_fetch_multiplier": 3, "top_up_batch_min": 2, "target_cards": 10,
          "role_families": [{"id": "ops", "tier": "core", "titles": ["operations manager"]}],
          "domains": [{"id": "grocery", "name": "Grocery", "keywords": "grocery"}]}
CRITERIA = {"search": SEARCH, "conditions": {"center": "Columbus, OH", "radius_miles": 40}}


def result(jid, label, fit, status="eligible", gaps=(), reasons=None):
    reqs = [{"kind": "want", "competency_id": g, "quote": f"Requires {g}", "score": 0, "mandatory": True,
             "qualification_status": "unresolved"} for g in gaps]
    out = {"id": jid, "company": f"Co {jid}", "title": "Operations Manager", "label": label, "functional_fit": fit,
           "status": status, "requirements": reqs}
    if reasons:
        out["l1"] = {"l1": "fail", "reasons": reasons}
    return out


class RunDir:
    """A run folder with a plan, a search log and evaluated results."""
    def __init__(self, results, min_fit=None, searches=None):
        d = self.d = Path(tempfile.mkdtemp())
        atexit.register(shutil.rmtree, d, ignore_errors=True)
        plan = P.plan(CRITERIA, target=3, min_fit=min_fit)
        (d / "plan.json").write_text(json.dumps(plan))
        log = searches if searches is not None else [{"id": s["id"], "status": "run", "results": 5}
                                                     for s in plan["searches"]]
        (d / "search_log.json").write_text(json.dumps({"searches": log}))
        (d / "results").mkdir()
        jobs = []
        for r in results:
            f = f"results/{r['id']}.json"
            (d / f).write_text(json.dumps(r))
            jobs.append({"id": r["id"], "result_file": f})
        (d / "manifest.json").write_text(json.dumps({"run_id": "t", "run_date": "2026-12-04", "jobs": jobs}))


class MinimumFit(unittest.TestCase):
    def test_plan_records_minimum_and_rejects_bad_values(self):
        self.assertEqual(P.plan(CRITERIA, target=10, min_fit=70)["min_fit"], 70)
        self.assertNotIn("min_fit", P.plan(CRITERIA, target=10))
        with self.assertRaises(ValueError):
            P.plan(CRITERIA, target=10, min_fit=0)

    def test_only_cards_at_or_above_the_minimum_count(self):
        run = RunDir([result("a", "Promising", 82), result("b", "Stretch", 70), result("c", "Stretch", 64),
                      result("d", "Deprioritize", 55)], min_fit=70)
        prog = P.card_progress(run.d)
        self.assertEqual(prog["cards"], 2)
        self.assertIn("at 70%+", prog["line"])
        without = RunDir([result("a", "Promising", 82), result("c", "Stretch", 64)])
        self.assertEqual(P.card_progress(without.d)["cards"], 2)

    def test_minimum_never_changes_a_label_and_hides_below_it(self):
        jobs = [result("a", "Promising", 82), result("c", "Stretch", 64)]
        run = {"run_id": "t", "run_date": "2026-12-04", "min_fit": 70, "discovered_count": 2, "jobs": jobs}
        self.assertEqual([j["id"] for j in P.review_queue(run)], ["a"])
        self.assertEqual(jobs[1]["label"], "Stretch")
        self.assertTrue(P.is_card(jobs[1]))
        self.assertFalse(P.is_card(jobs[1], 70))


class Diagnosis(unittest.TestCase):
    def test_discovery_failure_is_not_a_search_with_no_matches(self):
        plan = P.plan(CRITERIA, target=3)
        failed = [{"id": s["id"], "status": "unresolved", "results": 0, "reason": "connector missing"}
                  for s in plan["searches"]]
        d = P.diagnose(RunDir([], searches=failed).d)
        self.assertEqual(d["bottleneck"], "discovery")
        self.assertIn("not a search with zero matches", d["explanation"])

    def test_no_results(self):
        plan = P.plan(CRITERIA, target=3)
        empty = [{"id": s["id"], "status": "run", "results": 0} for s in plan["searches"]]
        self.assertEqual(P.diagnose(RunDir([], searches=empty).d)["bottleneck"], "no results")

    def test_conditions(self):
        jobs = [result(str(i), None, None, "excluded", reasons=["posted pay tops out at $50,000, below the minimum"])
                for i in range(3)] + [result("x", "Deprioritize", 50)]
        d = P.diagnose(RunDir(jobs).d)
        self.assertEqual(d["bottleneck"], "conditions")
        self.assertEqual(d["stopped_by_conditions"], {"pay": 3})

    def test_missing_evidence_names_the_ask(self):
        jobs = [result(str(i), "Deprioritize", 55, gaps=["sql"]) for i in range(3)]
        d = P.diagnose(RunDir(jobs, min_fit=70).d)
        self.assertEqual(d["bottleneck"], "missing evidence")
        self.assertEqual(d["common_evidence_gaps"][0], {"ask": "Requires sql", "jobs": 3})

    def test_below_threshold_lists_near_matches(self):
        jobs = [result("a", "Stretch", 66), result("b", "Stretch", 64), result("c", "Deprioritize", 40)]
        d = P.diagnose(RunDir(jobs, min_fit=70).d)
        self.assertEqual(d["bottleneck"], "below threshold")
        self.assertEqual([n["id"] for n in d["near_matches"]], ["a", "b"])
        self.assertEqual(d["below_min_fit"], 2)

    def test_missing_run_folder_is_an_error(self):
        with self.assertRaises(ValueError):
            P.diagnose(Path(tempfile.mkdtemp()) / "nope")

    def test_cards_found(self):
        self.assertEqual(P.diagnose(RunDir([result("a", "Promising", 80)], min_fit=70).d)["bottleneck"], "none")


class SelfReports(unittest.TestCase):
    def test_caps(self):
        reports = {"SKILL-excel": 3, "SKILL-word": 2, "SKILL-jira": 1, "SKILL-sql": 0}
        cap = evaluation.self_report_cap
        self.assertEqual(cap(["SKILL-excel"], reports), 3)
        self.assertEqual(cap(["SKILL-word"], reports), 3)
        self.assertEqual(cap(["SKILL-jira"], reports), 1)
        self.assertEqual(cap(["SKILL-sql"], reports), 0)
        self.assertIsNone(cap(["SKILL-excel", "NW-EXP-001"], reports))  # a story lifts the cap
        self.assertIsNone(cap([], reports))

    def test_validate_rejects_a_score_above_the_cap(self):
        run = json.loads((ROOT / "tests/fixtures/sample_run.json").read_text())
        job = copy.deepcopy(run["jobs"][0])
        ask = next(r for r in job["requirements"] if r.get("kind") != "condition" and r.get("score") == 4)
        ask["record_ids"] = ["SKILL-excel"]
        run["jobs"] = [job]
        run["discovered_count"], run["duplicate_count"] = 1, 0
        known = evaluation.career_ids() | {"SKILL-excel"}
        with patch.object(evaluation, "self_reports", return_value={"SKILL-excel": 3}):
            errors = P.validate(run, known_ids=known)
        self.assertTrue(any("self-reported" in e and "at most 3" in e for e in errors), errors)


class Screening(unittest.TestCase):
    def test_undisclosed_pay_fails_only_when_the_user_excludes_it(self):
        job = {"location": "Columbus, OH", "workplace": "Hybrid", "compensation": None}
        cond = {"center": "Columbus, OH", "radius_miles": 40, "acceptable_workplaces": ["hybrid"]}
        keep, _ = P.screen_job(job, cond, min_pay=80000)
        self.assertNotEqual(keep, "fail")
        drop, why = P.screen_job(job, {**cond, "_require_pay": True}, min_pay=80000)
        self.assertEqual(drop, "fail")
        self.assertIn("undisclosed pay", why[-1])

    def test_domain_searches_use_the_users_lead_title(self):
        texts = [s["text"] for s in P.plan(CRITERIA, target=3)["searches"] if s["kind"] == "domain"]
        self.assertEqual(texts, ["operations manager grocery"])


if __name__ == "__main__":
    unittest.main()
