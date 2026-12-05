#!/usr/bin/env python3
"""Throwaway prototypes for issue #91: three ways to navigate the career record, built from the same data.

Not part of the tool. Remove this folder before merging the branch once a navigation system is chosen.

  ARB_CAREER_REPO=/path/to/career-repo python3 prototypes/record-navigation/build.py

Writes output/prototypes/record-navigation/{timeline,explorer,hub}.html under the career repository (Git ignores
output/). Each page holds the whole record as data and renders one level at a time.

Shown: the career record (story, work, education, other experience, skills, goals and motivation).
Left out on purpose: tool settings (location and screening rules, pay, résumé presentation, application answers,
search criteria, standing facts). They are listed on each page as belonging to a separate settings view.
"""
import datetime
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent.parent / "tools"
sys.path.insert(0, str(TOOLS))
import evaluation  # noqa: E402
import record_page as rp  # noqa: E402

# Preference sections that are tool settings, not part of the career record.
SETTINGS = re.compile(r"location|working arrangement|screening|pay|role level|résumé presentation|resume presentation|"
                      r"application answers|documents", re.I)
YEAR = datetime.date.today().year


def years(text):
    ys = [int(y) for y in re.findall(r"\d{4}", text)]
    end = YEAR if "present" in text.lower() else (max(ys) if ys else None)
    return (min(ys) if ys else None), end


def build_data(root):
    recs, names = rp.load_records(root)
    by_id = {r["id"]: r for r in recs}
    kind = lambda *ks: [r for r in recs if r.get("record_type") in ks]
    in_file = lambda r, part: f"/{part}/" in "/" + r["_file"]
    side = lambda r: in_file(r, "education") or in_file(r, "additional")

    def fix_label(r):
        return f'{rp.KIND.get(r.get("record_type"), "Item")} "{rp.label(r)}" [{r["id"]} · {r["_file"]}]'

    def limits(r):
        items = [str(x) for k in ("limitations", "scope_and_status") for x in (r.get(k) or [])]
        return [rp.prose(x, by_id) for x in items]

    def first_words(r, n=18):
        words = re.sub(r"\s+", " ", str(r.get("current_account") or "")).split()
        return " ".join(words[:n]) + ("…" if len(words) > n else "")

    stories, results, roles, projects = {}, {}, {}, {}
    for o in kind("outcome"):
        results[o["id"]] = {"id": o["id"], "title": rp.label(o), "html": rp.prose(o.get("current_interpretation"), by_id),
                            "period": str(o.get("measurement_period") or ""), "fix": fix_label(o)}

    def role_stories(r):
        ids = [x for x in r.get("associated_experiences") or [] if by_id.get(x, {}).get("record_type") == "experience"]
        ids += [x["id"] for x in kind("experience") if r["id"] in (x.get("associated_roles") or []) and x["id"] not in ids]
        return ids

    def add_role(r, group):
        start, end = years(rp.dates(r))
        roles[r["id"]] = {"id": r["id"], "title": str(r.get("title") or ""), "dates": rp.dates(r), "start": start,
                          "end": end, "org": rp.org_of(r, names), "group": group, "stories": role_stories(r),
                          "account": rp.prose(r.get("current_account"), by_id) if r.get("current_account") else "",
                          "limits": limits(r), "fix": fix_label(r)}
        return r["id"]

    for x in kind("experience"):
        stories[x["id"]] = {"id": x["id"], "title": rp.label(x), "titled": bool(x.get("title")),
                            "teaser": first_words(x), "html": rp.prose(x.get("current_account"), by_id),
                            "results": [o for o in x.get("outcomes") or [] if o in results],
                            "limits": limits(x), "roles": [], "fix": fix_label(x)}

    employers = {}
    for r in kind("role"):
        if not side(r):
            employers.setdefault(rp.org_of(r, names), []).append(add_role(r, "work"))
    for pr in kind("project"):
        projects[pr["id"]] = {"id": pr["id"], "title": rp.label(pr), "note": str(pr.get("date_note") or ""),
                              "stories": [s for s in pr.get("associated_experiences") or [] if s in stories],
                              "results": [o for o in pr.get("outcomes") or [] if o in results],
                              "org": rp.org_of(pr, names), "fix": fix_label(pr)}
    work = []
    for org, rids in employers.items():
        spans = [years(roles[i]["dates"]) for i in rids]
        starts = [s for s, _ in spans if s]
        ends = [e for _, e in spans if e]
        claimed = {s for i in rids for s in roles[i]["stories"]}
        loose = [x["id"] for x in kind("experience") if not side(x) and x["id"] not in claimed
                 and (x.get("organization") or x.get("organization_id")) and rp.org_of(x, names) == org]
        work.append({"id": "emp-" + re.sub(r"[^a-z0-9]+", "-", org.lower()).strip("-"), "name": org, "roles": rids,
                     "start": min(starts) if starts else None, "end": max(ends) if ends else None,
                     "projects": [p for p, v in projects.items() if v["org"] == org], "loose": loose})
    work.sort(key=lambda w: (w["end"] or 0, w["start"] or 0), reverse=True)

    education = [add_role(r, "education") for r in recs if r.get("record_type") in ("education", "credentials")
                 or (r.get("record_type") == "role" and in_file(r, "education"))]
    other = [add_role(r, "other") for r in kind("role") if in_file(r, "additional")]
    for rid, role in roles.items():
        for s in role["stories"]:
            if s in stories:
                stories[s]["roles"].append(rid)

    skills = [{"name": s["name"], "ratings": [f'{x.get("rating")} · {x.get("rating_label") or ""}' for x in s["ratings"]],
               "stories": [i for i in s["stories"] if i in stories], "roles": [i for i in s["roles"] if i in roles]}
              for s in rp.skill_evidence(recs, rp.vocabulary_labels(root))]

    def chapters(path, keep=lambda h: True):
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if rp.EMPTY in text:
            return []
        out = []
        for head, body in rp.sections(text):
            if not keep(head):
                continue
            content = rp.strip_page(body)
            if path.name == "preferences.md":
                content = rp.user_content(content) or content
            html = rp.markdown(content, shift=2, by_id=by_id)
            if html.strip():
                out.append({"id": "ch-" + re.sub(r"[^a-z0-9]+", "-", head.lower()).strip("-"), "title": head, "html": html})
        return out

    story = chapters(root / "career/story.md", lambda h: h.lower() not in ("provenance",))
    goals = chapters(root / "career/preferences.md", lambda h: not SETTINGS.search(h))
    settings = [h for h, _ in rp.sections((root / "career/preferences.md").read_text(encoding="utf-8"))
                if SETTINGS.search(h)] if (root / "career/preferences.md").exists() else []

    contact = {}
    if (root / "career/contact.json").exists():
        contact = json.loads((root / "career/contact.json").read_text(encoding="utf-8"))
    return {"name": contact.get("name") or "Your career record", "built": datetime.date.today().isoformat(),
            "year": YEAR, "story": story, "work": work, "education": education, "other": other, "roles": roles,
            "stories": stories, "results": results, "projects": projects, "skills": skills, "goals": goals,
            "settings_left_out": settings + ["Search criteria and keywords", "Standing facts (work authorization, tenure)"],
            "anchors": {rp.anchor(r): r["id"] for r in recs}}


def main():
    root = evaluation.career_repo()
    data = build_data(root)
    out = root / "output/prototypes/record-navigation"
    out.mkdir(parents=True, exist_ok=True)
    core = (HERE / "core.js").read_text(encoding="utf-8")
    css = (TOOLS / "pages/base.css").read_text(encoding="utf-8") + (HERE / "core.css").read_text(encoding="utf-8")
    answers = (TOOLS / "pages/answers.js").read_text(encoding="utf-8")
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    for name in ("timeline", "explorer", "hub"):
        page = (HERE / f"{name}.html").read_text(encoding="utf-8")
        page = (page.replace("/*CSS*/", css).replace("/*ANSWERS_JS*/", answers).replace("/*CORE_JS*/", core)
                .replace("/*DATA*/", blob))
        (out / f"{name}.html").write_text(page, encoding="utf-8")
        print(f"wrote {out / (name + '.html')}")


if __name__ == "__main__":
    main()
