# MusicAI Roadmap

| Version | Goal | Status |
|---|---|---|
| v1.5 | GitHub migration, AI music editing and integration tests | Mirror and generation confirmed; editing integration testing pending |
| v1.6 | Cover/remix, advanced CPU audio processing and full UI redesign | Planned; some features already in v1.5 |
| v1.7 | Sound effects and additional audio models | Candidates to verify |
| v1.8 | Audio library, tags, search, favorites and saved presets | Planned |
| v1.9 | Additional music and editing models | Candidates to verify |
| v2.0 | Integrated music production studio | Planned |

## Development principles
- Keep GitHub as the source of truth for code; retain Drive audio and logs.
- One loaded music model per session; no model weights in Git.
- Preserve originals and prior working versions.
- Group related changes and test before release.
- Initially keep a single notebook until multi-file synchronization has been verified.
- Infinite music is not in the active roadmap.

## Next steps
- v1.5 Beta.2: validate and repair existing AI/CPU editing in actual molab; see TESTS.md.
- v1.6: custom, compact music studio UI with sidebar, waveform editor and shared player; verify molab compatibility before replacing working controls. Preserve the 70:30 prompt/settings layout, tab and previous/next navigation, input state, and tooltips.
- See HANDOVER.md and KNOWN_ISSUES.md for current baseline and outstanding work. Additional model names are candidates, not confirmed integrations.

## 2026-12-09 update
- User-directed priority: proceed directly to v1.6 UI redesign after user-reported prior editing tests; batch changes and fix issues after deployment.
- v1.6 Alpha.1: responsive workspace, navigation, generation/editor styling, surface theme, basic Drive library. Implementation in notebook.py; real molab validation pending.
- Next: fix UI integration issues, interactive waveform, persistent playback, richer editing controls. v1.8 advanced library metadata/tags/presets remains planned.
