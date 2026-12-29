# faceless-studio

Automated pipeline for a faceless YouTube channel: every week it picks true stories about famous people,
researches them, writes a first-person script with Claude, plans word-synced 2D animation scenes, voices them,
renders 1080p video with code-drawn characters, checks the result (technical + AI video review), fixes failing
scenes, and schedules the episodes on YouTube. It runs on GitHub Actions; no computer needs to stay on.

```
topics ─► research ─► script (Claude) ─► scenes.json ─► voice (Azure) ─► render (Pillow+FFmpeg) ─► QA (tech + Gemini) ─► fix ─► YouTube (scheduled)
   ▲                                                                                                                           │
   └──────────────────────────────── analytics (views, watch time, subs, revenue, cost per episode) ◄───────────────────────────┘
```

## Quick start

```bash
sudo apt-get install -y ffmpeg espeak-ng      # espeak-ng = offline test voice
pip install -r requirements.txt

python -m studio pilot                         # 44 s Pelé pilot -> episodes/pele-pilot/pele-pilot.mp4
python -m studio render episodes/pele-full/scenes.json   # full 5:53 episode with the same renderer
python -m pytest -q tests
python -m studio estimate                      # cost per episode / per month
```

Without API keys everything except Claude, Gemini, Azure and YouTube runs locally: the offline voice
(libespeak-ng, with real word timings) replaces Azure, and publishing becomes a dry run.

## Commands

| Command | What it does |
|---|---|
| `python -m studio pilot [--preview] [--copy-to DIR]` | Acceptance test: renders the Pelé pilot (2+ characters, map, word-synced actions, Azerbaijani voice, MP4). |
| `python -m studio render SCENES.json [--scene ID] [--revoice ID]` | Render any episode. Only changed scenes are re-rendered; `--revoice` re-synthesises the voice of one scene (e.g. after fixing a name in `config/lexicon.az.yaml`). |
| `python -m studio validate SCENES.json` | Schema + renderer-capability + anchor + claims validation. |
| `python -m studio weekly [--week YYYY-MM-DD]` | Plan the week (3 main + 2 backup stories) and produce/QA/schedule them. |
| `python -m studio daily` | Resume unfinished work, mark published videos, refresh analytics. |
| `python -m studio episode "Person" --angle "..." [--scenes file]` | Produce one episode now. |
| `python -m studio status` / `report` / `estimate` | State of all episodes / weekly report / cost estimate. |
| `python -m studio youtube-auth client_secret.json` | One-time, on your own computer: create the YouTube refresh token. |
| `python -m studio schema` | Export `schemas/scenes.schema.json` and `schemas/renderer_catalog.json`. |

## scenes.json

The contract between the writer (Claude) and the renderer. Each scene has narration text, background, elements
(characters, props, labels, scoreboard, map, timeline) and actions anchored to words:

```json
{"do": "enter", "target": "father", "at": {"word": "atam"}, "params": {"from": "right"}}
{"do": "set_state", "target": "case", "at": {"word": "köçdük"}, "params": {"state": "closed"}}
{"do": "map_route", "target": "map", "at": {"word": "köçdük", "offset": 0.25}, "params": {"from": "tc", "to": "bauru"}}
{"do": "score_set", "target": "board", "at": {"phrase": "iki qol"}, "params": {"score": [5, 2]}}
```

* `studio/render/catalog.py` is the single list of what the renderer can do. Claude receives it in the prompt and
  `studio/schema.py` rejects anything else (unknown action, prop, param, missing anchor word, unknown cast id...).
  Invalid output goes back to Claude with the error list (max `llm.max_repair_rounds`).
* Anchors resolve to real word timings from the TTS engine (Azure word boundaries / espeak word events), so motion
  lands on the spoken word.
* `claims[]` link each factual claim to `sources[]` and to the scenes where it is used; the build writes
  `claims.md` with timecodes.

## Visual style

Flat vector poster look: bold ink outlines, limited warm palette, two-tone cel shading, giant background numerals,
tilted sticker tags. Colours live in `config/style.yaml`; an episode can override them with `palette` in scenes.json.
Characters are code-drawn "rigs" (look parameters fixed per episode cast -> identical in every frame), with poses,
expressions, blinking and lip-flap while the narrator speaks.

## Persistence and resume

GitHub runners are ephemeral. `data/` (channel state, episodes, voice files, costs, YouTube ids, analytics) is mirrored
to an S3-compatible bucket (Cloudflare R2 recommended) when `S3_BUCKET` is set. Every stage is idempotent and saved
before the next starts, so a crashed run continues from the last finished stage. 2D render segments are not stored
(they are re-created from scenes.json + voice). The scenes of a 3D episode are shared by all machines of a run through the bucket
(`farm/<episode>/`, kept 3 days, `studio/farm.py`), so a dead or slow machine never holds up a video and a new try reuses them.

Double-upload protection: video id in state -> never upload again; an upload token is saved before uploading; if a
run died mid-upload, the channel's recent uploads are searched for the `ep-<id>` tag and the existing video is adopted.
`chat-episode` has its own concurrency group; `tools/turn.py` stops `daily-maintenance` and waits for any other production run before it starts.

## Budget

`config/channel.yaml -> budget` sets per-episode and per-month limits; `config/pricing.yaml` holds unit prices and
assumptions. Every paid call is checked before it runs and recorded (estimated, and actual token usage where the API
returns it) in `costs.json`. When a limit would be crossed the episode stops and a backup takes its slot.

## Modes

`mode: test` (default): nothing is published publicly. Uploads happen only if `youtube.upload_in_test_mode: true`,
and then stay private. `mode: production` (set the repository variable `STUDIO_MODE=production` once): episodes are
uploaded as private with `publishAt`, and YouTube publishes them by itself at the slot time (Asia/Baku).

## Layout

```
config/        channel.yaml, style.yaml, pricing.yaml, lexicon.az.yaml, topics.yaml
prompts/       Claude system prompts (script, scenes)
studio/        render/ (engine, characters, props, backgrounds, map, widgets), tts/, qa/, publish/,
               build.py, writer.py, research.py, topics.py, pipeline.py, analytics.py, costs.py, state.py, storage.py
episodes/      pele-pilot/, pele-full/ (test material in the same format Claude produces)
assets/        fonts (OFL), Natural Earth countries (public domain)
.github/workflows/  weekly.yml, daily.yml, ci.yml
```

## Chat-written episodes (owner 2026-12-19, current way of working)
No Claude API cost: the owner names a person in the claude.ai project chat; Claude researches, writes the script,
shows a costume sheet, writes `scenes.json` and commits `episodes/<dir>/{episode.json, script.json, scenes.json}`.
Then the **chat-episode** workflow (input `dir`) does voice, render, QA, private upload and Shorts.
`config/channel.yaml` `llm.provider: none` blocks every Claude API call; there is no schedule (weekly cron removed).
Free local check before dispatch: `python tools/chat_check.py episodes/<dir> --sheet sheet.jpg --stills stills.jpg`.
**Look:** new episodes are 3D puppets (owner approved 2026-12-28): put `"style": "3d"` at the top of `scenes.json`. `"style": "2d"`
selects the old flat renderer; older episodes without the field stay 2D. Names, options and a worked example: [render3d/README.md](render3d/README.md).
`episode.json`: `{"person": "...", "angle": "...", "question": "...", "category": "...", "id": "chat-<dir>"}`.
