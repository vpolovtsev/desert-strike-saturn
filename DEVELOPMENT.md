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

## Small task contracts

Give each worker goal, exact owned files, non-goals, invariant/format constraints and observable acceptance. Pass paths and the minimum relevant excerpt, not the supervisor's history. Use multiple agents only for genuinely independent files. Keep small edits inline when delegation overhead would dominate.

Workers edit; one integration owner verifies. A failed test is useful evidence, not a reason to re-run it unchanged or ask another model to inspect the entire project. Supervisor either clarifies the contract, fixes the defect or explicitly promotes that slice. Read only a failing log tail. Send the final patch and proof to `saturn-reviewer` for nontrivial changes; no repeating the whole implementation conversation.

Local calibration matters: an autonomous Qwen tool-agent trial looped on completion/wait without producing a usable harness and was cancelled. A small, tool-free camera-scenario proposal took 3.51 seconds (477 prompt / 760 output tokens), but incorrectly removed the existing combat-start step. Supervisor preserved that step before applying the two additions. Therefore local autonomy is **not** the default. Use one-shot proposals only where reviewing/correcting a small patch is cheaper than implementing it directly:

```bat
python tools/local_patch.py --file tools/scenarios/smoke.json --task "Describe one small, precisely bounded change"
```

The packet is limited to 32 KiB, output to 2,048 tokens, and the HTTP request has a configurable timeout (90 seconds by default). A failed/over-limit proposal exits nonzero, with no retry or cloud fallback. Output stays under `build/candidates`, with original source hashes and exact before/after text; it never applies itself. Check intent as well as syntax/hash matching. A larger accounting-change proposal exceeded the output cap and was rejected rather than silently accepted.


## Build and simulation gates

```bat
dev.cmd doctor
dev.cmd test
dev.cmd build
dev.cmd check
python -m unittest discover -s tests -p test_tooling.py -v
```

`tools/dev.py` is the manifest-driven runner; `saturn-dev.json` is the game adapter. It discovers MSVC without requiring a Developer Command Prompt, invokes the existing SH-COFF build and keeps verbose output under `build/qa`. Its summaries/reports are the model's default input. The native suite is still the maintained `tests/match.c`, not the older experiments under `build/`.

A native pass covers simulation/economy and deterministic continuation, not rendering, save BIOS behavior or actual Saturn frame pacing. Build/disc checks also enforce the real linked program end against SGL work RAM, declared VDP1 texture allocations, packed byte sizes and mixed-mode disc dependencies. Updating a texture layout requires updating the adapter and the actual renderer together; a manifest does not discover arbitrary C layout changes automatically.

## Emulator evidence

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/emulator.ps1
```

The Windows harness boots `build/game.cue` and captures a Union campaign launch, flight, field manual, locked kit, both checkpoint generations, combat, first victory and chart return. Each run has isolated configuration, backup RAM, screenshots and recordings under `build/qa/emulator`; the player's data is not touched. It uses the already-installed Saturn BIOS; it does not download firmware.

The harness targets key messages to its own SDL window rather than injecting global keyboard state, and briefly requests focus when launching. New scripts for other games can supply `-Project`, `-Emulator`, `-Cue` and `-Scenario`. Scenario JSON contains `wait_ms`, named `key`, optional `hold_ms`, and `capture` labels. Capture success is not semantic scene acceptance: inspect the images and relevant audio. The report deliberately leaves visual acceptance pending and hardware verification false.

For a complete campaign controller tape, compile `battle.c campaign.c tools/qa_route.c` together in an MSVC developer prompt. Run the resulting executable with `0`, `1` or `2` and redirect stdout to scenario JSON; pass that file to `-Scenario`. The generator plays a legal buying policy in the native sim and emits controller input for all five stops, starting from empty backup RAM. The simulator's expectations are not a substitute for inspecting the final chart and guidance status.

To stress the renderer, run `python tools/qa_crowd.py <stopped-smoke-run>/sav build/qa/crowd-seed` and launch `tools/scenarios/crowd.json` with `-SeedSave build/qa/crowd-seed -VideoCapture`. This fixture has 40 living broods per side and is **not** evidence of earned campaign progress. `tools/qa_backup.py prepare <stopped-smoke-run>/sav <new-seed-dir> --journal match` damages the newer record on a copy for cold-start fallback QA; repeat with `--journal pilot` for independent progress recovery. Use `tools/scenarios/recovery.json` to inspect the fallback.

Physical Saturn checks remain necessary for controller/display edges, frame pacing, CD transitions/loops and backup-RAM power cycles. Save-format changes require an explicit version/migration decision; equal structure size is not compatibility.

## Candidate media, never automatic replacement

```bat
python tools/media.py audit
python tools/media.py preview assets/title.pic assets/union.spr assets/buildings.spr assets/ground.spr
python tools/media.py audio --track 06-standard-raised
python tools/media.py background build/candidates/image.png
python tools/media.py preview build/candidates/background.pic -o build/candidates/background-preview.png
```

Preview decodes the actual packed Saturn formats. The audio renderer reuses the authored score and local FluidSynth/GeneralUser GS stack. The commands create candidates, not a new approved soundtrack. Image packers also support `units <RGBA atlas> <faction 0..2>` (four poses across, three units down) and `bases <RGBA atlas>` (three columns and three faction rows). Generated images do not magically have correct transparency, atlas framing or sprite silhouettes; author/review those before packing. Do not feed an unreviewed concept background directly into the game.

Bootstrap the isolated image environment once:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/media-runtime.ps1
M:\SaturnDev\media-venv\Scripts\python.exe tools\media.py image "Isometric frontier base concept, readable silhouette, isolated subject, flat background" --seed 42 --width 512 --height 512
```

The venv reuses the installed CUDA torch rather than replacing the global interpreter's GPU stack. Pip/Hugging Face caches and image weights live under `M:\SaturnDev\cache`; Ollama weights remain `M:\Ollama\models`. The image model is [Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo), used through its real Diffusers pipeline. First use downloads weights; later use is cached. Add `--cpu-offload` if GPU memory is constrained. Do not use cloud image billing as an invisible fallback.

Outputs default to `build/candidates`. Paths under approved `assets/` are rejected. Generated image, packed asset and audio files have provenance sidecars with source/recipe hashes; images also record the resolved immutable model revision, prompt, seed and settings. Seeds improve reproducibility but do not guarantee bit-identical output across GPU/software versions. Inspect at final Saturn resolution and listen before explicitly promoting candidates in a separate reviewed change. Existing editing sources are absent from Git; keep new authoring inputs when approving assets.

## Measure before claiming savings

```bat
python tools/usage.py "C:\path\to\session.jsonl" --include-workers --output build/qa/usage.json
```

This reports actual recorded requests, uncached input, output, cache reads/writes and recorded model cost, including separately recorded maintenance calls. It ignores non-session change logs and duplicate file arguments. It doesn't expose prompt contents. Recorded cost is not an invoice, especially for subscription/OAuth plans. Local zero provider cost is not zero electricity or elapsed time. Compare equivalent accepted tasks, include supervisor/review overhead and failed attempts, and measure wall time separately; there is no defensible percentage saving from one setup run.

## Reuse for another Saturn game

Copy `tools/dev.py` plus `saturn-dev.json` and adapt the compiler paths, source/test lists, memory allocations, approved asset sizes and disc layout. Copy the short `.omp` team definitions/command and rewrite the context map in `AGENTS.md`; retain the same expensive-planning/cheap-implementation/real-proof policy. Copy the emulator harness with a game-specific input scenario. The generic image/packer/preview code is reusable; faction counts, six-track audit and authored score are this game's adapters and must be adapted, not silently inherited as another game's requirements. Shared SDK, emulator, soundfont and media runtime stay under Homebrew/M:, not duplicated per project.

## Measured calibration from this tooling pass

These are the four implementation/review child sessions only, not the setup/supervisor conversation, model download, or image runtime. Different tasks and contexts: **not a like-for-like savings benchmark**. Costs are recorded catalog estimates, not billed subscription charges.

| Model / role | Recorded requests | Output tokens | Recorded estimate (USD) | Outcome |
| --- | ---: | ---: | ---: | --- |
| Qwen3 Coder autonomous trial | 292 | 95,026 | 0.00000 | Cancelled completion/wait loop; no usable build harness |
| Luna media implementation | 36 | 12,998 | 0.02448 | Useful implementation; supervisor/reviewer fixed output safety and runtime details |
| Sol independent acceptance reviews | 14 | 4,282 | 0.14126 | Found concrete shutdown/input-isolation/audio-destination defects |

The original local camera proposal is retained as `build/candidates/camera-proposal.json`; the supervisor-corrected result is `tools/scenarios/smoke.json` (the proposal itself was not automatically applied). Successful gates: native simulation (1.486 s), Saturn build plus package/memory checks (1.706 s), six tooling safety/accounting regressions, asset/audio audits and four deliberate bad-artifact rejections. The real linker end leaves 47,612 bytes before SGL work RAM.

The inspected emulator acceptance sheet is `build/qa/emulator/20261116-151421-933/acceptance-sheet.png`; `acceptance.json` separates manual visual approval from the generic harness capture report. It shows title/chart/deployment/Base Works/combat, both camera extremes, checkpoint saved and restored. Recorded audio is non-silent stereo PCM at 48 kHz; a capture's actual device/output rate need not equal the 44.1 kHz CD source rate. No physical-hardware or subjective listening approval is implied.

Real seeded local image generation and its packed 320x224 preview were inspected under `build/candidates`; a victory audio candidate was rendered. Neither replaced approved assets. Cold image loading dominated the observed 143-second command; the nine diffusion steps took about five seconds. Do not compare cold-start time with warmed generation or equate a concept image with a production-ready sprite atlas.

