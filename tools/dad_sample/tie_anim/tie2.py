import math
from chars import DAD, dark
TIE='#2B4C9B'; TIE_D='#1F3A7A'; STR='#F2C14E'; SLEEVE='#8A9A6E'; SKIN=DAD['skin']
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def lerp(a,b,x): return a+(b-a)*x
def lp(p,q,x): return (lerp(p[0],q[0],x),lerp(p[1],q[1],x))
def cub(P,t):
    a,b,c,d=P; u=1-t
    return (u**3*a[0]+3*u*u*t*b[0]+3*u*t*t*c[0]+t**3*d[0], u**3*a[1]+3*u*u*t*b[1]+3*u*t*t*c[1]+t**3*d[1])
def ribbon(P, w0, w1, fill, stripes=False, point=True, n=48):
    pts=[cub(P,i/n) for i in range(n+1)]
    L=[];R=[]
    for i,p in enumerate(pts):
        q=pts[min(i+1,n)]; r=pts[max(i-1,0)]
        dx,dy=q[0]-r[0],q[1]-r[1]; l=math.hypot(dx,dy) or 1
        nx,ny=-dy/l,dx/l; s=i/n
        w=lerp(w0,w1,s)/2
        if point and s>0.9: w*= (1-s)/0.1*0.85+0.15 if s<1 else 0.01
        L.append((p[0]+nx*w,p[1]+ny*w)); R.append((p[0]-nx*w,p[1]-ny*w))
    d='M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in L+R[::-1])+'Z'
    out=f'<path d="{d}" fill="{fill}"/>'
    if stripes:
        for k in (0.3,0.5,0.7):
            i=int(k*n); p=pts[i]; q=pts[i+1]; dx,dy=q[0]-p[0],q[1]-p[1]; l=math.hypot(dx,dy) or 1
            nx,ny=-dy/l,dx/l; w=lerp(w0,w1,k)/2*0.95
            out+=f'<path d="M{p[0]+nx*w-dx/l*10:.1f} {p[1]+ny*w-dy/l*10:.1f} L{p[0]-nx*w+dx/l*10:.1f} {p[1]-ny*w+dy/l*10:.1f}" stroke="{STR}" stroke-width="11"/>'
    return out
def hand(x,y,ang=0, from_=(1,1)):
    # sleeve from bottom corner + mitten hand
    side=1 if x>975 else (-1 if x<945 else from_[0])
    from_=(side,1)
    if abs(x-960)<75: x=960+side*75
    sx=960+side*820; sy=1250
    mx,my=x+side*330,y+260
    return (f'<path d="M{sx} {sy} Q{mx} {my} {x} {y+30}" stroke="{SLEEVE}" stroke-width="104" fill="none" stroke-linecap="round"/>'
            f'<path d="M{sx} {sy} Q{mx} {my} {x} {y+30}" stroke="#6E7D56" stroke-width="90" fill="none" stroke-linecap="round"/><circle cx="{x}" cy="{y+34}" r="50" fill="#5F6D49"/>'
            f'<g transform="translate({x} {y}) rotate({ang})"><ellipse cx="0" cy="0" rx="58" ry="48" fill="{SKIN}"/><ellipse cx="-{from_[0]*44}" cy="-26" rx="22" ry="34" fill="{SKIN}" transform="rotate({-from_[0]*30} -{from_[0]*44} -26)"/>'
            f'<path d="M-30 10 Q0 22 30 10" stroke="{dark(SKIN,.8)}" stroke-width="4" fill="none"/></g>')
def torso():
    s=SKIN
    return (f'<rect width="1920" height="1080" fill="#F6D9B0"/>'
      f'<path d="M380 1080 L430 430 Q520 300 740 260 H1180 Q1400 300 1490 430 L1540 1080Z" fill="{SLEEVE}"/>'
      f'<path d="M740 262 L960 720 L1180 262Z" fill="#F4F4F0"/>'  # shirt in V-neck
      f'<path d="M740 262 L960 720 L1180 262" stroke="{dark(SLEEVE,.8)}" stroke-width="26" fill="none"/>'
      f'<rect x="880" y="120" width="160" height="200" fill="{dark(s,.88)}"/>'
      f'<path d="M760 40 Q760 250 960 270 Q1160 250 1160 40 V0 H760Z" fill="{s}"/>'
      f'<path d="M770 110 Q790 255 960 268 Q1130 255 1150 110 Q1080 175 960 180 Q840 175 770 110Z" fill="#3A2A20" opacity=".42"/>'
      f'<path d="M905 195 Q960 226 1015 195" stroke="#5A2A1C" stroke-width="9" fill="none" stroke-linecap="round"/>')
def collar_flaps(): return ('<path d="M960 335 L812 292 L850 440Z" fill="#FFF" stroke="#DADAD2" stroke-width="3"/><path d="M960 335 L1108 292 L1070 440Z" fill="#FFF" stroke="#DADAD2" stroke-width="3"/>')
NB='<path d="M818 300 Q960 352 1102 300" stroke="#1F3A7A" stroke-width="30" fill="none"/>'
NARROW=lambda y0=340,ytip=930: ribbon([(1015,y0),(1020,y0+180),(1012,ytip-250),(1005,ytip)],44,52,dark(TIE,.9))
def path_point(pts, x):  # poly-bezier through 4 pts, x in 0..1
    return cub(pts, ease(x))

def frame(step, t, dur):
    """step 1..4 maps to narration t2..t5 (close-up part)."""
    o=[torso(), NB]
    if step==1:  # drape and adjust: wide end hangs viewer-left, longer
        k=ease(t/1.1); dy=lerp(-420,0,k)
        o.append(NARROW(340+dy,930+dy))
        tip=(880,1040+dy - 70*ease((t-1.4)/1.2))  # hand pulls it a bit to set length
        o.append(ribbon([(905,340+dy),(900,560+dy),(890,800+dy),tip],64,96,TIE,True))
        o.append(collar_flaps())
        if t>1.1:
            o.append(hand(tip[0]-10,tip[1]-90,10,(-1,1)))
            o.append(hand(1010,850,-8,(1,1)))
            a=ease((t-1.3)/.4)
            o.append(f'<g opacity="{a}" font-family="Nunito" font-weight="800" font-size="40" fill="#1F3A7A" stroke="#F6D9B0" stroke-width="8" paint-order="stroke"><text x="520" y="760">Enli uc →</text><text x="1090" y="620">← Dar uc</text></g>')
        return ''.join(o)
    if step==2:  # B: cross over (0-38%), C: wrap behind to left (38-68%), D: across front to right (68-100%)
        x=t/dur
        o.append(NARROW())
        if x<0.38:
            k=x/0.38
            tip=path_point([(880,970),(900,800),(1150,720),(1180,600)],k)
            o.append(ribbon([(905,340),(915,470),lerp_pt((900,700),(1040,560),k),tip],64,96,TIE,True))
            o.append(collar_flaps()); o.append(hand(tip[0],tip[1]+30,0,(-1,1) if k<.5 else (1,1)))
            o.append(hand(1010,860,-8,(1,1)) if k<.5 else hand(1000,880,-8,(-1,1)))
        elif x<0.68:
            k=(x-0.38)/0.30
            tip=path_point([(1180,600),(1150,700),(820,720),(760,620)],k)
            behind=ribbon([(1000,490),(1060,560),lerp_pt((1060,600),(860,640),k),tip],68,92,TIE_D)
            o.insert(1,behind)  # behind narrow
            o.append(ribbon([(905,340),(925,400),(970,450),(1000,492)],64,70,TIE,False,False))
            o.append(collar_flaps()); o.append(hand(tip[0],tip[1]+30,0,(-1,1)))
            o.append(hand(1000,880,-8,(1,1)))
        else:
            k=(x-0.68)/0.32
            tip=path_point([(760,620),(860,560),(1080,560),(1170,560)],k)
            o.insert(1,ribbon([(1000,490),(1040,560),(860,600),(840,570)],68,72,TIE_D,False,False))
            o.append(ribbon([(905,340),(925,400),(970,450),(1000,492)],64,70,TIE,False,False))
            o.append(ribbon([(830,565),(880,545),lerp_pt((900,560),(1060,555),k),tip],72,84,TIE,True))
            o.append(collar_flaps()); o.append(hand(tip[0],tip[1]+20,0,(1,1)))
            o.append(hand(980,860,-8,(-1,1)))
        return ''.join(o)
    if step==3:  # E: up behind into neck loop (0-48%), F: down through front band (48-100%)
        x=t/dur
        o.append(NARROW())
        o.insert(1,ribbon([(1000,490),(1040,560),(860,600),(840,570)],68,72,TIE_D,False,False))
        knot1=ribbon([(905,340),(925,400),(970,450),(1000,492)],64,70,TIE,False,False)
        band=ribbon([(840,560),(900,548),(1020,550),(1090,556)],76,78,TIE,False,False)+f'<path d="M860 565 L1070 560" stroke="{TIE_D}" stroke-width="5" opacity=".5"/>'
        if x<0.48:
            k=ease(x/0.48)
            tip=path_point([(1170,560),(1160,420),(1040,260),(960,150)],k)
            o.append(knot1); o.append(band)
            o.append(collar_flaps())
            o.append(ribbon([(1090,560),(1110,480),(1040,330),tip],78,90,TIE,True))  # emerging above the V
            o.append(hand(tip[0]+20,tip[1]-10,170,(1,1)))
            o.append(hand(960,700,0,(-1,1)))
        else:
            k=ease((x-0.48)/0.52)
            tip=path_point([(960,150),(980,300),(970,700),(960,960)],k)
            o.append(knot1)
            # blade goes from neck V down, passing BEHIND the band (through the loop)
            o.append(ribbon([(965,330),(975,max(360,tip[1]*0.4+150)),(965,lerp(400,700,k)),tip],80,96,TIE,True))
            o.append(band)
            o.append(collar_flaps())
            o.append(hand(tip[0],tip[1]+(20 if tip[1]>560 else -10),0 if tip[1]>560 else 170,(1,1)))
            o.append(hand(1080,560,-20,(-1,1)))  # holds the band open
        return ''.join(o)
    if step==4:  # G: tighten — hold narrow end, slide knot up
        k=ease(t/max(dur-0.2,0.1))
        ky=lerp(520,380,k); ks=lerp(1.0,0.72,k)
        o.append(NARROW(340,lerp(930,880,k)))
        knot=(f'<g transform="translate(960 {ky}) scale({ks}) translate(-960 -520)">'
              f'<path d="M880 420 Q960 400 1040 420 L1090 560 Q960 600 840 560Z" fill="{TIE}"/>'
              f'<path d="M880 420 Q960 470 1000 492" stroke="{TIE_D}" stroke-width="6" fill="none" opacity=".6"/>'
              f'<path d="M850 560 Q960 590 1080 556" stroke="{TIE_D}" stroke-width="8" fill="none" opacity=".6"/></g>')
        o.append(ribbon([(965,ky+20*ks),(970,ky+200),(965,800),(960,lerp(960,990,k))],lerp(96,86,k),108,TIE,True))
        o.append(knot)
        o.append(collar_flaps())
        o.append(hand(960,ky-30*ks+40,180,(1,1)))   # pushes knot up
        o.append(hand(1010,lerp(880,860,k),-8,(-1,1)))  # holds narrow end
        if k>=0.98:
            o.append('<text x="1270" y="560" font-family="Baloo" font-size="84" fill="#2E8B57" stroke="#F6D9B0" stroke-width="10" paint-order="stroke">Hazırdır!</text>')
        return ''.join(o)
def lerp_pt(p,q,k): return lp(p,q,ease(k))
