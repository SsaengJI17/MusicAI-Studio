---
name: MusicAI Studio — Listening Room
analyzedBy: getdesign.md (reference analysis); MusicAI Studio (adaptation)
source: https://github.com/VoltAgent/awesome-design-md/blob/main/design-md/suno/DESIGN.md
license: getdesign.md License — https://getdesign.md/license (reference); original project code remains under its own terms
reference_blob: a1907ea8da8641a9e6da5d0ec968c69b8add36ff
---

# MusicAI Studio design system

Independent adaptation of the Suno design analysis from awesome-design-md, not an official Suno design or affiliation. Do not copy logos, commercial fonts, cover art, marketing content or third-party assets.

## Visual language
A restrained listening-room workspace: near-black canvas, warm ivory ink, charcoal controls, rounded actions, minimal decoration. The music and waveform have priority over chrome.

## Tokens
- Canvas #101012; outer frame #000000; panels #19191b; raised controls #252529; hairline #303032.
- Main text and primary actions #f7f4ef; dark action text #101012; muted #a3a3a3.
- Accent pink #fd429c; green status #02d95c. Accent customization applies to selection/feedback, not every primary button.
- Generation action alone uses a darkened pink-orange gradient (#b92e57 to #a94415) to preserve readability.
- Light mode uses warm paper, dark ink, quiet gray controls; system mode follows browser preference.
- Spacing: 4, 8, 12, 16, 20, 24, 32px. Panels 20px radius, fields 12px, buttons full radius.
- Functional typography: Inter/system sans (no remote font dependency); expressive headlines and metrics use Georgia/system serif, adapted to compact studio proportions.

## Layout and interactions
- Compact header with model state, refresh, fullscreen and theme controls; sidebar 208px, collapses to icons at 820px and horizontal nav at 530px.
- Use a viewport-bounded grid with header, status, progress, minmax(0,1fr) workspace and player. Only central content and sidebar scroll. No fixed minimum height in the workspace. Keep footer in its own row, not behind scroll content.
- Native fullscreen on studio root when supported; maintain usable normal layout when host disallows it. Keyboard focus, clear labels, reduced-motion support. Test small landscape and portrait sizes.
- Generation is composer-first, with 70:30 settings; existing edit, library and history operations preserved. Track tiles use local abstract color surfaces, not invented artwork.
- Keep MusicAI identity, Korean UI, existing backend validation and data preservation. No extra GPU downloads or engine changes for UI releases.
- Existing native UI remains opt-out fallback. No CDN or additional web server.
