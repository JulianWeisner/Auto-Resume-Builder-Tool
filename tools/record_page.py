#!/usr/bin/env python3
"""Build one local page that shows the whole career record, so the user can see and move around it
without a Markdown app. Read-only.

The page shows the user's content: career story, roles with their experiences and outcomes, education,
additional experience, rated skills, preferences and the search setup. IDs and record machinery stay
hidden behind a "Show record details" switch. Empty parts say how to fill them.

  python3 tools/record_page.py [-o output/record/index.html]

Show it the way job cards are shown (agents/job-search.md, Showing the cards): drawn or published in a
Claude app, opened in the browser from a local agent, sent as a file from a cloud session. The page is
written under output/, which Git ignores. ARB_CAREER_REPO points it at another career folder.

Requires Python 3 and PyYAML (python3 tools/build_resume.py --setup installs it).
"""
import argparse
import datetime
import html
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from resume_check import use_tool_env
    use_tool_env()
    sys.exit("record_page: PyYAML is missing. Run `python3 tools/build_resume.py --setup`.")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluation  # noqa: E402

YAML_BLOCK = re.compile(r"```yaml\n(.*?)```", re.S)
EMPTY = "Empty until you fill it"
e = html.escape


def load_records(root):
    """Every record under career/ (templates excluded), with the collection file it came from."""
    out = []
    for p in sorted((root / "career").rglob("*.md")):
        if "_templates" in p.parts:
            continue
        for block in YAML_BLOCK.findall(p.read_text(encoding="utf-8")):
            try:
                d = yaml.safe_load(block)
            except yaml.YAMLError:
                continue
            if isinstance(d, dict) and "id" in d:
                d["_file"] = p.relative_to(root).as_posix()
                out.append(d)
    return out


def inline(text):
    """Bold, italics, code and links; links to other files become plain text (they would not open here)."""
    t = e(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)\*(?!\w)", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"\1", t)
    return t


def markdown(text, shift=1):
    """Enough Markdown for the record's prose pages: headings, paragraphs, lists, tables and quotes."""
    out, para, lst, table = [], [], [], []

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
        if lst:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in lst) + "</ul>")
            lst.clear()
        if table:
            rows = [r for r in table if not re.fullmatch(r"\|?[\s:|-]+\|?", r)]
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
            if cells:
                head = "".join(f"<th>{inline(c)}</th>" for c in cells[0])
                body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in cells[1:])
                out.append(f'<table class="t"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')
            table.clear()

    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            flush()
            level = min(6, len(m.group(1)) + shift)
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
        elif s.startswith("|"):
            if para or lst:
                flush()
            table.append(s)
        elif re.match(r"^[-*]\s+", s):
            if para or table:
                flush()
            lst.append(re.sub(r"^[-*]\s+", "", s))
        elif s.startswith(">"):
            flush()
            out.append("<blockquote>" + inline(s.lstrip("> ")) + "</blockquote>")
        elif not s:
            flush()
        else:
            if lst or table:
                flush()
            para.append(s)
    flush()
    return "\n".join(out)


def strip_page(text):
    """A prose page without its title, index link, fill-in instructions and unfilled placeholders."""
    keep, skip_list = [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("# ") or s.startswith("[Career index]") or EMPTY in s or s.startswith("How it gets filled"):
            continue
        if s.startswith("Question bank") or s in ("Liked:", "Not liked:", "Past jobs:"):
            skip_list = True
            continue
        if skip_list and (s.startswith("- ") or not s):
            continue
        skip_list = False
        if re.search(r"\{[^{}]{1,80}\}", s) or s.startswith("Record pattern") or s.startswith("<!--"):
            continue
        keep.append(line)
    return "\n".join(keep).strip()


DEFAULTS = ("not recorded", "default", "none", "see ")


def user_content(text):
    """What the user actually said in a preferences section: quotes and 'Recorded' notes, and table rows
    with a recorded value. Built-in explanations and defaults are left out. Empty when nothing is recorded."""
    lines, rows = [], []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if re.fullmatch(r"[\s:|-]+", s.strip("|")) or not cells[-1].lower().startswith(DEFAULTS):
                rows.append(s)
        elif s.startswith(">") or s.startswith("Recorded ") or (lines and lines[-1].startswith(">") and s):
            lines.append(s)
    real_rows = [r for r in rows if not re.fullmatch(r"\|?[\s:|-]+\|?", r)]
    if len(real_rows) > 1:  # header plus at least one recorded value
        lines += [""] + rows
    return "\n".join(lines).strip()


def sections(text):
    """'## Heading' sections of a prose page, as (heading, body)."""
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    return [(parts[i].strip(), parts[i + 1]) for i in range(1, len(parts) - 1, 2)]


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def month(v):
    m = re.fullmatch(r"(\d{4})-(\d{2})", str(v).strip())
    if m and 1 <= int(m.group(2)) <= 12:
        return f"{MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    return "Present" if str(v).strip().lower() == "present" else str(v)


def dates(r):
    for k in ("functional_window", "current_dates"):
        v = r.get(k)
        if isinstance(v, dict) and v.get("start"):
            return " – ".join(month(v.get(x)) for x in ("start", "end") if v.get(x))
    if r.get("display_dates"):
        return str(r["display_dates"])
    return " – ".join(month(r[k]) for k in ("start", "end") if r.get(k)) or str(r.get("date") or "")


def idtag(r):
    return f'<span class="rid">{e(str(r["id"]))} · {e(r["_file"])}</span>'


def limits(r):
    items = [str(x) for k in ("limitations", "scope_and_status") for x in (r.get(k) or [])]
    return f'<div class="lim"><b>Limits:</b> {"; ".join(e(x) for x in items)}</div>' if items else ""


def experience_html(x, by_id):
    outs = [by_id[o] for o in x.get("outcomes") or [] if o in by_id]
    outcome = "".join(f'<li id="{e(o["id"].lower())}"><b>{e(o.get("title", ""))}:</b> '
                      f'{e(str(o.get("current_interpretation") or ""))}'
                      f'{" (" + e(str(o["measurement_period"])) + ")" if o.get("measurement_period") else ""}'
                      f' {idtag(o)}</li>' for o in outs)
    tools = ", ".join(map(str, x.get("tools") or []))
    return (f'<div class="exp" id="{e(x["id"].lower())}"><h4>{e(x.get("title", ""))}</h4>'
            f'<p>{e(str(x.get("current_account") or ""))}</p>'
            + (f'<p class="muted">Tools: {e(tools)}</p>' if tools else "")
            + (f'<ul class="out">{outcome}</ul>' if outcome else "") + limits(x) + idtag(x) + "</div>")


def build(root):
    root = Path(root)
    recs = load_records(root)
    by_id = {r["id"]: r for r in recs}
    kind = lambda *ks: [r for r in recs if r.get("record_type") in ks]
    contact = {}
    if (root / "career/contact.json").exists():
        contact = json.loads((root / "career/contact.json").read_text(encoding="utf-8"))
    name = contact.get("name") or "Your career record"
    nav, body = [], []

    def section(sid, title, content, empty_hint):
        nav.append(f'<a href="#{sid}">{e(title)}</a>')
        inner = content or f'<p class="empty">Nothing here yet. {empty_hint}</p>'
        body.append(f'<section class="panel" id="{sid}"><h2>{e(title)}</h2>{inner}</section>')

    story = (root / "career/story.md").read_text(encoding="utf-8") if (root / "career/story.md").exists() else ""
    section("story", "Career story", "" if EMPTY in story else markdown(strip_page(story)),
            'Once your records exist, say <b>write my career story</b>.')

    used = set()
    groups = {}
    for r in kind("role"):
        if "education" in r["_file"] or "additional" in r["_file"]:
            continue
        groups.setdefault(r.get("organization") or "Other", []).append(r)
    work = []
    for org, roles in groups.items():
        items = []
        for r in roles:
            exps = [by_id[x] for x in r.get("associated_experiences") or [] if x in by_id]
            exps += [x for x in kind("experience") if r["id"] in (x.get("associated_roles") or []) and x not in exps]
            used.update(x["id"] for x in exps)
            skills = [s for s in kind("skill_report") if r["id"] in (s.get("associated_roles") or [])]
            sk = ", ".join(f'{e(s["title"])} ({e(str(s.get("rating_label", "")))})' for s in skills)
            items.append(f'<div class="role" id="{e(r["id"].lower())}"><h3>{e(r.get("title", ""))}</h3>'
                         f'<p class="muted">{e(dates(r))}{" · " + e(", ".join(map(str, r["tools"]))) if r.get("tools") else ""}</p>'
                         + limits(r) + idtag(r)
                         + "".join(experience_html(x, by_id) for x in exps)
                         + (f'<p class="muted">Skills you rated for this role: {sk}</p>' if sk else "")
                         + "</div>")
        work.append(f'<details open class="org"><summary>{e(org)}</summary>{"".join(items)}</details>')
    loose = [x for x in kind("experience") if x["id"] not in used and "additional" not in x["_file"]]
    if loose:
        work.append('<details open class="org"><summary>Not linked to a role yet</summary>'
                    + "".join(experience_html(x, by_id) for x in loose) + "</details>")
    section("work", "Work experience", "".join(work),
            "Say <b>help me fill my career record</b> and attach your résumé or CV.")

    edu = kind("education", "credentials") + [r for r in kind("role") if "education" in r["_file"]]
    section("education", "Education and credentials",
            "".join(f'<div class="role" id="{e(r["id"].lower())}"><h3>{e(r.get("title", ""))}</h3>'
                    f'<p class="muted">{e(str(r.get("organization") or ""))}{" · " + e(dates(r)) if dates(r) else ""}</p>'
                    f'{"<p>" + e(str(r["current_account"])) + "</p>" if r.get("current_account") else ""}'
                    f'{limits(r)}{idtag(r)}</div>' for r in edu),
            "Your degrees and certificates are added when your CV is imported.")

    add = [r for r in recs if "additional" in r["_file"] and r.get("record_type") in ("role", "experience")]
    section("additional", "Additional experience",
            "".join(experience_html(r, by_id) if r.get("record_type") == "experience" else
                    f'<div class="role"><h3>{e(r.get("title", ""))}</h3><p class="muted">'
                    f'{e(str(r.get("organization") or ""))} · {e(dates(r))}</p>{idtag(r)}</div>' for r in add),
            "Volunteering, side projects and anything else that shows what you can do.")

    skills = kind("skill_report")
    rows = "".join(f'<tr><td>{e(s["title"])}</td><td>{e(str(s.get("rating")))} · {e(str(s.get("rating_label", "")))}</td>'
                   f'<td>{e(", ".join(by_id[x].get("title", x) + " at " + str(by_id[x].get("organization", ""))  if x in by_id else x for x in s.get("associated_roles") or [])) or "Any role"}</td>'
                   f'<td>{e(str(s.get("recorded_on") or ""))}</td></tr>'
                   for s in sorted(skills, key=lambda s: (-int(s.get("rating") or 0), s["title"].lower())))
    section("skills", "Skills and tools you rated",
            (f'<p class="muted">Your own ratings: 0 never used · 1 with guidance · 2 independently · 3 advanced. '
             f'They back plain tool-use asks; bigger claims need a story.</p>'
             f'<table class="t"><thead><tr><th>Skill or tool</th><th>Rating</th><th>Where</th><th>Rated</th></tr></thead>'
             f'<tbody>{rows}</tbody></table>') if skills else "",
            "The skills review in your first run fills this.")

    prefs = (root / "career/preferences.md").read_text(encoding="utf-8") if (root / "career/preferences.md").exists() else ""
    pref_html = []
    for head, text in sections(prefs):
        content = strip_page(text)
        if user_content(content):
            pref_html.append(f"<h3>{e(head)}</h3>" + markdown(user_content(content), shift=3))
    section("preferences", "Goals and preferences", "".join(pref_html),
            "Say <b>help me record my preferences</b>, or set up a search.")

    crit_path = root / "career/search-criteria.yaml"
    crit = yaml.safe_load(crit_path.read_text(encoding="utf-8")) if crit_path.exists() else {}
    cond, comp, search = (crit or {}).get("conditions") or {}, (crit or {}).get("compensation") or {}, (crit or {}).get("search") or {}
    fams = [t for f in search.get("role_families") or [] for t in f.get("titles", [])]
    facts = [("Roles", ", ".join(fams)), ("Fields", ", ".join(d.get("name", "") for d in search.get("domains") or [])),
             ("Ways of working", ", ".join(cond.get("acceptable_workplaces") or [])),
             ("Searching from", f'{cond.get("center")} · within {cond.get("radius_miles")} miles' if cond.get("center") else ""),
             ("Minimum pay", f'${comp["minimum_annual_usd"]:,.0f} a year' if comp.get("minimum_annual_usd") else ""),
             ("Target pay", f'${comp["target_annual_usd"]:,.0f} a year' if comp.get("target_annual_usd") else ""),
             ("Employers left out", ", ".join(search.get("exclude_employers") or []))]
    section("search", "Search setup",
            "<dl>" + "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in facts if v) + "</dl>" if fams else "",
            "Say <b>set up my search</b>.")

    counts = {"roles": len([r for r in kind("role") if "education" not in r["_file"]]),
              "stories": len(kind("experience")), "results": len(kind("outcome")), "skills rated": len(skills)}
    summary = " · ".join(f"{v} {k}" for k, v in counts.items())
    page = (HERE / "pages/record.html").read_text(encoding="utf-8")
    return (page.replace("/*CSS*/", (HERE / "pages/base.css").read_text(encoding="utf-8"))
            .replace("{{NAME}}", e(name)).replace("{{SUMMARY}}", e(summary))
            .replace("{{DATE}}", datetime.date.today().isoformat())
            .replace("{{NAV}}", "".join(nav)).replace("{{BODY}}", "\n".join(body)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-o", "--out", default="output/record/index.html")
    a = ap.parse_args(argv)
    root = evaluation.career_repo()
    out = Path(a.out)
    if not out.is_absolute():
        out = root / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(root), encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
