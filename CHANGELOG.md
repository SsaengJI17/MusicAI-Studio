# Changelog

## v1.5 Beta.1 — nav.1
- Allow the generation navigation cell to react to its own page-state updates; ignore unchanged boundary navigation.
- Preserve existing generation and editing engines and all input controls.
- Python compile and mocked navigation callbacks passed; user subsequently reported that the navigation fix works after refresh. Full navigation regression remains pending.
- User confirmed GitHub-mirrored notebook starts and generates music.

## v1.5 Beta.1 — GitHub migration
- Import the existing Google Drive MusicAI v1.5 Beta.1 source into `notebook.py`.
- Replace the injected `fs = None` placeholder with a standalone Google Drive authentication cell.
- Preserve all generation and editing functionality; no new model features in this migration.
- Document molab mirroring and exclude runtime/private artifacts.
- Python syntax and GitHub blob readback verified; user subsequently confirmed molab startup and music generation. AI editing remains unverified.

## Previous milestones
- v1.5 Beta.1: AI and CPU editing, waveform selection, compact result player; actual molab testing pending.
- v1.4 Beta.2: compact tabs and parallel Drive uploads; actual molab testing pending.
- v1.4 Beta.1: lyrics, fixed seeds, automatic BPM, repeated batches; user reported all 27 checks passed.
- v1.3 Alpha.9: model management and advanced controls; user reported all 44 checks passed.

## Development handover (documentation only)
- Added AGENTS.md, HANDOVER.md, ARCHITECTURE.md, TESTS.md and KNOWN_ISSUES.md.
- Recorded user-confirmed GitHub execution and nav.1 update, remaining integration tests and requested UI overhaul.
- No changes to notebook.py or the music engine.
