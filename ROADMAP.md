# MusicAI Roadmap

| Version | Goal | Status |
|---|---|---|
| v1.5 | GitHub migration, AI music editing and integration tests | Migration implemented; molab testing pending |
| v1.6 | Cover/remix and advanced CPU audio processing | Planned; some features already in v1.5 |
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
