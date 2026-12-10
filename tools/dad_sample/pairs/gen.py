import json
def dark(c, f=.78):
    c=c.lstrip('#'); r,g,b=[int(c[i:i+2],16) for i in (0,2,4)]
    return '#%02x%02x%02x'%(int(r*f),int(g*f),int(b*f))

def head(cx, cy, r, p, look=(0,0), kid=False):
    s=p['skin']; h=p['hair']; o=[]
    o.append(f'<ellipse cx="{cx-r*.98}" cy="{cy+r*.1}" rx="{r*.16}" ry="{r*.24}" fill="{dark(s,.9)}"/><ellipse cx="{cx+r*.98}" cy="{cy+r*.1}" rx="{r*.16}" ry="{r*.24}" fill="{dark(s,.9)}"/>')
    hs=p.get('hairstyle')
    if hs=='curly':
        for a,b,rr in [(-.8,-.5,.42),(-.4,-.85,.45),(.1,-.95,.45),(.55,-.8,.45),(.85,-.45,.4),(-.95,-.05,.3),(.97,-.05,.3)]:
            o.append(f'<circle cx="{cx+a*r}" cy="{cy+b*r}" r="{rr*r}" fill="{h}"/>')
    if hs=='long_back':
        o.append(f'<path d="M{cx-r*1.02} {cy} Q{cx-r*1.1} {cy-r*1.15} {cx} {cy-r*1.12} Q{cx+r*1.1} {cy-r*1.15} {cx+r*1.02} {cy} V{cy+r*.35} H{cx-r*1.02}Z" fill="{h}"/>')
    o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{r}" ry="{r*(1.02 if kid else 1.1)}" fill="{s}"/>')
    # cheeks
    o.append(f'<circle cx="{cx-r*.55}" cy="{cy+r*.3}" r="{r*.16}" fill="#E8826B" opacity=".35"/><circle cx="{cx+r*.55}" cy="{cy+r*.3}" r="{r*.16}" fill="#E8826B" opacity=".35"/>')
    if hs=='short':
        o.append(f'<path d="M{cx-r*.98} {cy-r*.05} Q{cx-r*1.05} {cy-r*1.15} {cx} {cy-r*1.13} Q{cx+r*1.05} {cy-r*1.15} {cx+r*.98} {cy-r*.05} Q{cx+r*.85} {cy-r*.6} {cx+r*.3} {cy-r*.62} Q{cx-r*.2} {cy-r*.45} {cx-r*.6} {cy-r*.6} Q{cx-r*.9} {cy-r*.5} {cx-r*.98} {cy-r*.05}Z" fill="{h}"/>')
    elif hs=='side':
        o.append(f'<path d="M{cx-r*.98} {cy-r*.0} Q{cx-r*1.08} {cy-r*1.2} {cx+r*.1} {cy-r*1.15} Q{cx+r*1.05} {cy-r*1.1} {cx+r*.98} {cy-r*.1} Q{cx+r*.9} {cy-r*.55} {cx+r*.6} {cy-r*.7} Q{cx-r*.1} {cy-r*.75} {cx-r*.35} {cy-r*.5} Q{cx-r*.75} {cy-r*.75} {cx-r*.98} {cy}Z" fill="{h}"/>')
    elif hs=='messy':
        o.append(f'<path d="M{cx-r*1.0} {cy-r*.1} L{cx-r*1.15} {cy-r*.7} L{cx-r*.75} {cy-r*.85} L{cx-r*.7} {cy-r*1.25} L{cx-r*.25} {cy-r*1.05} L{cx} {cy-r*1.35} L{cx+r*.3} {cy-r*1.05} L{cx+r*.75} {cy-r*1.2} L{cx+r*.75} {cy-r*.8} L{cx+r*1.15} {cy-r*.7} L{cx+r*1.0} {cy-r*.1} Q{cx+r*.6} {cy-r*.6} {cx} {cy-r*.55} Q{cx-r*.6} {cy-r*.6} {cx-r*1.0} {cy-r*.1}Z" fill="{h}"/>')
    elif hs=='bald':
        o.append(f'<ellipse cx="{cx-r*.3}" cy="{cy-r*.7}" rx="{r*.3}" ry="{r*.12}" fill="#fff" opacity=".3"/>')
        o.append(f'<path d="M{cx-r*.99} {cy+r*.05} Q{cx-r*1.0} {cy-r*.4} {cx-r*.85} {cy-r*.5} L{cx-r*.8} {cy+r*.05}Z M{cx+r*.99} {cy+r*.05} Q{cx+r*1.0} {cy-r*.4} {cx+r*.85} {cy-r*.5} L{cx+r*.8} {cy+r*.05}Z" fill="{h}"/>')
    elif hs=='curly':
        o.append(f'<path d="M{cx-r*.9} {cy-r*.3} Q{cx} {cy-r*.8} {cx+r*.9} {cy-r*.3} Q{cx+r*.6} {cy-r*.65} {cx} {cy-r*.62} Q{cx-r*.6} {cy-r*.65} {cx-r*.9} {cy-r*.3}Z" fill="{h}"/>')
    elif hs=='long_back':
        o.append(f'<path d="M{cx-r*1.0} {cy-r*.1} Q{cx-r*1.0} {cy-r*1.15} {cx} {cy-r*1.12} Q{cx+r*1.0} {cy-r*1.15} {cx+r*1.0} {cy-r*.1} Q{cx+r*.4} {cy-r*.9} {cx-r*1.0} {cy-r*.1}Z" fill="{h}"/>')
    if p.get('cap'):
        c=p['cap']
        o.append(f'<path d="M{cx-r*1.02} {cy-r*.25} Q{cx-r*1.0} {cy-r*1.2} {cx} {cy-r*1.18} Q{cx+r*1.0} {cy-r*1.2} {cx+r*1.02} {cy-r*.25}Z" fill="{c}"/><path d="M{cx-r*.3} {cy-r*.3} Q{cx+r*.6} {cy-r*.5} {cx+r*1.55} {cy-r*.2} Q{cx+r*1.2} {cy-r*.05} {cx-r*.2} {cy-r*.2}Z" fill="{dark(c)}"/><circle cx="{cx}" cy="{cy-r*1.15}" r="{r*.08}" fill="{dark(c)}"/>')
    if p.get('beanie'):
        c=p['beanie']
        o.append(f'<path d="M{cx-r*1.0} {cy-r*.35} Q{cx-r*1.0} {cy-r*1.3} {cx} {cy-r*1.3} Q{cx+r*1.0} {cy-r*1.3} {cx+r*1.0} {cy-r*.35}Z" fill="{c}"/><rect x="{cx-r*1.05}" y="{cy-r*.55}" width="{r*2.1}" height="{r*.3}" rx="{r*.12}" fill="{dark(c)}"/>')
    lx,ly=look; ey=cy+r*.05
    for sx in (-1,1):
        ex=cx+sx*r*.36
        if p.get('happy_eyes'):
            o.append(f'<path d="M{ex-r*.13} {ey+r*.03} Q{ex} {ey-r*.13} {ex+r*.13} {ey+r*.03}" stroke="#2A1A10" stroke-width="{r*.07}" fill="none" stroke-linecap="round"/>')
        else:
            o.append(f'<ellipse cx="{ex+lx*r*.05}" cy="{ey+ly*r*.05}" rx="{r*.085}" ry="{r*.11}" fill="#2A1A10"/><circle cx="{ex+lx*r*.05+r*.03}" cy="{ey+ly*r*.05-r*.04}" r="{r*.03}" fill="#fff"/>')
        bc=p.get('brow', h if hs!='bald' else p.get('beard_c', '#4A3426'))
        o.append(f'<path d="M{ex-r*.15} {ey-r*.25+(r*.02 if sx<0 else 0)} Q{ex} {ey-r*.33} {ex+r*.15} {ey-r*.25}" stroke="{bc}" stroke-width="{r*.075}" fill="none" stroke-linecap="round"/>')
    if p.get('wrinkles'):
        o.append(f'<path d="M{cx-r*.62} {ey+r*.05} l-{r*.1} -{r*.05} M{cx-r*.62} {ey+r*.12} l-{r*.1} {r*.02} M{cx+r*.62} {ey+r*.05} l{r*.1} -{r*.05} M{cx+r*.62} {ey+r*.12} l{r*.1} {r*.02}" stroke="{dark(s,.75)}" stroke-width="{r*.03}" stroke-linecap="round"/>')
    o.append(f'<path d="M{cx} {cy+r*.12} Q{cx-r*.1} {cy+r*.32} {cx+r*.02} {cy+r*.35}" stroke="{dark(s,.8)}" stroke-width="{r*.06}" fill="none" stroke-linecap="round"/>')
    b=p.get('beard'); bcol=p.get('beard_c','#4A3426')
    if b=='full':
        o.append(f'<path d="M{cx-r*.98} {cy+r*.0} Q{cx-r*.95} {cy+r*1.25} {cx} {cy+r*1.35} Q{cx+r*.95} {cy+r*1.25} {cx+r*.98} {cy} Q{cx+r*.75} {cy+r*.45} {cx+r*.35} {cy+r*.42} Q{cx} {cy+r*.35} {cx-r*.35} {cy+r*.42} Q{cx-r*.75} {cy+r*.45} {cx-r*.98} {cy}Z" fill="{bcol}"/>')
    elif b=='short':
        o.append(f'<path d="M{cx-r*.95} {cy+r*.1} Q{cx-r*.85} {cy+r*1.05} {cx} {cy+r*1.12} Q{cx+r*.85} {cy+r*1.05} {cx+r*.95} {cy+r*.1} Q{cx+r*.7} {cy+r*.5} {cx+r*.3} {cy+r*.47} Q{cx} {cy+r*.42} {cx-r*.3} {cy+r*.47} Q{cx-r*.7} {cy+r*.5} {cx-r*.95} {cy+r*.1}Z" fill="{bcol}"/>')
    elif b=='stubble':
        o.append(f'<path d="M{cx-r*.92} {cy+r*.2} Q{cx-r*.8} {cy+r*1.05} {cx} {cy+r*1.1} Q{cx+r*.8} {cy+r*1.05} {cx+r*.92} {cy+r*.2} Q{cx+r*.5} {cy+r*.55} {cx} {cy+r*.5} Q{cx-r*.5} {cy+r*.55} {cx-r*.92} {cy+r*.2}Z" fill="{bcol}" opacity=".35"/>')
    mo=p.get('mustache')
    if mo or b in ('full','short'):
        o.append(f'<path d="M{cx-r*.42} {cy+r*.55} Q{cx-r*.2} {cy+r*.38} {cx} {cy+r*.47} Q{cx+r*.2} {cy+r*.38} {cx+r*.42} {cy+r*.55} Q{cx+r*.2} {cy+r*.53} {cx} {cy+r*.58} Q{cx-r*.2} {cy+r*.53} {cx-r*.42} {cy+r*.55}Z" fill="{dark(bcol,.85) if b else bcol}"/>')
    # smile
    my=cy+r*.62
    if kid:
        o.append(f'<path d="M{cx-r*.25} {my-r*.05} Q{cx} {my+r*.25} {cx+r*.25} {my-r*.05}Z" fill="#7A2E22"/><path d="M{cx-r*.15} {my+r*.07} Q{cx} {my+r*.2} {cx+r*.15} {my+r*.07}" fill="#E8826B"/>')
    else:
        o.append(f'<path d="M{cx-r*.22} {my} Q{cx} {my+r*.17} {cx+r*.22} {my}" stroke="#5A2A1C" stroke-width="{r*.06}" fill="none" stroke-linecap="round"/>')
    if p.get('glasses'):
        g=p['glasses']
        o.append(f'<g fill="none" stroke="{g}" stroke-width="{r*.06}"><circle cx="{cx-r*.36}" cy="{ey}" r="{r*.24}"/><circle cx="{cx+r*.36}" cy="{ey}" r="{r*.24}"/><path d="M{cx-r*.12} {ey} H{cx+r*.12} M{cx-r*.6} {ey} L{cx-r*.95} {ey-r*.05} M{cx+r*.6} {ey} L{cx+r*.95} {ey-r*.05}"/></g>')
    if p.get('headphones'):
        c=p['headphones']
        o.append(f'<path d="M{cx-r*1.0} {cy+r*.1} Q{cx-r*1.1} {cy+r*1.0} {cx-r*.3} {cy+r*1.15}" stroke="{c}" stroke-width="{r*.12}" fill="none"/><rect x="{cx-r*1.22}" y="{cy-r*.1}" width="{r*.35}" height="{r*.5}" rx="{r*.14}" fill="{c}"/><rect x="{cx+r*.87}" y="{cy-r*.1}" width="{r*.35}" height="{r*.5}" rx="{r*.14}" fill="{c}"/>')
    return ''.join(o)

def person(cx, top, scale, p, look, kid=False, arm_to=None, extra=''):
    r=95*scale if not kid else 92*scale
    hy=top+r
    sk=p['skin']; sh=p['shirt']; pa=p['pants']; o=[]
    W=150*scale if not kid else 105*scale
    by=hy+r*(1.05 if kid else 1.15); bh=(330 if not kid else 210)*scale
    leg=(250 if not kid else 165)*scale
    # legs
    o.append(f'<rect x="{cx-W*.75}" y="{by+bh-30}" width="{W*.68}" height="{leg}" rx="{W*.25}" fill="{pa}"/><rect x="{cx+W*.07}" y="{by+bh-30}" width="{W*.68}" height="{leg}" rx="{W*.25}" fill="{pa}"/>')
    sc=p.get('shoes','#3B2A20')
    o.append(f'<rect x="{cx-W*.85}" y="{by+bh+leg-60*scale}" width="{W*.82}" height="{36*scale}" rx="{16*scale}" fill="{sc}"/><rect x="{cx+W*.03}" y="{by+bh+leg-60*scale}" width="{W*.82}" height="{36*scale}" rx="{16*scale}" fill="{sc}"/>')
    # neck
    o.append(f'<rect x="{cx-r*.3}" y="{hy+r*.7}" width="{r*.6}" height="{r*.5}" fill="{dark(sk,.88)}"/>')
    # left arm (hanging or holding)
    o.append(f'<path d="M{cx-W*.95} {by+40*scale} Q{cx-W*1.3} {by+bh*.5} {cx-W*1.15} {by+bh*.9}" stroke="{p.get("sleeve",sh)}" stroke-width="{62*scale if not kid else 48*scale}" fill="none" stroke-linecap="round"/><circle cx="{cx-W*1.15}" cy="{by+bh*.9+22*scale}" r="{28*scale if not kid else 22*scale}" fill="{sk}"/>')
    # torso
    o.append(f'<path d="M{cx-W} {by+bh} L{cx-W*1.05} {by+50*scale} Q{cx-W} {by} {cx-W*.5} {by-4} H{cx+W*.5} Q{cx+W} {by} {cx+W*1.05} {by+50*scale} L{cx+W} {by+bh}Z" fill="{sh}"/>')
    if p.get('plaid'):
        pc=p['plaid']
        for i in range(-2,3):
            o.append(f'<path d="M{cx+i*W*.42} {by} V{by+bh}" stroke="{pc}" stroke-width="{12*scale}" opacity=".6"/>')
        for j in range(1,4):
            o.append(f'<path d="M{cx-W*1.03} {by+j*bh/4} H{cx+W*1.03}" stroke="{pc}" stroke-width="{12*scale}" opacity=".6"/>')
    if p.get('stripes'):
        for j in range(1,5):
            o.append(f'<path d="M{cx-W*1.03} {by+j*bh/5} H{cx+W*1.03}" stroke="{p["stripes"]}" stroke-width="{14*scale}"/>')
    if p.get('vest'):
        v=p['vest']
        o.append(f'<path d="M{cx-W*.95} {by+bh} L{cx-W*1.0} {by+50*scale} Q{cx-W*.9} {by+5} {cx-W*.45} {by} L{cx} {by+bh*.45} L{cx+W*.45} {by} Q{cx+W*.9} {by+5} {cx+W*1.0} {by+50*scale} L{cx+W*.95} {by+bh}Z" fill="{v}"/>')
        for k in range(3): o.append(f'<circle cx="{cx}" cy="{by+bh*(.55+k*.15)}" r="{7*scale}" fill="{dark(v,.6)}"/>')
    if p.get('overalls'):
        v=p['overalls']
        o.append(f'<path d="M{cx-W*.7} {by+bh*.35} H{cx+W*.7} V{by+bh} H{cx-W*.7}Z" fill="{v}"/><path d="M{cx-W*.6} {by+bh*.35} L{cx-W*.55} {by} M{cx+W*.6} {by+bh*.35} L{cx+W*.55} {by}" stroke="{v}" stroke-width="{24*scale}"/><rect x="{cx-W*.3}" y="{by+bh*.48}" width="{W*.6}" height="{bh*.2}" rx="6" fill="{dark(v,.85)}"/>')
    if p.get('hoodie'):
        o.append(f'<path d="M{cx-W*.55} {by+2} Q{cx} {by+70*scale} {cx+W*.55} {by+2}" stroke="{dark(sh,.8)}" stroke-width="{26*scale}" fill="none"/><path d="M{cx-W*.15} {by+40*scale} v{70*scale} M{cx+W*.15} {by+40*scale} v{70*scale}" stroke="#F2F2F2" stroke-width="{6*scale}" stroke-linecap="round"/><path d="M{cx-W*.55} {by+bh*.6} H{cx+W*.55} V{by+bh*.88} H{cx-W*.55}Z" fill="{dark(sh,.88)}"/>')
    if p.get('collar'):
        o.append(f'<path d="M{cx-W*.45} {by} L{cx} {by+55*scale} L{cx+W*.45} {by} L{cx+W*.2} {by+5} L{cx} {by+30*scale} L{cx-W*.2} {by+5}Z" fill="{p["collar"]}"/>')
    # right arm to target
    if arm_to:
        tx,ty=arm_to
        o.append(f'<path d="M{cx+W*.95} {by+40*scale} Q{cx+W*1.5} {by+bh*.45} {tx} {ty}" stroke="{p.get("sleeve",sh)}" stroke-width="{62*scale}" fill="none" stroke-linecap="round"/><ellipse cx="{tx+8}" cy="{ty+4}" rx="{34*scale}" ry="{26*scale}" fill="{sk}"/>')
    else:
        o.append(f'<path d="M{cx+W*.95} {by+40*scale} Q{cx+W*1.3} {by+bh*.5} {cx+W*1.15} {by+bh*.9}" stroke="{p.get("sleeve",sh)}" stroke-width="{62*scale if not kid else 48*scale}" fill="none" stroke-linecap="round"/><circle cx="{cx+W*1.15}" cy="{by+bh*.9+22*scale}" r="{28*scale if not kid else 22*scale}" fill="{sk}"/>')
    o.append(head(cx, hy, r, p, look, kid))
    o.append(extra)
    return ''.join(o), (cx, by)

PAIRS = json.load(open('pairs.json'))
def scene(i, pr):
    bg1,bg2=pr['bg']
    d,k=pr['dad'],pr['son']
    dx=1060; kx=1430
    kidsvg,(kcx,kby)=person(kx, 470, 1.0, k, (-1,-1.2), kid=True)
    dadsvg,_=person(dx, 245, 1.0, d, (1,.6), arm_to=(kx-85, kby+18))
    # draw dad first, then kid, then dad's hand again on top of kid's shoulder
    hand=f'<ellipse cx="{kx-78}" cy="{kby+24}" rx="34" ry="26" fill="{d["skin"]}"/>'
    floor=f'<ellipse cx="1220" cy="1010" rx="560" ry="40" fill="#000" opacity=".12"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">
<defs><radialGradient id="bg" cx=".5" cy=".4" r=".8"><stop offset="0" stop-color="{bg1}"/><stop offset="1" stop-color="{bg2}"/></radialGradient></defs>
<rect width="1920" height="1080" fill="url(#bg)"/><circle cx="1220" cy="520" r="420" fill="#fff" opacity=".18"/>{floor}
{dadsvg}{kidsvg}{hand}
<g font-family="Baloo"><text x="90" y="150" font-size="96" fill="{pr["ink"]}">{i}</text><text x="90" y="230" font-size="64" fill="{pr["ink"]}">{pr["name"]}</text>
<text x="90" y="290" font-family="Nunito" font-weight="600" font-size="36" fill="{pr["ink"]}" opacity=".8">{pr["dad_desc"]}</text>
<text x="90" y="340" font-family="Nunito" font-weight="600" font-size="36" fill="{pr["ink"]}" opacity=".8">{pr["son_desc"]}</text></g>
</svg>'''

for i,pr in enumerate(PAIRS,1):
    open(f'p{i}.svg','w').write(scene(i,pr))
