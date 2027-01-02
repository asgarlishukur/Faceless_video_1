# render3d: the 3D puppet style

The channel's look since 2026-12-28 (approved by the owner). Everything is built from code with three.js: no AI video model, no paid API.
`studio/render/three_d.py` calls it once per scene, so voice, sound, captions timing, QA, Shorts and resuming work as before.

## How an episode picks it

`"style": "3d"` at the top level of `scenes.json`; `"2d"` is the old flat renderer. `tools/chat_check.py` refuses a new episode
without the field. Scenes, elements, actions, word anchors and `cast` looks have the same format in both styles.
Differences in 3D:

- Allowed names are in `catalog.json` (places, props, poses, expressions, text styles, looks). Validation rejects any other name.
- Backgrounds are real settings. Most take `"params": {"time": "day|morning|evening|night|storm|snow"}`; `places` in the catalog lists the other options.
- Camera shots, gestures, lip-sync and the hero's yellow scarf are automatic (the hero is whoever has `"speaker": true`).
- `set_state` exists only in 2D.

Character `params`: `hold` (a prop in the hand) with `hold_scale` (its size in metres), `ride` (a mount), `tag` (a name plate).
Any element: `z` (metres towards the camera). Props with writing on them (`prop_text`) take `"text"`.
Text style `quote` is the paper slip for another person's words. The rest is in `prop_params`.

Worked example: `episodes/style-3d-sample/scenes.json`.

## Free checks

```
cd render3d && npm ci && npx playwright install --with-deps chromium && cd ..   # optional, 2-3 times faster frames: apt-get install mesa-vulkan-drivers
python tools/chat_check.py episodes/<dir> --sheet cast.jpg               # everyone's looks
python tools/chat_check.py episodes/<dir> --stills scenes.jpg [ids...]   # two frames of every scene (or of the named ones)
```

A render needs no GPU; `tests/test_3d.py` renders one small scene.

## Files

- `play.js` plays any scene (director, actors, overlays); `render_scene.js` runs it in headless Chromium and pipes frames to ffmpeg
- `people.js` puppets, `wardrobe.js` clothes, hats, beards; `acting.js` poses and faces
- `places.js` settings, `sets.js` lights and street pieces, `props.js` props, `kit.js` helpers, `overlay.js` plates, slips and captions
- `egypt.js` everything for ancient Egypt: temples, Abu Simbel, Kadesh, tomb hall, statues, cartouche, chariot (`ride: "chariot"`), mummies
- `tesla.js` Colorado, Wardenclyffe, hotel lobby; `zadeh.js` Baku, Berkeley, New York flat, Sendai subway, appliance shop, washer, fuzzy scale
- `mata.js` Paris, Guimet museum, Java, circus, court; goat carriage, fur trunk, empty glass dome, Shiva, Eiffel Tower
- `greek.js` Alexander's world: Greek city and hall, Tyre with its causeway, Persepolis (also burning), Babylon, battle plain, Sogdian Rock; Gordian knot, jar of Diogenes, siege tower, fire ship, phalanx, funeral cart, honey jar, glass coffin, gold mule
- `napoleon.js` Napoleon's world: harbour with a flag, old Paris with flags, burning Moscow, battlefield (`foe`, `mud`), Longwood on Saint Helena, the Invalides tomb; rabbits, pug, snow fort, Rosetta Stone, painting (`kind` alps/boney), grenadiers, food jars, submarine, rats
- `ali.js` Muhammad Ali's world: boxing gym, pool under water, airliner cabin, bright arena (`banner`), Kinshasa ring, Rome 1960, Atlanta 1996 (`lit`); child's bike, big bus, flying rocks, parachute, heavy bag, microphones, four singers, mainframe, title belt, bee, comic, wall star, torch, tooth; accessories `gold_medal`, `parachute`; pose `floor_kick`
- `space.js` Neil Armstrong's world: the Moon, spacecraft cabin (`kind`, `view`, `spin`, `alarm`), launch pad, mission control, aircraft carrier, desert air base, bakery, quarantine, barber shop; Saturn V, Eagle, X-15, Gemini, jets, jeep, flying bed, 1202 alarm, fuel gauge, capsule, moon rocks, mice; outfit `spacesuit`, hats `space_helmet` `comm_cap` `flight_helmet`, accessory `backpack`
- `hun.js` Attila's world: wooden palace and banquet hall, Constantinople's walls (`broken`, `build`), Aquileia (`breach`), Catalaunian plain (`quiet`), Milan hall (`flip`), silk funeral tent; wooden cup and plate, sword of the war god (`grass`), saddle pyre, stork nest, gold purse, three coffins, Hun bow (`broken`), ram, bath house, riders; hats `hun_cap` `hun_crown` `roman_helmet` `mitre`, accessory `fur_collar` (with a colour), build `broad`
- `dali.js` Salvador Dali's world: dream plain, Port Lligat (`eggs`), studio, lecture hall (`title`), Fifth Avenue shop window (`changed`, `broken`), TV quiz, restaurant, Theatre-Museum, crypt (`open`); melting watch, camembert, key and plate, diving helmet, wolfhounds, 2.5 m loaf (`broken`), lobster phone, fur bath, flying cats, cauliflower car, ocelot, swan ashtray (`flip`), baby elephant; hats `barretina` `diving_helmet` `velvet_bow`, moustache `dali`
- `chanel.js` Coco Chanel's world: Aubazine orphanage, La Rotonde cabaret, Royallieu chateau, hat shop, Deauville, perfume lab, rue Cambon (`shut`, `flags`, text), mirrored stairs (`crowd`, `cold`), atelier, yacht, Highlands, white train, Hollywood, Ritz (`grey`), Lake Geneva (`grave`); perfume bottle, test vials, atomizer, mannequin (`kind`), corset, sewing machine, scissors, quilted bag (`open`), cut sweater, necklace over the rail, salmon, gas heater, GI queue, lion gravestone, camellias, Cadillac; outfit `tweed`, hats `boater` (plume = ribbon) `bird_hat` `nun_veil`, accessories `pearl_rope` `scissors` `two_tone`
- `frida.js`: Frida Kahlo's world (Blue House, her room, mural hall, gallery, twin houses, ofrenda; her pictures, four-poster bed, corset, red boot...). A character in the `lie` pose with `params.bed: "four_poster"` lies in the bed with the mirror.
- To add a prop, place or pose: write it in its file **and** list it in `catalog.json` (a test compares the two)
- `film.js`, `look.js`, `render.js`, `index.html`: the hand-made sample the owner approved (v3), kept as the reference.
  `THREE_DIR=render3d/node_modules/three node render3d/render.js stills /tmp/out 0.8,5.7 0.5`

The look: bright full-frame sets with petrol green, brass, copper and plum accents; tall puppets with a head shape per person and black
bead eyes; brass plates for titles; typed paper slips for quotes; word-by-word slab captions. The owner rejected round heads with big
white eyes and pill captions (too close to the reference video) and dark miniature sets (the background disappears).
