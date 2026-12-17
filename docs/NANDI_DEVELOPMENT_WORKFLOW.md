# Nandi development workflow

17 December 2026 • Local pilot • Use D:\Nandi directly

## Before and after a change

1. Run the following in PowerShell. Verify the actual checkout, branch and uncommitted changes before editing. Stop on unexpected divergence. Review affected files and preserve local edits. Do not reset, switch branches, push or copy another checkout over this one.

```powershell
Set-Location D:\Nandi
git rev-parse --show-toplevel
git branch --show-current
git rev-parse HEAD
git status --short
git diff --stat
.venv\Scripts\python.exe tools\refresh_nandi_map.py
```

2. Read data/dev-tools/revision.json separately from data/dev-tools/nandi-graph.json. Compare branch, commit, dirty paths and per-file hashes with the current source. Refresh after edits and branch changes. For newly untracked code review the explicit allowlist first. The scanner includes Git-tracked Python, Java and CJS plus named untracked source. Keep private inputs, vendors, recordings, configuration secrets, backups, databases and generated files out of scope. Review QML, embedded HTML, manifest, scripts and dynamic bindings manually.
3. Trace callers, affected features and tests. Prefer existing helpers, preserve contracts, add a small regression case, compare the actual diff and test both the owner module and connected paths. Update the [master checklist](NANDI_MASTER_TIMELINE.md) with evidence. Validate artifacts in the canonical folder before handing them off.

```powershell
.venv\Scripts\python.exe -m unittest tests.test_recordings tests.test_mobile_link
node mobile/test.cjs
.venv\Scripts\python.exe -m unittest discover -s tests
git diff --check
git status --short
```

Use temporary fixtures and mocks. The audit-specific check.py stores test IDs in data/dev-tools. Use a fresh run label and preserve baseline.txt and merged.txt. It is a Python-level guard, not process isolation. Never perform customer, campaign, Git remote or trading actions in tests. Keep the current signing identity and public desktop pin. The standard mobile/build.ps1 writes unversioned outputs. Preserve previous builds before running it and verify new filenames, signatures, embedded versions, endpoint and HTML separately.

## Actual tool use and evidence

**Graphify.** [Graphify Labs source](https://github.com/Graphify-Labs/graphify) matched the graphifyy package metadata. Binary packages were staged only under data/dev-tools/lib. Version 0.9.130 ran local extract and build_from_json. 214 sources were extracted, none marked failed or skipped. Two yielded no symbols, ollama_train/scripts/generate_conversations.py and tor_browser/__main__.py. Raw JSON contains 3,271 nodes and 9,087 edges, including 8,284 extracted and 803 inferred. The directed build returned 3,443 nodes and 8,296 edges. These are different representations. No semantic model call or uploaded repository was used.

| Map evidence | What needs a regression check |
|---|---|
| memory/mobile_link.py imports memory/recordings.py at line 19 and calls import_recording at line 83 in this snapshot | Authentication and limits before decode, duplicates, transcript review, legacy pairing and phone interface |
| 90 raw links from sqlite_store to schema, 55 from repository to schema and 24 from memory_service to schema | Migrations, restore, search, existing sessions and events before changing shared memory records |
| 32 links from gui/main_window to transcript_panel and 25 to prompt_library_service | Tk panels and external prompt dependency alongside Qt |
| 24 links from Atlas campaign_control to campaign_actions | Keep reports read-only, test approvals using mocked actions |
| 22 links from development/coordinator to development/store | Verify history, checkpoints, resumability and status |
| app.py ties provider, development, audio, memory and service constructors together | Startup wiring needs cross-module checks even after a small service change |

Counts describe static edge records. Inspect inferred links in source. They do not measure actual runtime traffic. To list inbound dependencies for another module, change the target in this read-only example.

```powershell
@'
import json
g = json.load(open("data/dev-tools/nandi-graph.json", encoding="utf-8"))
target = "memory/recordings.py"
ids = {n["id"] for n in g["nodes"] if n["source_file"] == target}
for e in g["edges"]:
    if e["target"] in ids and e.get("source_file") != target:
        print(e.get("source_file"), e.get("source_location"), e["relation"], e["confidence"])
'@ | .venv\Scripts\python.exe -
```

**Ponytail.** [Pinned skill](https://github.com/DietrichGebert/ponytail/blob/c01848810e995f356b91dfcf5d1d24fa8c5dda67/skills/ponytail/SKILL.md) is under data/dev-tools/ponytail/skills/ponytail. Applied its scope and minimal-change review to the merge. Kept the existing pairing transport, preserved the desktop certificate and settings, omitted redundant ignore rules and avoided a router rewrite. Read the local text during review. It is not globally active.

**Agency Skills.** [Pinned collection](https://github.com/bestagentkits/agency-skills/tree/a837f9f81a4dc42b58a9ba87ab65e5110112a9c8/skills) has three selected role guides under data/dev-tools/agency-skills/skills. The following is a manual exercise on a fictional enquiry. No agent service was connected.

- Engineering senior developer review — on a small screen the review region and soft keyboard compete with chat controls. Check font scaling, cancellation, orientation and visible status before release.
- Support responder — if a caller requested a callback but the number is uncertain, hold the draft. Verify identity and permission against the recording. A possible Bengali opener after confirmation is “আসসালামু আলাইকুম। আপনি তথ্য জানতে চেয়েছিলেন। এখন কি দুই মিনিট কথা বলা সুবিধাজনক হবে?” No message was sent.
- Marketing content creator — for an opted-in customer asking about a service, use one short choice instead of a sales pitch. “আপনি আগে কোন তথ্যটি জানতে চান, দাম নাকি কাজ শেষ করার সময়?” Avoid unverified claims. Keep names and numbers out of shared drafts.

**OmniRoute.** The former repository redirected to [cheaper-inference/OmniRoute](https://github.com/cheaper-inference/OmniRoute/tree/1280f7fbd92e526f945da4008301104e45f5efd6/open-sse/services/accountFallback). Four pinned credit-classifier TypeScript files and the license are under data/dev-tools/omni-*. The local TypeScript compiler was installed with scripts disabled. Rerun the offline exercise from the project root.

```powershell
Push-Location data/dev-tools
node check-credit.cjs
Pop-Location
```

All four assertions passed. HTTP 429 with insufficient_quota and 402 with out of credits classified as exhausted. A plain 429 rate limit and a 400 quoting an invalid parameter did not. Proposed behavior is to stop chargeable retries on exhaustion, offer an available local model or defer, and record the decision. This test ran the upstream classifier only. No gateway, provider accounts, automatic routing, cost enforcement or model switching was installed in Nandi.

## Maintenance limits

These tools are local to this PC and ignored by Git. A fresh clone needs a reviewed environment and the public pinned components before these commands will work. Keep development dependencies separate from application packages. Review data backup coverage before retaining large model or tooling directories. Keep verification logs local. No global skill registration, background service, API credential or paid request was needed.


## Automatic Graphify lookup · 17 December 2026

After restarting Nandi, Development chat, inspections and code-change prompts for this Nandi checkout automatically consult development/graph_context.py. This includes recognized self-change requests from regular chat that reach the evolution engine. Other project roots receive no Nandi map. Regular conversational answers do not automatically run Graphify.

The lookup checks the active Git branch and commit, recorded source file hashes, and the map digest against data/dev-tools/revision.json. It reads data/dev-tools/nandi-graph.json locally and supplies up to four filename matches and five connected paths as context. This is a partial filename-based hint. It cannot detect new unlisted files or cover QML and embedded HTML. A missing or stale snapshot adds a warning to the model context. It does not block a task or silently rebuild. After changes, run .venv\Scripts\python.exe tools/refresh_nandi_map.py from the project root. Include new untracked sources in its manifest.

The lookup grants no permissions. A recognized self-edit can invoke Codex CLI without separate approval per edit. Check Development access before asking for changes. With no saved setting, Full access defaults to enabled. Read-only limits the runner. Review changes and tests before relying on them and restart the desktop for source updates.
