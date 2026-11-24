# Directing Desert Strike Saturn with omp
## Launch the game director
Open `team.cmd`, or run `omp` in the game repository. Type **`/goal`** and press Enter to open the objective box, or enter **`/goal <your objective>`** directly. This is omp's native persistent goal; no `/work`, `/plan` or roster selection is needed. An omp chat launched in a different workspace does **not** acquire the Saturn team when you paste a path into it. From a shell, `team.cmd --goal "your objective"` starts a fresh interactive goal directly.
The director turns the objective into playable milestones, assigns only the staff needed, inspects the integrated result, and moves on without waiting for a new prompt. If only a real console or a player can supply required evidence, the director pauses with a specific request rather than marking the goal complete. To continue an interrupted session, reopen it with `team.cmd --resume`, supply any missing evidence and use `/goal resume`. Keep omp running for unattended progress; closing it is not a background job.

| Staff | Model or tool | Assignment |
| :--- | :--- | :--- |
| Main session: direction, milestone sequencing, final acceptance | OpenAI GPT-6.2 Astra | Stays in charge. May fix hard frame-budget issues or author key art itself. |
| `saturn-gameplay`, `saturn-platform` | OpenAI GPT-6.1 Terra | Own bounded gameplay/balance or SH-2, rendering, CD and save changes. |
| `saturn-worker`, `saturn-media`, `scout` | OpenAI GPT-6 Luna | Specified implementation and candidate media production; scout is read-only. Use local image/audio tools for the actual pixels and samples. |
| `saturn-reviewer` | OpenAI GPT-6.1 Terra | Independent QA on risky integrations and release candidates; report reproducible issues, not aesthetic vetoes. |
| `saturn-critic` | Anthropic Claude Sonnet 5.5 | One focused independent opinion only when a consequential question remains unresolved. DeepSeek is not an automatic route. |
| Builds, artifact checks, media conversion | Existing scripts and local tools | No model needed to interpret a successful deterministic check. |
## Cost controls

At most three leaf agents run concurrently, with six-minute time limits and per-role request budgets. No nested teams, standing advisor, completion probes, automatic retry-model fallback, or premium service tier for children. A worker that stalls returns evidence instead of consuming a second attempt at the same task. Keep one GPU job at a time; do not run Ollama alongside diffusion.
`Alt+A` shows actual child model IDs and usage. Role budgets are not invoice caps. If you want a session spend guard, launch `team.cmd --warn-cost 5 --max-cost 10` (example USD estimates, including children; in-flight requests can finish above the cap). No dollar limit or provider change is needed to give an ordinary goal. Configuration is project-local.