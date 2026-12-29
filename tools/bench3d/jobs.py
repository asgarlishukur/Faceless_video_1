import json,sys
sys.path.insert(0,'.')
from pathlib import Path
from studio.render import three_d
from studio.render.engine import SceneTiming
from studio.text_norm import tokenize
doc=json.load(open('episodes/mata-hari/scenes.json'))
for sc in doc['scenes']:
    if sc['id'].split('_')[0] in ('s01','s24','s28','s13','s56','s42'):
        toks=tokenize(sc["narration"]["text"]);w=[{"text":t.text,"start":.35+i*.42,"end":.7+i*.42} for i,t in enumerate(toks)]
        p=Path('/tmp/w/j')/sc['id'].split('_')[0];p.mkdir(parents=True,exist_ok=True)
        (p/'job.json').write_text(json.dumps(three_d.job(doc,sc,SceneTiming(duration=.75+len(toks)*.42,words=w),True)))
