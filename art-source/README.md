# Native Starship Catch artwork

Run `python3 tools/build_art.py` from the project root. The generator requires
only Python's standard library. `native_base.py` preserves the existing v2 source
drawing data; the two original source packs remain unchanged.

The generated PNGs use the conventional manual GB Studio source shades. Sprite
PNGs use opaque `#65ff00` as their transparent marker; alpha source siblings are
retained here. Native RGB555 resource colors, frame sizes, anchors, and tile
counts are in `manifest.json`. `tools/color_config.py` supplies the ordered
background/sprite palette slots and complete tile attributes to the assembler.
Color previews in `previews/` apply those exact tile attributes and the native
sprite color remapping; they remain source-art mockups, not emulator captures.
`before-gray-art-board.png` preserves the original gray preview for comparison.

The color revision separates blue sky, deeper blue ocean, green marsh, bright
silver steel, lavender/orange exhaust, and yellow bananas. In baked ship/plume
tiles, only sky pixels outside exact opaque object masks are reindexed from
source shade `#86c06c` to `#306850`. This allows blue sky and silver midtones to
coexist in one hardware palette without gray tile boxes. No silhouette, anchor,
arm travel, exhaust length, or collision geometry changes. The generator asserts
that these are the only changed background source pixels.

Palette arrays use native resource order. GB Studio emits sprite colors as
`[p0,p0,p1,p3]`, so the visible middle shade occupies resource slot 1. Every
configured color is an exact expanded RGB555 value. Physical/emulator display
correction can differ from these direct source-color previews.

The flight background is 160x384; its final 160x144 section retains the original
coast and tower. Catch height remains ship source origin y272, arms
origin `(43,272)`, source catch lugs `(3,13)` and `(12,13)`. All five ship poses
retain the 16x48 frame and 8,24 pivot.
The usable receiving span is ship origin x52..72 with capture tolerance and
tower clearance. The secured ship keeps its actual catch x.

`ship.png` now contains 25 frames in five groups of five tilt poses: base 0..4,
emit-left-long/push-right 5..9, emit-right-long/push-left 10..14,
emit-left-short/push-right 15..19, and emit-right-short/push-left 20..24.
The cold-gas burst is four pixels long or two pixels short, uses the existing
white/pale-blue steel palette, and stays inside the middle 8x16 object pair.
All 25 frames still use exactly six sparse hardware objects. The silhouette and
anchors are preserved; inset port shading is visible even while coasting. These
fore/aft ports are a game-scale Starship interpretation, not verified engineering
coordinates for a specific vehicle block. The manifest retains reference links.
Inspect
`previews/ship-rcs-contact-native.png` or its 3x sibling for emission directions.

Foreground arms have four 48x24 stages. **Build sparse 8x16 objects with source
Y=8**, covering rows 8..23. This uses 4/4/5/6 objects; a grid starting at Y=0
unnecessarily doubles them. In the final pose, up to six arm objects overlap two
ship objects on a scanline. `flight.png` bakes only the common rear arm beam
and diagonal brace. Its moving tip is supplied as `rear_tip.png`, four 16x16
poses, at world `(75,272)`. Change front-arm and rear-tip frames together; this
uses at most ten objects on the catch scanline including the ship.
The foreground tip moves13px from open to closed; rear tips converge from the
opposite side. The native HUD names OPEN, CLOSING, CLOSED and OPENING states.
`arms_rear_patches.png` provides four opaque 56x24 patch stages at world origin
`(40,272)`, tile `(5,34)`. Update rear and foreground stage together.
The same atlas is also supplied under `assets/tilesets/`. That folder additionally
contains `secured_patch.png`, a56x64 opaque background-only patch with the
closed rear structure. `assets/backgrounds/secured.png` supplies the full160x384
version. Both leave the ship and foreground arm dynamic, preserving the actual
catch position. Celebration particles share the hardware scanline budget with
these actors; native admission keeps the total at or below ten objects.

The banana sheet contains four exact 8x8 quarter-turn poses. If the engine uses
8x16 objects, pad the unused lower tile transparently rather than duplicating
the banana. Its own palette is dark brown, yellow, and pale yellow.

Opening ship shot: the baked ship is drawn at 2x source scale with origin
`(64,16)`. An optional normal-size exhaust overlay belongs at `(72,108)`.
Opening tower shot includes both open arms. Native animation/playback checks
and actual compiler sprite allocation remain integration responsibilities.
