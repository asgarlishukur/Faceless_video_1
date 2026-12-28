# render3d: 3D puppet style (sample v3)

A style sample, not part of the pipeline yet. Draws the "Edison joke" part of the Tesla episode in 3D with three.js, reusing the
episode's own paid voice-over (`samples/clip.m4a` + `samples/clip.json`, made by the free `shorts-list` workflow with `audio_source`).
No AI video model, no paid API. All models are built from code.

- `kit.js` helpers, limbs, machines; `people.js` puppets (head shapes, hair, faces, scarf, hats, walk)
- `sets.js` places and lights; `look.js` the cast; `film.js` the shots, timed to the words
- `render.js` renders: `npm i three@0.180` somewhere, then

```
THREE_DIR=<dir>/node_modules/three node render3d/render.js stills /tmp/out 0.8,5.7 0.5
THREE_DIR=<dir>/node_modules/three node render3d/render.js film /tmp/film.mp4 30 4
```

About 6 frames per second at 1920x1080 on 4 CPU cores, no GPU.

Our look, chosen by the owner step by step: bright full-frame sets (v1) with accents from our palette (petrol green, brass, copper, plum),
tall puppets with a head shape per person and black bead eyes, the hero always in the channel's yellow scarf, brass plates for titles,
typed paper slips for other people's lines, word-by-word slab captions, camera arcs. The dark museum-miniature sets of v2 are in git (57549cd).
