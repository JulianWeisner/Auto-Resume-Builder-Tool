---
name: record
description: Show the user's whole career record as one page (story, roles and their stories, projects, education, skills with the stories that show them, preferences, search setup). Use when they say "show my record", "what have we recorded" or run the record shortcut.
---

# Show my record

Run `python3 tools/record_page.py`. It writes `output/record/index.html` and changes nothing. Show the page the first way that works here:

1. **This chat can draw or publish HTML** (Claude apps): show the page there.
2. **This AI tool runs on the user's own computer** (Claude Code, Codex CLI or Gemini CLI in a terminal): open the file in the user's browser (`open` on macOS, `start` on Windows, `xdg-open` on Linux) and give its path.
3. **A cloud session** (Claude Code on the web, Codex cloud or any remote container): send the file for the user to open in their browser.

Do not retype the record in the chat. Tell the user in one line that **Correct this** beside any item collects corrections to hand back. When they paste the message it copies ("Please update my career record with these corrections…"), follow [Corrections from the record page](../../../agents/information-update.md#corrections-from-the-record-page). Add at most one line, for example what is still empty and the step that fills it. To show one part only ("show my career story"), follow [Showing the user their record](../../../AGENTS.md#showing-the-user-their-record) instead.
