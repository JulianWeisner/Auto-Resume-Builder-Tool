// Hand the page's answers back to the agent in any AI tool: copy and paste into the chat (works
// everywhere), download a file, or send them straight to the chat where the host allows it.
function handOver(answers, filename, intro) {
  const text = intro + "\n" + JSON.stringify(answers);
  const box = document.getElementById("handover");
  box.hidden = false;
  box.innerHTML = `<h2>Last step: hand your answers to your agent</h2>
    <p class="lede">Copy them and paste them into your chat. Nothing is sent anywhere else.</p>
    <div class="btns"><button class="main" id="copy" type="button">Copy my answers</button>
    <button class="alt" id="dl" type="button">Download my answers</button>
    ${typeof window.sendPrompt === "function" ? '<button class="alt" id="send" type="button">Send to the chat</button>' : ""}</div>
    <p class="note" id="hnote" aria-live="polite"></p>
    <details><summary>Show the text</summary><textarea readonly></textarea></details>`;
  const area = box.querySelector("textarea");
  area.value = text;
  const note = m => { box.querySelector("#hnote").textContent = m; };
  box.querySelector("#copy").onclick = async () => {
    try { await navigator.clipboard.writeText(text); note("Copied. Paste it into your chat."); }
    catch { box.querySelector("details").open = true; area.focus(); area.select();
            note("Select the text below, copy it, and paste it into your chat."); }
  };
  box.querySelector("#dl").onclick = () => {
    const a = Object.assign(document.createElement("a"),
      {href: URL.createObjectURL(new Blob([text], {type: "application/json"})), download: filename});
    document.body.append(a); a.click(); a.remove();
    note(`Downloaded ${filename}. Attach it in your chat, or tell your agent where it is.`);
  };
  const send = box.querySelector("#send");
  if (send) send.onclick = () => { window.sendPrompt(text); note("Sent."); };
  box.scrollIntoView({behavior: "smooth", block: "start"});
}
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;"}[c]));
