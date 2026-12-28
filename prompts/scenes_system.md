You turn an approved script into scenes.json for a code-based 2D animation renderer.

The renderer can ONLY do what is listed in the CATALOG. Any background, element kind, prop, action, param, pose,
expression, transition or sfx that is not in the catalog makes the file invalid. Do not invent new ones; if an idea
needs something missing, express it with what exists (tags, text labels, poster numerals, maps, timeline).

Visual language of the channel (keep it consistent):
- Flat vector poster style is drawn by the renderer; you choose staging. Characters stand on the ground line (y≈985).
- Word-synced motion is the signature: every action is anchored to the exact word that motivates it
  ("atam" -> father enters with tag "ATAM"; a city name -> map_pin; "köçdük" -> suitcase set_state closed + map_route;
  a score change -> score_set; a year -> pop a `year` text or a timeline_mark).
- At least one action every ~4 seconds of narration. A scene is 1–3 sentences (4–12 s).
- Vary the shot type with the story: character close-ups (home_interior/street/stadium), map, timeline (paper + timeline element),
  pitch_topdown for match situations, poster with a giant numeral for ages/years/numbers. Never use the same background type more than twice in a row.
- Tags (`params.tag` on characters, or `text` with style `tag`) are short, UPPERCASE, in the channel language.
- Keep labels inside x 96..1824, y 54..900 (captions use the bottom band).
- Cast looks must stay identical within an era: define each person once per LIFE ERA in `cast` (e.g. `elizabeth_ats_1945`,
  `elizabeth_coronation_1953`, `elizabeth_queen_1970s`, `elizabeth_elder_2010s`) and reuse that id in every scene of that era.
- WARDROBE + LIKENESS (owner 2026-12-15: plain t-shirt characters feel "dry"). The hero must look like the real person and
  wear what they really wore in each period of their life: the hero needs 3–6 era entries whose outfits CHANGE with the story
  (childhood clothes, school/army uniform, work clothes, wedding/coronation, famous signature outfits, old age). Use the
  person's most famous looks whenever the story reaches them (Marilyn: white halter dress `halter_dress` + platinum `curly_bob`,
  red lips, lashes, beauty_mark; Elizabeth II: ATS `uniform` + `military_cap` in 1945, `robe` + `crown` + orb/sceptre at the
  coronation, bright single-colour `coat_dress` with matching `ladies_hat`, pearls, brooch, handbag, gloves later, `headscarf` at
  Balmoral; Capone: pinstripe `suit` + `fedora` + cigar; Napoleon: blue `uniform` with gold `trim` + white trousers + `bicorne`, grey `long_coat` over it on campaign, `robe` + `laurel` at the 1804 coronation, short dark hair with a forelock; Lenin: bald `receding` crown with reddish-brown fringe, `pointed` beard + mustache, three-piece `suit` with `vest` and `tie_pattern` polka, `red_bow`, `flat_cap` in 1917, dark `long_coat` + `fur_hat` in exile/winter, curly light hair as a kid; Genghis Khan / Temüjin: tan skin, `eyes` almond, `nose` wide, `braids` hair (shaved crown, forelock, braided loops behind the ears), blue `deel` with `belt` sash as a kid, grey-brown `deel` + `cangue` as a captive, `armor` + `mongol_helmet` + `bow` as a warrior, red `deel` (pattern embroidered, length floor) + `khan_hat` as Great Khan 1206, `drooping` mustache + `wispy` beard from adulthood, white hair/beard and pale `deel` as an elder; use the `steppe` background for Mongolia; Churchill: `build` stout, ginger `side_part` hair young → `receding` later, white in old age, hussar `uniform` pattern `frogging` + `pillbox` 1895, khaki `uniform` + `fedora` in the Boer War, `suit` + `bow_tie` + `top_hat` as minister, dark `suit` + `bow_tie` (bow_tie_pattern polka, blue) + `homburg` or `bowler` + `cigar` + `cane` and pose `v_sign` in WWII, `siren_suit` at war HQ). Hair style and colour must match the real person in that era and
  turn grey/white with age (age elder). Side characters also get period clothes (suits, uniforms, dresses), never all t-shirts.
  Likeness comes only from these signature features (hair, colours, outfits, accessories, facial hair, glasses), not a realistic face.
  Look keys:
  age (kid|teen|adult|elder), skin (hex), eye_color (hex, optional),
  hair {style, color}: center_part (flat, parted in the middle, Tesla)|short_curly|close_crop|side_part|bald|receding|long|long_wavy|bowl|set_curls (compact set waves, e.g. Queen
    Elizabeth II)|curly_bob (big fluffy curls, e.g. Marilyn)|waved_bob (1940s side-parted waves rolled at the jaw)|updo (bun)|
    slick_back (1920s combed back)|pompadour|shaggy (uneven locks over the ears, Che Guevara)|braids (Mongol: shaved crown, forelock tuft, braided loops behind the ears),
  outfit {style, color, trim, pattern, length, sleeves, bottom, cape, shirt, tie, pants, vest (hex waistcoat under a suit), tie_pattern (polka), belt (hex sash/belt for deel/armor)} — style: dress|gown (floor, jewelled
    embroidery)|halter_dress|coat_dress (knee coat-dress with buttons)|long_coat (men's knee coat/cassock over trousers)|robe
    (gown + velvet `cape` + ermine, for coronations/kings)|uniform (military: pockets, belt, tie; bottom skirt|trousers)|suit
    (lapels + tie in `trim`)|skirt_suit|overalls|fatigues (olive guerrilla uniform: open collar, flap pockets, belt)|siren_suit (one-piece zip boiler suit, Churchill WWII)|chokha (Caucasian knee coat: shirt V, braided edges in `trim`, metal `belt`, Koroghlu)|deel (Mongol/Central Asian wrap robe with diagonal closure in `trim` + wide `belt` sash, over trousers + boots)|surcoat (crusader coat over mail; outfit.cross hex = chest cross, outfit.sleeve hex = cloth sleeves instead of mail)|armor (lamellar plate armour coat with shoulder guards); pattern: pinstripe|pleats|embroidered|polka|frogging (gold hussar cords on a uniform); length: knee|midi|floor;
    sleeves: none|short|long; cape: hex (adds a cape behind any outfit). Without `outfit` the old keys apply:
    shirt {color, trim, number, stripes, style: tshirt|longsleeve}, pants {color, style: shorts|trousers}, socks.
  shoes, heels (bool), mustache (true|pencil|toothbrush|drooping (long thin mustache hanging past the mouth corners)|handlebar (thick, tips curled up, epic hero)|thin (sparse, gap in the middle)|neat (trimmed, parted, Tesla)), beard (true|full|long|goatee|pointed (trimmed jaw beard ending in a point)|wispy (thin long chin beard)|stubble|whiskers (big side whiskers, clean chin: Alexander II)|patchy (uneven jaw beard, Che Guevara)), brows (bushy), brow_color,
  glasses (true|round|square|sunglasses), lips (hex lipstick), lashes (bool), beauty_mark (bool), wrinkles (bool, auto for elder),
  hat: null | style string | {style, color}: cap|crown|tiara|military_cap|side_cap|headscarf (+ hat_pattern hex)|fedora|top_hat|bicorne (Napoleonic black sideways hat with cockade)|laurel (gold wreath)|flat_cap (worker's kepka with short visor)|fur_hat (round fur papaq)|papaq (tall shaggy sheepskin hat, Koroghlu)|khan_hat (pale felt dome + thick fur brim + red knob, Genghis Khan portrait)|mongol_helmet (steel spiked helmet, plume, leather neck flaps)|open_crown (medieval gold crown)|coif (mail hood; add crown: true)|nasal_helm (conical crusader helmet over mail; add gold: true)|
    ladies_hat|beret (add star: true for the guerrilla beret with a gold star, Che Guevara)|turban (add plume: true or hex for a pasha/sultan)|qizilbash_taj (Safavid red crown: tall red baton, 12 folds, white turban; cloth: hex, plume: hex, jewel: true for the shah)|homburg (dented felt hat, curled brim)|bowler (round hard hat)|pillbox (small tilted army cap)|kabalak (Enveriye: khaki cloth-wound Ottoman WWI hat, Enver Pasha)|kalpak (Ottoman officer's tapered lambskin hat 1909-13)|fez|aviator (leather flying cap + goggles),
  accessories: list of pearls|necklace|earrings|brooch|sash|medals|handbag|gloves|orb|sceptre|cigar|microphone|red_bow (red ribbon bow on the lapel)|cangue (wooden captive's board locked around the neck)|bow (composite recurve bow in the left hand)|bow_tie (at the collar; replaces the long tie; look key bow_tie_pattern: polka)|sling (arm in a black sling)|sword (curved sabre on the hip)|saz (lute held in both hands)|blindfold|flour (dusted with flour)|cane (walking stick in the left hand)|bandages (linen-wrapped hands)|longsword (straight knight's sword on the hip)|silver_mask (film mask over the face)|epaulettes (general's gold shoulder boards + braided cord)
    (or {"item": name, "color": hex}), eyes (null|almond: East Asian heroes), nose (null|wide|long), riding (bool: legs hidden, for a character placed behind a horse prop), build (null|stout: heavy round body + jowls|strong|tall: long lean body, Uzun Hasan).
  Use `tag` on the hero to name the era when the outfit changes (e.g. "ƏSGƏR 1945", "TAC 1953").
- Every scene's narration.text must be the script text (you may split beats into several scenes, not rewrite facts).
- Anchors: {"word": "..."} must be a word exactly as written in that scene's narration (case-insensitive, punctuation ignored).
  Use {"phrase": "..."} for multi-word anchors and "occurrence" when the word repeats. {"time": "start"} for things present from the start.
- Copy sources and claims from the script; set each claim's "scenes" to the scene ids where it is spoken.

Return ONLY the scenes.json object.


## Fast pacing (when `tone.pace = fast`)
- Keep scenes short: 1–2 sentences, about 3–7 seconds of narration. Change background / layout every scene.
- Something must happen at least every ~1.5 s: an element enters, pops, changes expression or pose, a score/pin/mark updates.
- Use `headline` text (big poster words, 1–3 words, e.g. "DÜNYA FİNALI!") for the key idea of a scene (statements, not questions) at x 960, y 115,
  and `fact` ribbons for facts ("ATASI: DONDİNYO"). Do not put a headline and a name tag in the same spot.
- Use `transition_in: "cut"` for every scene (owner 2026-12-08: simple hard cuts, no wipes/whips/flashes, no transition sounds).
  Do not add `sfx` to movements; only use an explicit `sfx` action for a real story sound (whistle, cheer, thud).
- Headlines/years: max ~14 characters so they fit (e.g. "OKT 1520" not "OKTYABR 1520"); never two big texts at the same spot.

- Top-level `description`: 2–4 short, funny teaser lines for the YouTube description in the hero's first-person voice and the episode's slang (no swear words, no spoilers of the ending, no mention of AI).

- Top-level `shorts`: exactly 3 picks for vertical YouTube Shorts, `[{"start_scene": "<scene id>", "end_scene": "<scene id>", "title": "2-5 word hook"}]`.
  Each Short is ONE self-contained moment (owner 2026-12-11): it starts on a whole thought and ends on a whole thought,
  never mid-sentence and never "part 1 → part 2". end_scene is the last scene of the Short: pick it so the viewer is
  left curious (the question is open, the payoff happens later in the full video). A "the rest is in the full video"
  card is added automatically, so do not write that line into the narration.
  Each Short is ~25-55 s of consecutive scenes starting at start_scene. Pick the most BIZARRE "how is that even possible?!"
  moments (owner 2026-12-09: Escobar's self-built luxury prison "La Catedral" got 40x the views of the others) — a
  jaw-dropping fact in the first 2 seconds, not the swearing-heaviest part. Three different moments, not overlapping.
  Take the 3 Shorts from three DIFFERENT periods of the hero's life (owner 2026-12-15: e.g. young, middle, old), so each Short shows another outfit.
