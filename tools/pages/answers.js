// Hand the page's answers back to the agent in any AI tool: copy and paste into the chat (works
// everywhere), download a file, or send them straight to the chat where the host allows it.
// Every hand-over bar is live from the start and copies the answers as they are at that moment.
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;"}[c]));
const HAND_BARS = [];

// opts: collect() -> answers; filename; intro(answers) -> first line; problem(answers) -> "" or why not yet;
// status(answers) -> short progress text shown in every bar; label: the copy button's text (default
// "Copy my answers"); format(answers) -> the whole text to hand over, instead of intro plus JSON.
// Inside an app's frame (a Claude app's artifact or chat view) downloads are blocked, so Download shows only
// when the page is open in a browser tab of its own. Copy works everywhere.
function framed() {
  try { return window.self !== window.top; } catch { return true; }
}

function handBar(el, opts) {
  const send = typeof window.sendPrompt === "function", dl = !framed();
  el.innerHTML = `<div class="hb-row"><span class="hb-status" aria-live="polite"></span>
    <span class="btns"><button class="main" type="button" data-hb="copy">${esc(opts.label || "Copy my answers")}</button>
    ${dl ? '<button class="alt" type="button" data-hb="dl">Download</button>' : ""}
    ${send ? '<button class="alt" type="button" data-hb="send">Send to the chat</button>' : ""}</span></div>
    <p class="note" data-hb="note" aria-live="polite"></p>
    <details data-hb="fallback" hidden><summary>Show the text</summary><textarea readonly></textarea></details>`;
  const note = m => { el.querySelector("[data-hb=note]").textContent = m; };
  const text = () => {
    const a = opts.collect(), why = opts.problem ? opts.problem(a) : "";
    if (why) { note(why); return null; }
    return opts.format ? opts.format(a) : opts.intro(a) + "\n" + JSON.stringify(a);
  };
  el.querySelector("[data-hb=copy]").onclick = async () => {
    const t = text(); if (t === null) return;
    try { await navigator.clipboard.writeText(t); note("Copied. Paste it into your chat."); }
    catch {
      const box = el.querySelector("[data-hb=fallback]"), area = box.querySelector("textarea");
      box.hidden = false; box.open = true; area.value = t; area.focus(); area.select();
      note("Select the text below, copy it, and paste it into your chat.");
    }
  };
  if (dl) el.querySelector("[data-hb=dl]").onclick = () => {
    const t = text(); if (t === null) return;
    const a = Object.assign(document.createElement("a"),
      {href: URL.createObjectURL(new Blob([t], {type: opts.format ? "text/plain" : "application/json"})),
       download: opts.filename});
    document.body.append(a); a.click(); a.remove();
    note(`Downloaded ${opts.filename}. Attach it in your chat, or tell your agent where it is.`);
  };
  if (send) el.querySelector("[data-hb=send]").onclick = () => {
    const t = text(); if (t === null) return;
    window.sendPrompt(t); note("Sent.");
  };
  HAND_BARS.push({el, opts});
  refreshBars();
}

function refreshBars() {
  for (const {el, opts} of HAND_BARS) {
    el.querySelector(".hb-status").textContent = opts.status ? opts.status(opts.collect()) : "";
    el.querySelector("[data-hb=note]").textContent = "";
  }
}
