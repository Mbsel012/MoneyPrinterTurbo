"""Whiteboard drawings for the Cifra Clara Shorts (1080x1920).
Each drawing is a function of S = the start time (seconds) of every spoken line,
so the doodles appear exactly when the narration reaches them.
Add a new Short: decorate a draw function with @short("<slug>")."""
from cifra_clara.whiteboard.engine import *  # noqa: F401,F403
from cifra_clara.whiteboard.engine import FS, LOGO, INK, NAVY, GREY, GREEN, TERRA, GOLD, T, ROW, P, DOT

def vpage(inner):
    return f"""<html><head><style>
@font-face{{font-family:'Permanent Marker';src:url('file://{FS}/permanent-marker/files/permanent-marker-latin-400-normal.woff2')}}
@font-face{{font-family:'Patrick Hand';src:url('file://{FS}/patrick-hand/files/patrick-hand-latin-400-normal.woff2')}}
@font-face{{font-family:'Fraunces';font-weight:600;src:url('file://{FS}/fraunces/files/fraunces-latin-600-normal.woff2')}}
*{{margin:0}} body{{width:1080px;height:1920px;overflow:hidden;position:relative;background:#fdfcf7}}
body:after{{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at center,rgba(0,0,0,0) 60%,rgba(80,60,20,.07));pointer-events:none}}
@keyframes draw{{to{{stroke-dashoffset:0}}}} @keyframes fade{{to{{opacity:1}}}} @keyframes writ{{to{{clip-path:inset(-25% -5% -25% 0)}}}}
@keyframes hl{{to{{transform:scaleX(1) skewX(-6deg)}}}}
.brand{{position:absolute;left:60px;top:150px;display:flex;align-items:center;gap:12px;font:600 34px Fraunces;color:{NAVY}}}
.tag{{position:absolute;right:60px;top:166px;font:32px 'Patrick Hand';color:{GREY}}}
</style></head><body>
<svg width="0" height="0" style="position:absolute"><filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="4"/><feDisplacementMap in="SourceGraphic" scale="4"/></filter></svg>
<div class="brand">{LOGO}Cifra Clara</div><div class="tag">Finanzas desde Cero</div>{inner}</body></html>"""

def VSVG(inner, x=0, y=0, s=1.0):
    return (f'<svg style="position:absolute;left:0;top:0;overflow:visible" width="1080" height="1920">'
            f'<g transform="translate({x},{y}) scale({s})" filter="url(#rough)">{inner}</g></svg>')
def C(y, txt, t0, size=90, color=INK, font="PM", italic=False, hl=None):
    """Centered text line (written on)."""
    if hl is not None:
        return ROW(y, [(txt, t0, size, color, hl)])
    return T(0, y, txt, t0, size, color, font, italic=italic, anchor="center")
def CEN(y, txt, t0, size=40): return T(0, y, txt, t0, size, GREY, "PH", italic=True, anchor="center")

DRAWINGS = {}
def short(slug, *_ignored):
    """Register a drawing. Extra args (title, desc, lines) are kept only for reference;
    the episode JSON is the source of truth for the words."""
    def deco(fn): DRAWINGS[slug] = fn; return fn
    return deco

@short("short1-cafe-730", "Este café de $2 te cuesta $730 ☕ #shorts",
       "Los gastos hormiga: compras pequeñas que suman mucho. Calcula el tuyo: precio × veces por semana × 52. Video completo: Finanzas desde Cero, Empieza aquí.",
 [("Este café de dos dólares te cuesta setecientos treinta dólares.", "This two-dollar coffee costs you seven hundred thirty dollars."),
  ("Sí, porque si lo compras todos los días, son sesenta dólares al mes, y setecientos treinta al año.", "Yes, because if you buy it every day, that's sixty dollars a month, and seven hundred thirty a year."),
  ("A esto se le llama gasto hormiga: compras pequeñas que haces casi sin pensarlo.", "This is called an 'ant expense': small purchases you make almost without thinking."),
  ("Para calcular el tuyo: precio, por veces a la semana, por cincuenta y dos.", "To calculate yours: price, times how often per week, times fifty-two."),
  ("Un refresco de un dólar cincuenta, cinco veces por semana: trescientos noventa dólares al año.", "A one-dollar-fifty soda, five times a week: three hundred ninety dollars a year."),
  ("No tienes que dejarlo. Redúcelo a la mitad, y ese dinero se queda contigo.", "You don't have to quit it. Cut it in half, and that money stays with you."),
  ("¿Cuál es tu gasto hormiga? Te leo en los comentarios. El video completo está en el canal.", "What's your ant expense? I'll read you in the comments. The full video is on the channel.")])
def _(S):
    h = VSVG(cup(.05), 330, 330, 1.6) + C(700, "$2", .15, 130, NAVY) + VSVG(arrow(540, 860, 540, 960, .6), 0, 0) + C(980, "$730", .8, 190, TERRA, hl=1.4)
    h += CEN(1200, "$2 coffee = $730 a year", 1.0)
    h = f'<div style="position:absolute;inset:0;animation:fade .01s 0s both">{h}</div>'
    # later layers drawn on a second panel that replaces the hook after s2
    out = f'<div style="position:absolute;inset:0;animation:outv .4s {S[2]-.3:.2f}s forwards">{h}'
    out += T(90, 1280, "$60 / mes", S[1] + 2.8, 80, INK) + T(590, 1280, "$730 / año", S[1] + 4.6, 80, TERRA) + '</div>'
    g = f'<div style="position:absolute;inset:0;opacity:0;animation:fade .3s {S[2]-.1:.2f}s forwards">'
    g += C(320, "GASTO HORMIGA", S[2] + .3, 96, TERRA) + CEN(450, "\"ant expense\" · small + frequent", S[2] + 1.6)
    for i in range(3): g += VSVG(ant(S[2] + 1.0 + i * .4, True), 230 + i * 230, 560, 1.1)
    g += C(760, "PRECIO × VECES × 52", S[3] + .4, 74, NAVY, hl=S[3] + 3.6) + CEN(870, "price × times per week × 52", S[3] + 2.4)
    g += C(980, "refresco: $1.50 × 5 × 52", S[4] + .4, 62, INK, "PH") + C(1070, "= $390 / año", S[4] + 3.0, 96, TERRA)
    g += C(1210, "÷ 2  →  se queda contigo", S[5] + 1.6, 64, GREEN) + CEN(1300, "cut in half → it stays with you", S[5] + 2.6)
    g += '</div>'
    return out + g

@short("short2-reto-7-dias", "Si el dinero no te alcanza, haz esto 7 días 📒 #shorts",
       "El reto de 7 días: anota cada gasto (fecha, en qué, cuánto) y descubre a dónde se va tu dinero. Plantilla gratis de la FDIC en el video completo: Finanzas desde Cero, Empieza aquí.",
 [("Si el dinero nunca te alcanza, haz este reto durante siete días.", "If your money never lasts, do this challenge for seven days."),
  ("Anota cada gasto en el momento: la fecha, en qué gastaste y cuánto.", "Write down every expense right away: the date, what you spent on and how much."),
  ("Regla uno: todo cuenta, incluso un dólar.", "Rule one: everything counts, even one dollar."),
  ("Regla dos: anota en el momento, no en la noche.", "Rule two: write it down right away, not at night."),
  ("Regla tres: no te culpes. Solo observa.", "Rule three: don't blame yourself. Just observe."),
  ("María lo hizo, y descubrió veinte dólares a la semana en snacks, refrescos y envíos: unos ochenta y seis dólares al mes.", "María did it, and found twenty dollars a week in snacks, sodas and delivery: about eighty-six dollars a month."),
  ("Empieza hoy, desde tu próxima compra. El video completo está en el canal.", "Start today, from your next purchase. The full video is on the channel.")])
def _(S):
    h = C(300, "EL RETO DE", .05, 90, INK) + C(410, "7 DÍAS", .3, 170, TERRA, hl=.9) + CEN(610, "the 7-day challenge", .8)
    days = "".join(P(f"M{80+i*135} 700 L{190+i*135} 700 L{190+i*135} 800 L{80+i*135} 800 Z", .4 + i * .12, .25, NAVY, 5) for i in range(7))
    h += VSVG(days) + "".join(T(117 + i * 135, 715, "LMMJVSD"[i], .5 + i * .12, 54, NAVY) for i in range(7))
    h += VSVG(notebook(S[1], 860, 300, 3), 120, 860)
    for i, (a, en) in enumerate([("FECHA", "date"), ("¿EN QUÉ?", "on what?"), ("¿CUÁNTO?", "how much?")]):
        h += T(150 + i * 290, 885, a, S[1] + .6 + i * .9, 50, NAVY) + T(152 + i * 290, 945, en, S[1] + 1.0 + i * .9, 30, GREY, "PH", italic=True)
    h += T(150, 1010, "lunes      refresco      $1.50", S[1] + 3.6, 52, INK, "PH")
    out = f'<div style="position:absolute;inset:0;animation:outv .4s {S[2]-.3:.2f}s forwards">{h}</div>'
    g = f'<div style="position:absolute;inset:0;opacity:0;animation:fade .3s {S[2]-.1:.2f}s forwards">' + C(300, "3 REGLAS", S[2] - .05, 110, INK) + CEN(430, "3 rules", S[2] + .6)
    for i, (es, en) in enumerate([("Todo cuenta, hasta $1", "everything counts, even $1"), ("Anota en el momento", "write it down right away"), ("Sin culparte", "no self-blame")]):
        t0 = S[2 + i]; y = 540 + i * 160
        g += VSVG(check(t0), 110, y + 15, 1.2) + T(200, y, es, t0 + .2, 66, NAVY if i != 1 else TERRA) + T(204, y + 82, en, t0 + .9, 34, GREY, "PH", italic=True)
    g += C(1040, "María: $20 / semana", S[5] + 1.0, 70, INK) + C(1140, "≈ $86 / mes", S[5] + 6.0, 120, TERRA, hl=S[5] + 6.8) + CEN(1300, "≈ $86 a month found", S[5] + 7.0)
    g += '</div>'
    return out + g

@short("short3-85-perdidos", "Gana $600, gasta $515… ¿y le quedan $0? 🤔 #shorts",
       "La cuenta más importante del dinero: ingreso − gastos = lo que te queda. ¿Dónde estaban los $85 de María? Video completo: Finanzas desde Cero, Empieza aquí.",
 [("María gana seiscientos dólares, gasta quinientos quince… y le quedan cero. ¿Dónde está el resto?", "María earns six hundred dollars, spends five hundred fifteen… and has zero left. Where's the rest?"),
  ("Renta, doscientos cincuenta. Comida, ciento ochenta. Pasajes, sesenta. Teléfono, veinticinco.", "Rent, two hundred fifty. Food, one hundred eighty. Transport, sixty. Phone, twenty-five."),
  ("Deberían sobrarle ochenta y cinco dólares cada mes. Pero desaparecen.", "She should have eighty-five dollars left every month. But it disappears."),
  ("La regla más importante del dinero es esta: ingreso, menos gastos, es igual a lo que te queda.", "The most important money rule is this: income, minus expenses, equals what you have left."),
  ("Si no sabes a dónde se va lo que sobra, se va en gastos pequeños que no anotas.", "If you don't know where the extra goes, it goes on small expenses you don't write down."),
  ("¿Quieres saber dónde estaban los ochenta y cinco dólares de María? Mira el video completo en el canal.", "Want to know where María's eighty-five dollars were? Watch the full video on the channel.")])
def _(S):
    h = VSVG(maria(.05, "worried"), 90, 290, 1.05) + T(560, 330, "+$600", .3, 96, GREEN) + T(560, 460, "−$515", 1.2, 96, TERRA) + T(560, 600, "= $0 ?", 2.4, 110, INK)
    h += VSVG(qmark(3.0), 860, 760, 1.4)
    h += VSVG(notebook(S[1], 820, 380, 4), 130, 900)
    for i, (a, b_) in enumerate([("Renta", "$250"), ("Comida", "$180"), ("Pasajes", "$60"), ("Teléfono", "$25")]):
        t0 = S[1] + [0.2, 1.6, 3.0, 4.2][i]; y = 930 + i * 80
        h += T(180, y, a, t0, 56, INK, "PH") + T(700, y, b_, t0 + .2, 56, TERRA, "PH")
    out = f'<div style="position:absolute;inset:0;animation:outv .4s {S[2]-.3:.2f}s forwards">{h}</div>'
    g = f'<div style="position:absolute;inset:0;opacity:0;animation:fade .3s {S[2]-.1:.2f}s forwards">'
    g += C(300, "Debería quedar:", S[2], 70, INK, "PH") + C(400, "$85", S[2] + 1.0, 200, GREEN) + C(640, "→ desaparecen", S[2] + 3.0, 70, TERRA) + CEN(740, "should be left: $85 → disappears", S[2] + 3.4)
    g += C(860, "INGRESO − GASTOS", S[3] + 2.6, 84, NAVY) + C(970, "= LO QUE QUEDA", S[3] + 4.4, 84, NAVY, hl=S[3] + 5.2) + CEN(1090, "income − expenses = what's left", S[3] + 5.4)
    for i in range(3): g += VSVG(ant(S[4] + 1.2 + i * .4, True), 240 + i * 230, 1200, 1.0)
    g += '</div>'
    return out + g

