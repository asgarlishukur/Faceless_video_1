"""Single source of truth for what the renderer supports.

Claude is given this catalog (via `catalog_for_prompt()`) and the validator
rejects any scenes.json that uses something not listed here.
"""
from __future__ import annotations

BACKGROUNDS = {
    "stadium": {"params": {"time": ["day", "night"], "crowd": "bool", "numeral": "string"}, "desc": "Stadium side view: stands with crowd, pitch, floodlights."},
    "home_interior": {"params": {"mood": ["warm", "evening"]}, "desc": "Modest family room: wall, window, table, framed picture."},
    "street": {"params": {"time": ["day", "evening"], "road": ["dirt", "paved"]}, "desc": "Small-town street with low colourful houses."},
    "steppe": {"params": {"time": ["day", "evening"], "yurts": "bool"}, "desc": "Mongolian/Central Asian steppe: big sky, blue mountains, grass hills, white gers (yurts)."},
    "egypt": {"params": {"time": ["day", "evening"]}, "desc": "Ancient Egypt outdoors: desert, three pyramids, the Nile with a reed boat, date palms."},
    "palace": {"params": {"style": ["egypt", "rome"], "time": ["day", "evening"]}, "desc": "Palace hall: egypt = lotus columns, hieroglyph frieze, torches; rome = white marble columns, red curtain."},
    "ring": {"params": {"ropes": ["classic", "blue"]}, "desc": "Boxing ring inside a dark arena: canvas, ropes, corner posts, crowd, spotlights."},
    "rooftop": {"params": {"time": ["day", "evening"]}, "desc": "Flat city rooftop with a wooden pigeon coop, water tower and brick skyline."},
    "cell": {"params": {}, "desc": "Prison cell: grey block wall, barred window, bunk, steel bars at the edges."},
    "office": {"params": {}, "desc": "Early 1900s office: shelves of coloured folders, tall window, panelled wall."},
    "classroom": {"params": {"formula": "string"}, "desc": "Lecture room with a big green blackboard; `formula` = large chalk text on the board."},
    "lake": {"params": {"time": ["day", "evening"]}, "desc": "Water with a green far shore and a wooden pier in front (sailing scenes)."},
    "jungle": {"params": {"time": ["day", "evening"]}, "desc": "Tropical mountains: green ridges, palms, bushes, earth path (guerrilla / rainforest scenes)."},
    "ship_cabin": {"params": {}, "desc": "Inside an old cargo ship: riveted steel wall, two portholes, pipes, plank floor."},
    "chenlibel": {"params": {"time": ["day", "evening"], "fort": "bool"}, "desc": "Koroghlu's Chenlibel: two snow-capped peaks, mist, stone fortress on the ridge, grass."},
    "mill": {"params": {}, "desc": "Inside an old water mill: stone wall, wooden wheel, millstones, flour sacks."},
    "stable": {"params": {"dark": "bool"}, "desc": "Wooden horse stable with straw; dark = no light except one thin ray."},
    "ottoman": {"params": {"time": ["day", "evening"]}, "desc": "Eastern palace hall: pointed arches, blue tiles, lamps, red carpet (sultan / pasha)."},
    "pitch_topdown": {"params": {}, "desc": "Top-down tactical pitch for formations and movement arrows."},
    "paper": {"params": {"color": "palette"}, "desc": "Plain textured paper colour card; for titles, questions, timelines."},
    "poster": {"params": {"color": "palette", "numeral": "string", "numeral_color": "palette"}, "desc": "Flat poster colour with a giant graphic numeral (age, year, shirt number)."},
    "map": {"params": {}, "desc": "Ocean colour; use together with a `map` element."},
}

ELEMENT_KINDS = {
    "character": "Character from the episode cast (`ref` = cast id). Anchor: feet (bottom-centre). Optional `params.tag` shows a tilted name tag above the head (e.g. \"ATAM\").",
    "prop": "Object from the prop catalog (`ref`). Anchor: bottom-centre.",
    "text": "On-screen label/title (`text`, `style`). Anchor: centre.",
    "scoreboard": "Match scoreboard (`params.left`, `params.right`, `params.score`, `params.label`).",
    "map": "Map filling the frame (`params.bbox` [lon0,lat0,lon1,lat1], `params.focus` ISO3 list, `params.title`).",
    "timeline": "Horizontal timeline (`params.start`, `params.end` years).",
}

PROPS = {
    "suitcase": {"states": ["open", "closed"], "desc": "Old travel suitcase; `set_state closed` animates the lid shut."},
    "sockball": {"states": [], "desc": "Ball made of a stuffed sock tied with string."},
    "football": {"states": [], "desc": "1950s leather football."},
    "ball80s": {"states": [], "desc": "White 1980s match ball with dark panels."},
    "jersey": {"states": [], "desc": "Blue football shirt with a glittery silver number 10."},
    "earring": {"states": [], "desc": "Big sparkling diamond ear stud."},
    "pigeon": {"states": [], "desc": "Friendly grey-blue pigeon, side view."},
    "tiger": {"states": [], "desc": "Big sitting white tiger with black stripes and a pink nose."},
    "gorilla": {"states": [], "desc": "Big silverback gorilla sitting with arms on the ground."},
    "cage": {"states": [], "desc": "Zoo cage bars (put in front of an animal)."},
    "bathtub": {"states": [], "desc": "Shiny gold bathtub with foam bubbles."},
    "rolls": {"states": [], "desc": "Silver 1980s luxury limousine-style car, side view."},
    "gift_box": {"states": [], "desc": "Small open gift box with a cartoon ear inside."},
    "money": {"states": [], "desc": "Stack of green banknotes."},
    "ice_glove": {"states": [], "desc": "Rubber glove filled with ice water, tied at the wrist."},
    "compass": {"states": [], "desc": "Gold pocket compass with a red needle."},
    "violin": {"states": [], "desc": "Violin with its bow."},
    "parrot": {"states": [], "desc": "Gloomy red-green parrot on a perch."},
    "brain_jar": {"states": [], "desc": "Glass jar with a cartoon pink brain, label A. E."},
    "sailboat": {"states": [], "desc": "Small sailing dinghy named TİNEF."},
    "nobel": {"states": [], "desc": "Gold prize medal on a blue ribbon."},
    "letter": {"states": [], "desc": "Typed letter with a signature."},
    "sundial": {"states": [], "desc": "Stone garden sundial."},
    "sandals": {"states": [], "desc": "Pair of brown strap sandals."},
    "baby": {"states": [], "desc": "Smiling baby in a wooden cradle with a pink blanket."},
    "chair": {"states": [], "desc": "Wooden chair."},
    "drawer": {"states": [], "desc": "Desk drawer full of papers, label FİZİKA."},
    "buick": {"states": [], "desc": "Dark-red American car, side view."},
    "hut": {"states": [], "desc": "Thatched wooden hut."},
    "eclipse": {"states": [], "desc": "Total solar eclipse with a gold corona."},
    "cooler": {"states": [], "desc": "Beer cooler standing on a cardboard box."},
    "motorcycle": {"states": [], "desc": "Old loaded 1930s motorcycle, tank label PODEROSA."},
    "toilet": {"states": [], "desc": "Smelly ship's toilet with cartoon stink lines."},
    "melons": {"states": [], "desc": "Pile of melons with an eaten slice."},
    "raft": {"states": [], "desc": "Log raft with a thatched roof, sign MAMBO-TANQO."},
    "yacht": {"states": [], "desc": "Old white motor yacht named GRANMA."},
    "banknote": {"states": [], "desc": "Green Cuban banknote signed Che."},
    "camera": {"states": [], "desc": "1950s photo camera."},
    "two_boxes": {"states": [], "desc": "Medicine box (DƏRMAN) next to an ammunition box (PATRON)."},
    "tooth": {"states": [], "desc": "Stubborn angry tooth held by pliers."},
    "tshirt": {"states": [], "desc": "Red T-shirt with a bereted portrait and a -20% price tag."},
    "bazooka": {"states": [], "desc": "Green rocket launcher with a cartoon muzzle star."},
    "rugby_ball": {"states": [], "desc": "Brown leather rugby ball."},
    "armored_train": {"states": [], "desc": "Derailed armoured train cars."},
    "long_cigar": {"states": [], "desc": "Absurdly long cigar with a gold band numbered 1."},
    "soup": {"states": [], "desc": "Bowl of hot soup."},
    "leaf_trail": {"states": [], "desc": "Trail of chewed sugar-cane peel on the ground."},
    "qirat": {"states": [], "desc": "Koroghlu's grey horse Qirat, saddled, side view facing right (a character placed behind it with a smaller y looks like the rider)."},
    "wild_horse": {"states": [], "desc": "Grey horse without a saddle, side view facing right."},
    "durat": {"states": [], "desc": "Brown horse Durat, saddled, side view facing right."},
    "foals": {"states": [], "desc": "Two skinny foals, grey and brown."},
    "sky_stone": {"states": [], "desc": "Meteorite with a fiery trail."},
    "misri_sword": {"states": [], "desc": "Shining curved sword Misri, upright."},
    "awl": {"states": [], "desc": "Shoemaker's awl."},
    "calf": {"states": [], "desc": "Spotted calf, side view."},
    "ox": {"states": [], "desc": "Brown horned ox, side view."},
    "musket": {"states": [], "desc": "Old long matchlock gun."},
    "musket_shot": {"states": [], "desc": "The same gun just fired, with a puff of smoke."},
    "saz": {"states": [], "desc": "Ashig's saz (long-necked lute)."},
    "seal_letter": {"states": [], "desc": "Letter with a big red wax seal."},
    "treasure": {"states": [], "desc": "Heap of gold coins and gems."},
    "plov": {"states": [], "desc": "Huge steaming cauldron of plov."},
    "foam_spring": {"states": [], "desc": "Foaming twin spring under two colliding stars."},
    "ferman": {"states": [], "desc": "Sultan's order scroll, 1580, TUTUN!"},
    "epic_book": {"states": [], "desc": "Old red book titled KOROĞLU 1842."},
    "newspaper": {"states": [], "desc": "Folded newspaper."},
    "trophy": {"states": [], "desc": "Generic golden cup (not a real trophy design)."},
    "shoe_box": {"states": [], "desc": "Shoe-shine box."},
    "carpet": {"states": ["rolled", "open"], "desc": "Patterned carpet; `rolled` = a long roll, `set_state open` unrolls it flat."},
    "ship": {"states": ["gold", "war"], "desc": "Ancient galley side view: gold = royal barge with purple sail, war = warship with ram and red sail."},
    "goblet": {"states": [], "desc": "Gold goblet with a big pearl above it."},
    "fish": {"states": [], "desc": "Cartoon fish (dried, salted)."},
    "scroll": {"states": [], "desc": "Papyrus scroll, half open."},
    "basket": {"states": [], "desc": "Woven basket of figs with a small cartoon snake peeking out."},
    "coin": {"states": [], "desc": "Big gold coin with a queen's profile."},
}

TEXT_STYLES = ["title", "subtitle", "label", "year", "question", "tag", "headline", "fact"]

POSES = ["stand", "wave", "cheer", "point", "kick", "talk_a", "talk_b", "talk_c", "v_sign", "guard", "punch"]
EXPRESSIONS = ["neutral", "happy", "sad", "surprised", "determined", "tongue"]

# action -> allowed element kinds + params (name -> type / enum)
ACTIONS = {
    "enter": {"kinds": ["character", "prop", "text", "scoreboard", "timeline"], "params": {"from": ["left", "right", "bottom", "top"], "duration": "number"}, "desc": "Slide in from an edge."},
    "exit": {"kinds": ["character", "prop", "text", "scoreboard", "timeline"], "params": {"to": ["left", "right", "bottom", "top"], "duration": "number"}, "desc": "Slide out."},
    "pop_in": {"kinds": ["character", "prop", "text", "scoreboard", "timeline"], "params": {"duration": "number"}, "desc": "Scale up with a bounce."},
    "pop_out": {"kinds": ["character", "prop", "text", "scoreboard", "timeline"], "params": {"duration": "number"}, "desc": "Scale down and disappear."},
    "fade_in": {"kinds": ["character", "prop", "text", "scoreboard", "timeline", "map"], "params": {"duration": "number"}, "desc": "Fade in."},
    "fade_out": {"kinds": ["character", "prop", "text", "scoreboard", "timeline", "map"], "params": {"duration": "number"}, "desc": "Fade out."},
    "move_to": {"kinds": ["character", "prop", "text"], "params": {"x": "number", "y": "number", "duration": "number"}, "desc": "Move to position."},
    "jump": {"kinds": ["character", "prop"], "params": {"height": "number", "duration": "number"}, "desc": "Hop (joy, goal)."},
    "pose": {"kinds": ["character"], "params": {"pose": POSES}, "desc": "Change body pose."},
    "expression": {"kinds": ["character"], "params": {"expression": EXPRESSIONS}, "desc": "Change face."},
    "set_state": {"kinds": ["prop"], "params": {"state": "string", "duration": "number"}, "desc": "Prop state change (e.g. suitcase closed)."},
    "score_set": {"kinds": ["scoreboard"], "params": {"score": "pair"}, "desc": "Update the score with a flip animation."},
    "map_pin": {"kinds": ["map"], "params": {"pin": "string", "lon": "number", "lat": "number", "label": "string"}, "desc": "Drop a labelled city pin."},
    "map_route": {"kinds": ["map"], "params": {"from": "string", "to": "string", "duration": "number", "icon": ["suitcase", "none"]}, "desc": "Draw an animated path between two pins."},
    "timeline_mark": {"kinds": ["timeline"], "params": {"year": "number", "label": "string"}, "desc": "Add a marker to a timeline."},
    "camera_zoom": {"kinds": ["camera"], "params": {"zoom": "number", "x": "number", "y": "number", "duration": "number"}, "desc": "Zoom the camera towards a point."},
    "shake": {"kinds": ["camera"], "params": {"duration": "number", "amplitude": "number"}, "desc": "Short camera shake (impact)."},
    "sfx": {"kinds": ["audio"], "params": {"name": "sfx"}, "desc": "Play a sound effect."},
}

SFX = ["pop", "whoosh", "ding", "click", "cheer", "whistle", "thud", "paper", "suitcase", "tick"]

TRANSITIONS = ["cut", "fade", "wipe_left", "wipe_right", "iris", "whip_left", "whip_right", "flash", "punch"]


def catalog_for_prompt() -> dict:
    return {
        "backgrounds": BACKGROUNDS, "element_kinds": ELEMENT_KINDS, "props": PROPS, "text_styles": TEXT_STYLES,
        "poses": POSES, "expressions": EXPRESSIONS, "actions": ACTIONS, "sfx": SFX, "transitions": TRANSITIONS,
        "canvas": {"width": 1920, "height": 1080, "title_safe": [96, 54, 1824, 1026]},
    }
