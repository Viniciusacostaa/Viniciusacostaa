#!/usr/bin/env python3
"""Gera os SVGs do perfil.  Uso: python scripts/build.py [foto.jpg]
Precisa de: pip install pillow fonttools ; npm i devicon @fontsource/vt323
(rode o npm na raiz do projeto ou aponte NODE_MODULES)."""
import os, re, sys, random
from html import escape
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = Path(__file__).resolve().parent.parent
NM = Path(os.environ.get("NODE_MODULES", ROOT / "node_modules"))
OUT = ROOT / "assets"
OUT.mkdir(exist_ok=True)
FOTO = sys.argv[1] if len(sys.argv) > 1 else None

THEMES = {
    "dark":  dict(bg="#0d1117", panel="#11161f", line="#2a2f3d", text="#d7dae0", muted="#8b93a3", accent="#a78bfa"),
    "light": dict(bg="#ffffff", panel="#faf9fd", line="#d8d4e6", text="#1f2430", muted="#5b6272", accent="#5b21b6"),
}
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace"

font = TTFont(NM / "@fontsource/vt323/files/vt323-latin-400-normal.woff")
glyphs, cmap, upm = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm

def pixel(text, x, y, size, fill):
    """Texto em VT323 convertido em curvas (o GitHub não carrega fontes externas)."""
    s, adv, parts = size / upm, 0, []
    for ch in text:
        g = glyphs[cmap.get(ord(ch), cmap[ord("?")])]
        pen = SVGPathPen(glyphs)
        g.draw(pen)
        parts.append(f'<path transform="translate({adv} 0)" d="{pen.getCommands()}"/>')
        adv += g.width
    return f'<g fill="{fill}" transform="translate({x} {y}) scale({s} {-s})">{"".join(parts)}</g>'

def svg(name, w, h, body, css="", label=""):
    css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(label)}"><style>{css}</style>{body}</svg>', encoding="utf-8")

def text(x, y, s, fill, size=14, extra=""):
    return f'<text x="{x}" y="{y}" fill="{fill}" font-family="{MONO}" font-size="{size}" xml:space="preserve" {extra}>{escape(s)}</text>'

def panel(w, h, t):
    return f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" fill="{t["panel"]}" stroke="{t["line"]}"/>'

# ---------- retrato ----------
COLS, ROWS = 80, 62
RAMP = " .,:;<>/|()#%@"

def silhueta():
    """Figura provisória, usada enquanto não há foto."""
    im = Image.new("L", (310, 368), 0)
    d = ImageDraw.Draw(im)
    d.ellipse((20, 235, 290, 520), fill=120)
    d.rectangle((125, 190, 185, 260), fill=150)
    d.ellipse((85, 40, 225, 225), fill=215)
    d.chord((78, 25, 232, 160), 180, 360, fill=95)
    return im.filter(ImageFilter.GaussianBlur(6))

def retrato(tema):
    if FOTO:
        src = ImageOps.exif_transpose(Image.open(FOTO)).convert("RGBA")
        src = ImageOps.fit(src, (320, 400), centering=(0.5, 0.3))
    else:
        src = silhueta().convert("RGBA")
        src.putalpha(src.getchannel("R").point(lambda v: 255 if v > 30 else 0))
    src = src.resize((COLS, ROWS), Image.LANCZOS)
    g, a = src.convert("L").load(), src.getchannel("A").load()
    vals = sorted(g[x, y] for y in range(ROWS) for x in range(COLS) if a[x, y] >= 128)
    lo, hi = vals[len(vals) // 50], vals[-len(vals) // 50]
    def ch(x, y):
        if a[x, y] < 128:
            return (" ", 0)
        v = min(1, max(0, (g[x, y] - lo) / max(1, hi - lo)))
        if tema == "light":          # no claro, o que é escuro ganha tinta
            v = 1 - v
        v = v * v * (3 - 2 * v)      # curva em S: mais contraste nos traços
        n = round(v * (len(RAMP) - 2))
        return (RAMP[1 + n], min(4, int(v * 5)))
    return [[ch(x, y) for x in range(COLS)] for y in range(ROWS)]

def tons(y, linha, cor):
    """Uma linha do retrato: o símbolo e a opacidade variam com o tom."""
    spans, atual, buf = "", None, ""
    for c, n in linha + [("", None)]:
        if n != atual and buf:
            spans += f'<tspan fill-opacity="{0.22 + 0.195 * atual:.2f}">{escape(buf)}</tspan>'
            buf = ""
        atual = n
        buf += c
    return (f'<text x="20" y="{y}" fill="{cor}" font-family="{MONO}" font-size="6.6" font-weight="bold" '
            f'xml:space="preserve" textLength="322" lengthAdjust="spacingAndGlyphs">{spans}</text>')

# ---------- topo ----------
def hero(tema, t):
    random.seed(7)
    W, H = 840, 430
    css = (".r{animation:in .5s ease-out both}.n{animation:ruido 1.1s steps(2) both}"
           "@keyframes in{from{opacity:0}to{opacity:1}}"
           "@keyframes ruido{0%{opacity:0}15%,70%{opacity:.8}100%{opacity:0}}"
           ".i{animation:sobe .7s ease-out both}@keyframes sobe{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}"
           ".type{animation:type 1.8s steps(23) 2.2s backwards}@keyframes type{from{opacity:1;transform:translateX(0)}to{opacity:1;transform:translateX(230px)}}"
           ".cur{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}")
    b = panel(W, H, t)
    fixo = 'textLength="322" lengthAdjust="spacingAndGlyphs"'
    for i, linha in enumerate(retrato(tema)):
        y, d = 30 + i * 6.2, i * 0.03
        ruido = "".join(random.choice("/,.<>;:\\|") if c != " " else " " for c, _ in linha)
        b += f'<g class="n" style="animation-delay:{d:.2f}s" opacity="0">{text(20, y, ruido, t["muted"], 6.6, fixo)}</g>'
        b += f'<g class="r" style="animation-delay:{d+0.65:.2f}s">{tons(y, linha, t["accent"])}</g>'
    x = 380
    b += f'<line x1="360" y1="28" x2="360" y2="{H-28}" stroke="{t["line"]}"/>'
    b += f'<g class="i" style="animation-delay:.3s">{pixel("Vinicius Costa", x, 70, 52, t["text"])}</g>'
    b += text(x, 100, "Desenvolvedor Full Stack", t["accent"], 15, 'textLength="216"')
    b += f'<rect class="type" x="{x-2}" y="84" width="230" height="22" fill="{t["panel"]}" opacity="0"/>'
    b += f'<rect class="cur" x="{x+222}" y="87" width="8" height="16" fill="{t["accent"]}"/>'
    infos = [("Formação", "Sistemas de Informação"), ("Foco", "C# · .NET · ASP.NET Core"),
             ("Front-end", "React · Next.js · TypeScript"), ("Também", "C++"),
             ("Dados", "SQL · MySQL"), ("Projetos", "NaVia · ApexSpecs"),
             ("GitHub", "@Viniciusacostaa")]
    for i, (k, v) in enumerate(infos):
        y = 152 + i * 34
        b += (f'<g class="i" style="animation-delay:{0.8+i*0.15:.2f}s">{text(x, y, k, t["muted"])}'
              f'{text(x+110, y, v, t["text"])}<line x1="{x}" y1="{y+11}" x2="{W-28}" y2="{y+11}" stroke="{t["line"]}" stroke-dasharray="2 4"/></g>')
    svg(f"hero-{tema}.svg", W, H, b, css, "Vinicius Costa, desenvolvedor full stack")

# ---------- classe em C# ----------
def classe(tema, t):
    kw, ty, st = t["accent"], ("#7fb4ca" if tema == "dark" else "#1d5f7a"), ("#a5c29a" if tema == "dark" else "#3f6b34")
    P, K, T, S = t["text"], kw, ty, st
    linhas = [
        [("public sealed class ", K), ("Vinicius", T), (" : ", P), ("Desenvolvedor", T)],
        [("{", P)],
        [("    public string", K), (" Formacao => ", P), ('"Sistemas de Informação"', S), (";", P)],
        [("    public string", K), ("[] Foco => [", P), ('"C#"', S), (", ", P), ('".NET"', S), (", ", P), ('"React"', S), ("];", P)],
        [("    public string", K), (" Objetivo => ", P), ('"Criar software claro, útil e bem feito"', S), (";", P)],
        [("}", P)],
    ]
    W, H = 840, 210
    css = (".c{animation:c .9s steps(40) backwards}@keyframes c{from{opacity:1;transform:translateX(0)}to{opacity:1;transform:translateX(800px)}}")
    b = panel(W, H, t) + text(24, 30, "SobreMim.cs", t["muted"], 13) + f'<line x1="1" y1="44" x2="{W-1}" y2="44" stroke="{t["line"]}"/>'
    for i, partes in enumerate(linhas):
        y = 74 + i * 23
        spans = "".join(f'<tspan fill="{c}">{escape(s)}</tspan>' for s, c in partes)
        b += text(24, y, str(i + 1), t["muted"], 13)
        b += f'<text x="56" y="{y}" font-family="{MONO}" font-size="14" xml:space="preserve">{spans}</text>'
        b += f'<rect class="c" style="animation-delay:{i*0.7:.1f}s" x="52" y="{y-16}" width="780" height="22" fill="{t["panel"]}" opacity="0"/>'
    svg(f"sobre-{tema}.svg", W, H, b, css, "Classe C# Vinicius: estudante de Sistemas de Informação, foco em C#, .NET e React")

# ---------- tecnologias ----------
# (rótulo, pasta do devicon, variante, cor no escuro, cor no claro)
STACK = [
    ("Linguagens", [("C#", "csharp", "plain", "#a99bd6", "#5a3e8c"), ("C++", "cplusplus", "plain", "#8aa9d0", "#2f5688"),
                    ("TypeScript", "typescript", "plain", "#85a8cf", "#2b5c8f"), ("SQL", "azuresqldatabase", "plain", "#8fb3bd", "#2c6372")]),
    ("Back-end", [(".NET", "dotnetcore", "plain", "#a596dc", "#4c2f9e"), ("EF Core", "entityframeworkcore", "plain", "#93a9c9", "#3d5578"),
                  ("Node.js", "nodejs", "plain", "#97bd8c", "#3f6b34")]),
    ("Front-end", [("React", "react", "original", "#86bfcd", "#1f6c80"), ("Next.js", "nextjs", "plain", "#c9ccd4", "#262b36"),
                   ("HTML", "html5", "plain", "#d49a82", "#9c4a28"),
                   ("CSS", "css3", "plain", "#86a6d2", "#2a548f"), ("Tailwind", "tailwindcss", "original", "#83bdbd", "#1d6b6e")]),
    ("Dados e ferramentas", [("MySQL", "mysql", "original", "#88adc0", "#2d5f78"), ("Git", "git", "plain", "#d09483", "#9b4330"),
                             ("Linux", "linux", "plain", "#cdbd8a", "#6f5d24")]),
]

def icone(pasta, variante, cor, x, y, s):
    raw = (NM / f"devicon/icons/{pasta}/{pasta}-{variante}.svg").read_text()
    vb = re.search(r'viewBox="([^"]+)"', raw).group(1)
    miolo = re.sub(r"^.*?<svg[^>]*>|</svg>\s*$", "", raw, flags=re.S)
    miolo = re.sub(r'\s(fill|style|class)="(?!none)[^"]*"', "", miolo)
    return f'<svg x="{x}" y="{y}" width="{s}" height="{s}" viewBox="{vb}" fill="{cor}">{miolo}</svg>'

def stack(tema, t):
    W, H = 840, 24 + len(STACK) * 82
    b = panel(W, H, t)
    for r, (grupo, itens) in enumerate(STACK):
        y = 24 + r * 82
        b += text(24, y + 30, grupo, t["muted"], 13)
        for i, (nome, pasta, var, escuro, claro) in enumerate(itens):
            x = 208 + i * 88
            cor = escuro if tema == "dark" else claro
            b += icone(pasta, var, cor, x + 18, y, 36) + text(x + 36, y + 56, nome, t["text"], 11, 'text-anchor="middle"')
    svg(f"stack-{tema}.svg", W, H, b, label="Tecnologias: " + ", ".join(i[0] for _, g in STACK for i in g))

def titulo(tema, t, slug, nome):
    b = pixel("> " + nome, 0, 28, 30, t["accent"]) + f'<line x1="0" y1="42" x2="840" y2="42" stroke="{t["line"]}"/>'
    svg(f"t-{slug}-{tema}.svg", 840, 48, b, label=nome)

for tema, t in THEMES.items():
    hero(tema, t); classe(tema, t); stack(tema, t)
    for slug, nome in [("tech", "Tecnologias"), ("projetos", "Projetos"), ("contrib", "Contribuições"), ("contato", "Contato")]:
        titulo(tema, t, slug, nome)
print("ok")
