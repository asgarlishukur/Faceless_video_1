"""Test material: a full ~5.5 minute Pelé episode written in the same scenes.json format Claude produces.
(Used to prove the renderer handles full episodes before the Claude API key is connected.)"""
import json
from pathlib import Path

pilot = json.loads(Path("episodes/pele-pilot/scenes.json").read_text())
cast = dict(pilot["cast"])
cast["pele_final"] = {"name": "Pele (1958 final)", "look": {**pilot["cast"]["pele_teen"]["look"], "shirt": {"color": "#2E5DB8", "trim": "#FFFFFF", "number": 10}, "pants": {"color": "#FFFFFF"}}}
cast["pele_santos"] = {"name": "Pele (Santos)", "look": {**pilot["cast"]["pele_teen"]["look"], "shirt": {"color": "#FFFFFF", "trim": "#2B2135", "number": 10}, "pants": {"color": "#FFFFFF"}}}
cast["celeste"] = {"name": "Selesta (ana)", "look": {"age": "adult", "skin": "#7A4A2E", "hair": {"style": "long", "color": "#17100E"}, "shirt": {"color": "#E9A23B", "trim": "#C9473A", "style": "longsleeve"}, "pants": {"color": "#C9473A", "style": "trousers"}, "socks": "#7A4A2E", "shoes": "#5A3A2A"}}
cast["de_brito"] = {"name": "Valdemar de Brito (məşqçi)", "look": {"age": "adult", "skin": "#C8956D", "hair": {"style": "side_part", "color": "#3A2A20"}, "shirt": {"color": "#F6EBD3", "trim": "#2B2135", "style": "longsleeve"}, "pants": {"color": "#4A4A5A", "style": "trousers"}, "socks": "#2B2135", "shoes": "#2B2135", "hat": "cap"}}
cast["teammate"] = {"name": "Komanda yoldaşı", "look": {"age": "adult", "skin": "#A86B45", "hair": {"style": "short_curly", "color": "#1E1614"}, "shirt": {"color": "#FCD228", "trim": "#148C46", "number": 7}, "pants": {"color": "#2846A0"}}}
cast["swede"] = {"name": "İsveç oyunçusu", "look": {"age": "adult", "skin": "#F1C9A5", "hair": {"style": "side_part", "color": "#E2C26A"}, "shirt": {"color": "#F7D33A", "trim": "#2E5DB8"}, "pants": {"color": "#2E5DB8"}}}

def ch(id, ref, x, vis=False, **kw):
    e = {"id": id, "kind": "character", "ref": ref, "x": x, "y": 985, "visible": vis}
    if "tag" in kw: e["params"] = {"tag": kw.pop("tag")}
    e.update(kw); return e
def prop(id, ref, x, y=930, vis=False, **kw): return {"id": id, "kind": "prop", "ref": ref, "x": x, "y": y, "visible": vis, **kw}
def txt(id, text, style, x, y, vis=False): return {"id": id, "kind": "text", "text": text, "style": style, "x": x, "y": y, "visible": vis}
def board(l, r, sc, label, vis=True): return {"id": "board", "kind": "scoreboard", "x": 960, "y": 170, "visible": vis, "params": {"left": l, "right": r, "score": sc, "label": label}}
def A(do, target, at, **params):
    a = {"do": do, "target": target, "at": at if isinstance(at, dict) else ({"phrase": at} if " " in at else {"word": at})}
    sfx = params.pop("sfx", None)
    if params: a["params"] = params
    if sfx is not None: a["sfx"] = sfx
    return a
def S(id, bg, text, elements, actions, chapter=None, tr="cut", cam=(1.0, 1.04), hold=None, bgp=None):
    s = {"id": id, "background": {"type": bg, **({"params": bgp} if bgp else {})}, "transition_in": tr, "camera": {"zoom": list(cam)},
         "narration": {"text": text}, "elements": elements, "actions": actions}
    if chapter: s["chapter"] = chapter
    if hold: s["hold"] = hold
    return s
def mapel(bbox, title): return {"id": "map", "kind": "map", "params": {"bbox": bbox, "focus": ["BRA"], "title": title}}
start = {"time": "start"}

scenes = [
 S("s01_date", "stadium", "29 iyun 1958-ci il. İsveç, Solna şəhəri, Rasunda stadionu. Dünya çempionatının finalı.",
   [txt("date", "29 İYUN 1958", "tag", 1450, 360), board("BRA", "SWE", [0, 0], "FİNAL", vis=False)],
   [A("pop_in", "date", "29"), A("pop_in", "board", "finalı"), A("sfx", "audio", "stadionu", name="whistle")], chapter="Final, 1958", tr="fade", cam=(1.0, 1.08)),
 S("s02_teams", "stadium", "Meydanda ev sahibi İsveç və mənim komandam Braziliya var. Bu gün biz mavi forma geyinmişik.",
   [ch("swede", "swede", 1350, facing="left", tag="İSVEÇ"), ch("pele", "pele_final", 560, speaker=True, tag="BRAZİLİYA"), txt("blue", "MAVİ FORMA", "tag", 560, 300)],
   [A("enter", "swede", "İsveç", **{"from": "right"}), A("enter", "pele", "Braziliya", **{"from": "left"}), A("pop_in", "blue", "mavi")]),
 S("s03_age", "poster", "Mənim cəmi 17 yaşım var.", [ch("pele", "pele_final", 1300, speaker=True, facing="left")],
   [A("pop_in", "pele", "Mənim"), A("expression", "pele", "17", expression="determined")], bgp={"color": "red", "numeral": "17"}, hold=0.4),
 S("s04_goals", "stadium", "Və bu finalda iki qol vuracağam. Bəs mən bura necə gəlib çıxdım?",
   [ch("pele", "pele_final", 960, True, speaker=True), txt("q", "NECƏ?", "question", 960, 230)],
   [A("pose", "pele", "qol", pose="cheer"), A("jump", "pele", "qol", height=70), A("sfx", "audio", "vuracağam", name="cheer"), A("pose", "pele", "Bəs", pose="stand"), A("pop_in", "q", "necə")]),
 S("s05_back", "paper", "Gəlin, hər şeyə əvvəldən baxaq.", [{"id": "tl", "kind": "timeline", "x": 960, "y": 540, "visible": False, "params": {"start": 1940, "end": 1958}}],
   [A("pop_in", "tl", "Gəlin"), A("timeline_mark", "tl", "əvvəldən", year=1940, label="BAŞLANĞIC")], tr="wipe_left", hold=0.5),

 S("s06_born", "map", "Mən 1940-cı ilin 23 oktyabrında Braziliyada, Minas-Jerays ştatının Três Corações şəhərində doğulmuşam.",
   [mapel([-66, -31, -34, -5], "BRAZİLİYA"), txt("year", "1940", "year", 1600, 200)],
   [A("pop_in", "year", "1940-cı"), A("map_pin", "map", "Três Corações", pin="tc", lon=-45.25, lat=-21.69, label="Três Corações")], chapter="Uşaqlıq", tr="iris"),
 S("s07_name", "home_interior", "Valideynlərim mənə Edson adını verdilər. Bu ad amerikalı ixtiraçı Tomas Edisonun şərəfinə qoyulmuşdu. Ailədə isə məni Diko çağırırdılar.",
   [ch("mom", "celeste", 1180, facing="left", tag="ANAM"), ch("dad", "dondinho", 1480, facing="left", tag="ATAM"), ch("kid", "pele_kid", 560, speaker=True),
    txt("edson", "EDSON", "label", 560, 300), txt("edison", "TOMAS EDİSON", "tag", 960, 200), txt("dico", "DİKO", "tag", 560, 420)],
   [A("enter", "mom", "Valideynlərim", **{"from": "right"}), A("enter", "dad", "Valideynlərim", **{"from": "right"}), A("pop_in", "kid", "mənə"),
    A("pop_in", "edson", "Edson"), A("pop_in", "edison", "Edisonun"), A("pop_out", "edson", "Ailədə"), A("pop_in", "dico", "Diko"), A("expression", "kid", "Diko", expression="happy")], tr="wipe_right"),
 S("s08_father", "home_interior", "Atam Dondinyo da futbolçu idi. Anamın adı isə Selesta idi.",
   [ch("dad", "dondinho", 1250, facing="left", tag="DONDİNYO"), ch("mom", "celeste", 650, tag="SELESTA"), prop("ball", "football", 960, scale=0.5)],
   [A("enter", "dad", "Atam", **{"from": "right"}), A("pop_in", "ball", "futbolçu"), A("pose", "dad", "futbolçu", pose="wave"), A("enter", "mom", "Anamın", **{"from": "left"})]),
 S("s09_move", "map", "Mən hələ balaca ikən ailəmiz San-Paulu ştatındakı Bauru şəhərinə köçdü.",
   [mapel([-66, -31, -34, -5], "BRAZİLİYA"), prop("case", "suitcase", 260, 1000, state="open", scale=0.9)],
   [A("pop_in", "case", start), A("map_pin", "map", start, pin="tc", lon=-45.25, lat=-21.69, label="Três Corações", sfx=False),
    A("map_pin", "map", "Bauru", pin="bauru", lon=-49.07, lat=-22.32, label="Bauru"), A("set_state", "case", "köçdü", state="closed"),
    A("map_route", "map", {"word": "köçdü", "offset": 0.25}, **{"from": "tc", "to": "bauru", "duration": 1.3})], tr="iris"),
 S("s10_poor", "street", "Bauruda kasıb yaşayırdıq.", [ch("kid", "pele_kid", 820, speaker=True, tag="BAURU"), txt("poor", "KASIBLIQ", "tag", 1350, 300)],
   [A("enter", "kid", start, **{"from": "left"}), A("pop_in", "poor", "kasıb"), A("expression", "kid", "kasıb", expression="sad")], tr="wipe_left", hold=0.4),
 S("s11_sock", "street", "Əsl futbol topu almağa pulumuz çatmırdı. Ona görə corabın içinə qəzet doldurub iplə bağlayırdıq. Bəzən isə qreypfrutla oynayırdıq.",
   [ch("kid", "pele_kid", 700, True, speaker=True, expression="sad"), prop("paper", "newspaper", 1250, 880, scale=0.8), prop("sock", "sockball", 1100, 900, scale=0.7), txt("fruit", "QREYPFRUT", "tag", 1300, 320)],
   [A("pop_in", "paper", "qəzet"), A("pop_out", "paper", {"word": "bağlayırdıq", "edge": "end"}), A("pop_in", "sock", "iplə"), A("expression", "kid", "iplə", expression="happy"),
    A("pop_in", "fruit", "qreypfrutla"), A("pose", "kid", "oynayırdıq", pose="kick"), A("jump", "sock", "oynayırdıq", height=150, sfx="thud")]),
 S("s12_nick", "paper", "Pele ləqəbini məktəbdə almışam. Deyilənə görə, yerli komandanın qapıçısı Bilenin adını düzgün deyə bilmirdim.",
   [ch("kid", "pele_kid", 700, speaker=True), txt("bile", "BİLE", "label", 1300, 380), txt("pele", "PELE", "title", 1300, 640)],
   [A("enter", "kid", "Pele", **{"from": "left"}), A("pop_in", "bile", "Bilenin"), A("pop_in", "pele", "bilmirdim"), A("expression", "kid", "bilmirdim", expression="surprised")], tr="wipe_right", bgp={"color": "mustard"}),
 S("s13_dislike", "paper", "Əvvəlcə bu ləqəbi heç sevmirdim.", [ch("kid", "pele_kid", 700, True, speaker=True), txt("pele", "PELE", "title", 1300, 640, True)],
   [A("expression", "kid", "sevmirdim", expression="sad"), A("pop_out", "pele", "sevmirdim")], bgp={"color": "mustard"}, hold=0.4),

 S("s14_teams", "street", "Bauruda bir neçə həvəskar komandada oynadım: Sete de Setembro, Canto do Rio və São Paulinho.",
   [ch("kid", "pele_kid", 500, speaker=True), txt("t1", "SETE DE SETEMBRO", "tag", 1250, 250), txt("t2", "CANTO DO RIO", "tag", 1250, 410), txt("t3", "SÃO PAULINHO", "tag", 1250, 570)],
   [A("enter", "kid", start, **{"from": "left"}), A("pop_in", "t1", "Sete"), A("pop_in", "t2", "Canto"), A("pop_in", "t3", "São")], chapter="Bauru və ilk komandalar", tr="fade"),
 S("s15_brito", "street", "Sonra Bauru Atlétiko klubunun gənclər komandasına düşdüm. Məşqçimiz Valdemar de Brito idi.",
   [ch("teen", "pele_teen", 600, speaker=True), ch("coach", "de_brito", 1300, facing="left", tag="MƏŞQÇİ")],
   [A("enter", "teen", "Sonra", **{"from": "left"}), A("enter", "coach", "Valdemar", **{"from": "right"}), A("pose", "coach", "Brito", pose="point")]),
 S("s16_youth", "poster", "Onunla birlikdə San-Paulu ştatının gənclər çempionatını iki dəfə qazandıq.",
   [prop("cup", "trophy", 960, 900, scale=1.1), txt("two", "2 DƏFƏ ÇEMPİON", "tag", 960, 260)],
   [A("pop_in", "cup", "çempionatını"), A("pop_in", "two", "dəfə")], bgp={"color": "sky", "numeral": "2", "numeral_color": "cream"}, tr="wipe_left"),

 S("s17_santos", "map", "1956-cı ildə Valdemar de Brito məni Bauru şəhərindən Santosa apardı.",
   [mapel([-58, -28, -40, -17], "SAN-PAULU"), txt("year", "1956", "year", 1600, 200), prop("case", "suitcase", 260, 1000, state="open", scale=0.9)],
   [A("pop_in", "year", "1956-cı"), A("pop_in", "case", "Valdemar"), A("map_pin", "map", "Bauru", pin="bauru", lon=-49.07, lat=-22.32, label="Bauru"),
    A("map_pin", "map", "Santosa", pin="santos", lon=-46.33, lat=-23.96, label="Santos"), A("set_state", "case", "apardı", state="closed"),
    A("map_route", "map", {"word": "apardı", "offset": 0.2}, **{"from": "bauru", "to": "santos", "duration": 1.3})], chapter="Santos", tr="iris"),
 S("s18_promise", "paper", "O, Santos klubunun rəhbərlərinə bu oğlanın dünyanın ən yaxşı futbolçusu olacağını demişdi.",
   [ch("coach", "de_brito", 560, tag="VALDEMAR DE BRİTO"), ch("teen", "pele_santos", 1340, facing="left", speaker=False)],
   [A("enter", "coach", start, **{"from": "left"}), A("pose", "coach", "oğlanın", pose="point"), A("pop_in", "teen", "oğlanın"), A("expression", "teen", "yaxşı", expression="surprised")], bgp={"color": "cream"}),
 S("s19_contract", "poster", "Həmin il, 15 yaşımda Santosla peşəkar müqavilə imzaladım.",
   [ch("teen", "pele_santos", 1250, True, speaker=True, facing="left"), prop("paper", "newspaper", 650, 820, scale=1.0), txt("deal", "MÜQAVİLƏ", "tag", 650, 330)],
   [A("pop_in", "paper", "müqavilə"), A("pop_in", "deal", "müqavilə"), A("expression", "teen", "imzaladım", expression="happy")], bgp={"color": "red", "numeral": "15"}),
 S("s20_debut", "stadium", "7 sentyabr 1956-cı ildə ilk rəsmi oyunuma çıxdım və ilk qolumu vurdum. Komandamız 7:1 hesabı ilə qalib gəldi.",
   [board("SAN", "RAQ", [0, 0], "İLK OYUN · 1956"), ch("teen", "pele_santos", 1350, speaker=True, facing="left"), prop("ball", "football", 1050, scale=0.55)],
   [A("enter", "teen", "ilk", **{"from": "right"}), A("pop_in", "ball", "qolumu"), A("jump", "teen", "qolumu", height=60), A("score_set", "board", "qolumu", score=[1, 0]),
    A("score_set", "board", "7:1", score=[7, 1]), A("pose", "teen", "qalib", pose="cheer")]),
 S("s21_topscorer", "poster", "Növbəti mövsüm, cəmi 16 yaşında, liqada ən çox qol vuran oyunçu oldum.",
   [ch("teen", "pele_santos", 1300, speaker=True, facing="left"), txt("top", "BOMBARDİR", "tag", 600, 300)],
   [A("pop_in", "teen", "Növbəti"), A("pop_in", "top", "qol"), A("pose", "teen", "oldum", pose="cheer")], bgp={"color": "mustard", "numeral": "16", "numeral_color": "red"}, tr="wipe_right"),

 S("s22_callup", "stadium", "Peşəkar olandan cəmi on ay sonra məni Braziliya millisinə çağırdılar.",
   [ch("teen", "pele_teen", 700, speaker=True, tag="MİLLİ KOMANDA"), ch("mate", "teammate", 1250, facing="left")],
   [A("enter", "teen", "Braziliya", **{"from": "left"}), A("enter", "mate", "millisinə", **{"from": "right"}), A("expression", "teen", "çağırdılar", expression="happy")], chapter="Milli komanda", tr="fade"),
 S("s23_argentina", "stadium", "İlk oyunum 7 iyul 1957-ci ildə Marakana stadionunda Argentinaya qarşı oldu. Biz 1:2 uduzduq, amma Braziliyanın yeganə qolunu mən vurdum.",
   [board("BRA", "ARG", [0, 0], "MARAKANA · 1957"), ch("teen", "pele_teen", 1300, True, speaker=True, facing="left"), prop("ball", "football", 1000, scale=0.55)],
   [A("score_set", "board", "uduzduq", score=[1, 2], sfx=False), A("expression", "teen", "uduzduq", expression="sad"), A("pop_in", "ball", "yeganə"),
    A("jump", "teen", "vurdum", height=50), A("expression", "teen", "vurdum", expression="determined")]),
 S("s24_youngest", "poster", "O vaxt 16 yaşım vardı. Ölkəm üçün qol vuran ən gənc futbolçu oldum.",
   [ch("teen", "pele_teen", 1300, speaker=True, facing="left"), txt("rec", "ƏN GƏNC", "tag", 600, 300)],
   [A("pop_in", "teen", "vaxt"), A("pop_in", "rec", "gənc")], bgp={"color": "sky", "numeral": "16", "numeral_color": "cream"}, tr="wipe_left"),

 S("s25_sweden", "map", "1958-ci ildə dünya çempionatı üçün İsveçə yollandıq.",
   [{"id": "map", "kind": "map", "params": {"bbox": [-85, -40, 35, 68], "focus": ["BRA", "SWE"], "title": "BRAZİLİYA → İSVEÇ"}}, prop("case", "suitcase", 260, 1000, state="open", scale=0.8)],
   [A("pop_in", "case", start), A("map_pin", "map", start, pin="rio", lon=-43.2, lat=-22.9, label="Braziliya", sfx=False),
    A("map_pin", "map", "İsveçə", pin="sto", lon=18.07, lat=59.33, label="İsveç"), A("set_state", "case", "yollandıq", state="closed"),
    A("map_route", "map", {"word": "yollandıq", "offset": 0.2}, **{"from": "rio", "to": "sto", "duration": 1.6})], chapter="İsveç 1958", tr="iris", hold=0.6),
 S("s26_injury", "paper", "Amma turnirə dizimdə zədə ilə gəlmişdim.",
   [ch("teen", "pele_teen", 800, True, speaker=True), txt("inj", "DİZ ZƏDƏSİ", "tag", 1350, 320)],
   [A("pop_in", "inj", "zədə"), A("expression", "teen", "zədə", expression="sad")], bgp={"color": "cream"}, hold=0.3),
 S("s27_mates", "home_interior", "Komanda yoldaşlarım məşqçidən məni oyuna buraxmağı xahiş etdilər.",
   [ch("teen", "pele_teen", 560, True, speaker=True, expression="sad"), ch("m1", "teammate", 1150, facing="left", tag="KOMANDA"), ch("m2", "teammate", 1500, facing="left")],
   [A("enter", "m1", "Komanda", **{"from": "right"}), A("enter", "m2", "yoldaşlarım", **{"from": "right"}), A("pose", "m1", "xahiş", pose="point"), A("expression", "teen", "etdilər", expression="happy")], bgp={"mood": "evening"}),
 S("s28_ussr", "stadium", "İlk oyunum qrupun üçüncü matçında Sovet İttifaqına qarşı oldu. Biz 2:0 qalib gəldik.",
   [board("BRA", "SSRİ", [0, 0], "QRUP OYUNU"), ch("teen", "pele_final", 1300, speaker=True, facing="left")],
   [A("enter", "teen", "İlk", **{"from": "right"}), A("score_set", "board", "2:0", score=[2, 0]), A("pose", "teen", "qalib", pose="cheer")]),
 S("s29_wales", "pitch_topdown", "Dörddəbir finalda Uelsə qarşı oyunun yeganə qolunu mən vurdum.",
   [prop("ball", "football", 960, 600, True, scale=0.45), txt("wal", "UELS", "tag", 1500, 200), txt("score", "1:0", "year", 960, 230)],
   [A("pop_in", "wal", "Uelsə"), A("move_to", "ball", "qolunu", x=1800, y=590, duration=0.7, sfx="whoosh"), A("pop_in", "score", "vurdum"), A("shake", "camera", "vurdum")], tr="wipe_right"),
 S("s30_record", "poster", "Bununla dünya çempionatlarında qol vuran ən gənc oyunçu oldum.",
   [ch("teen", "pele_final", 1300, speaker=True, facing="left"), txt("rec", "REKORD", "tag", 600, 300)],
   [A("pop_in", "teen", "Bununla"), A("pop_in", "rec", "gənc"), A("pose", "teen", "oldum", pose="cheer")], bgp={"color": "red", "numeral": "17"}),
 S("s31_france", "stadium", "Yarımfinalda Fransaya qarşı üç qol vurdum. Biz 5:2 qalib gəldik.",
   [board("BRA", "FRA", [0, 0], "YARIMFİNAL"), ch("teen", "pele_final", 1300, speaker=True, facing="left"), txt("hat", "HET-TRİK", "tag", 560, 420)],
   [A("enter", "teen", "Yarımfinalda", **{"from": "right"}), A("pop_in", "hat", "üç"), A("score_set", "board", "5:2", score=[5, 2]), A("jump", "teen", "qalib", height=60)]),

 S("s32_final", "stadium", "Və nəhayət, final. Ev sahibi İsveç oyunun əvvəlində hesabı açdı.",
   [board("BRA", "SWE", [0, 0], "FİNAL"), ch("swede", "swede", 1350, facing="left", tag="İSVEÇ"), ch("pele", "pele_final", 560, True, speaker=True)],
   [A("enter", "swede", "İsveç", **{"from": "right"}), A("score_set", "board", "hesabı", score=[0, 1]), A("pose", "swede", "açdı", pose="cheer"), A("expression", "pele", "açdı", expression="surprised")], chapter="Final", tr="fade"),
 S("s33_vava", "stadium", "Amma biz tez cavab verdik. Komanda yoldaşım Vava iki qol vurdu və önə keçdik.",
   [board("BRA", "SWE", [0, 1], "FİNAL"), ch("vava", "teammate", 1300, facing="left", tag="VAVA"), ch("pele", "pele_final", 560, True, speaker=True)],
   [A("enter", "vava", "Vava", **{"from": "right"}), A("score_set", "board", "iki", score=[2, 1]), A("pose", "vava", "keçdik", pose="cheer"), A("expression", "pele", "keçdik", expression="happy")]),
 S("s34_volley", "pitch_topdown", "İkinci hissədə topu müdafiəçinin başı üzərindən aşırdım və yerə düşməmiş qapıya vurdum.",
   [prop("ball", "football", 900, 640, True, scale=0.45), txt("def", "MÜDAFİƏÇİ", "tag", 1350, 420), txt("score", "3:1", "year", 960, 230)],
   [A("pop_in", "def", "müdafiəçinin"), A("move_to", "ball", "aşırdım", x=1500, y=600, duration=0.6), A("jump", "ball", "aşırdım", height=220, duration=0.6, sfx="whoosh"),
    A("move_to", "ball", "vurdum", x=1820, y=590, duration=0.4, sfx="thud"), A("pop_in", "score", "vurdum"), A("shake", "camera", "vurdum")], tr="wipe_left", hold=0.4),
 S("s35_zagallo", "stadium", "Hesab 3:1 oldu. Sonra Zagalo da qol vurdu.",
   [board("BRA", "SWE", [2, 1], "FİNAL"), ch("pele", "pele_final", 560, True, speaker=True, pose="cheer", expression="happy"), ch("zag", "teammate", 1300, facing="left", tag="ZAGALO")],
   [A("score_set", "board", "3:1", score=[3, 1]), A("enter", "zag", "Zagalo", **{"from": "right"}), A("score_set", "board", "vurdu", score=[4, 1])]),
 S("s36_header", "stadium", "İsveç bir qol da vurdu, amma son dəqiqələrdə başla vurduğum qol hesabı 5:2 etdi.",
   [board("BRA", "SWE", [4, 1], "FİNAL"), ch("pele", "pele_final", 960, True, speaker=True)],
   [A("score_set", "board", "vurdu", score=[4, 2], sfx=False), A("expression", "pele", "vurdu", expression="determined"), A("jump", "pele", "başla", height=90),
    A("score_set", "board", "5:2", score=[5, 2]), A("pose", "pele", "etdi", pose="cheer"), A("expression", "pele", "etdi", expression="happy"), A("sfx", "audio", "etdi", name="cheer")]),
 S("s37_champions", "stadium", "Braziliya ilk dəfə dünya çempionu oldu.",
   [ch("pele", "pele_final", 1250, True, speaker=True, pose="cheer", expression="happy"), ch("mate", "teammate", 700, True, pose="cheer", expression="happy"), prop("cup", "trophy", 960, 930, scale=0.9)],
   [A("pop_in", "cup", "çempionu"), A("jump", "pele", "çempionu", height=80), A("jump", "mate", "çempionu", height=80), A("sfx", "audio", "Braziliya", name="cheer")], cam=(1.0, 1.1), hold=0.8),
 S("s38_best", "poster", "Turnirdə dörd oyunda altı qol vurdum və turnirin ən yaxşı gənc oyunçusu seçildim.",
   [ch("pele", "pele_final", 1300, speaker=True, facing="left"), txt("g", "4 OYUN · 6 QOL", "tag", 600, 300), txt("best", "ƏN YAXŞI GƏNC OYUNÇU", "tag", 600, 470)],
   [A("pop_in", "pele", "Turnirdə"), A("pop_in", "g", "altı"), A("pop_in", "best", "seçildim")], bgp={"color": "sky", "numeral": "6", "numeral_color": "cream"}, tr="wipe_right"),

 S("s39_timeline", "paper", "Doğulduğum şəhərdən dünya kubokuna qədər yol cəmi on yeddi il çəkdi.",
   [{"id": "tl", "kind": "timeline", "x": 960, "y": 560, "visible": True, "params": {"start": 1940, "end": 1958}}],
   [A("timeline_mark", "tl", "Doğulduğum", year=1940, label="DOĞULDUM"), A("timeline_mark", "tl", "kubokuna", year=1956, label="SANTOS"),
    A("timeline_mark", "tl", {"word": "kubokuna", "offset": 0.5}, year=1958, label="ÇEMPİON")], chapter="Sonra", tr="fade", hold=0.6),
 S("s40_then_now", "street", "Bauruda corab topla oynayan o uşaq artıq bütün dünyanın tanıdığı Pele idi.",
   [ch("kid", "pele_kid", 600, True), ch("pele", "pele_final", 1300, facing="left", speaker=True), prop("sock", "sockball", 820, 900, True, scale=0.6)],
   [A("jump", "sock", "corab", height=100), A("enter", "pele", "Pele", **{"from": "right"}), A("pose", "pele", "idi", pose="wave"), A("expression", "kid", "idi", expression="happy")]),
 S("s41_end", "poster", "Mən Peleyəm. Bu, mənim ilk dünya çempionatımın hekayəsi idi.",
   [ch("pele", "pele_final", 960, speaker=True), txt("end", "PELE · 1958", "label", 960, 200)],
   [A("pop_in", "pele", "Mən"), A("pop_in", "end", "Peleyəm"), A("camera_zoom", "camera", "hekayəsi", zoom=1.15, x=960, y=600, duration=2.0)], bgp={"color": "red", "numeral": "10"}, tr="iris", hold=1.5),
]

srcs = pilot["sources"]
claims = [
 ("c1", "The 1958 World Cup final was played on 29 June 1958 at Råsunda Stadium in Solna, Sweden.", ["wiki_final"], ["s01_date"]),
 ("c2", "Brazil wore blue shirts in the 1958 final against hosts Sweden.", ["wiki_final"], ["s02_teams"]),
 ("c3", "Pelé was 17 at the 1958 final and scored twice in it.", ["wiki_pele", "wiki_final"], ["s03_age", "s04_goals"]),
 ("c4", "Born 23 October 1940 in Três Corações, Minas Gerais, Brazil.", ["wiki_pele", "britannica"], ["s06_born"]),
 ("c5", "Named Edson after Thomas Edison; family nickname Dico.", ["wiki_pele"], ["s07_name"]),
 ("c6", "Father Dondinho was a footballer; mother Celeste Arantes.", ["wiki_pele", "britannica"], ["s08_father"]),
 ("c7", "Grew up in poverty in Bauru, São Paulo state.", ["wiki_pele"], ["s09_move", "s10_poor"]),
 ("c8", "Could not afford a ball; played with a sock stuffed with newspaper tied with string, or a grapefruit.", ["wiki_pele"], ["s11_sock"]),
 ("c9", "Nickname reportedly from mispronouncing local goalkeeper Bilé's name; he originally disliked it.", ["wiki_pele"], ["s12_nick", "s13_dislike"]),
 ("c10", "Played for amateur teams Sete de Setembro, Canto do Rio, São Paulinho.", ["wiki_pele"], ["s14_teams"]),
 ("c11", "Led Bauru Atlético Clube juniors, coached by Waldemar de Brito, to two São Paulo state youth championships.", ["wiki_pele"], ["s15_brito", "s16_youth"]),
 ("c12", "In 1956 de Brito took him to Santos and told directors he would be the greatest football player in the world.", ["wiki_pele"], ["s17_santos", "s18_promise"]),
 ("c13", "Signed a professional contract with Santos in 1956 at 15.", ["wiki_pele"], ["s19_contract"]),
 ("c14", "Debut 7 September 1956, scored his first goal in a 7–1 win.", ["wiki_pele"], ["s20_debut"]),
 ("c15", "Top scorer in the league in the 1957 season at 16.", ["wiki_pele"], ["s21_topscorer"]),
 ("c16", "Called up to Brazil ten months after turning professional.", ["wiki_pele"], ["s22_callup"]),
 ("c17", "International debut 7 July 1957 at the Maracanã vs Argentina, lost 1–2, scored Brazil's goal; youngest scorer for his country at 16.", ["wiki_pele"], ["s23_argentina", "s24_youngest"]),
 ("c18", "Arrived at the 1958 World Cup with a knee injury; teammates insisted on his selection.", ["wiki_pele"], ["s26_injury", "s27_mates"]),
 ("c19", "First World Cup match vs USSR in the third group game; Brazil won 2–0.", ["wiki_pele"], ["s28_ussr"]),
 ("c20", "Scored the only goal vs Wales in the quarter-final, youngest World Cup goalscorer.", ["wiki_pele"], ["s29_wales", "s30_record"]),
 ("c21", "Hat-trick vs France in the semi-final, Brazil won 5–2.", ["wiki_pele"], ["s31_france"]),
 ("c22", "Final: Sweden scored first, Vavá scored twice, Pelé's flick over a defender and volley, Zagallo scored, Sweden pulled one back, Pelé's late header made it 5–2.", ["wiki_final"], ["s32_final", "s33_vava", "s34_volley", "s35_zagallo", "s36_header"]),
 ("c23", "Brazil's first World Cup title.", ["wiki_final"], ["s37_champions"]),
 ("c24", "Six goals in four matches; named best young player of the tournament.", ["wiki_pele"], ["s38_best"]),
]
doc = {"schema_version": "1.0", "episode_id": "pele-1958", "language": "az",
       "title": "Pele: corab topdan dünya kubokuna | 17 yaşında çempion",
       "question": "Corab topla oynayan uşaq 17 yaşında necə dünya çempionu oldu?",
       "palette": pilot["palette"], "thumbnail": {"text": "17 yaşında çempion", "numeral": "17", "hero": "pele_final", "color": "red"},
       "lexicon": {"Canto": "Kanto", "do": "du", "Rio": "Riu", "São": "San", "Paulinho": "Paulinyo", "Setembro": "Setembru", "Minas-Jerays": "Minas Jerays",
                   "Atlétiko": "Atletiko", "Solna": "Solna", "Rasunda": "Rasunda", "Vava": "Vava", "Zagalo": "Zaqalo", "SSRİ": "es es er i"},
       "cast": cast, "sources": srcs,
       "claims": [{"id": i, "text": t, "sources": s, "scenes": sc} for i, t, s, sc in claims], "scenes": scenes}
Path("episodes/pele-full/scenes.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
words = sum(len(s["narration"]["text"].split()) for s in scenes)
print("scenes", len(scenes), "words", words)

# ---- longer narration (5–7 minute target); every added sentence is covered by a claim below
NEW = {
 "s01_date": "29 iyun 1958-ci il. İsveç, Solna şəhəri, Rasunda stadionu. Tribunalar ağzına qədər doludur. Bu gün burada dünya çempionatının finalı oynanacaq.",
 "s02_teams": "Meydanda ev sahibi İsveç və mənim komandam Braziliya var. İki komandanın da forması sarı olduğu üçün bu gün biz mavi forma geyinmişik.",
 "s03_age": "Mənim cəmi 17 yaşım var. Bu, həyatımın ilk dünya çempionatıdır.",
 "s04_goals": "Və bu finalda iki qol vuracağam. Bəs Bauru küçələrində corab topla oynayan bir uşaq bura necə gəlib çıxdı?",
 "s05_back": "Gəlin, hər şeyə əvvəldən baxaq. Hekayəm on yeddi il əvvəl, Braziliyanın kiçik bir şəhərində başlayır.",
 "s06_born": "Mən 1940-cı ilin 23 oktyabrında Braziliyada, Minas-Jerays ştatının Três Corações şəhərində doğulmuşam. Tam adım Edson Arantes du Nasimentudur.",
 "s07_name": "Valideynlərim mənə Edson adını verdilər. Bu ad amerikalı ixtiraçı Tomas Edisonun şərəfinə qoyulmuşdu. Ailədə isə məni Diko çağırırdılar.",
 "s08_father": "Bizim evdə ilk futbolçu mən deyildim. Atam Dondinyo da futbolçu idi. Anamın adı isə Selesta idi.",
 "s09_move": "Mən hələ balaca ikən ailəmiz San-Paulu ştatındakı Bauru şəhərinə köçdü. Uşaqlığım məhz orada keçdi.",
 "s10_poor": "Bauruda kasıb yaşayırdıq. Pul qazanmaq üçün mən də uşaq yaşlarımdan işləməli olurdum.",
 "s14_teams": "Bauruda bir neçə həvəskar komandada oynadım: Sete de Setembro, Canto do Rio və São Paulinho. Hər yeni komanda mənim üçün yeni bir məktəb idi.",
 "s16_youth": "Onunla birlikdə San-Paulu ştatının gənclər çempionatını iki dəfə qazandıq. Valdemar de Brito məndə böyük futbolçu görürdü.",
 "s17_santos": "1956-cı ildə Valdemar de Brito məni Bauru şəhərindən okean sahilindəki Santosa apardı. Orada eyni adlı futbol klubu var idi.",
 "s21_topscorer": "Növbəti mövsüm, cəmi 16 yaşında, əsas heyətdə oynamağa başladım və liqada ən çox qol vuran oyunçu oldum.",
 "s25_sweden": "1958-ci ildə dünya çempionatı üçün İsveçə yollandıq. Komandamızda Didi, Qarrinça və Vava kimi ustad oyunçular vardı.",
 "s27_mates": "İlk iki oyunda meydana çıxmadım. Sonra komanda yoldaşlarım məşqçidən məni oyuna buraxmağı xahiş etdilər.",
 "s29_wales": "Dörddəbir finalda Uelsə qarşı çətin oyun oldu. Oyunun yeganə qolunu mən vurdum və biz yarımfinala çıxdıq.",
 "s31_france": "Yarımfinalda Fransaya qarşı oynadıq. Onların hücumçusu Jüst Fonten həmin turnirdə on üç qol vurmuşdu. Amma bu oyunda mən üç qol vurdum və biz 5:2 qalib gəldik.",
 "s32_final": "Və nəhayət, final. Ev sahibi İsveç oyunun dördüncü dəqiqəsində hesabı açdı.",
 "s37_champions": "Final fiti çalındı. Braziliya tarixində ilk dəfə dünya çempionu oldu.",
 "s38_best": "Turnirdə dörd oyunda altı qol vurdum və turnirin ən yaxşı gənc oyunçusu seçildim. Turnirin ən yaxşı oyunçusu isə komanda yoldaşım Didi oldu.",
 "s39_timeline": "Doğulduğum şəhərdən dünya kubokuna qədər yol cəmi on yeddi il çəkdi. Bauru, Santos, milli komanda və nəhayət İsveç.",
 "s41_end": "Mən Peleyəm. Bu, mənim ilk dünya çempionatımın hekayəsi idi. Amma futbolda yolum hələ yenicə başlayırdı.",
}
for s in doc["scenes"]:
    if s["id"] in NEW:
        s["narration"]["text"] = NEW[s["id"]]
# extra actions for the added sentences
def add(sid, *acts):
    next(s for s in doc["scenes"] if s["id"] == sid)["actions"].extend(acts)
add("s05_back", A("timeline_mark", "tl", "kiçik", year=1940, label="BAŞLANĞIC"))
next(s for s in doc["scenes"] if s["id"] == "s05_back")["actions"] = [A("pop_in", "tl", "Gəlin"), A("timeline_mark", "tl", "kiçik", year=1940, label="BAŞLANĞIC")]
for s in doc["scenes"]:
    if s["id"] == "s06_born":
        s["elements"].append(txt("full", "EDSON ARANTES DO NASCIMENTO", "tag", 1150, 860))
        s["actions"].append(A("pop_in", "full", "Tam"))
    if s["id"] == "s10_poor":
        s["elements"].append(prop("box", "shoe_box", 1250, 930, scale=0.8))
        s["actions"] = [A("enter", "kid", start, **{"from": "left"}), A("pop_in", "poor", "kasıb"), A("expression", "kid", "kasıb", expression="sad"),
                        A("pop_out", "poor", "Pul"), A("expression", "kid", "işləməli", expression="determined")]
        s["elements"] = [e for e in s["elements"] if e["id"] != "box"]
    if s["id"] == "s20_debut":
        s["actions"][0]["at"]["occurrence"] = 1
    if s["id"] == "s25_sweden":
        s["elements"].append(txt("stars", "DİDİ · QARRİNÇA · VAVA", "tag", 1200, 860))
        s["actions"].append(A("pop_in", "stars", "Didi"))
    if s["id"] == "s27_mates":
        s["actions"].insert(0, A("expression", "teen", "çıxmadım", expression="sad"))
    if s["id"] == "s31_france":
        s["elements"].append(txt("font", "FONTEN · 13 QOL", "tag", 1400, 420))
        s["actions"].insert(0, A("pop_in", "font", "Fonten"))
        s["actions"].insert(1, A("pop_out", "font", {"word": "Amma"}))
    if s["id"] == "s38_best":
        s["elements"].append(txt("didi", "DİDİ: ƏN YAXŞI OYUNÇU", "tag", 1250, 860))
        s["actions"].append(A("pop_in", "didi", "Didi"))
    if s["id"] == "s39_timeline":
        s["actions"].append(A("timeline_mark", "tl", "milli", year=1957, label="MİLLİ"))
doc["lexicon"].update({"Nasimentudur": "Nasimentudur", "Jüst": "Jüst", "Fonten": "Fonten", "Qarrinça": "Qarrinça"})
doc["claims"] += [
 {"id": "c25", "text": "Full name Edson Arantes do Nascimento.", "sources": ["wiki_pele"], "scenes": ["s06_born"]},
 {"id": "c26", "text": "As a child he worked to earn money for the family (tea shops/servant work).", "sources": ["wiki_pele"], "scenes": ["s10_poor"]},
 {"id": "c27", "text": "Santos is a coastal city; Santos FC is based there.", "sources": ["wiki_pele"], "scenes": ["s17_santos"]},
 {"id": "c28", "text": "Became a starter for Santos in 1957.", "sources": ["wiki_pele"], "scenes": ["s21_topscorer"]},
 {"id": "c29", "text": "Brazil's 1958 squad included Didi, Garrincha and Vavá; Didi was named best player of the tournament.", "sources": ["wiki_final"], "scenes": ["s25_sweden", "s38_best"]},
 {"id": "c30", "text": "Pelé did not play Brazil's first two matches of the 1958 tournament.", "sources": ["wiki_pele"], "scenes": ["s27_mates"]},
 {"id": "c31", "text": "Just Fontaine (France) scored 13 goals at the 1958 World Cup.", "sources": ["wiki_final"], "scenes": ["s31_france"]},
 {"id": "c32", "text": "Sweden opened the scoring in the 4th minute of the final; both teams wore yellow, so Brazil changed to blue.", "sources": ["wiki_final"], "scenes": ["s32_final", "s02_teams"]},
]
Path("episodes/pele-full/scenes.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
print("words", sum(len(s["narration"]["text"].split()) for s in doc["scenes"]))
for s in doc["scenes"]:
    for a in s["actions"]:
        if s["id"] == "s08_father" and a["at"].get("word") == "futbolçu":
            a["at"]["occurrence"] = 2
        if s["id"] == "s31_france" and a["at"].get("word") == "üç":
            a["at"]["occurrence"] = 2
Path("episodes/pele-full/scenes.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
# ---- review fixes after watching the first full render
for s in doc["scenes"]:
    for e in s["elements"]:
        if s["id"] == "s07_name" and e["id"] == "edison": e["x"], e["y"] = 870, 470
        if s["id"] == "s04_goals" and e["id"] == "q": e["x"], e["y"] = 1450, 320
    if s["id"] == "s25_sweden":
        s["elements"][0]["params"]["bbox"] = [-80, -40, 40, 76]
    if s["id"] in ("s29_wales", "s34_volley"):
        s["elements"] += [ch("pele", "pele_final", 640, True, speaker=True, scale=0.55), ch("def1", "swede", 1380, True, facing="left", scale=0.55)]
        s["elements"] = [e for e in s["elements"] if e["id"] != "def"]
        for e in s["elements"]:
            if e["id"] == "pele": e["y"] = 820
            if e["id"] == "def1": e["y"] = 800
        s["actions"] = [a for a in s["actions"] if a["target"] != "def"]
        s["actions"].append(A("pose", "pele", {"word": "vurdum"}, pose="kick"))
        if s["id"] == "s34_volley":
            s["elements"][-1]["params"] = {"tag": "MÜDAFİƏÇİ"}
    if s["id"] == "s40_then_now":
        for a in s["actions"]:
            if a["target"] == "pele" and a["do"] == "enter": a["at"] = {"word": "tanıdığı"}
Path("episodes/pele-full/scenes.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2))
