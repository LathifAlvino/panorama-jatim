"""Generator ilustrasi hero Panorama: lanskap Bromo-Semeru yang bertekstur (punggung bukit fraktal,
alur erosi, kabut, butiran halus), bukan bentuk bulat-bulat."""
import math
import random
import sys

W, H = 1600, 760
out = []
A = out.append


def poly(pts, close_to=None):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    if close_to is not None:
        d += f" L{pts[-1][0]:.1f} {close_to} L{pts[0][0]:.1f} {close_to}Z"
    return d


def fractal(n, rough, seed):
    r = random.Random(seed)
    N = 2 ** n
    ys = [0.0] * (N + 1)
    ys[0], ys[N] = r.uniform(-1, 1), r.uniform(-1, 1)
    step, a = N, 1.0
    while step > 1:
        half = step // 2
        for i in range(half, N, step):
            ys[i] = (ys[i - half] + ys[i + half]) / 2 + r.uniform(-a, a)
        a *= rough
        step = half
    m = max(abs(v) for v in ys) or 1
    return [v / m for v in ys]


def anchor_fn(anchors):
    def f(x):
        if x <= anchors[0][0]:
            return anchors[0][1]
        for (x0, y0), (x1, y1) in zip(anchors, anchors[1:]):
            if x <= x1:
                t = (x - x0) / (x1 - x0)
                t = (1 - math.cos(t * math.pi)) / 2
                return y0 + (y1 - y0) * t
        return anchors[-1][1]
    return f


def ridge(base_fn, amp, seed, n=8, rough=0.55, x0=-50, x1=1650, amp_fn=None):
    ys = fractal(n, rough, seed)
    N = len(ys) - 1
    pts = []
    for i, v in enumerate(ys):
        x = x0 + (x1 - x0) * i / N
        a = amp_fn(x) if amp_fn else amp
        pts.append((x, base_fn(x) + a * v))
    return pts


def cone(cx, top, base, half_base, half_top, expo, seed, jit=2.2, rim_dip=0.0):
    r = random.Random(seed)
    n = 70

    def off(t):
        return half_top + (half_base - half_top) * t ** expo

    left, right = [], []
    for side, lst in ((-1, left), (1, right)):
        for i in range(n + 1):
            t = i / n
            j = r.uniform(-jit, jit) * (0.4 + t) + math.sin(t * 9 + seed + side) * jit * 0.8
            y = top + (base - top) * t
            lst.append((cx + side * (off(t) + j), y + r.uniform(-0.6, 0.6)))
    rim = []
    k = 9
    for i in range(1, k):
        u = i / k
        x = cx - half_top + 2 * half_top * u
        y = top + r.uniform(-4, 3) + rim_dip * math.sin(u * math.pi)
        rim.append((x, y))
    pts = list(reversed(left)) + rim + right
    return {"pts": pts, "off": off, "cx": cx, "top": top, "base": base}


def gullies(c, count, seed, color, op_range, w_range, u_range=(-1, 1), t0=(0.0, 0.1), t1=1.0):
    r = random.Random(seed)
    s = []
    for _ in range(count):
        u = r.uniform(*u_range)
        ta = r.uniform(*t0)
        tb = r.uniform(0.75, t1)
        pts = []
        steps = 11
        wob = r.uniform(-4, 4)
        for i in range(steps + 1):
            t = ta + (tb - ta) * i / steps
            x = c["cx"] + u * c["off"](t) + wob * math.sin(t * 7 + u * 5) * t
            y = c["top"] + (c["base"] - c["top"]) * t
            pts.append((x, y))
        s.append(f'<path d="{poly(pts)}" stroke="{color}" stroke-opacity="{r.uniform(*op_range):.2f}" '
                 f'stroke-width="{r.uniform(*w_range):.1f}"/>')
    return "".join(s)


def facets(c, seed, count, color, op_range):
    """Bidang cahaya/bayangan memanjang di lereng gunung (kesan lipatan batuan)."""
    r = random.Random(seed)
    s = []
    for _ in range(count):
        u1 = r.uniform(-0.95, 0.85)
        u2 = u1 + r.uniform(0.06, 0.2)
        ta, tb = r.uniform(0.0, 0.2), r.uniform(0.7, 1.0)
        left, right = [], []
        steps = 10
        for i in range(steps + 1):
            t = ta + (tb - ta) * i / steps
            y = c["top"] + (c["base"] - c["top"]) * t
            left.append((c["cx"] + u1 * c["off"](t), y))
            right.append((c["cx"] + u2 * c["off"](t) * (1 + 0.03 * math.sin(t * 8)), y))
        pts = left + list(reversed(right))
        s.append(f'<path d="{poly(pts)}Z" fill="{color}" fill-opacity="{r.uniform(*op_range):.2f}"/>')
    return "".join(s)


def catmull(pts, per=10):
    out_pts = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out_pts.append((x, y))
    out_pts.append(pts[-1])
    return out_pts


def plume(center, w0, w1, seed, grow=0.9, lobes=0.22):
    r = random.Random(seed)
    cl = catmull(center, 8)
    n = len(cl)
    L, R = [], []
    ph = r.uniform(0, 6)
    for i, (x, y) in enumerate(cl):
        t = i / (n - 1)
        if i == 0:
            dx, dy = cl[1][0] - x, cl[1][1] - y
        else:
            dx, dy = x - cl[i - 1][0], y - cl[i - 1][1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        w = w0 + (w1 - w0) * t ** grow
        w *= 1 + lobes * math.sin(t * 15 + ph) + r.uniform(-0.1, 0.1)
        L.append((x + nx * w, y + ny * w))
        R.append((x - nx * w, y - ny * w))
    return L + list(reversed(R))


def pine(cx, base, h, w, color, seed, tiers=8):
    r = random.Random(seed)
    s = [f'<rect x="{cx - w * 0.06:.1f}" y="{base - h * 0.18:.1f}" width="{w * 0.12:.1f}" height="{h * 0.2:.1f}"/>']
    top = base - h
    for k in range(tiers):
        t0 = k / tiers
        t1 = (k + 1.6) / tiers
        y0 = top + h * 0.9 * t0
        y1 = top + h * 0.9 * min(t1, 1.0)
        half = w * (0.12 + 0.88 * (t1 ** 0.9)) / 2
        pts = [(cx, y0 - h * 0.02)]
        m = r.randint(4, 6)
        for i in range(1, m + 1):
            u = i / m
            yy = y0 + (y1 - y0) * u ** 1.15 + r.uniform(-1.5, 1.5)
            pts.append((cx + half * u + r.uniform(-1.5, 1.5), yy))
            if i < m:
                pts.append((cx + half * (u - 0.5 / m) * 0.82, yy - (y1 - y0) / m * 0.35))
        pts.append((cx, y1 + 2))
        left = []
        for (x, y) in pts[1:-1]:
            left.append((2 * cx - x + r.uniform(-1.2, 1.2), y + r.uniform(-1, 1)))
        full = pts[:-1] + [pts[-1]] + list(reversed(left))
        s.append(f'<path d="{poly(full)}Z"/>')
    return f'<g fill="{color}">' + "".join(s) + "</g>"


# --------------------------------------------------------------------------------------------------
A(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice">')
A("""<defs>
<linearGradient id="langit" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#0C1340"/><stop offset=".26" stop-color="#2B2C7A"/><stop offset=".44" stop-color="#6F4C9C"/>
<stop offset=".58" stop-color="#C8708F"/><stop offset=".7" stop-color="#F2917A"/><stop offset=".82" stop-color="#FFBE7A"/><stop offset="1" stop-color="#FFE2A8"/>
</linearGradient>
<radialGradient id="cahaya" cx=".5" cy=".5" r=".5">
<stop offset="0" stop-color="#FFF1C9" stop-opacity=".95"/><stop offset=".25" stop-color="#FFD08A" stop-opacity=".55"/><stop offset=".6" stop-color="#FFA66E" stop-opacity=".18"/><stop offset="1" stop-color="#FFB070" stop-opacity="0"/>
</radialGradient>
<linearGradient id="laut" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFC48A"/><stop offset=".6" stop-color="#E88F86"/><stop offset="1" stop-color="#B7648F"/></linearGradient>
<linearGradient id="gSemeru" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2F2878"/><stop offset=".5" stop-color="#4F3F92"/><stop offset=".8" stop-color="#6C54A8"/><stop offset="1" stop-color="#A5719F"/></linearGradient>
<linearGradient id="gBromo" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3B3A86"/><stop offset=".6" stop-color="#4E4A98"/><stop offset="1" stop-color="#7B5BA3"/></linearGradient>
<linearGradient id="gAsap" gradientUnits="userSpaceOnUse" x1="1085" y1="300" x2="1250" y2="120">
<stop offset="0" stop-color="#4A3E7A" stop-opacity=".95"/><stop offset=".35" stop-color="#7C6A9E" stop-opacity=".85"/><stop offset=".7" stop-color="#C8AEC6" stop-opacity=".6"/><stop offset="1" stop-color="#F7D6D0" stop-opacity=".05"/>
</linearGradient>
<linearGradient id="mAwan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity="1"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="mAwan1"><rect x="0" y="250" width="1600" height="190" fill="url(#mAwan)"/></mask>
<mask id="mAwan2"><rect x="0" y="400" width="1600" height="150" fill="url(#mAwan)"/></mask>
<mask id="mKabut1"><rect x="0" y="520" width="1600" height="130" fill="url(#mAwan)"/></mask>
<mask id="mKabut2"><rect x="0" y="575" width="1600" height="110" fill="url(#mAwan)"/></mask>
<radialGradient id="vinyet" cx=".5" cy=".55" r=".75"><stop offset=".55" stop-color="#0A0F36" stop-opacity="0"/><stop offset="1" stop-color="#0A0F36" stop-opacity=".42"/></radialGradient>
<linearGradient id="kiriGelap" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0A0F36" stop-opacity=".30"/><stop offset=".55" stop-color="#0A0F36" stop-opacity="0"/></linearGradient>

<filter id="awan1" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.0022 0.034" numOctaves="4" seed="8"/>
<feColorMatrix type="matrix" values="0 0 0 0 .89  0 0 0 0 .60  0 0 0 0 .75  4 0 0 0 -1.75"/></filter>
<filter id="awan2" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.003 0.045" numOctaves="4" seed="21"/>
<feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 .78  0 0 0 0 .6  4 0 0 0 -1.8"/></filter>
<filter id="kabut1" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.004 0.03" numOctaves="3" seed="4"/>
<feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 .84  0 0 0 0 .76  3.4 0 0 0 -1.25"/></filter>
<filter id="kabut2" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.005 0.04" numOctaves="3" seed="13"/>
<feColorMatrix type="matrix" values="0 0 0 0 .93  0 0 0 0 .66  0 0 0 0 .72  3.4 0 0 0 -1.3"/></filter>
<filter id="batu" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.3 0.018" numOctaves="4" seed="5"/>
<feColorMatrix type="matrix" values="0 0 0 0 .1  0 0 0 0 .07  0 0 0 0 .3  4.2 0 0 0 -1.75"/></filter>
<filter id="batuTerang" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.22 0.02" numOctaves="3" seed="17"/>
<feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 .67  0 0 0 0 .6  4 0 0 0 -1.9"/></filter>
<filter id="bukitTex" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.05 0.2" numOctaves="3" seed="9"/>
<feColorMatrix type="matrix" values="0 0 0 0 .05  0 0 0 0 .1  0 0 0 0 .22  3.4 0 0 0 -1.35"/></filter>
<filter id="asap" x="-40%" y="-40%" width="180%" height="180%">
<feTurbulence type="fractalNoise" baseFrequency="0.017 0.024" numOctaves="4" seed="3" result="n"/>
<feDisplacementMap in="SourceGraphic" in2="n" scale="30" xChannelSelector="R" yChannelSelector="G" result="d"/>
<feGaussianBlur in="d" stdDeviation="1.7"/></filter>
<filter id="asapLembut" x="-50%" y="-50%" width="200%" height="200%">
<feTurbulence type="fractalNoise" baseFrequency="0.011 0.016" numOctaves="3" seed="12" result="n"/>
<feDisplacementMap in="SourceGraphic" in2="n" scale="70" xChannelSelector="R" yChannelSelector="G" result="d"/>
<feGaussianBlur in="d" stdDeviation="7"/></filter>
<filter id="serat" x="-10%" y="-10%" width="120%" height="120%">
<feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="3" seed="2" result="n"/>
<feDisplacementMap in="SourceGraphic" in2="n" scale="9" xChannelSelector="R" yChannelSelector="G"/>
<feGaussianBlur stdDeviation=".8"/></filter>
<filter id="butir" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="3" seed="31"/>
<feColorMatrix type="matrix" values="0 0 0 0 .08  0 0 0 0 .05  0 0 0 0 .2  0 0 0 -2.3 1.28"/></filter>
<filter id="butirTerang" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves="2" seed="44"/>
<feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 .92  0 0 0 0 .8  0 0 0 2.4 -1.5"/></filter>
</defs>""")

# ---- langit ----
A(f'<rect width="{W}" height="{H}" fill="url(#langit)"/>')

# bintang (makin jarang dan redup mendekati cakrawala)
r = random.Random(5)
st = []
for _ in range(80):
    x, y = r.uniform(0, W), r.uniform(8, 330)
    fade = max(0.1, 1 - y / 360)
    rad = r.choice([0.7, 0.9, 1.1, 1.1, 1.5, 1.9])
    op = r.uniform(0.35, 0.95) * fade
    st.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rad}" fill="#fff" fill-opacity="{op:.2f}"/>')
for _ in range(4):
    x, y = r.uniform(80, 1500), r.uniform(20, 200)
    st.append(f'<path d="M{x - 5:.0f} {y:.0f}H{x + 5:.0f}M{x:.0f} {y - 5:.0f}V{y + 5:.0f}" stroke="#fff" stroke-opacity=".5" stroke-width=".8"/>')
A("<g>" + "".join(st) + "</g>")


# ---- rasi 38 titik (38 kabupaten/kota); 8 titik berwarna = 8 topik ----
rn = random.Random(38)
nodes = []
tries = 0
while len(nodes) < 38 and tries < 8000:
    tries += 1
    x, y = rn.uniform(800, 1580), rn.uniform(120, 300)
    if 1010 < x < 1270 and y > 90:
        continue
    if all(math.hypot(x - a, y - b) > 50 for a, b in nodes):
        nodes.append((x, y))
inn, edges = {0}, []
while len(inn) < len(nodes):
    best = None
    for i in inn:
        for j in range(len(nodes)):
            if j in inn:
                continue
            d = math.hypot(nodes[i][0] - nodes[j][0], nodes[i][1] - nodes[j][1])
            if best is None or d < best[0]:
                best = (d, i, j)
    edges.append((best[1], best[2]))
    inn.add(best[2])
for i in range(len(nodes)):
    near = sorted(range(len(nodes)), key=lambda j: math.hypot(nodes[i][0] - nodes[j][0], nodes[i][1] - nodes[j][1]))[1:3]
    for j in near:
        if rn.random() < 0.22 and (i, j) not in edges and (j, i) not in edges:
            edges.append((i, j))
A('<path d="' + "".join(f'M{nodes[i][0]:.0f} {nodes[i][1]:.0f}L{nodes[j][0]:.0f} {nodes[j][1]:.0f}' for i, j in edges) +
  '" stroke="#DCD4FF" stroke-opacity=".17" stroke-width=".8" fill="none"/>')
topik_warna = ["#EF6B50", "#B392E8", "#6FCB84", "#5BA8F0", "#F59E4B", "#F6D04D", "#F28BB0", "#3FBFD0"]
pick = rn.sample(range(len(nodes)), 8)
plain = [n for k, n in enumerate(nodes) if k not in pick]
A('<g fill="#fff" fill-opacity=".75">' + "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="1.5"/>' for x, y in plain) + "</g>")
A('<g filter="url(#glow)" opacity=".8">' + "".join(f'<circle cx="{nodes[k][0]:.0f}" cy="{nodes[k][1]:.0f}" r="4.5" fill="{c}"/>' for k, c in zip(pick, topik_warna)) + "</g>")
A("".join(f'<circle cx="{nodes[k][0]:.0f}" cy="{nodes[k][1]:.0f}" r="2.3" fill="{c}"/>' for k, c in zip(pick, topik_warna)))

# awan lapisan tipis memanjang
A('<rect x="0" y="250" width="1600" height="190" filter="url(#awan1)" mask="url(#mAwan1)" opacity=".5"/>')
A('<rect x="0" y="400" width="1600" height="150" filter="url(#awan2)" mask="url(#mAwan2)" opacity=".6"/>')

# matahari dan cahayanya (separuh tertutup bahu Semeru)
SUN = (1208, 508)
A(f'<circle cx="{SUN[0]}" cy="{SUN[1]}" r="300" fill="url(#cahaya)"/>')
A(f'<circle cx="{SUN[0]}" cy="{SUN[1]}" r="50" fill="#FFF3D1"/>')


A("""<defs>
<linearGradient id="gFadeS" gradientUnits="userSpaceOnUse" x1="0" y1="400" x2="0" y2="610"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>
<linearGradient id="gFadeB" gradientUnits="userSpaceOnUse" x1="0" y1="500" x2="0" y2="610"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>
<mask id="mFadeS"><rect x="0" y="0" width="1600" height="760" fill="url(#gFadeS)"/></mask>
<mask id="mFadeB"><rect x="0" y="0" width="1600" height="760" fill="url(#gFadeB)"/></mask>
<linearGradient id="gKaki" gradientUnits="userSpaceOnUse" x1="0" y1="500" x2="0" y2="640"><stop offset="0" stop-color="#2A3A78" stop-opacity="0"/><stop offset=".6" stop-color="#2A3F7A" stop-opacity=".75"/><stop offset="1" stop-color="#27456F" stop-opacity=".95"/></linearGradient>
<linearGradient id="gMid" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3D6096"/><stop offset="1" stop-color="#244A68"/></linearGradient>
<linearGradient id="gKamp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#55609F"/><stop offset="1" stop-color="#3B4F8E"/></linearGradient>
<filter id="glow" x="-150%" y="-150%" width="400%" height="400%"><feGaussianBlur stdDeviation="2.4"/></filter>
</defs>""")

# ---- punggung bukit jauh ----
far1 = ridge(lambda x: 508 + 18 * math.sin(x / 240 + 1), 26, 101, n=8, rough=0.6)
A(f'<path d="{poly(far1, 780)}" fill="#C27BAA" fill-opacity=".5"/>')
far2 = ridge(anchor_fn([(-50, 538), (300, 520), (560, 534), (900, 548), (1300, 538), (1650, 520)]), 30, 202,
             n=8, rough=0.6)
A(f'<path d="{poly(far2, 780)}" fill="#8B5FA6" fill-opacity=".85"/>')
# garis kontur tipis di punggung jauh
A('<g fill="none" stroke="#C99AC4" stroke-opacity=".22" stroke-width="1">')
for k in range(1, 4):
    pts = [(x, y + k * 11 + 3 * math.sin(x / 40 + k)) for x, y in far2[::3]]
    A(f'<path d="{poly(pts)}"/>')
A("</g>")

# kabut lapis pertama
A('<rect x="0" y="520" width="1600" height="130" filter="url(#kabut1)" mask="url(#mKabut1)" opacity=".55"/>')

# tembok kaldera Tengger (punggung datar bergerigi)
tengger = ridge(anchor_fn([(300, 600), (480, 540), (620, 508), (900, 506), (1000, 520), (1100, 560), (1200, 610)]),
                10, 303, x0=300, x1=1200, n=7, rough=0.62)
A(f'<path d="{poly(tengger, 700)}" fill="#6A4F9E" fill-opacity=".9"/>')

# ---- Batok (kerucut simetris beralur) ----
bat = cone(655, 524, 650, 140, 6, 1.4, 11, jit=1.8)
A(f'<clipPath id="cBatok"><path d="{poly(bat["pts"])}Z"/></clipPath>')
A(f'<path d="{poly(bat["pts"])}Z" fill="url(#gBromo)"/>')
A('<g clip-path="url(#cBatok)" fill="none" stroke-linecap="round"><g mask="url(#mFadeB)">')
A(gullies(bat, 18, 41, "#2A2672", (0.14, 0.3), (0.7, 1.4), t0=(0, 0.05)))
A(facets(bat, 42, 5, "#8B6CC0", (0.10, 0.18)))
A('<rect x="520" y="500" width="270" height="160" filter="url(#batu)" opacity=".38" stroke="none"/>')
A('</g><rect x="500" y="500" width="320" height="160" fill="url(#gKaki)" stroke="none"/>')
A("</g>")

# ---- Bromo ----
bro = cone(792, 488, 650, 195, 40, 1.5, 12, jit=2.2, rim_dip=7)
A(f'<clipPath id="cBromo"><path d="{poly(bro["pts"])}Z"/></clipPath>')
A(f'<path d="{poly(bro["pts"])}Z" fill="url(#gBromo)"/>')
A('<g clip-path="url(#cBromo)" fill="none" stroke-linecap="round"><g mask="url(#mFadeB)">')
A(gullies(bro, 24, 51, "#262270", (0.14, 0.3), (0.7, 1.5), t0=(0.0, 0.08)))
A(facets(bro, 52, 6, "#9672C4", (0.10, 0.2)))
A('<rect x="620" y="470" width="340" height="190" filter="url(#batu)" opacity=".4" stroke="none"/>')
A('<rect x="620" y="470" width="340" height="190" filter="url(#batuTerang)" opacity=".16" stroke="none"/>')
A('</g><rect x="600" y="500" width="400" height="160" fill="url(#gKaki)" stroke="none"/>')
A("</g>")
# kawah Bromo dan asap tipis
A('<path d="M757 489 L790 497 L828 489 L822 484 L792 490 L762 484Z" fill="#241F66" fill-opacity=".8"/>')
wisp = plume([(792, 490), (802, 462), (820, 436), (848, 414), (884, 398)], 3, 20, 71, lobes=0.18)
A(f'<path d="{poly(wisp)}Z" fill="#EBD0D8" fill-opacity=".42" filter="url(#asap)"/>')

# ---- Semeru ----
sem = cone(1085, 300, 660, 285, 30, 1.75, 21, jit=2.6, rim_dip=6)
A(f'<clipPath id="cSemeru"><path d="{poly(sem["pts"])}Z"/></clipPath>')
A(f'<path d="{poly(sem["pts"])}Z" fill="url(#gSemeru)"/>')
A('<g clip-path="url(#cSemeru)" fill="none" stroke-linecap="round" stroke-linejoin="round"><g mask="url(#mFadeS)">')
A(facets(sem, 61, 7, "#12104A", (0.10, 0.22)))
A(facets(sem, 62, 8, "#B07AB0", (0.07, 0.15)))
A(gullies(sem, 48, 63, "#241E68", (0.12, 0.3), (0.7, 1.8)))
A(gullies(sem, 22, 64, "#C79AC4", (0.12, 0.28), (0.8, 1.6), u_range=(0.1, 1), t0=(0.05, 0.2)))
A('<rect x="840" y="290" width="500" height="380" filter="url(#batu)" opacity=".42" stroke="none"/>')
A('<rect x="840" y="290" width="500" height="380" filter="url(#batuTerang)" opacity=".2" stroke="none"/>')
A('</g><rect x="800" y="500" width="600" height="170" fill="url(#gKaki)" stroke="none"/>')
# aliran awan panas / lahar di lereng
flow = []
fl, fr = [], []
for i in range(0, 15):
    t = 0.05 + 0.52 * i / 14
    y = 300 + (660 - 300) * t
    u1 = 0.16 + 0.30 * t + 0.03 * math.sin(t * 17)
    u2 = u1 + 0.05 + 0.20 * t
    fl.append((1085 + u1 * sem["off"](t), y))
    fr.append((1085 + u2 * sem["off"](t), y))
A(f'<path d="{poly(fl + list(reversed(fr)))}Z" fill="#D2C0E4" fill-opacity=".24" stroke="none" filter="url(#serat)"/>')
A("</g>")
# cahaya tepi (rim light) dari matahari di sisi kanan, dan pantulan lembut di sisi kiri
rim_r = [p for p in sem["pts"] if p[0] > 1085 and p[1] < 520]
rim_l = [p for p in sem["pts"] if p[0] < 1085 and p[1] < 470]
A(f'<path d="{poly(rim_r)}" fill="none" stroke="#FFC9A0" stroke-opacity=".6" stroke-width="2.2" stroke-linejoin="round"/>')
A(f'<path d="{poly(rim_l)}" fill="none" stroke="#C9A2E0" stroke-opacity=".28" stroke-width="1.4" stroke-linejoin="round"/>')
# bibir kawah
A('<path d="M1060 302 L1075 309 L1090 304 L1104 310 L1112 301 L1100 296 L1084 300 L1070 295Z" fill="#241D66" fill-opacity=".85"/>')

# kepulan abu Semeru: lajur bergerigi, tertiup ke kanan atas
col = [(1086, 302), (1092, 268), (1106, 236), (1132, 208), (1170, 186), (1215, 170)]
A(f'<path d="{poly(plume(col, 16, 70, 81, lobes=0.08))}Z" fill="#F2D0CF" fill-opacity=".2" filter="url(#asapLembut)"/>')
A(f'<path d="{poly(plume(col, 9, 40, 82, grow=0.8, lobes=0.12))}Z" fill="url(#gAsap)" filter="url(#asap)"/>')
col2 = [(1088, 300), (1098, 270), (1118, 240), (1148, 214), (1190, 194)]
A(f'<path d="{poly(plume(col2, 6, 22, 83, lobes=0.15))}Z" fill="#E8C9D2" fill-opacity=".45" filter="url(#asap)"/>')

# kabut di kaki gunung
A('<rect x="0" y="575" width="1600" height="110" filter="url(#kabut2)" mask="url(#mKabut2)" opacity=".45"/>')


# ---- bukit kampung di kiri: tiap topik punya penanda kecil yang wajar di lanskap desa ----
kamp = ridge(anchor_fn([(-50, 588), (90, 574), (240, 558), (380, 564), (500, 574), (580, 590), (650, 606), (720, 620)]),
             4, 515, n=7, rough=0.6, x0=-50, x1=720)
A(f'<path d="{poly(kamp, 700)}" fill="url(#gKamp)"/>')
A(f'<path d="{poly(kamp)}" fill="none" stroke="#FFB48C" stroke-opacity=".3" stroke-width="1.2"/>')


def base_at(x0, x1):
    return max(p[1] for p in kamp if x0 - 3 <= p[0] <= x1 + 3) + 2


NAVY = "#1B2760"
rk = random.Random(2026)
dark, glows, lights = [], [], []

# rumah-rumah sederhana (Kemiskinan: jendela kuning)
for hx in [132, 158, 184, 210, 296, 320]:
    w, h, rh = rk.randint(10, 15), rk.randint(6, 9), rk.randint(4, 6)
    by = base_at(hx, hx + w)
    dark.append(f'<path d="M{hx} {by + 8:.0f}V{by - h:.0f}L{hx + w / 2:.1f} {by - h - rh:.0f}L{hx + w} {by - h:.0f}V{by + 8:.0f}Z"/>')
    if rk.random() < 0.75:
        wx = hx + rk.randint(2, w - 4)
        glows.append((wx + 1, by - h + 3, 4, "#F6D04D"))
        lights.append(f'<rect x="{wx}" y="{by - h + 2:.0f}" width="2" height="2.2" fill="#FFE27A"/>')

# menara BTS (Kesenjangan Digital merah muda, Pemakaian Internet cyan)
tx = 262
tb = base_at(tx - 9, tx + 9)
tt = tb - 66


def half(y):
    return 1.6 + 6.4 * (y - tt) / (tb - tt)


lat = [f'M{tx - 8} {tb:.0f}L{tx - 1.6} {tt:.0f}M{tx + 8} {tb:.0f}L{tx + 1.6} {tt:.0f}']
for k in range(5):
    y1 = tb - k * 13
    y2 = y1 - 13
    lat.append(f'M{tx - half(y1):.1f} {y1:.0f}L{tx + half(y2):.1f} {y2:.0f}M{tx + half(y1):.1f} {y1:.0f}L{tx - half(y2):.1f} {y2:.0f}M{tx - half(y1):.1f} {y1:.0f}H{tx + half(y1):.1f}')
A(f'<path d="{"".join(lat)}" stroke="{NAVY}" stroke-width="1.1" fill="none" stroke-linejoin="round"/>')
dark.append(f'<rect x="{tx - 3.2}" y="{tt - 4:.0f}" width="6.4" height="4"/>')
glows.append((tx, tt - 5, 4, "#FF6F8E"))
lights.append(f'<circle cx="{tx}" cy="{tt - 5:.0f}" r="1.5" fill="#FF8BA3"/>')


def arc(cx, cy, r, a0, a1):
    p0 = (cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0)))
    p1 = (cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1)))
    return f'M{p0[0]:.1f} {p0[1]:.1f}A{r} {r} 0 0 1 {p1[0]:.1f} {p1[1]:.1f}'


acy = tt - 3
sig = ""
for r_, col, op in ((9, "#F28BB0", .75), (15, "#F28BB0", .5), (22, "#3FBFD0", .45), (29, "#3FBFD0", .25)):
    sig += f'<path d="{arc(tx, acy, r_, -42, 42)}{arc(tx, acy, r_, 138, 222)}" stroke="{col}" stroke-opacity="{op}" stroke-width="1.2" fill="none" stroke-linecap="round"/>'

# Puskesmas (Kesehatan - Fasilitas: palang koral)
px_, pw, ph = 352, 40, 15
pb = base_at(px_, px_ + pw)
dark.append(f'<rect x="{px_}" y="{pb - ph:.0f}" width="{pw}" height="{ph + 8}"/>')
dark.append(f'<rect x="{px_ - 1.5}" y="{pb - ph - 1.5:.0f}" width="{pw + 3}" height="2.4"/>')
dark.append(f'<rect x="{px_ + 15}" y="{pb - ph - 7:.0f}" width="10" height="7"/>')
ccx, ccy = px_ + 20, pb - ph - 13
glows.append((ccx, ccy, 9, "#EF6B50"))
lights.append(f'<rect x="{ccx - 1.2}" y="{ccy - 3.8:.1f}" width="2.4" height="7.6" fill="#FF8A6E"/><rect x="{ccx - 3.8}" y="{ccy - 1.2:.1f}" width="7.6" height="2.4" fill="#FF8A6E"/>')
for i in (0, 1, 3, 4):
    wx = px_ + 4 + i * 7.6
    lights.append(f'<rect x="{wx:.1f}" y="{pb - ph + 4:.0f}" width="3" height="3.4" fill="#FFE3A8"/>')

# joglo / balai warga (Kesehatan - Lansia: lampion ungu)
jx = 432
jb = base_at(jx - 18, jx + 18)
dark.append(f'<rect x="{jx - 16}" y="{jb - 9:.0f}" width="32" height="17"/>')
dark.append(f'<path d="M{jx - 21} {jb - 9:.0f}L{jx - 12} {jb - 17:.0f}H{jx + 12}L{jx + 21} {jb - 9:.0f}Z"/>')
dark.append(f'<path d="M{jx - 11} {jb - 17:.0f}L{jx - 5} {jb - 24:.0f}H{jx + 5}L{jx + 11} {jb - 17:.0f}Z"/>')
for lx, lr in ((jx, 2.3), (jx - 9, 1.5), (jx + 9, 1.5)):
    glows.append((lx, jb - 4.5, 5, "#B392E8"))
    lights.append(f'<circle cx="{lx}" cy="{jb - 4.5:.1f}" r="{lr}" fill="#D2B8FF"/>')

# sekolah (Pendidikan: jendela hijau muda, bendera merah putih)
sx, sw, sh_ = 484, 46, 13
sb = base_at(sx, sx + sw)
dark.append(f'<rect x="{sx}" y="{sb - sh_:.0f}" width="{sw}" height="{sh_ + 8}"/>')
dark.append(f'<rect x="{sx - 1.5}" y="{sb - sh_ - 1.6:.1f}" width="{sw + 3}" height="2.2"/>')
dark.append(f'<rect x="{sx + 39.4}" y="{sb - sh_ - 22:.0f}" width="1.2" height="22"/>')
for i in range(6):
    wx = sx + 4 + i * 6.8
    glows.append((wx + 1.5, sb - sh_ + 5, 3.5, "#6FCB84"))
    lights.append(f'<rect x="{wx:.1f}" y="{sb - sh_ + 3:.1f}" width="3" height="3.6" fill="#CFF7B0"/>')
lights.append(f'<rect x="{sx + 40.6}" y="{sb - sh_ - 22:.0f}" width="7" height="2.6" fill="#E5303E"/><rect x="{sx + 40.6}" y="{sb - sh_ - 19.4:.1f}" width="7" height="2.6" fill="#F4F0EE"/>')

A(f'<g fill="{NAVY}">' + "".join(dark) + "</g>")
A('<g filter="url(#glow)" opacity=".75">' + "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r_}" fill="{c}"/>' for x, y, r_, c in glows) + "</g>")
A("".join(lights))
A(sig)

# ---- daratan berhutan yang turun ke tepi selat ----
mid_fn = anchor_fn([(-50, 604), (180, 588), (400, 612), (620, 596), (840, 614), (960, 626), (1030, 641), (1075, 652),
                    (1300, 652), (1650, 652)])
mid = ridge(mid_fn, 12, 404, n=8, rough=0.55, amp_fn=lambda x: 12 if x < 1020 else 1.5)
A(f'<path d="{poly(mid, 780)}" fill="url(#gMid)"/>')
land = [p for p in mid if p[0] < 1060]
A('<g fill="none" stroke-linecap="round">')
for k in range(1, 7):
    pts = [(x, y + k * 11 + 2.5 * math.sin(x / 31 + k * 1.7)) for x, y in land[::3]]
    A(f'<path d="{poly(pts)}" stroke="#86B7B0" stroke-opacity="{0.24 - k * 0.025:.2f}" stroke-width="1.2"/>')
rt = random.Random(313)
tk = []
for x, y in land:
    for _ in range(2):
        bx = x + rt.uniform(-3, 3)
        tk.append(f'M{bx:.0f} {y + 2:.0f}l{rt.uniform(-1.5, 1.5):.1f} {-rt.uniform(5, 13):.0f}')
A(f'<path d="{"".join(tk)}" stroke="#1B405E" stroke-opacity=".9" stroke-width="2" stroke-linecap="round"/>')
tk = []
for x, y in land[::2]:
    for _ in range(5):
        bx = x + rt.uniform(-5, 5)
        yy = y + rt.uniform(4, 40)
        tk.append(f'M{bx:.0f} {yy:.0f}l0 {-rt.uniform(3, 8):.0f}')
A(f'<path d="{"".join(tk)}" stroke="#1B405E" stroke-opacity=".45" stroke-width="1.6" stroke-linecap="round"/>')
A("</g>")
A(f'<path d="{poly(land)}" fill="none" stroke="#FFB48C" stroke-opacity=".32" stroke-width="1.3"/>')

# ---- kota kecil di kaki bukit, tepat di tepi selat ----
rc = random.Random(88)
bd, win = [], []
x = 948
while x < 1062:
    w, h = rc.randint(7, 15), rc.randint(9, 36)
    gy = mid_fn(x + w / 2) + 9
    bd.append(f'<rect x="{x}" y="{gy - h:.0f}" width="{w}" height="{h + 12}"/>')
    for _ in range(rc.randint(1, 4)):
        win.append(f'<rect x="{x + rc.randint(1, max(1, w - 3))}" y="{gy - h + rc.randint(3, max(4, h - 4)):.0f}" width="1.6" height="2"/>')
    x += w + rc.randint(1, 3)
A('<g fill="#1C2B62">' + "".join(bd) + "</g>")
A('<g fill="#FFD9A0" fill-opacity=".9">' + "".join(win[::2]) + "</g>")
A('<g fill="#BFE0FF" fill-opacity=".9">' + "".join(win[1::2]) + "</g>")

# ---- selat ----
A('<path d="M1010 740 C1022 704 1046 672 1086 650 L1650 645 V740Z" fill="url(#laut)"/>')
A('<path d="M1034 676 C1050 664 1068 656 1088 650" stroke="#FFD9A0" stroke-opacity=".6" stroke-width="1.4" fill="none"/>')
rr = random.Random(77)
gl = []
for _ in range(120):
    y = rr.uniform(654, 702)
    spread = 40 + (y - 650) * 2.2
    x = SUN[0] + rr.gauss(0, spread * 0.6) + (y - 650) * 0.2
    ln = rr.uniform(10, 46) * (1 + (y - 650) / 60)
    if x > 1090:
        gl.append(f'M{x:.0f} {y:.1f}h{ln:.0f}')
A(f'<path d="{"".join(gl)}" stroke="#FFF1CB" stroke-opacity=".5" stroke-width="1.3" stroke-linecap="round"/>')
gl2 = []
for _ in range(70):
    y = rr.uniform(652, 705)
    x = rr.uniform(1080, 1620)
    gl2.append(f'M{x:.0f} {y:.1f}h{rr.uniform(8, 30):.0f}')
A(f'<path d="{"".join(gl2)}" stroke="#7E4A90" stroke-opacity=".28" stroke-width="1.1" stroke-linecap="round"/>')
# lampu kota memantul di air dekat tepi
lp = "".join(f'M{1062 + i * 5 + rr.uniform(-1, 1):.0f} {660 + rr.uniform(0, 6):.0f}v{rr.uniform(6, 20):.0f}' for i in range(7))
A(f'<path d="{lp}" stroke="#FFD9A0" stroke-opacity=".4" stroke-width="1.2" stroke-linecap="round"/>')

# tepi seberang
far_sh = ridge(anchor_fn([(1400, 656), (1490, 641), (1570, 634), (1650, 630)]), 3, 909, x0=1400, x1=1650, n=6)
A(f'<path d="{poly(far_sh, 660)}" fill="#264E6C"/>')
ft = "".join(f'M{x:.0f} {y + 1:.0f}l0 {-rr.uniform(3, 8):.0f}' for x, y in far_sh[::1])
A(f'<path d="{ft}" stroke="#1B405E" stroke-width="1.8" stroke-linecap="round"/>')


# kapal barang melintas di bawah jembatan (Ekonomi: kontainer biru)
A('<path d="M1364 661H1414L1409 669H1370Z" fill="#14214F"/>')
A('<rect x="1367" y="652" width="8" height="9" fill="#14214F"/><rect x="1369" y="654" width="1.6" height="2" fill="#FFE3A8"/><rect x="1372" y="654" width="1.6" height="2" fill="#FFE3A8"/>')
cc = ["#5BA8F0", "#2F6FB5", "#7F8FA8", "#5BA8F0", "#C9553D", "#3C5E92"]
cont = ""
for i in range(6):
    for j in range(2 if i % 2 else 3):
        cont += f'<rect x="{1378 + i * 5.7:.1f}" y="{657.4 - j * 3.9:.1f}" width="5.2" height="3.6" fill="{cc[(i + j * 2) % 6]}" fill-opacity=".92"/>'
A(cont)
A('<rect x="1366" y="670" width="46" height="2" fill="#6A3A78" fill-opacity=".35"/>')

# ---- jembatan kabel-penahan: berpangkal di darat, tiang berdiri di air ----
DECK = 646
A('<g stroke="#1D2C62" fill="none" stroke-linecap="round">')
A(f'<path d="M975 662 C1020 660 1050 654 1092 {DECK} L1230 {DECK - 1} L1430 {DECK - 1} L1650 {DECK - 3}" stroke-width="3.2"/>')
A(f'<path d="M1092 {DECK + 4} L1230 {DECK + 3} L1430 {DECK + 3} L1650 {DECK + 1}" stroke-width="1" stroke-opacity=".6"/>')
A(f'<path d="M1088 {DECK + 1} V{DECK + 18}" stroke-width="4.5"/>')
for tx in (1232, 1430):
    A(f'<path d="M{tx - 4} {DECK + 10} V566 M{tx + 4} {DECK + 10} V566" stroke-width="3.4"/>')
    A(f'<path d="M{tx - 4} 584 H{tx + 4} M{tx - 4} 616 H{tx + 4}" stroke-width="2.2"/>')
    A(f'<path d="M{tx - 4} 566 H{tx + 4}" stroke-width="3"/>')
    A(f'<path d="M{tx - 9} {DECK + 11} H{tx + 9}" stroke-width="4.5"/>')
    for j in range(1, 11):
        ty = 568 + j * 2.6
        A(f'<path d="M{tx} {ty:.1f} L{tx - 19 * j} {DECK - 1}" stroke-width=".9" stroke-opacity=".75"/>')
        A(f'<path d="M{tx} {ty:.1f} L{tx + 19 * j} {DECK - 1}" stroke-width=".9" stroke-opacity=".75"/>')
for px in range(1130, 1640, 58):
    A(f'<path d="M{px} {DECK + 2} v{12 + (px % 7)}" stroke-width="2.2" stroke-opacity=".6"/>')
A("</g>")


bl = "".join(f'<circle cx="{x}" cy="{DECK - 4}" r="1.1"/>' for x in range(1100, 1650, 26)) + '<circle cx="1232" cy="564" r="1.8"/><circle cx="1430" cy="564" r="1.8"/>'
A(f'<g fill="#F59E4B" filter="url(#glow)" opacity=".85">{bl}</g><g fill="#FFC27A">{bl}</g>')

# ---- bukit depan dengan rumput ----
front_fn = anchor_fn([(-50, 652), (140, 614), (300, 622), (440, 650), (560, 684), (700, 700), (860, 692), (1000, 684),
                      (1130, 668), (1260, 678), (1400, 690), (1500, 674), (1650, 662)])
front = ridge(front_fn, 7, 505, n=8, rough=0.6)
A(f'<path d="{poly(front, 780)}" fill="#1B6F6C"/>')
A(f'<clipPath id="cFront"><path d="{poly(front, 780)}"/></clipPath>')
A('<g clip-path="url(#cFront)" fill="none" stroke-linecap="round">')
for k in range(1, 8):
    pts = [(x, y + k * 11 + 3 * math.sin(x / 45 + k * 2)) for x, y in front[::3]]
    A(f'<path d="{poly(pts)}" stroke="#3FA390" stroke-opacity="{0.42 - k * 0.04:.2f}" stroke-width="1.4"/>')
A('<rect x="-50" y="590" width="1700" height="180" filter="url(#bukitTex)" opacity=".1" stroke="none"/>')
A("</g>")
rg = random.Random(606)
tuft = []
for i in range(0, len(front), 1):
    x, y = front[i]
    for _ in range(2):
        bx = x + rg.uniform(-3, 3)
        ln = rg.uniform(4, 11)
        lean = rg.uniform(-3, 3)
        tuft.append(f'M{bx:.0f} {y + 1:.0f}l{lean:.1f} {-ln:.0f}')
A(f'<path d="{"".join(tuft)}" stroke="#3FA390" stroke-opacity=".7" stroke-width="1.1" stroke-linecap="round"/>')
A(f'<path d="{poly(front)}" fill="none" stroke="#FFC08D" stroke-opacity=".35" stroke-width="1.2"/>')

# pohon cemara belakang (lebih pucat)
A(pine(212, 700, 70, 40, "#15575A", 9, tiers=7))
A(pine(1598, 690, 80, 44, "#15575A", 10, tiers=7))
A(pine(1338, 690, 64, 36, "#15575A", 19, tiers=7))

# ---- latar paling depan ----
dark_fn = anchor_fn([(-50, 708), (160, 686), (320, 696), (480, 720), (640, 746), (820, 732), (980, 718), (1140, 706),
                     (1360, 710), (1650, 728)])
dark = ridge(dark_fn, 6, 606, n=8, rough=0.6)
A(f'<path d="{poly(dark, 780)}" fill="#0F4A4B"/>')
rd = random.Random(707)
tf = []
for i in range(0, len(dark)):
    x, y = dark[i]
    for _ in range(2):
        bx = x + rd.uniform(-3, 3)
        tf.append(f'M{bx:.0f} {y + 1:.0f}l{rd.uniform(-3, 3):.1f} {-rd.uniform(4, 13):.0f}')
A(f'<path d="{"".join(tf)}" stroke="#1F7A6E" stroke-opacity=".75" stroke-width="1.2" stroke-linecap="round"/>')

# pohon cemara depan
A(pine(82, 712, 140, 66, "#0B3638", 1, tiers=9))
A(pine(152, 716, 98, 50, "#0B3638", 2, tiers=8))
A(pine(1470, 706, 150, 70, "#0B3638", 3, tiers=9))
A(pine(1544, 712, 106, 54, "#0B3638", 4, tiers=8))

# ---- butiran halus + vinyet ----
A(f'<rect width="{W}" height="{H}" filter="url(#butir)" opacity=".16"/>')
A(f'<rect width="{W}" height="{H}" filter="url(#butirTerang)" opacity=".06"/>')
A(f'<rect width="{W}" height="{H}" fill="url(#vinyet)"/>')
A(f'<rect width="{W}" height="460" fill="url(#kiriGelap)"/>')
A("</svg>")

from pathlib import Path
path = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent / "assets" / "hero_panorama.svg")
with open(path, "w") as f:
    f.write("\n".join(out))
print(path, sum(len(s) for s in out) // 1024, "KB")
