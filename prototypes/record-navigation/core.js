// Shared engine for the three navigation prototypes: data, routes, screens, in-page links and the
// "Correct this" tray. Each prototype supplies only its shell: how the user moves between screens.
const D = /*DATA*/;
const $ = s => document.querySelector(s);
const plural = (n, w) => `${n} ${n === 1 ? w : w.endsWith("y") && !/[aeiou]y$/.test(w) ? w.slice(0, -1) + "ies" : w + "s"}`;
const empById = Object.fromEntries(D.work.map(w => [w.id, w]));
const empOfRole = {};
D.work.forEach(w => w.roles.forEach(r => { empOfRole[r] = w; }));
const storyOfResult = {};
Object.values(D.stories).forEach(s => s.results.forEach(o => { storyOfResult[o] ??= s.id; }));

// ---- routes -------------------------------------------------------------------------------------------
function routeOf(id) {
  if (D.stories[id]) return `#/story-item/${id}`;
  if (D.roles[id]) return `#/role/${id}`;
  if (D.projects[id]) return `#/project/${id}`;
  if (D.results[id]) return `#/result/${id}`;
  return "#/";
}
function parse() {
  const [, kind = "", ...rest] = decodeURIComponent(location.hash.replace(/^#/, "")).split("/");
  return {kind, id: rest.join("/")};
}

// Where a screen sits, from the most general to it, so the user can step back one level at a time.
function trail(kind, id) {
  const home = [{label: "Overview", href: "#/"}];
  const work = [...home, {label: "Work", href: "#/work"}];
  const roleTrail = rid => {
    const r = D.roles[rid];
    if (!r) return home;
    const base = r.group === "education" ? [...home, {label: "Education", href: "#/education"}]
      : r.group === "other" ? [...home, {label: "Other experience", href: "#/other"}]
      : [...work, {label: empOfRole[rid]?.name ?? r.org, href: `#/emp/${empOfRole[rid]?.id}`}];
    return [...base, {label: r.title, href: `#/role/${rid}`}];
  };
  switch (kind) {
    case "work": case "education": case "other": case "skills": case "story": case "goals":
      return home;
    case "emp": return work;
    case "role": return roleTrail(id).slice(0, -1);
    case "story-item": {
      const s = D.stories[id];
      return s?.roles[0] ? roleTrail(s.roles[0]) : work;
    }
    case "result": {
      const s = storyOfResult[id];
      return s ? [...trail("story-item", s), {label: D.stories[s].title, href: `#/story-item/${s}`}] : work;
    }
    case "project": {
      const p = D.projects[id], w = D.work.find(x => x.name === p?.org);
      return w ? [...work, {label: w.name, href: `#/emp/${w.id}`}] : work;
    }
    case "skill": return [...home, {label: "Skills", href: "#/skills"}];
    case "chapter": return [...home, {label: "Career story", href: "#/story"}];
    case "goal": return [...home, {label: "Goals and motivation", href: "#/goals"}];
    default: return [];
  }
}
function crumbsHtml(kind, id) {
  const t = trail(kind, id);
  return t.length ? `<nav class="crumbs">${t.map(c => `<a href="${c.href}">${esc(c.label)}</a>`).join(" › ")}</nav>` : "";
}

// The years an employer's roles cover, as separate stretches: a gap between roles stays a gap.
function stretches(w) {
  const spans = w.roles.map(r => [D.roles[r].start, D.roles[r].end ?? D.roles[r].start]).filter(([a]) => a).sort((x, y) => x[0] - y[0]);
  const out = [];
  for (const [a, z] of spans) {
    const last = out[out.length - 1];
    if (last && a <= last[1]) last[1] = Math.max(last[1], z); else out.push([a, z]);
  }
  return out;
}
const spanText = w => stretches(w).map(([a, z]) => span(a, z)).join(", ") || span(w.start, w.end);

// ---- small pieces -------------------------------------------------------------------------------------
const fixBtn = (what, text = "Correct this") => `<button class="fix" type="button" data-fix="${esc(what)}">${text}</button>`;
const span = (a, b) => a ? (a === b ? `${a}` : `${a}–${b === D.year ? "now" : b}`) : "";
const limitsHtml = items => items.length
  ? `<details class="limits"><summary>What this does and doesn't claim</summary><ul>${items.map(x => `<li>${x}</li>`).join("")}</ul></details>` : "";
const storyRow = id => {
  const s = D.stories[id];
  return s ? `<a class="item" href="#/story-item/${id}"><b>${esc(s.titled ? s.title : s.teaser)}</b>
    ${s.titled ? `<span class="muted">${esc(s.teaser)}</span>` : ""}
    ${s.results.length ? `<span class="pill">${plural(s.results.length, "result")}</span>` : ""}</a>` : "";
};
const roleRow = id => {
  const r = D.roles[id];
  return `<a class="item" href="#/role/${id}"><b>${esc(r.title)}</b><span class="muted">${esc(r.group === "work" ? r.dates : [r.org, r.dates].filter(Boolean).join(" · "))}</span>
    <span class="pill">${plural(r.stories.length, "story")}</span></a>`;
};
const empRow = w => `<a class="item" href="#/emp/${w.id}"><b>${esc(w.name)}</b><span class="muted">${spanText(w)}</span>
  <span class="pill">${plural(w.roles.length, "role")} · ${plural(new Set(w.roles.flatMap(r => D.roles[r].stories)).size, "story")}</span></a>`;
const linkList = ids => ids.map(i => `<a href="${routeOf(i)}">${esc((D.stories[i] || D.roles[i] || D.results[i] || D.projects[i]).title)}</a>`).join(" · ");

// ---- screens ------------------------------------------------------------------------------------------
// Each returns {title, html}. Lists show one line per item; full text appears only on an item's own screen.
const SCREENS = {
  work: () => ({title: "Work", html: `<p class="muted">Newest first. Open an employer to see its roles.</p>
    <div class="list">${D.work.map(empRow).join("")}</div>${fixBtn('The "Work" section: something to correct or add', "Add or correct something here")}`}),
  emp: id => {
    const w = empById[id];
    if (!w) return null;
    return {title: w.name, html: `<p class="muted">${spanText(w)}</p>
      <h3>Roles</h3><div class="list">${w.roles.map(roleRow).join("")}</div>
      ${w.loose.length ? `<h3>Stories not linked to a role</h3><div class="list">${w.loose.map(storyRow).join("")}</div>` : ""}
      ${w.projects.length ? `<h3>Projects</h3><div class="list">${w.projects.map(p => `<a class="item" href="#/project/${p}"><b>${esc(D.projects[p].title)}</b>
        <span class="pill">${plural(D.projects[p].stories.length, "story")}</span></a>`).join("")}</div>` : ""}
      ${fixBtn(`Employer "${w.name}": something to correct or add`, "Add or correct something here")}`};
  },
  role: id => {
    const r = D.roles[id];
    if (!r) return null;
    return {title: r.title, html: `<p class="muted">${esc([r.group !== "work" ? r.org : "", r.dates].filter(Boolean).join(" · "))}</p>
      ${r.account ? `<p>${r.account}</p>` : ""}${limitsHtml(r.limits)}${fixBtn(r.fix)}
      <h3>${plural(r.stories.length, "story")}</h3><div class="list">${r.stories.map(storyRow).join("") || '<p class="muted">No stories yet.</p>'}</div>`};
  },
  "story-item": id => {
    const s = D.stories[id];
    if (!s) return null;
    const projects = Object.values(D.projects).filter(p => p.stories.includes(id));
    return {title: s.titled ? s.title : "Story", html: `
      ${s.roles.length ? `<p class="muted">${s.roles.map(r => `<a href="#/role/${r}">${esc(D.roles[r].title)}</a> · ${esc(D.roles[r].org)}`).join("<br>")}</p>` : ""}
      <p>${s.html}</p>${limitsHtml(s.limits)}${fixBtn(s.fix)}
      ${s.results.length ? `<h3>Results</h3><div class="list">${s.results.map(o => `<div class="item static"><b>${esc(D.results[o].title)}</b>
        <span>${D.results[o].html}${D.results[o].period ? ` (${esc(D.results[o].period)})` : ""}</span>${fixBtn(D.results[o].fix)}</div>`).join("")}</div>` : ""}
      ${projects.length ? `<p class="muted">Part of: ${projects.map(p => `<a href="#/project/${p.id}">${esc(p.title)}</a>`).join(" · ")}</p>` : ""}`};
  },
  result: id => {
    const o = D.results[id];
    if (!o) return null;
    const from = Object.values(D.stories).filter(s => s.results.includes(id)).map(s => s.id);
    return {title: o.title, html: `<p>${o.html}${o.period ? ` (${esc(o.period)})` : ""}</p>${fixBtn(o.fix)}
      ${from.length ? `<h3>Stories behind it</h3><div class="list">${from.map(storyRow).join("")}</div>` : ""}`};
  },
  project: id => {
    const p = D.projects[id];
    if (!p) return null;
    return {title: p.title, html: `${p.note ? `<p class="muted">${esc(p.note)}</p>` : ""}${fixBtn(p.fix)}
      <h3>Stories</h3><div class="list">${p.stories.map(storyRow).join("")}</div>
      ${p.results.length ? `<h3>Results</h3><p>${linkList(p.results)}</p>` : ""}`};
  },
  education: () => ({title: "Education", html: `<div class="list">${D.education.map(roleRow).join("")}</div>
    ${fixBtn('The "Education" section: something to correct or add', "Add or correct something here")}`}),
  other: () => ({title: "Other experience", html: `<p class="muted">Work and activity kept apart from the main career line.</p>
    <div class="list">${D.other.map(roleRow).join("")}</div>
    ${fixBtn('The "Other experience" section: something to correct or add', "Add or correct something here")}`}),
  skills: () => {
    const shown = D.skills.filter(s => s.stories.length || s.ratings.length);
    return {title: "Skills", html: `<p class="muted">${plural(shown.length, "skill")}. Your rating is your own statement; the number of stories is the evidence.</p>
      <input type="search" id="skill-filter" placeholder="Filter skills">
      <div class="list" id="skill-list">${shown.map(s => `<a class="item" href="#/skill/${encodeURIComponent(s.name)}" data-name="${esc(s.name.toLowerCase())}">
        <b>${esc(s.name)}</b><span class="muted">${s.ratings.length ? "Rated " + esc(s.ratings.join(", ")) : "Not rated"}</span>
        <span class="pill">${plural(s.stories.length, "story")}</span></a>`).join("")}</div>`};
  },
  skill: name => {
    const s = D.skills.find(x => x.name === name);
    if (!s) return null;
    return {title: s.name, html: `<p class="muted">${s.ratings.length ? "Your rating: " + esc(s.ratings.join(", ")) : "Not rated"}</p>
      ${fixBtn(`Skill or tool "${s.name}"`)}
      <h3>Stories that show it</h3><div class="list">${s.stories.map(storyRow).join("") || '<p class="muted">No story yet.</p>'}</div>
      ${s.roles.length ? `<h3>Where you used it</h3><div class="list">${s.roles.map(roleRow).join("")}</div>` : ""}`};
  },
  story: () => ({title: "Career story", html: `<div class="list">${D.story.map(c => `<a class="item" href="#/chapter/${c.id}"><b>${esc(c.title)}</b></a>`).join("")}</div>`}),
  chapter: id => {
    const c = D.story.find(x => x.id === id);
    return c && {title: c.title, html: `<div class="prose">${c.html}</div>${fixBtn(`Career story, "${c.title}"`)}`};
  },
  goals: () => ({title: "Goals and motivation", html: `<div class="list">${D.goals.map(c => `<a class="item" href="#/goal/${c.id}"><b>${esc(c.title)}</b></a>`).join("")}</div>
    ${settingsNote()}`}),
  goal: id => {
    const c = D.goals.find(x => x.id === id);
    return c && {title: c.title, html: `<div class="prose">${c.html}</div>${fixBtn(`Goals, "${c.title}"`)}`};
  },
};
function settingsNote() {
  return `<p class="muted settings-note">Not shown here: ${esc(D.settings_left_out.join(", "))}. These are tool settings, and
    will have their own settings view.</p>`;
}
function screen(kind, id) {
  const f = SCREENS[kind];
  const s = f && f(id);
  return s && {...s, crumbs: crumbsHtml(kind, id)};
}

// Links inside record text point at "#anchor"; send them to that record's screen instead.
document.addEventListener("click", ev => {
  const a = ev.target.closest("a[href^='#']");
  if (!a || a.getAttribute("href").startsWith("#/")) return;
  const id = D.anchors[a.getAttribute("href").slice(1)];
  if (!id) return;
  ev.preventDefault();
  location.hash = id in D.results && storyOfResult[id] ? `#/story-item/${storyOfResult[id]}` : routeOf(id);
});
document.addEventListener("input", ev => {
  if (ev.target.id !== "skill-filter") return;
  const q = ev.target.value.trim().toLowerCase();
  document.querySelectorAll("#skill-list .item").forEach(r => { r.hidden = q && !r.dataset.name.includes(q); });
});

// ---- "Correct this" tray (same hand-over as the record page) -----------------------------------------
const FIXES = [];
document.body.insertAdjacentHTML("beforeend", `<div class="tray" id="tray" hidden>
  <details><summary id="tray-sum"></summary><ol id="tray-items"></ol></details><div class="handbar" id="hb"></div></div>`);
function drawTray() {
  $("#tray").hidden = !FIXES.length;
  $("#tray-sum").textContent = `${plural(FIXES.length, "correction")} ready for your agent`;
  $("#tray-items").innerHTML = FIXES.map((f, i) => `<li><b>${esc(f.item.replace(/ \[[^\]]*\]$/, ""))}</b>: ${esc(f.change)}
    <button type="button" data-rm="${i}">Remove</button></li>`).join("");
  refreshBars();
}
document.addEventListener("click", ev => {
  const rm = ev.target.closest("[data-rm]");
  if (rm) { FIXES.splice(Number(rm.dataset.rm), 1); drawTray(); return; }
  const b = ev.target.closest("button.fix");
  if (!b) return;
  if (b.nextElementSibling?.classList.contains("fixform")) { b.nextElementSibling.remove(); return; }
  const f = document.createElement("div");
  f.className = "fixform";
  f.innerHTML = `<label class="field">What should change?<textarea></textarea></label><div class="btns">
    <button class="main" type="button" data-a="add">Add to my corrections</button><button class="alt" type="button" data-a="cancel">Cancel</button></div>`;
  b.after(f);
  f.querySelector("textarea").focus();
  f.addEventListener("click", e2 => {
    const act = e2.target.dataset?.a;
    if (!act) return;
    const change = f.querySelector("textarea").value.trim();
    if (act === "add" && !change) return;
    if (act === "add") { FIXES.push({item: b.dataset.fix, change}); b.textContent = "Correction added · add another"; b.classList.add("added"); drawTray(); }
    f.remove();
  });
});
handBar($("#hb"), {
  collect: () => FIXES, filename: "record-corrections.txt", label: "Copy for my agent",
  problem: a => a.length ? "" : "Add a correction first.",
  format: a => "Please update my career record with these corrections. I made them on my record page; they are " +
    "my own words. Each item names the record's ID and file in brackets.\n\n" +
    a.map((c, i) => `${i + 1}. ${c.item}\n   ${c.change.replace(/\n/g, "\n   ")}`).join("\n\n"),
});
drawTray();

// Counts for overview screens.
const COUNTS = {
  employers: D.work.length, roles: D.work.reduce((n, w) => n + w.roles.length, 0),
  stories: Object.keys(D.stories).length, results: Object.keys(D.results).length,
  skills: D.skills.filter(s => s.stories.length || s.ratings.length).length,
  rated: D.skills.filter(s => s.ratings.length).length,
};
