import sys; sys.path.insert(0,'.')
from gen_lib import head, person, dark
DAD={"skin":"#D9A57E","hair":"#1C1410","hairstyle":"short","beard":"light","beard_c":"#3A2A20","brow":"#1C1410","shirt":"#8A9A6E","collar":None,"pants":"#23262B","shoes":"#E8E2D6"}
SON={"skin":"#EDC29E","hair":"#4A2E1E","hairstyle":None,"beanie":"#E0702A","shirt":"#E2482E","pants":"#2F5A3E","shoes":"#D9C3A0"}
def watch(x,y,s=1): return f'<rect x="{x-14*s}" y="{y-10*s}" width="{28*s}" height="{20*s}" rx="5" fill="#C9CED3" stroke="#8C949B" stroke-width="3"/><circle cx="{x}" cy="{y}" r="{7*s}" fill="#5A6E8C"/>'
def bg(c1,c2,shade=False):
    return f'<defs><radialGradient id="bg" cx=".5" cy=".4" r=".8"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></radialGradient><radialGradient id="hl" cx=".35" cy=".3" r=".7"><stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".18"/></radialGradient><filter id="soft"><feDropShadow dx="0" dy="14" stdDeviation="12" flood-opacity=".28"/></filter></defs><rect width="1920" height="1080" fill="url(#bg)"/>'
def svg(body): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">{body}</svg>'
def label(t1,t2,ink):
    return f'<g font-family="Baloo"><text x="90" y="170" font-size="72" fill="{ink}">{t1}</text><text x="90" y="235" font-family="Nunito" font-weight="600" font-size="38" fill="{ink}" opacity=".8">{t2}</text></g>'

# --- Pose A: dad holds toddler on his arm (like the elevator photos)
def poseA(shade=False, wave=0.0, dblink=False, sblink=False, bob=0.0, dad_tie=False, son_tie=False, cx=1150):
    import math
    W=175; top=200+bob; r=100
    d=dict(DAD); d['happy_eyes']=False; d['blink']=dblink
    o=[]
    by=top+2*r+r*.15
    bh=340
    # legs/shoes
    o.append(f'<rect x="{cx-W*.75}" y="{by+bh-30}" width="{W*.68}" height="260" rx="40" fill="{d["pants"]}"/><rect x="{cx+W*.07}" y="{by+bh-30}" width="{W*.68}" height="260" rx="40" fill="{d["pants"]}"/>')
    o.append(f'<rect x="{cx-W*.85}" y="{by+bh+200}" width="{W*.82}" height="38" rx="16" fill="{d["shoes"]}"/><rect x="{cx+W*.03}" y="{by+bh+200}" width="{W*.82}" height="38" rx="16" fill="{d["shoes"]}"/>')
    o.append(f'<rect x="{cx-r*.32}" y="{top+r*1.7}" width="{r*.64}" height="{r*.55}" fill="{dark(d["skin"],.88)}"/>')
    # left (viewer) arm down with watch
    o.append(f'<path d="M{cx-W*.95} {by+40} Q{cx-W*1.35} {by+bh*.5} {cx-W*1.15} {by+bh*.9}" stroke="{d["shirt"]}" stroke-width="72" fill="none" stroke-linecap="round"/><circle cx="{cx-W*1.15}" cy="{by+bh*.9+26}" r="32" fill="{d["skin"]}"/>{watch(cx-W*1.15, by+bh*.9-6)}')
    # torso (broad)
    o.append(f'<path d="M{cx-W} {by+bh} L{cx-W*1.08} {by+55} Q{cx-W} {by} {cx-W*.5} {by-4} H{cx+W*.5} Q{cx+W} {by} {cx+W*1.08} {by+55} L{cx+W} {by+bh}Z" fill="{d["shirt"]}"/>')
    o.append(f'<path d="M{cx-W*.35} {by} Q{cx} {by+40} {cx+W*.35} {by}" stroke="{dark(d["shirt"],.8)}" stroke-width="14" fill="none"/>')
    if shade: o.append(f'<path d="M{cx-W} {by+bh} L{cx-W*1.08} {by+55} Q{cx-W} {by} {cx-W*.5} {by-4} H{cx+W*.5} Q{cx+W} {by} {cx+W*1.08} {by+55} L{cx+W} {by+bh}Z" fill="url(#hl)"/>')
    if dad_tie: o.append(f'<path d="M{cx-40} {by} L{cx} {by+38} L{cx+40} {by}Z" fill="#fff"/><path d="M{cx-16} {by+14} L{cx+16} {by+14} L{cx+10} {by+44} L{cx-10} {by+44}Z M{cx-10} {by+44} L{cx-28} {by+260} L{cx} {by+300} L{cx+28} {by+260} L{cx+10} {by+44}Z" fill="#2B4C9B"/><path d="M{cx-20} {by+120} L{cx+20} {by+100} M{cx-24} {by+180} L{cx+24} {by+160} M{cx-26} {by+240} L{cx+26} {by+220}" stroke="#F2C14E" stroke-width="8"/>')
    o.append(head(cx, top+r, r, d, (1,.3)))
    if shade: o.append(f'<ellipse cx="{cx}" cy="{top+r}" rx="{r}" ry="{r*1.1}" fill="url(#hl)"/>')
    tx=cx+W*1.25; ty=by-40
    t=dict(SON); t['blink']=sblink; tr=80
    # dad right arm goes behind toddler
    o.append(f'<path d="M{cx+W*.95} {by+40} Q{cx+W*1.2} {by+200} {tx-20} {ty+270}" stroke="{d["shirt"]}" stroke-width="72" fill="none" stroke-linecap="round"/>')
    o.append(f'<path d="M{tx-20} {ty+260} Q{tx+40} {ty+295} {tx+95} {ty+245}" stroke="{dark(d["shirt"],.92)}" stroke-width="66" fill="none" stroke-linecap="round"/>')
    # legs dangling
    o.append(f'<path d="M{tx-25} {ty+250} q-5 70 -20 110" stroke="{t["pants"]}" stroke-width="46" fill="none" stroke-linecap="round"/><path d="M{tx+35} {ty+250} q15 60 15 110" stroke="{t["pants"]}" stroke-width="46" fill="none" stroke-linecap="round"/>')
    o.append(f'<ellipse cx="{tx-55}" cy="{ty+368}" rx="34" ry="20" fill="{t["shoes"]}"/><ellipse cx="{tx+62}" cy="{ty+368}" rx="34" ry="20" fill="{t["shoes"]}"/>')
    o.append(f'<path d="M{tx-85} {ty+260} Q{tx-95} {ty+115} {tx-50} {ty+100} H{tx+50} Q{tx+95} {ty+115} {tx+85} {ty+260}Z" fill="{t["shirt"]}"/>')
    o.append(f'<path d="M{tx} {ty+105} V{ty+260}" stroke="{dark(t["shirt"],.75)}" stroke-width="6"/><path d="M{tx-50} {ty+100} Q{tx} {ty+135} {tx+50} {ty+100}" stroke="#2F5A3E" stroke-width="18" fill="none"/>')
    if shade: o.append(f'<path d="M{tx-85} {ty+260} Q{tx-95} {ty+115} {tx-50} {ty+100} H{tx+50} Q{tx+95} {ty+115} {tx+85} {ty+260}Z" fill="url(#hl)"/>')
    # toddler waving arm
    ang=math.radians(-60+wave); ex=tx+70+150*math.cos(ang); ey=ty+140+150*math.sin(ang)
    o.append(f'<path d="M{tx+70} {ty+140} Q{tx+125} {ty+100} {ex} {ey}" stroke="{t["shirt"]}" stroke-width="40" fill="none" stroke-linecap="round"/><circle cx="{ex+4*math.cos(ang)}" cy="{ey+4*math.sin(ang)}" r="22" fill="{t["skin"]}"/>')
    if son_tie: o.append(f'<path d="M{tx} {ty+102} l-14 12 l14 12 l14 -12Z M{tx-9} {ty+122} L{tx} {ty+200} L{tx+9} {ty+122}Z" fill="#2B4C9B"/>')
    o.append(head(tx, ty+10, tr, t, (-1,0), kid=True))
    if shade: o.append(f'<ellipse cx="{tx}" cy="{ty+10}" rx="{tr}" ry="{tr}" fill="url(#hl)"/>')
    # toddler hand on dad's shoulder
    o.append(f'<path d="M{tx-75} {ty+140} Q{tx-110} {ty+120} {cx+W*.85} {by+20}" stroke="{t["shirt"]}" stroke-width="38" fill="none" stroke-linecap="round"/><circle cx="{cx+W*.82}" cy="{by+18}" r="20" fill="{t["skin"]}"/>')
    # dad's hand under toddler
    o.append(f'<ellipse cx="{tx+100}" cy="{ty+238}" rx="34" ry="28" fill="{d["skin"]}"/>')
    g='<g filter="url(#soft)">' if shade else '<g>'
    return g+''.join(o)+'</g>'

# --- Pose B: dad crouching, hugging toddler from behind (like the last photo)
def poseB():
    d=dict(DAD); d['happy_eyes']=True; t=dict(SON); t['beanie']=None; t['hairstyle']='messy'; t['shirt']='#C9D3B4'; t['vest']=None
    cx=1100; o=[]
    r=100; hy=330
    # crouched legs (knees out)
    o.append(f'<path d="M{cx-150} 700 Q{cx-330} 760 {cx-260} 960" stroke="{d["pants"]}" stroke-width="110" fill="none" stroke-linecap="round"/><path d="M{cx+150} 700 Q{cx+330} 760 {cx+260} 960" stroke="{d["pants"]}" stroke-width="110" fill="none" stroke-linecap="round"/>')
    o.append(f'<ellipse cx="{cx-290}" cy="{1000}" rx="70" ry="28" fill="#E8E2D6"/><ellipse cx="{cx+290}" cy="1000" rx="70" ry="28" fill="#E8E2D6"/>')
    # torso
    o.append(f'<path d="M{cx-190} 760 L{cx-200} {hy+r+70} Q{cx-180} {hy+r+20} {cx-90} {hy+r+15} H{cx+90} Q{cx+180} {hy+r+20} {cx+200} {hy+r+70} L{cx+190} 760Z" fill="{d["shirt"]}"/>')
    o.append(f'<rect x="{cx-r*.32}" y="{hy+r*.7}" width="{r*.64}" height="{r*.5}" fill="{dark(d["skin"],.88)}"/>')
    o.append(head(cx+10, hy, r, d, (0,0)))
    # toddler in front
    tx=cx-10; tr=82; thy=560
    o.append(f'<rect x="{tx-60}" y="840" width="52" height="140" rx="24" fill="{t["pants"]}"/><rect x="{tx+8}" y="840" width="52" height="140" rx="24" fill="{t["pants"]}"/>')
    o.append(f'<ellipse cx="{tx-38}" cy="990" rx="40" ry="22" fill="{t["shoes"]}"/><ellipse cx="{tx+38}" cy="990" rx="40" ry="22" fill="{t["shoes"]}"/>')
    o.append(f'<path d="M{tx-100} 860 Q{tx-110} {thy+110} {tx-60} {thy+95} H{tx+60} Q{tx+110} {thy+110} {tx+100} 860Z" fill="#2F5A3E"/>')
    o.append(f'<path d="M{tx-80} 860 Q{tx-90} {thy+115} {tx-45} {thy+98} H{tx+45} Q{tx+90} {thy+115} {tx+80} 860Z" fill="{t["shirt"]}"/><path d="M{tx} {thy+100} V860" stroke="{dark(t["shirt"],.8)}" stroke-width="5"/>')
    o.append(head(tx, thy, tr, t, (0,0), kid=True))
    # dad arms wrapping around toddler + watch
    o.append(f'<path d="M{cx-190} {hy+r+80} Q{cx-250} 760 {tx-30} 800" stroke="{d["shirt"]}" stroke-width="70" fill="none" stroke-linecap="round"/><ellipse cx="{tx-20}" cy="800" rx="36" ry="28" fill="{d["skin"]}"/>')
    o.append(f'<path d="M{cx+190} {hy+r+80} Q{cx+250} 760 {tx+40} 790" stroke="{d["shirt"]}" stroke-width="70" fill="none" stroke-linecap="round"/><ellipse cx="{tx+40}" cy="788" rx="36" ry="28" fill="{d["skin"]}"/>{watch(tx+90, 790)}')
    return '<g>'+''.join(o)+'</g>'

