import sys, math, json, subprocess
sys.path.insert(0,'.')
import chars
import tie2
from chars import svg, DAD, dark
from gen_lib import head
W,H=1920,1080
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def lerp(a,b,x): return a+(b-a)*x

BADGE=lambda n,title,a: (f'<g opacity="{a}"><circle cx="142" cy="132" r="62" fill="#F5A623"/><text x="142" y="155" font-family="Nunito" font-weight="800" font-size="64" fill="#fff" text-anchor="middle">{n}</text>'
  f'<text x="234" y="120" font-family="Nunito" font-weight="800" font-size="38" fill="#B5650B" stroke="#FFF3E0" stroke-width="6" paint-order="stroke">{n}-{"Cİ" if n in (1,2) else "CÜ"} ADDIM</text>'
  f'<text x="234" y="176" font-family="Nunito" font-weight="800" font-size="54" fill="#3A2416" stroke="#FFF3E0" stroke-width="8" paint-order="stroke">{title}</text></g>')
def pill(txt,a): 
    w=len(txt)*21+110
    return f'<g opacity="{a}"><rect x="80" y="960" width="{w}" height="76" rx="38" fill="#3A2416" opacity=".85"/><circle cx="124" cy="998" r="14" fill="#F5A623"/><text x="156" y="1012" font-family="Nunito" font-weight="600" font-size="38" fill="#fff">{txt}</text></g>'
def bgwarm(): return '<defs><radialGradient id="bg" cx=".5" cy=".4" r=".8"><stop offset="0" stop-color="#FFE6BF"/><stop offset="1" stop-color="#F4B97A"/></radialGradient></defs><rect width="1920" height="1080" fill="url(#bg)"/>'

def blink(t, period=3.7, off=0.0): return ((t+off) % period) < 0.12

# ---------- wide shot: dad holding son
def wide(t, dur, title=None, ties=False, zoom=(1.0,1.1)):
    z=lerp(zoom[0],zoom[1],ease(t/dur))
    wave=25*math.sin(t*6.0) if (t%4)<2.2 else 0
    bob=3*math.sin(t*2.2)
    body=chars.poseA(wave=wave, dblink=blink(t), sblink=blink(t,3.1,1.3), bob=bob, dad_tie=ties, son_tie=ties, cx=1050)
    g=f'<g transform="translate(960 560) scale({z}) translate(-960 -560)"><circle cx="1120" cy="520" r="440" fill="#fff" opacity=".2"/><ellipse cx="1080" cy="1010" rx="420" ry="36" fill="#000" opacity=".12"/>{body}</g>'
    txt=''
    if title:
        a=ease((t-0.4)/0.6)
        txt=f'<g opacity="{a}" font-family="Baloo"><text x="110" y="200" font-size="92" fill="#5A3218">{title[0]}</text><text x="112" y="275" font-family="Nunito" font-weight="800" font-size="44" fill="#B5650B">{title[1]}</text></g>'
    return bgwarm()+g+txt

# ---------- close-up of dad's chest + tie
NECK=(960,330)
def collar():
    # sweater swapped for shirt in close-ups: white shirt + collar, chin with light beard at top
    s=DAD['skin']
    return (f'<rect width="1920" height="1080" fill="#F6D9B0"/>'
      f'<path d="M420 1080 L470 420 Q560 300 760 270 H1160 Q1360 300 1450 420 L1500 1080Z" fill="#F4F4F0"/>'
      f'<rect x="880" y="120" width="160" height="200" fill="{dark(s,.88)}"/>'
      f'<path d="M760 60 Q760 250 960 270 Q1160 250 1160 60 V0 H760Z" fill="{s}"/>'
      f'<path d="M770 120 Q790 260 960 272 Q1130 260 1150 120 Q1080 180 960 184 Q840 180 770 120Z" fill="#3A2A20" opacity=".42"/>'
      f'<path d="M905 200 Q960 232 1015 200" stroke="#5A2A1C" stroke-width="9" fill="none" stroke-linecap="round"/>'
      f'<path d="M960 1080 V330" stroke="#DADAD2" stroke-width="4"/>'
      f'<circle cx="960" cy="560" r="9" fill="#D0D0C8"/><circle cx="960" cy="760" r="9" fill="#D0D0C8"/><circle cx="960" cy="960" r="9" fill="#D0D0C8"/>')
def collar_flaps():
    return ('<path d="M960 330 L800 300 L840 450 Z" fill="#FFFFFF" stroke="#DADAD2" stroke-width="3"/>'
            '<path d="M960 330 L1120 300 L1080 450 Z" fill="#FFFFFF" stroke="#DADAD2" stroke-width="3"/>')
TIE='#2B4C9B'; STR='#F2C14E'
def wide_end(x,y,ang=0,length=640,behind=False):
    c=dark(TIE,.75) if behind else TIE
    pts=f'M-34 0 L34 0 L62 {length-70} L0 {length} L-62 {length-70}Z'
    stripes=''.join(f'<path d="M-{40+i*6} {120+i*130} L{40+i*6} {90+i*130}" stroke="{STR}" stroke-width="12"/>' for i in range(4)) if not behind else ''
    return f'<g transform="translate({x} {y}) rotate({ang})"><path d="{pts}" fill="{c}"/>{stripes}</g>'
def narrow_end(x,y,ang=0,length=420):
    return f'<g transform="translate({x} {y}) rotate({ang})"><path d="M-22 0 L22 0 L34 {length-40} L0 {length} L-34 {length-40}Z" fill="{dark(TIE,.88)}"/></g>'
def neck_band(): return '<path d="M800 300 Q960 360 1120 300" stroke="#1F3A7A" stroke-width="30" fill="none"/>'
def son_inset(t):
    sp=dict(chars.SON); sp['blink']=blink(t,2.9,.5)
    return f'<g><circle cx="1720" cy="880" r="150" fill="#FFF3E0" stroke="#F5A623" stroke-width="10"/><clipPath id="ci"><circle cx="1720" cy="880" r="145"/></clipPath><g clip-path="url(#ci)"><path d="M1620 1060 Q1720 960 1820 1060Z" fill="#E2482E"/>{head(1720, 880+4*math.sin(t*3), 85, sp, (-1,-1), kid=True)}</g></g>'
def arrow(d,prog,len_=900):
    off=len_*(1-prog)
    return f'<path d="{d}" stroke="#F5A623" stroke-width="12" fill="none" stroke-linecap="round" stroke-dasharray="26 18" stroke-dashoffset="0" opacity=".9" style="stroke-dasharray:{len_};stroke-dashoffset:{off}"/>'

def close(step, t, dur):
    z=lerp(1.0,1.06,ease(t/dur))
    o=[collar()]
    if step==1:   # tie drops on neck
        k=ease(t/1.2); dy=lerp(-380,0,k)
        o+= [neck_band() if k>.95 else '', narrow_end(1030,330+dy,-4), wide_end(890,330+dy,4,700), collar_flaps()]
        a=ease((t-1.3)/.4)
        o.append(f'<g opacity="{a}" font-family="Nunito" font-weight="800" font-size="40"><text x="560" y="780" fill="#2B4C9B">Enli uc →</text><text x="1110" y="640" fill="#2B4C9B">← Dar uc</text></g>')
    elif step==2: # cross over then wrap behind
        k1=ease(t/2.0); k2=ease((t-2.4)/2.0)
        ang=lerp(4,-38,k1)  # swing across to the right over narrow
        if k2<=0:
            o+= [neck_band(), narrow_end(1030,330,-4), wide_end(890,330,ang,700), collar_flaps()]
        else:
            ang2=lerp(-38,18,k2)
            o+= [neck_band(), wide_end(890,330,ang2,700,behind=True), narrow_end(1030,330,-4), collar_flaps()]
        o.append(arrow("M700 860 Q900 700 1150 700", ease(t/2.0), 480))
    elif step==3: # up through neck loop, down through front loop
        k=t/dur
        o+= [neck_band(), narrow_end(1000,330,-2)]
        # knot loop
        o.append('<path d="M900 470 Q960 430 1020 470 L1000 560 Q960 580 920 560Z" fill="#1F3A7A"/>')
        if k<.5:
            kk=ease(k/.5); y=lerp(520,120,kk)
            o.append(wide_end(960,y,180,520))
        else:
            kk=ease((k-.5)/.45); y=lerp(80,470,kk)
            o.append(wide_end(960,y,0,lerp(300,620,kk)))
        o.append(collar_flaps())
        o.append(arrow('M960 560 Q1040 300 960 200 Q880 300 960 600 L960 900', ease(k/.95), 1200))
    elif step==4: # slide knot up to collar
        k=ease(t/3.0); ky=lerp(560,345,k)
        o+= [neck_band(), wide_end(960,ky+10,0,700-0*(ky-345))]
        o.append(f'<path d="M920 {ky-30} L1000 {ky-30} L985 {ky+40} L935 {ky+40}Z" fill="#1F3A7A"/>')
        o.append(collar_flaps())
        if k>=1:
            a=ease((t-3.2)/.4)
            o.append(f'<g opacity="{a}"><text x="1250" y="560" font-family="Baloo" font-size="80" fill="#2E8B57">✓ Hazırdır!</text></g>')
    body=''.join(o)
    return f'<g transform="translate(960 540) scale({z}) translate(-960 -540)">{body}</g>'+son_inset(t)

STEPS=[(1,'Boynuna at','Qalstuk'),(2,'Üstündən keçir, arxadan dolandır','Qalstuk'),(3,'Yuxarı çıxart, ilmədən aşağı sal','Qalstuk'),(4,'Düyünü yuxarı çək','Qalstuk')]

def frame(name, t, dur, idx):
    if name=='t1':
        return wide(t,dur,title=('Qalstuk bağlamaq','Atadan oğula · 4 sadə addım'))
    if name=='t5' and t>dur-3.2:
        tt=t-(dur-3.2)
        return wide(tt,3.2,ties=True,zoom=(1.12,1.0))
    step=idx
    cd=dur-3.2 if name=='t5' else dur
    z=lerp(1.42,1.5,ease(t/dur))
    body=f'<g transform="translate(960 560) scale({z}) translate(-960 -600)">'+tie2.frame(step,t,cd)+'</g>'+son_inset(t)
    a=ease((t-.3)/.3)
    return body+BADGE(step,STEPS[step-1][1],a)+pill('Alət: qalstuk, güzgü' if step==1 else 'Yavaş-yavaş, tələsmə', a)

if __name__=='__main__':
    durs=json.loads(sys.argv[1]); fps=int(sys.argv[2]); outdir=sys.argv[3]
    import os; os.makedirs(outdir,exist_ok=True)
    n=0; manifest=[]
    for idx,(name,dur) in enumerate(durs):
        for f in range(int(dur*fps)):
            t=f/fps
            open(f'{outdir}/{n:05d}.svg','w').write(svg(frame(name,t,dur,idx))); n+=1
    print(n,'frames')
