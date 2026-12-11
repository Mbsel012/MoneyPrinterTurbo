# Cifra Clara whiteboard engine (doodles drawn on with CSS animation, filmed frame by frame).
import asyncio, os, subprocess, html, shutil
import numpy as np, soundfile as sf

def _find_fonts():
    """@fontsource folder (npm i @fontsource/permanent-marker @fontsource/patrick-hand @fontsource/fraunces)."""
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.environ.get("CC_FONTS", ""), os.path.join(here, "node_modules", "@fontsource"),
              "/home/claude/render/node_modules/@fontsource"):
        if p and os.path.isdir(p):
            return p.replace("\\", "/")
    raise SystemExit("Fonts not found. In cifra_clara/whiteboard run: npm i @fontsource/permanent-marker @fontsource/patrick-hand @fontsource/fraunces")


FS = _find_fonts()
NAVY, GOLD, TERRA, INK, GREY, GREEN, BLUE = "#13315c", "#e9a23b", "#c8553d", "#1d1d1f", "#6b7280", "#2f855a", "#3b82f6"
ACT = []   # animation intervals for the current scene (start, end)

def _reg(t0, d): ACT.append((t0, t0 + d))

# ---------- primitives
def P(d, t0, dur, color=INK, w=7):
    _reg(t0, dur)
    return (f'<path d="{d}" pathLength="1" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" '
            f'style="stroke-dasharray:1;stroke-dashoffset:1;animation:draw {dur:.2f}s ease-in-out {t0:.2f}s forwards"/>')
def DOT(cx, cy, r, t0, color=INK):
    _reg(t0, .2)
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}" style="opacity:0;animation:fade .2s {t0:.2f}s forwards"/>'
def SVG(inner, x=0, y=0, s=1.0):
    return (f'<svg style="position:absolute;left:0;top:0;overflow:visible" width="1920" height="1080">'
            f'<g transform="translate({x},{y}) scale({s})" filter="url(#rough)">{inner}</g></svg>')
def T(x, y, txt, t0, size=60, color=INK, font="PM", dur=None, italic=False, anchor="left"):
    dur = dur if dur is not None else max(.35, min(1.4, len(txt) * .045))
    _reg(t0, dur)
    fam = "'Permanent Marker'" if font == "PM" else "'Patrick Hand'"
    pos = f"left:{x}px;" if anchor == "left" else (f"left:0;right:0;text-align:center;" if anchor == "center" else f"right:{x}px;")
    it = "font-style:italic;" if italic else ""
    return (f'<div style="position:absolute;{pos}top:{y}px;font:{size}px {fam};color:{color};white-space:nowrap;{it}">'
            f'<span style="display:inline-block;clip-path:inset(-25% 100% -25% 0);animation:writ {dur:.2f}s steps({max(4, len(txt)*2)}) {t0:.2f}s forwards">{html.escape(txt)}</span></div>')
def EN(x, y, txt, t0, size=36, anchor="left"):
    return T(x, y, txt, t0, size, GREY, "PH", italic=True, anchor=anchor)
def ROW(y, items, gap=34):
    kids = ""
    for it in items:
        txt, t0, size, color = it[:4]; hl = it[4] if len(it) > 4 else None
        dur = max(.3, min(1.2, len(txt) * .05)); _reg(t0, dur)
        if hl is not None:
            _reg(hl, .5)
            kids += (f'<span style="position:relative;display:inline-block"><span style="position:absolute;left:-14px;right:-14px;top:18%;bottom:6%;'
                     f'background:{GOLD};opacity:.5;border-radius:10px;transform-origin:left;transform:scaleX(0) skewX(-6deg);animation:hl .5s ease-out {hl:.2f}s forwards"></span>')
        kids += (f'<span style="display:inline-block;font:{size}px \'Permanent Marker\';color:{color};white-space:nowrap;'
                 f'clip-path:inset(-25% 100% -25% 0);animation:writ {dur:.2f}s steps({max(4, len(txt)*2)}) {t0:.2f}s forwards">{html.escape(txt)}</span>'
                 + ("</span>" if hl is not None else ""))
    return f'<div style="position:absolute;left:0;right:0;top:{y}px;display:flex;justify-content:center;align-items:baseline;gap:{gap}px">{kids}</div>'
def HL(x, y, w, h, t0):
    _reg(t0, .5)
    return (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{GOLD};opacity:.45;border-radius:10px;'
            f'transform-origin:left;transform:scaleX(0) skewX(-6deg);animation:hl .5s ease-out {t0:.2f}s forwards"></div>')

# ---------- doodle library (local coordinates; place with SVG(x, y, s))
def maria(t0, mood="worried"):
    g = [P("M200 60 C150 60 128 100 130 135 C132 175 165 202 200 202 C240 202 270 175 270 132 C270 92 245 60 200 60", t0, .6),
         P("M132 128 C128 62 265 40 270 118 C245 100 215 92 190 70 C175 95 150 110 132 128", t0 + .5, .5),
         P("M262 92 C318 96 334 178 302 214 C306 168 292 132 266 120", t0 + .9, .4),
         DOT(178, 135, 7, t0 + 1.25), DOT(224, 135, 7, t0 + 1.3)]
    if mood == "worried":
        g += [P("M160 112 L188 104", t0 + 1.35, .15, w=6), P("M212 104 L240 112", t0 + 1.4, .15, w=6), P("M180 176 Q200 162 220 176", t0 + 1.45, .2, w=6)]
    elif mood == "think":
        g += [P("M162 106 L188 106", t0 + 1.35, .15, w=6), P("M212 100 Q225 94 238 102", t0 + 1.4, .15, w=6), P("M184 172 L216 168", t0 + 1.45, .2, w=6)]
    else:
        g += [P("M162 108 Q175 100 188 106", t0 + 1.35, .15, w=6), P("M212 106 Q225 100 238 108", t0 + 1.4, .15, w=6), P("M176 166 Q200 192 224 166", t0 + 1.45, .2, w=6)]
    g += [P("M200 202 L200 220", t0 + 1.55, .1), P("M176 222 L138 410 L262 410 L224 222 Z", t0 + 1.6, .5, TERRA),
          P("M180 240 L118 330", t0 + 2.0, .2), P("M220 240 L284 312", t0 + 2.05, .2),
          P("M176 410 L170 530 L148 534 M224 410 L230 530 L252 534", t0 + 2.2, .35)]
    return "".join(g)
def wallet(t0, color=NAVY):
    return P("M0 0 L170 0 L170 100 L0 100 Z", t0, .4, color) + P("M0 28 L170 28", t0 + .35, .15, color) + P("M128 50 L170 50 L170 78 L128 78 Z", t0 + .45, .2, color)
def calendar(t0, cross=True):
    s = P("M0 20 L260 20 L260 260 L0 260 Z", t0, .5) + P("M0 70 L260 70", t0 + .45, .15) + P("M50 0 L50 45 M210 0 L210 45", t0 + .55, .15)
    if cross: s += P("M55 110 L205 230 M205 110 L55 230", t0 + 1.6, .35, TERRA, 10)
    return s
def bill(t0, c=NAVY):
    return P("M0 0 L170 0 L170 90 L0 90 Z", t0, .4, c) + P("M85 18 C60 18 60 45 85 45 C110 45 110 72 85 72 M85 8 L85 82", t0 + .35, .4, c, 6)
def arrow(x1, y1, x2, y2, t0, c=INK, w=9):
    import math
    a = math.atan2(y2 - y1, x2 - x1); L = 34
    p1 = (x2 - L * math.cos(a - .5), y2 - L * math.sin(a - .5)); p2 = (x2 - L * math.cos(a + .5), y2 - L * math.sin(a + .5))
    return P(f"M{x1} {y1} L{x2} {y2} M{p1[0]:.0f} {p1[1]:.0f} L{x2} {y2} L{p2[0]:.0f} {p2[1]:.0f}", t0, .45, c, w)
def notebook(t0, w=520, h=600, lines=6):
    s = P(f"M0 0 L{w} 0 L{w} {h} L0 {h} Z", t0, .5, NAVY)
    for i in range(1, lines + 1):
        y = i * h / (lines + 1); s += P(f"M30 {y:.0f} L{w-30} {y:.0f}", t0 + .4 + i * .05, .2, "#c7cbd3", 3)
    for i in range(6): s += P(f"M-14 {40+i*95} C-30 {50+i*95} -30 {70+i*95} -14 {80+i*95}", t0 + .3, .2, INK, 5)
    return s
def phone(t0):
    return P("M0 20 Q0 0 20 0 L140 0 Q160 0 160 20 L160 280 Q160 300 140 300 L20 300 Q0 300 0 280 Z", t0, .5) + \
           P("M20 40 L140 40 L140 250 L20 250 Z", t0 + .45, .3, "#9aa3b2", 4) + P("M65 272 L95 272", t0 + .7, .1, INK, 6) + \
           P("M35 80 L120 80 M35 120 L110 120 M35 160 L125 160 M35 200 L100 200", t0 + .8, .4, NAVY, 5)
def grid(t0):
    s = P("M0 0 L260 0 L260 220 L0 220 Z", t0, .4, GREEN)
    for x in (87, 174): s += P(f"M{x} 0 L{x} 220", t0 + .35, .15, GREEN, 4)
    for y in (55, 110, 165): s += P(f"M0 {y} L260 {y}", t0 + .45, .15, GREEN, 4)
    return s
def cup(t0):
    return P("M0 0 L20 160 Q24 180 44 180 L116 180 Q136 180 140 160 L160 0 Z", t0, .5, TERRA) + P("M156 40 C210 40 210 110 150 110", t0 + .45, .3, TERRA) + \
           P("M40 -20 C25 -45 55 -60 40 -85 M80 -20 C65 -45 95 -60 80 -85 M120 -20 C105 -45 135 -60 120 -85", t0 + .7, .5, GREY, 4)
def ant(t0, coin=False):
    s = (P("M0 30 C0 10 30 10 30 30 C30 50 0 50 0 30", t0, .25) + P("M30 30 C30 15 55 15 55 30 C55 45 30 45 30 30", t0 + .1, .25) +
         P("M55 30 C55 5 100 5 100 30 C100 55 55 55 55 30", t0 + .2, .25) +
         P("M35 40 L25 62 M45 42 L48 64 M60 45 L70 66 M35 20 L28 0 M75 10 L80 -8", t0 + .4, .3, INK, 4) +
         P("M5 22 L-10 0 M12 20 L4 -4", t0 + .5, .15, INK, 4))
    if coin: s += P("M40 -30 C40 -60 90 -60 90 -30 C90 0 40 0 40 -30", t0 + .6, .3, GOLD, 6) + P("M65 -45 L65 -15", t0 + .85, .1, GOLD, 5)
    return s
def piggy(t0):
    return (P("M40 100 C40 20 260 20 260 100 C260 170 200 190 150 190 C90 190 40 170 40 100", t0, .6, TERRA) +
            P("M250 80 C280 80 285 120 255 120", t0 + .5, .2, TERRA) + P("M120 40 L140 10 L160 40", t0 + .6, .2, TERRA) +
            P("M80 180 L80 215 M120 188 L120 215 M190 188 L190 215 M230 175 L230 210", t0 + .7, .3, TERRA) +
            P("M125 50 L175 50", t0 + .9, .15, INK, 8) + DOT(215, 85, 6, t0 + 1.0) + P("M40 100 C10 95 15 70 30 80", t0 + 1.05, .2, TERRA, 5))
def coin(t0, c=GOLD):
    return P("M0 30 C0 -10 60 -10 60 30 C60 70 0 70 0 30", t0, .3, c, 6) + P("M30 10 L30 50", t0 + .25, .1, c, 5)
def check(t0, c=GREEN):
    return P("M0 20 L18 40 L52 0", t0, .3, c, 9)
def cross(t0, c=TERRA):
    return P("M0 0 L40 40 M40 0 L0 40", t0, .3, c, 9)
def qmark(t0, c=GOLD):
    return P("M0 20 C0 -10 50 -10 50 20 C50 40 25 40 25 62", t0, .35, c, 7) + DOT(25, 82, 5, t0 + .35, c)
def bulb(t0):
    return P("M48 0 C8 0 0 50 25 72 L28 100 L68 100 L71 72 C96 50 88 0 48 0 M33 112 L63 112", t0, .5, GOLD, 6)
def magnifier(t0):
    return P("M0 60 C0 0 120 0 120 60 C120 120 0 120 0 60", t0, .4, NAVY) + P("M102 100 L160 160", t0 + .35, .2, NAVY, 12)
def bubble(t0, w=360, h=160):
    return P(f"M30 0 L{w-30} 0 Q{w} 0 {w} 30 L{w} {h-30} Q{w} {h} {w-30} {h} L90 {h} L50 {h+45} L60 {h} L30 {h} Q0 {h} 0 {h-30} L0 30 Q0 0 30 0", t0, .6, NAVY, 6)
def house(t0):
    return P("M0 90 L100 0 L200 90 M25 70 L25 200 L175 200 L175 70", t0, .6, NAVY) + P("M80 200 L80 135 L120 135 L120 200", t0 + .5, .25, NAVY, 6)
def bus(t0):
    return P("M0 20 Q0 0 20 0 L230 0 Q250 0 250 20 L250 120 L0 120 Z", t0, .5, GOLD) + P("M20 25 L80 25 L80 65 L20 65 Z M100 25 L160 25 L160 65 L100 65 Z M180 25 L230 25 L230 65 L180 65 Z", t0 + .45, .5, GOLD, 5) + \
           P("M40 120 C40 150 80 150 80 120 M170 120 C170 150 210 150 210 120", t0 + .9, .3)
def cart(t0):
    return P("M0 0 L40 0 L70 120 L210 120 L240 30 L55 30", t0, .5, NAVY) + P("M85 150 C85 170 110 170 110 150 C110 130 85 130 85 150 M185 150 C185 170 210 170 210 150 C210 130 185 130 185 150", t0 + .45, .3, NAVY, 6)
def subscribe(t0):
    return P("M0 20 Q0 0 20 0 L340 0 Q360 0 360 20 L360 90 Q360 110 340 110 L20 110 Q0 110 0 90 Z", t0, .5, "#d62828", 8)
def num_circle(n, t0, c=NAVY):
    return P("M0 40 C0 -13 80 -13 80 40 C80 93 0 93 0 40", t0, .35, c, 6)

# ---------- page shell
LOGO = f"""<svg width="54" height="54" viewBox="0 0 440 440"><path d="M368 118 A170 170 0 1 0 368 322" fill="none" stroke="{NAVY}" stroke-width="34" stroke-linecap="round"/>
<rect x="150" y="250" width="36" height="72" rx="8" fill="{TERRA}"/><rect x="204" y="205" width="36" height="117" rx="8" fill="{GOLD}"/><rect x="258" y="152" width="36" height="170" rx="8" fill="{NAVY}"/><circle cx="368" cy="118" r="30" fill="{GOLD}"/></svg>"""
def page(inner, chapter=""):
    ch = f'<div class="ch">{html.escape(chapter)}</div>' if chapter else ""
    return f"""<html><head><style>
@font-face{{font-family:'Permanent Marker';src:url('file://{FS}/permanent-marker/files/permanent-marker-latin-400-normal.woff2')}}
@font-face{{font-family:'Patrick Hand';src:url('file://{FS}/patrick-hand/files/patrick-hand-latin-400-normal.woff2')}}
@font-face{{font-family:'Fraunces';font-weight:600;src:url('file://{FS}/fraunces/files/fraunces-latin-600-normal.woff2')}}
*{{margin:0}} body{{width:1920px;height:1080px;overflow:hidden;position:relative;background:#fdfcf7}}
body:after{{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at center,rgba(0,0,0,0) 60%,rgba(80,60,20,.07));pointer-events:none}}
@keyframes draw{{to{{stroke-dashoffset:0}}}} @keyframes fade{{to{{opacity:1}}}} @keyframes writ{{to{{clip-path:inset(-25% -5% -25% 0)}}}}
@keyframes hl{{to{{transform:scaleX(1) skewX(-6deg)}}}}
.brand{{position:absolute;right:60px;top:40px;display:flex;align-items:center;gap:12px;font:600 30px Fraunces;color:{NAVY};opacity:.9}}
.ch{{position:absolute;left:60px;top:52px;font:30px 'Patrick Hand';color:{GREY};letter-spacing:1px}}
</style></head><body>
<svg width="0" height="0" style="position:absolute"><filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="4"/><feDisplacementMap in="SourceGraphic" scale="4"/></filter></svg>
<div class="brand">{LOGO}Cifra Clara</div>{ch}{inner}</body></html>"""

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
def mmss(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"

def tts_scene(k, sents, speed=0.92, lead=0.5, gap=0.38, tail=0.9):
    sr = 24000; t = lead; starts, ends = [], []; audio = [np.zeros(int(lead * sr), np.float32)]
    for es, _ in sents:
        s, sr = k.create(es, voice="ef_dora", speed=speed, lang="es")
        starts.append(t); t += len(s) / sr; ends.append(t)
        audio += [s.astype(np.float32), np.zeros(int(gap * sr), np.float32)]; t += gap
    audio.append(np.zeros(int(tail * sr), np.float32)); t += tail
    return np.concatenate(audio), sr, starts, ends, t

async def render_scene(pg, html_text, total, wdir, tag):
    """Render only the frames where something moves; hold the rest. Returns concat list path."""
    open(f"{wdir}/{tag}.html", "w").write(html_text)
    await pg.goto(f"file://{wdir}/{tag}.html"); await pg.evaluate("document.fonts.ready")
    times = {0.0}
    for a, b in ACT:
        t = a
        while t < b + 0.04:
            times.add(round(min(t, total - 0.04), 2)); t += 0.04
    times = sorted(x for x in times if 0 <= x < total)
    lines = []; n = 0
    for i, t0 in enumerate(times):
        await pg.evaluate(f"document.getAnimations().forEach(a=>{{a.pause();a.currentTime={t0*1000:.0f}}})")
        p = f"{wdir}/{tag}_{n:05d}.jpg"; n += 1
        await pg.screenshot(path=p, type="jpeg", quality=90)
        nxt = times[i + 1] if i + 1 < len(times) else total
        lines.append(f"file '{p}'\nduration {max(0.04, nxt - t0):.3f}")
    lines.append(f"file '{p}'")
    open(f"{wdir}/{tag}.txt", "w").write("\n".join(lines))
    return f"{wdir}/{tag}.txt", p

def encode(list_path, wav, out):
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",list_path,"-i",wav,"-vf","fps=25,format=yuv420p",
        "-c:v","libx264","-preset","veryfast","-crf","21","-r","25","-c:a","aac","-b:a","160k","-ar","44100","-ac","1","-shortest",out], check=True)

def dur(path):
    return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path],capture_output=True,text=True).stdout.strip())
