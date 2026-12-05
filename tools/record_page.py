#!/usr/bin/env python3
"""Build one local page that shows the whole career record, so the user can see and move around it
without a Markdown app. Read-only.

The page shows the user's content: career story, roles with their experiences and outcomes, projects, education,
additional experience, skills (the user's ratings beside the stories and roles that show each skill), preferences
and the search setup. IDs and record machinery stay hidden behind a "Show record IDs" switch. Empty parts say how
to fill them. "Correct this" beside each item collects the user's corrections and hands them to the agent as one
message (agents/information-update.md, Corrections from the record page).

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


FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def load_records(root):
    """Every record under career/ (templates excluded), with the collection file it came from, and the
    employer name for each organization code (an organization folder stores only the code on its records)."""
    out, names = [], {}
    for p in sorted((root / "career").rglob("*.md")):
        if "_templates" in p.parts:
            continue
        text = p.read_text(encoding="utf-8")
        front = FRONT.match(text)
        meta = yaml.safe_load(front.group(1)) if front else None
        h1 = re.search(r"^# (.+)$", text, re.M)
        if isinstance(meta, dict) and meta.get("organization_id"):
            code = str(meta["organization_id"])
            if meta.get("organization"):
                names[code] = str(meta["organization"])
            elif meta.get("record_type") == "role_collection" and h1 and code not in names:
                names[code] = re.sub(r"\s+roles$", "", h1.group(1).strip(), flags=re.I)
        for block in YAML_BLOCK.findall(text):
            try:
                d = yaml.safe_load(block)
            except yaml.YAMLError:
                continue
            if isinstance(d, dict) and "id" in d:
                d["_file"] = p.relative_to(root).as_posix()
                out.append(d)
    for d in out:  # a record naming its employer outright beats a collection heading
        if d.get("organization_id") and d.get("organization"):
            names.setdefault(str(d["organization_id"]), str(d["organization"]))
    return out, names


def org_of(r, names):
    if r.get("organization"):
        return str(r["organization"])
    code = r.get("organization_id")
    return names.get(str(code), str(code)) if code else "Other"


def label(r):
    """What a link to a record says: its title, or the opening words of its account when it has none."""
    if r.get("title"):
        return str(r["title"])
    words = str(r.get("current_account") or r.get("current_interpretation") or "").split()
    return " ".join(words[:8]) + ("…" if len(words) > 8 else "") if words else "a related record"


def anchor(r):
    return str(r["id"]).lower()


def link(r):
    return f'<a class="xref" href="#{e(anchor(r))}">{e(label(r))}</a><span class="rid"> {e(str(r["id"]))}</span>'


def prose(text, by_id):
    """A record's text, with references to other records turned into links named after them, not IDs."""
    t = e(str(text or ""))
    if not by_id:
        return t
    ids = sorted((i for i in by_id if isinstance(i, str) and i in t), key=len, reverse=True)
    if not ids:
        return t
    pat = re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, ids)) + r")(?![\w-])")
    return pat.sub(lambda m: link(by_id[m.group(1)]), t)


def inline(text, by_id=None):
    """Bold, italics, code and links. A link to a record goes to that record on this page, named after it;
    other links to files become plain text (they would not open here)."""
    t = e(text)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)\*(?!\w)", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: record_link(m.group(1), m.group(2), by_id), t)
    return t


def record_link(text, target, by_id):
    """[text](file.md#anchor) as a link on this page when the anchor names a record, else plain text."""
    anchors = {str(i).lower(): r for i, r in (by_id or {}).items()}
    r = anchors.get(target.rpartition("#")[2].lower()) if "#" in target else None
    if not r:
        return text
    return link(r) if html.unescape(text) == str(r["id"]) else f'<a class="xref" href="#{e(anchor(r))}">{text}</a>'


def markdown(text, shift=1, by_id=None):
    """Enough Markdown for the record's prose pages: headings, paragraphs, lists, tables and quotes."""
    out, para, lst, table = [], [], [], []

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para), by_id) + "</p>")
            para.clear()
        if lst:
            out.append("<ul>" + "".join(f"<li>{inline(x, by_id)}</li>" for x in lst) + "</ul>")
            lst.clear()
        if table:
            rows = [r for r in table if not re.fullmatch(r"\|?[\s:|-]+\|?", r)]
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
            if cells:
                head = "".join(f"<th>{inline(c, by_id)}</th>" for c in cells[0])
                body = "".join("<tr>" + "".join(f"<td>{inline(c, by_id)}</td>" for c in r) + "</tr>" for r in cells[1:])
                out.append(f'<table class="t"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')
            table.clear()

    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            flush()
            level = min(6, len(m.group(1)) + shift)
            out.append(f"<h{level}>{inline(m.group(2), by_id)}</h{level}>")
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
            out.append("<blockquote>" + inline(s.lstrip("> "), by_id) + "</blockquote>")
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


KIND = {"role": "Role", "experience": "Story", "outcome": "Result", "project": "Project",
        "education": "Education", "credentials": "Credential"}


def fix(r=None, what=None):
    """A "Correct this" button. It names the item for the agent in words, with its ID and file so the agent
    finds the exact record; the page script collects the user's corrections and hands them over."""
    if r is not None:
        what = f'{KIND.get(r.get("record_type"), "Item")} "{label(r)}" [{r["id"]} · {r["_file"]}]'
    return f'<button class="fix" type="button" data-fix="{e(what)}">Correct this</button>'


def limits(r, by_id=None):
    items = [str(x) for k in ("limitations", "scope_and_status") for x in (r.get(k) or [])]
    return f'<div class="lim"><b>Limits:</b> {"; ".join(prose(x, by_id) for x in items)}</div>' if items else ""


def experience_html(x, by_id, shown):
    """A story with its results. A result already shown under another story is a link back to it."""
    shown.add(x["id"])
    outs = [by_id[o] for o in x.get("outcomes") or [] if o in by_id]
    outcome = "".join(f'<li>{link(o)}</li>' if o["id"] in shown else outcome_html(o, by_id) for o in outs)
    shown.update(o["id"] for o in outs)
    tools = ", ".join(map(str, x.get("tools") or []))
    head = f'<h4>{e(str(x["title"]))}</h4>' if x.get("title") else ""
    return (f'<div class="exp" id="{e(anchor(x))}">{head}'
            f'<p>{prose(x.get("current_account"), by_id)}</p>'
            + (f'<p class="muted">Tools: {e(tools)}</p>' if tools else "")
            + (f'<ul class="out">{outcome}</ul>' if outcome else "") + limits(x, by_id) + idtag(x) + fix(x) + "</div>")


def outcome_html(o, by_id):
    title = f'<b>{e(str(o["title"]))}:</b> ' if o.get("title") else ""
    period = f' ({e(str(o["measurement_period"]))})' if o.get("measurement_period") else ""
    return (f'<li id="{e(anchor(o))}">{title}{prose(o.get("current_interpretation"), by_id)}{period}'
            f' {idtag(o)} {fix(o)}</li>')


def project_html(pr, by_id, shown):
    """A project groups stories and results; it has no account of its own, so it links to them.
    Results no story shows are written out here, so every result appears somewhere on the page."""
    stories = [by_id[i] for i in pr.get("associated_experiences") or [] if i in by_id]
    results = [by_id[i] for i in pr.get("outcomes") or [] if i in by_id]
    when = dates(pr) if str(pr.get("date") or "") else ""
    note = " · ".join(x for x in (when, str(pr.get("date_note") or "")) if x)
    parts = [f'<h4>{e(label(pr))}</h4>']
    if pr.get("current_account"):
        parts.append(f'<p>{prose(pr["current_account"], by_id)}</p>')
    if note:
        parts.append(f'<p class="muted">{e(note)}</p>')
    if stories:
        parts.append('<p class="muted">Stories: ' + " · ".join(link(x) for x in stories) + "</p>")
    linked = [o for o in results if o["id"] in shown]
    if linked:
        parts.append('<p class="muted">Results: ' + " · ".join(link(o) for o in linked) + "</p>")
    rest = [o for o in results if o["id"] not in shown]
    shown.update(o["id"] for o in rest)
    if rest:
        parts.append('<ul class="out">' + "".join(outcome_html(o, by_id) for o in rest) + "</ul>")
    return (f'<div class="proj" id="{e(anchor(pr))}">' + "".join(parts) + limits(pr, by_id) + idtag(pr) + fix(pr)
            + "</div>")


RATING = "0 never used · 1 with guidance · 2 independently · 3 advanced"


def vocabulary_labels(root):
    """Display names for capability and function tags: '- **CAP-sql-reporting** — SQL Reporting'."""
    path = root / "career/vocabulary.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"\*\*([A-Z]+-[\w-]+)\*\*\s*[—-]\s*(.+)", text)}


def skill_key(name):
    return re.sub(r"[^a-z0-9+#]+", " ", name.lower()).strip()


def skill_evidence(recs, labels):
    """The whole skills picture: every skill the user rated, every capability tagged on a story and every tool
    named on a story or role, matched by name. Each entry keeps the user's rating (if any) apart from the
    stories and roles that show the skill: a rating is the user's statement, a story is evidence."""
    by_id = {r["id"]: r for r in recs}
    roles_of = {}
    for r in recs:
        if r.get("record_type") in ("role", "education", "credentials"):
            for x in r.get("associated_experiences") or []:
                roles_of.setdefault(x, []).append(r["id"])
    for r in recs:
        if r.get("record_type") == "experience":
            for rid in r.get("associated_roles") or []:
                if rid in by_id and rid not in roles_of.setdefault(r["id"], []):
                    roles_of[r["id"]].append(rid)
    skills = {}

    def entry(name):
        name = labels.get(str(name), str(name)).strip()
        k = skill_key(name)
        return skills.setdefault(k, {"name": name, "ratings": [], "stories": [], "roles": []}) if k else None

    def add(lst, rid):
        if rid in by_id and rid not in lst:
            lst.append(rid)

    for r in recs:
        kind = r.get("record_type")
        if kind == "skill_report":
            s = entry(r.get("title") or "")
            if s:
                s["name"] = str(r["title"]).strip()  # the user's own name for a skill they rated wins
                s["ratings"].append(r)
                for rid in r.get("associated_roles") or []:
                    add(s["roles"], rid)
        elif kind == "experience":
            for name in list(r.get("capabilities") or []) + list(r.get("tools") or []):
                s = entry(name)
                if s:
                    add(s["stories"], r["id"])
                    for rid in roles_of.get(r["id"], []):
                        add(s["roles"], rid)
        elif kind in ("role", "education", "credentials"):
            for name in r.get("tools") or []:
                s = entry(name)
                if s:
                    add(s["roles"], r["id"])
    return sorted(skills.values(), key=lambda s: (-len(s["stories"]), -max([int(x.get("rating") or 0) for x in s["ratings"]] or [-1]),
                                                   s["name"].lower()))


def skills_html(entries, by_id, names):
    if not entries:
        return ""

    def links(ids, keep=2):
        shown = " · ".join(link(by_id[i]) for i in ids[:keep])
        more = ids[keep:]
        if more:
            shown += (f' <details class="more"><summary>{len(more)} more</summary>'
                      + " · ".join(link(by_id[i]) for i in more) + "</details>")
        return shown

    def role_name(i):
        r = by_id[i]
        return (f'<a class="xref" href="#{e(anchor(r))}">{e(label(r))}</a>'
                f'<span class="muted"> · {e(org_of(r, names))}</span><span class="rid"> {e(str(r["id"]))}</span>')

    rows = []
    for s in entries:
        rating = "; ".join(f'{e(str(x.get("rating")))} · {e(str(x.get("rating_label") or ""))}' for x in s["ratings"])
        stories = links(s["stories"]) if s["stories"] else ('<span class="muted">No story yet</span>' if s["ratings"] else "")
        roles = " · ".join(role_name(i) for i in s["roles"][:2])
        if len(s["roles"]) > 2:
            roles += (f' <details class="more"><summary>{len(s["roles"]) - 2} more</summary>'
                      + " · ".join(role_name(i) for i in s["roles"][2:]) + "</details>")
        rows.append(f'<tr><td>{e(s["name"])} {fix(what="Skill or tool " + chr(34) + s["name"] + chr(34))}</td><td>{rating or '<span class="muted">Not rated</span>'}</td>'
                    f'<td>{stories}</td><td>{roles}</td></tr>')
    backed = sum(1 for s in entries if s["stories"])
    rated = sum(1 for s in entries if s["ratings"])
    unbacked = sum(1 for s in entries if s["ratings"] and not s["stories"])
    summary = f"{len(entries)} skills and tools · {backed} shown by stories · {rated} rated by you"
    if unbacked:
        summary += f" · {unbacked} rated with no story yet"
    return (f'<p class="muted">Your rating is your own statement ({RATING}). A story is the evidence: '
            f'a rated skill with no story can back a plain tool-use ask, and a story with a result is what '
            f'supports a stronger claim. Skills with the most stories come first.</p>'
            f'<details class="skills"><summary>{e(summary)}</summary>'
            f'<table class="t"><thead><tr><th>Skill or tool</th><th>Your rating</th><th>Stories that show it</th>'
            f'<th>Where you used it</th></tr></thead><tbody>{"".join(rows)}</tbody></table></details>')


def build(root):
    root = Path(root)
    recs, names = load_records(root)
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
        add = fix(what=f'The "{title}" section: something to correct or add').replace(">Correct this<", ">Correct or add something here<")
        body.append(f'<section class="panel" id="{sid}"><div class="sechead"><h2>{e(title)}</h2>{add}</div>{inner}</section>')

    story = (root / "career/story.md").read_text(encoding="utf-8") if (root / "career/story.md").exists() else ""
    section("story", "Career story", "" if EMPTY in story else markdown(strip_page(story), by_id=by_id),
            'Once your records exist, say <b>write my career story</b>.')

    shown = set()  # every story and result is written out once; later mentions link to it
    in_file = lambda r, part: f"/{part}/" in "/" + r["_file"]
    side = lambda r: in_file(r, "education") or in_file(r, "additional")

    def role_html(r, with_org=False):
        """A role, degree or credential with its stories. A story already shown under an earlier role is
        listed as a link, so each story appears once."""
        exps = [by_id[x] for x in r.get("associated_experiences") or []
                if x in by_id and by_id[x].get("record_type") == "experience"]
        exps += [x for x in kind("experience") if r["id"] in (x.get("associated_roles") or []) and x not in exps]
        seen = [x for x in exps if x["id"] in shown]
        stories = "".join(experience_html(x, by_id, shown) for x in exps if x not in seen)
        also = ('<p class="muted">Also in this role: ' + " · ".join(link(x) for x in seen) + "</p>") if seen else ""
        rated = [s for s in kind("skill_report") if r["id"] in (s.get("associated_roles") or [])]
        sk = ", ".join(f'{e(s["title"])} ({e(str(s.get("rating_label", "")))})' for s in rated)
        meta = [org_of(r, names)] if with_org else []
        meta += [dates(r)] if dates(r) else []
        meta += [", ".join(map(str, r["tools"]))] if r.get("tools") else []
        account = f'<p>{prose(r["current_account"], by_id)}</p>' if r.get("current_account") else ""
        return (f'<div class="role" id="{e(anchor(r))}"><h3>{e(str(r.get("title") or ""))}</h3>'
                + (f'<p class="muted">{e(" · ".join(meta))}</p>' if meta else "")
                + account + limits(r, by_id) + idtag(r) + fix(r) + stories + also
                + (f'<p class="muted">Skills you rated for this role: {sk}</p>' if sk else "") + "</div>")

    def recency(rs):
        """Newest year an employer's roles reach ("Present" counts as now), then the newest start year,
        so the most recent employer comes first."""
        spans = [dates(r).lower() for r in rs]
        end = "9999" if any("present" in t for t in spans) else max(re.findall(r"\d{4}", " ".join(spans)) or ["0000"])
        start = max((re.findall(r"\d{4}", t) or ["0000"])[0] for t in spans) if spans else "0000"
        return end, start

    groups, projects, unlinked = {}, {}, {}
    for r in kind("role"):
        if not side(r):
            groups.setdefault(org_of(r, names), []).append(r)
    for pr in kind("project"):
        projects.setdefault(org_of(pr, names), []).append(pr)
    orgs = sorted(groups, key=lambda o: recency(groups[o]), reverse=True)
    orgs += [o for o in projects if o not in groups]
    work = []
    for org in orgs:
        items = [role_html(r) for r in groups.get(org, [])]
        loose = [x for x in kind("experience") if x["id"] not in shown and not side(x)
                 and (x.get("organization") or x.get("organization_id")) and org_of(x, names) == org]
        if loose:
            items.append('<div class="role"><h3>Not linked to a role yet</h3>'
                         + "".join(experience_html(x, by_id, shown) for x in loose) + "</div>")
        if projects.get(org):
            items.append('<div class="projects"><h3>Projects</h3>'
                         + "".join(project_html(pr, by_id, shown) for pr in projects[org]) + "</div>")
        work.append(f'<details open class="org"><summary>{e(org)}</summary>{"".join(items)}</details>')

    edu = [r for r in recs if r.get("record_type") in ("education", "credentials")
           or (r.get("record_type") == "role" and in_file(r, "education"))]
    edu_html = "".join(role_html(r, with_org=True) for r in edu)
    add_html = "".join(role_html(r, with_org=True) for r in kind("role") if in_file(r, "additional"))

    loose = [x for x in kind("experience") if x["id"] not in shown and not side(x)]
    if loose:
        work.append('<details open class="org"><summary>Not linked to a role yet</summary>'
                    + "".join(experience_html(x, by_id, shown) for x in loose) + "</details>")
    add_loose = [x for x in kind("experience") if x["id"] not in shown and side(x)]
    add_html += "".join(experience_html(x, by_id, shown) for x in add_loose)
    stray = [o for o in kind("outcome") if o["id"] not in shown]
    if stray:
        shown.update(o["id"] for o in stray)
        work.append('<details open class="org"><summary>Results not linked to a story yet</summary><ul class="out">'
                    + "".join(outcome_html(o, by_id) for o in stray) + "</ul></details>")

    section("work", "Work experience", "".join(work),
            "Say <b>help me fill my career record</b> and attach your résumé or CV.")
    section("education", "Education and credentials", edu_html,
            "Your degrees and certificates are added when your CV is imported.")
    section("additional", "Additional experience", add_html,
            "Volunteering, side projects and anything else that shows what you can do.")

    skills = kind("skill_report")
    skill_rows = skill_evidence(recs, vocabulary_labels(root))
    section("skills", "Skills and tools", skills_html(skill_rows, by_id, names),
            "The skills review in your first run fills this, and the skills your stories show appear here.")

    prefs = (root / "career/preferences.md").read_text(encoding="utf-8") if (root / "career/preferences.md").exists() else ""
    pref_html = []
    for head, text in sections(prefs):
        content = strip_page(text)
        if user_content(content):
            pref_html.append(f"<h3>{e(head)}</h3>" + markdown(user_content(content), shift=3, by_id=by_id))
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
              "stories": len(kind("experience")), "results": len(kind("outcome")), "skills and tools": len(skill_rows)}
    summary = " · ".join(f"{v} {k}" for k, v in counts.items()) + f" ({len(skills)} rated by you)"
    page = (HERE / "pages/record.html").read_text(encoding="utf-8")
    return (page.replace("/*CSS*/", (HERE / "pages/base.css").read_text(encoding="utf-8"))
            .replace("/*ANSWERS_JS*/", (HERE / "pages/answers.js").read_text(encoding="utf-8"))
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
