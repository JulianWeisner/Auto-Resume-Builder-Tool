#!/usr/bin/env python3
"""First-run pages and their imports: the skills review and the search setup.

The agent writes a small draft JSON from what it imported; this script turns it into a
self-contained page. The user marks the page and hands back their answers (Copy my answers,
pasted into the chat, or Download my answers). The import commands then write those answers
into the career record, so the agent never retypes them.

  onboarding.py review-page DRAFT.json -o review.html     skills review ("Upload and validate")
  onboarding.py import-review ANSWERS.json [--date D]     write the ratings to career/skills/records.md
  onboarding.py search-page DRAFT.json -o search.html     search setup ("Refine your search")
  onboarding.py apply-search ANSWERS.json                 write the choices to career/search-criteria.yaml
  onboarding.py catalog                                   the common skills and tools every review offers

ANSWERS may be a file holding the pasted text; anything around the JSON is ignored. Writing is an
information update: run these only when the user has asked to fill their record or set up a search.
ARB_CAREER_REPO points every command at another career folder (tests, the sample person).

Requires Python 3 and PyYAML (python3 tools/build_resume.py --setup installs it).
"""
import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # use the setup environment when it exists (build_resume.py --setup)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from resume_check import use_tool_env
    use_tool_env()
    sys.exit("onboarding: PyYAML is missing. Run `python3 tools/build_resume.py --setup`.")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluation  # noqa: E402

PAGES = HERE / "pages"
RATINGS = ["Never used", "With guidance", "Independently", "Advanced"]
MARKER = "<!-- Records go below this line. -->"
# Asked of everyone once, at profile level, unless a record or the user places them in a role.
CATALOG = {
    "Office and collaboration": [
        "Microsoft Word", "Microsoft Excel", "Microsoft PowerPoint", "Microsoft Outlook", "Microsoft Teams",
        "SharePoint", "OneDrive", "Google Docs", "Google Sheets", "Google Slides", "Slack", "Zoom"],
    "Everyday work skills": [
        "Project planning", "Scheduling and calendars", "Budget tracking", "Writing reports",
        "Presenting to a group", "Training colleagues", "Customer service", "Vendor or supplier contact",
        "Meeting notes and follow-up", "Data entry and record keeping"],
    "AI assistants": ["ChatGPT", "Claude", "Microsoft Copilot", "Google Gemini"],
}


def repo():
    return evaluation.career_repo()


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-") or "skill"


def skill_id(skill, role=None):
    return f"SKILL-{slug(skill)}" + (f"-AT-{role}" if role else "")


def load_answers(path):
    """The answers JSON, from a file holding either the JSON or pasted text around it."""
    text = Path(path).read_text(encoding="utf-8") if path != "-" else sys.stdin.read()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no answers found: paste or save the text from Copy my answers")
    return json.loads(text[start:end + 1])


def skills_file(root=None):
    return Path(root or repo()) / "career/skills/records.md"


def read_reports(root=None):
    """Existing skill reports in file order."""
    path = skills_file(root)
    if not path.exists():
        return []
    out = []
    for block in re.findall(r"```yaml\n(.*?)```", path.read_text(encoding="utf-8"), re.S):
        d = yaml.safe_load(block)
        if isinstance(d, dict) and d.get("record_type") == "skill_report":
            out.append(d)
    return out


FIELDS = ("id", "record_type", "title", "category", "rating", "rating_label", "associated_roles",
          "years_of_use", "user_note", "recorded_on", "account_basis", "verification")


def render_report(d):
    lines = [f'<a id="{d["id"].lower()}"></a>', "```yaml"]
    for k in FIELDS:
        v = d.get(k)
        if v is None and k in ("years_of_use", "user_note"):
            continue
        lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    lines.append("```")
    return "\n".join(lines)


def write_reports(reports, root=None):
    """Rewrite the record section of career/skills/records.md; the page text above the marker is kept.
    Profile-level ratings first, then role ratings, each alphabetical."""
    path = skills_file(root)
    head = path.read_text(encoding="utf-8").split(MARKER)[0] if path.exists() else (
        "# Skills and tools you rated\n\n[Career index](../README.md)\n\n")
    head = head.replace("**Empty until you fill it.** ", "") if reports else head
    ordered = sorted(reports, key=lambda d: (bool(d.get("associated_roles")), str(d.get("associated_roles")),
                                             d["title"].lower()))
    body = "\n\n".join(render_report(d) for d in ordered)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(head.rstrip() + "\n\n" + MARKER + "\n\n" + body + ("\n" if body else ""), encoding="utf-8")


def import_review(answers, date=None, root=None):
    """Write each rating as a self-reported skill record. Blank (null) means skipped: no record, no credit.
    A 0 is kept so the skill is not offered again. Returns what changed and what the agent still applies."""
    if answers.get("kind") != "skills-review":
        raise ValueError("these are not skills-review answers")
    date = date or answers.get("made_on") or datetime.date.today().isoformat()
    known = evaluation.career_ids(root or repo())
    reports = {d["id"]: d for d in read_reports(root)}
    added, updated, unchanged, skipped = [], [], [], 0
    for r in answers.get("ratings", []):
        rating, skill = r.get("rating"), str(r.get("skill") or "").strip()
        if not skill:
            continue
        if rating is None or rating == "":
            skipped += 1
            continue
        rating = int(rating)
        if not 0 <= rating <= 3:
            raise ValueError(f"{skill}: rating must be 0-3")
        role = r.get("role") or None
        if role and role not in known:
            raise ValueError(f"{skill}: role {role} is not a record in your career files")
        rid = skill_id(skill, role)
        new = {"id": rid, "record_type": "skill_report", "title": skill,
               "category": r.get("category") or "Your own addition", "rating": rating,
               "rating_label": RATINGS[rating], "associated_roles": [role] if role else [],
               "years_of_use": r.get("years_of_use"), "user_note": (r.get("note") or None),
               "recorded_on": date, "account_basis": "user self-report in the skills review",
               "verification": "user self-report"}
        old = reports.get(rid)
        if old and old.get("rating") == rating and old.get("user_note") == new["user_note"]:
            unchanged.append(rid)
            continue
        if old:
            new["years_of_use"] = new["years_of_use"] or old.get("years_of_use")
            updated.append(f"{rid}: {old.get('rating')} -> {rating}")
        else:
            added.append(rid)
        reports[rid] = new
    write_reports(list(reports.values()), root)
    return {"added": len(added), "updated": updated, "unchanged": len(unchanged), "skipped_blank": skipped,
            "file": "career/skills/records.md",
            "for_the_agent": {"role_notes": answers.get("role_notes") or {},
                              "corrections": answers.get("corrections") or {},
                              "next": answers.get("next") or "search"}}


def page(name, data, title):
    html = (PAGES / f"{name}.html").read_text(encoding="utf-8")
    css = (PAGES / "base.css").read_text(encoding="utf-8")
    js = (PAGES / "answers.js").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return (html.replace("/*CSS*/", css).replace("/*ANSWERS_JS*/", js)
            .replace("/*DATA*/null", payload).replace("{{TITLE}}", title))


def review_data(draft, root=None):
    existing = {}
    for d in read_reports(root):
        roles = d.get("associated_roles") or [None]
        existing[f"{d['title'].lower()}|{roles[0] or ''}"] = d.get("rating")
    groups = [{"name": k, "skills": v} for k, v in CATALOG.items()]
    for name, skills in (draft.get("profile_suggested") or {}).items():
        groups.append({"name": name, "skills": skills})
    return {"kind": "skills-review", "made_on": datetime.date.today().isoformat(),
            "imported": draft.get("imported") or [], "groups": groups, "roles": draft.get("roles") or [],
            "education": draft.get("education") or [], "corrections": draft.get("corrections") or [],
            "existing": existing}


def search_data(draft, criteria):
    cond, comp, search = criteria.get("conditions") or {}, criteria.get("compensation") or {}, criteria.get("search") or {}
    d = dict(draft)
    d.setdefault("center", cond.get("center"))
    d.setdefault("radius_miles", cond.get("radius_miles") or 25)
    d.setdefault("workplaces", cond.get("acceptable_workplaces") or ["remote", "hybrid"])
    d.setdefault("remote_region", "United States")
    d.setdefault("local_region", (cond.get("metro_aliases") or [None])[0])
    d.setdefault("minimum", comp.get("minimum_annual_usd"))
    d.setdefault("target", comp.get("target_annual_usd"))
    d.setdefault("basis", "year")
    d.setdefault("include_undisclosed", comp.get("include_undisclosed_pay", True) is not False)
    d.setdefault("travel_percent_max", cond.get("travel_percent_max"))
    d.setdefault("relocation", bool(cond.get("relocation_outside_area")))
    d.setdefault("exclude_employers", search.get("exclude_employers") or [])
    d.setdefault("cards", search.get("target_cards") or 10)
    d.setdefault("min_fit", None)
    have_titles = {t.lower() for f in search.get("role_families") or [] for t in f.get("titles", [])}
    roles = list(d.get("roles") or [])
    for t in sorted(have_titles - {str(r.get("title", "")).lower() for r in roles}):
        roles.append({"title": t, "checked": True, "saved": True})
    d["roles"] = roles
    d["kind"] = "search-setup"
    return d


PER = {"year": 1, "month": 12, "hour": 2080}


def annual(amount, basis):
    if amount in (None, ""):
        return None
    return round(float(amount) * PER.get(basis or "year", 1))


def fmt(value):
    return "null" if value is None else json.dumps(value, ensure_ascii=False)


def set_keys(text, section, values):
    """Replace `key: value` lines under a top-level section, keeping their comments and every other line.
    Lists of mappings are written as block lists. Keys not present are added at the end of the section."""
    lines = text.split("\n")
    start = next((i for i, l in enumerate(lines) if re.match(rf"^{section}:\s*(#.*)?$", l)), None)
    if start is None:
        lines += [f"{section}:"]
        start = len(lines) - 1
    end = next((i for i in range(start + 1, len(lines)) if lines[i] and not lines[i].startswith(" ")), len(lines))
    for key, value in values.items():
        idx = next((i for i in range(start + 1, end) if re.match(rf"^  {re.escape(key)}:", lines[i])), None)
        block = isinstance(value, list) and value and isinstance(value[0], dict)
        if idx is not None:
            line = lines[idx]
            comment = ""
            m = re.search(r"\s(#.*)$", line)
            if m and not block:
                comment = "  " + m.group(1)
            # drop any block items that belonged to this key
            j = idx + 1
            while j < end and (lines[j].startswith("    -") or lines[j].startswith("      ")):
                j += 1
            if block:
                new = [f"  {key}:"] + [f"    - {fmt(v)}" for v in value]
            else:
                new = [f"  {key}: {fmt(value)}{comment}"]
            lines[idx:j] = new
            end += len(new) - (j - idx)
        else:
            new = [f"  {key}:"] + [f"    - {fmt(v)}" for v in value] if block else [f"  {key}: {fmt(value)}"]
            lines[end:end] = new
            end += len(new)
    return "\n".join(lines)


def apply_search(answers, root=None):
    """Write the search setup into career/search-criteria.yaml. Returns the summary and the run request
    (cards and any minimum fit), which belongs to this search only and is not saved as a default."""
    if answers.get("kind") != "search-setup":
        raise ValueError("these are not search-setup answers")
    path = Path(root or repo()) / "career/search-criteria.yaml"
    text = path.read_text(encoding="utf-8")
    roles = [r.strip() for r in answers.get("roles") or [] if str(r).strip()]
    recommended = answers.get("recommended") or []
    rec_roles = [r["name"] for r in recommended if r.get("kind") == "role"]
    fields = [f.strip() for f in answers.get("fields") or [] if str(f).strip()]
    fields += [r["name"] for r in recommended if r.get("kind") == "field"]
    if not roles and not rec_roles:
        raise ValueError("choose at least one role to search for")
    families, seen = [], set()
    for title, tier in [(t, "core") for t in roles] + [(t, "exploratory") for t in rec_roles]:
        fid = slug(title)
        if fid in seen:
            continue
        seen.add(fid)
        families.append({"id": fid, "tier": tier, "titles": [title.lower()]})
    domains = [{"id": slug(f), "name": f, "keywords": f.lower()} for f in dict.fromkeys(fields)]
    workplaces = [w for w in ("remote", "hybrid", "onsite") if w in (answers.get("workplaces") or [])]
    if not workplaces:
        raise ValueError("choose at least one way of working: remote, hybrid or on-site")
    center = (answers.get("center") or "").strip() or None
    if not center and set(workplaces) - {"remote"}:
        raise ValueError("hybrid or on-site needs a place to search from")
    local = (answers.get("local_region") or "").strip()
    cond = {"center": center or "United States", "radius_miles": int(answers.get("radius_miles") or 25),
            "metro_aliases": [local] if local and local != center else [],
            "acceptable_workplaces": workplaces, "preferred_workplace": workplaces[0],
            "relocation_outside_area": bool(answers.get("relocation"))}
    if answers.get("travel_percent_max") not in (None, ""):
        cond["travel_percent_max"] = int(answers["travel_percent_max"])
    basis = answers.get("basis") or "year"
    comp = {"minimum_annual_usd": annual(answers.get("minimum"), basis),
            "target_annual_usd": annual(answers.get("target"), basis),
            "include_undisclosed_pay": answers.get("include_undisclosed", True) is not False}
    search = {"role_families": families, "domains": domains,
              "exclude_employers": [e.strip() for e in answers.get("exclude_employers") or [] if str(e).strip()]}
    text = set_keys(text, "conditions", cond)
    text = set_keys(text, "compensation", comp)
    text = set_keys(text, "search", search)
    check = yaml.safe_load(text)  # the file must still parse and hold exactly what was asked
    assert check["search"]["role_families"] == families and check["conditions"]["center"] == cond["center"]
    path.write_text(text, encoding="utf-8")
    cards = int(answers.get("cards") or check["search"].get("target_cards") or 10)
    min_fit = int(answers["min_fit"]) if answers.get("min_fit") not in (None, "") else None
    return {"file": "career/search-criteria.yaml", "families": [f["titles"][0] for f in families],
            "domains": [d["name"] for d in domains], "workplaces": workplaces, "center": cond["center"],
            "minimum_annual_usd": comp["minimum_annual_usd"],
            "this_search": {"cards": cards, "min_fit": min_fit,
                            "plan": f"pipeline.py plan --target {cards}" + (f" --min-fit {min_fit}" if min_fit else "")},
            "unsupported": ([f"remote region '{answers['remote_region']}': only US remote roles are searched; "
                             "others are asked about"] if answers.get("remote_region")
                            and not re.search(r"\b(us|usa|united states)\b", answers["remote_region"], re.I) else []),
            "next": answers.get("next") or "search"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("review-page", "search-page"):
        p = sub.add_parser(name)
        p.add_argument("draft")
        p.add_argument("-o", "--out", required=True)
    p = sub.add_parser("import-review")
    p.add_argument("answers")
    p.add_argument("--date")
    p = sub.add_parser("apply-search")
    p.add_argument("answers")
    sub.add_parser("catalog")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "catalog":
            print(json.dumps(CATALOG, indent=1, ensure_ascii=False))
        elif a.cmd in ("review-page", "search-page"):
            draft = json.loads(Path(a.draft).read_text(encoding="utf-8"))
            if a.cmd == "review-page":
                html = page("review", review_data(draft), "Upload and validate")
            else:
                crit = yaml.safe_load((repo() / "career/search-criteria.yaml").read_text(encoding="utf-8")) or {}
                html = page("search", search_data(draft, crit), "Refine your search")
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            Path(a.out).write_text(html, encoding="utf-8")
            print(f"wrote {a.out}")
        elif a.cmd == "import-review":
            print(json.dumps(import_review(load_answers(a.answers), a.date), indent=1, ensure_ascii=False))
        elif a.cmd == "apply-search":
            print(json.dumps(apply_search(load_answers(a.answers)), indent=1, ensure_ascii=False))
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"onboarding: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
