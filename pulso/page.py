"""Render the static status page: one self-contained HTML file, no JavaScript."""
from datetime import datetime
from html import escape

from . import history

MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

DARK = "--bg:#0D1620;--ink:#E9EEF2;--blue:#7FB2E5;--gold:#F2C14E;--line:#243444;--soft:#93A4B3;--tile:#13202D"

CSS = """
:root{--bg:#F6F3EC;--ink:#10212B;--blue:#1B4B8F;--gold:#E8A917;--line:#D9D3C4;--soft:#5B6B76;--tile:#FFFFFF;
--serif:Georgia,'Times New Roman',serif;--mono:ui-monospace,'SF Mono',Menlo,Consolas,'DejaVu Sans Mono',monospace}
@media (prefers-color-scheme:dark){:root:not([data-esquema=claro]){%(dark)s}}
:root[data-esquema=escuro]{%(dark)s}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--serif);line-height:1.5}
main{max-width:920px;margin:0 auto;padding:56px 24px 72px}
header{display:flex;gap:20px;align-items:center;margin-bottom:12px}
header svg{flex:none}
h1{font-size:56px;line-height:1;margin:0;letter-spacing:-1px}
.lema{margin:6px 0 0;font-style:italic;font-size:19px}
.quando{font-family:var(--mono);font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--soft);margin:28px 0 8px}
.alvo{display:grid;grid-template-columns:1fr 150px 300px 110px;gap:20px;align-items:center;
border-top:2px solid var(--line);padding:22px 0}
.alvo:last-of-type{border-bottom:2px solid var(--line)}
h2{font-size:22px;margin:0}
.host{font-family:var(--mono);font-size:13px;color:var(--soft)}
.valor{font-family:var(--mono);font-size:30px;font-weight:700;text-align:right;white-space:nowrap}
.valor small{font-size:14px;font-weight:400;color:var(--soft)}
.valor.falhou{color:var(--gold);font-size:20px}
.grafico svg{display:block;width:100%%;height:auto}
.grafico p,.extra{font-family:var(--mono);font-size:12px;color:var(--soft);margin:4px 0 0}
.extra{text-align:right;margin:0}
.extra b{display:block;font-size:17px;color:var(--ink)}
footer{margin-top:36px;font-size:15px;color:var(--soft);max-width:62ch}
footer a{color:var(--blue)}
.vazio{border-top:2px solid var(--line);padding:22px 0;font-style:italic}
@media (max-width:760px){h1{font-size:44px}.alvo{grid-template-columns:1fr auto;gap:10px 16px}
.grafico{grid-column:1/-1}.extra{grid-column:1/-1;text-align:left}.extra b{display:inline}}
""" % {"dark": DARK}

TILE = (
    '<svg width="64" height="64" viewBox="0 0 100 100" aria-hidden="true">'
    '<rect width="100" height="100" fill="var(--tile)"/>'
    '<g fill="none" stroke="var(--blue)" stroke-width="9">'
    + "".join(f'<path d="M{r} 0a{r} {r} 0 0 1-{r} {r}"/><path d="M{100 - r} 100a{r} {r} 0 0 1 {r}-{r}"/>'
              for r in (26, 50, 74))
    + '</g><circle cx="50" cy="50" r="5.5" fill="var(--gold)"/></svg>'
)


def fmt(value):
    """Format milliseconds the Portuguese way: decimal comma."""
    return f"{value:.1f}".replace(".", ",")


def fmt_when(iso):
    moment = datetime.fromisoformat(iso)
    return f"{moment.day} {MONTHS[moment.month - 1]} {moment.year}, {moment:%H:%M} UTC"


def sparkline(values, width=300, height=64, pad=6):
    """Line chart of the medians. Failed rounds (None) break the line and get a mark."""
    known = [v for v in values if v is not None]
    if not known:
        return ""
    low, high = min(known), max(known)
    span = (high - low) or 1.0
    step = (width - 2 * pad) / max(len(values) - 1, 1)

    def point(index, value):
        y = height - pad - (value - low) / span * (height - 2 * pad)
        return pad + index * step, y

    segments, current, marks = [], [], []
    for index, value in enumerate(values):
        if value is None:
            if current:
                segments.append(current)
                current = []
            marks.append(f'<rect x="{pad + index * step - 1.5:.1f}" y="{height - 9}" width="3" height="9" fill="var(--gold)"/>')
        else:
            current.append(point(index, value))
    if current:
        segments.append(current)

    lines = ""
    for segment in segments:
        if len(segment) == 1:
            x, y = segment[0]
            lines += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="var(--blue)"/>'
        else:
            coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in segment)
            lines += f'<polyline points="{coords}" fill="none" stroke="var(--blue)" stroke-width="2" stroke-linejoin="round"/>'
    last = ""
    if values[-1] is not None:
        x, y = point(len(values) - 1, values[-1])
        last = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="var(--gold)"/>'
    label = f"Evolução da latência: entre {fmt(low)} e {fmt(high)} milissegundos em {len(values)} medições"
    return (f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{label}">'
            f'<line x1="0" y1="{height - 0.5}" x2="{width}" y2="{height - 0.5}" stroke="var(--line)"/>'
            f'{lines}{"".join(marks)}{last}</svg>')


def target_row(name, rounds):
    values = history.series(rounds, name)
    latest = rounds[-1]["alvos"].get(name) if rounds else None
    if latest and latest["mediana"] is not None:
        value = f'<div class="valor">{fmt(latest["mediana"])} <small>ms</small></div>'
    else:
        value = '<div class="valor falhou">sem resposta</div>'
    known = [v for v in values if v is not None]
    caption = f"{fmt(min(known))} – {fmt(max(known))} ms em {len(values)} medições" if known else "sem dados"
    uptime = history.availability(rounds, name)
    uptime_text = "–" if uptime is None else f"{fmt(uptime)} %"
    return (
        f'<section class="alvo"><div><h2>{escape(name)}</h2></div>{value}'
        f'<div class="grafico">{sparkline(values)}<p>{caption}</p></div>'
        f'<p class="extra"><b>{uptime_text}</b> respostas</p></section>'
    )


def render(names, rounds, scheme=None):
    """Return the whole page. `scheme` ("claro"/"escuro") forces a colour scheme."""
    attr = f' data-esquema="{scheme}"' if scheme else ""
    if rounds:
        when = f"Última medição: {fmt_when(rounds[-1]['quando'])}"
        body = "".join(target_row(name, rounds) for name in names)
    else:
        when = "Ainda sem medições"
        body = '<p class="vazio">A primeira medição ainda não correu.</p>'
    return f"""<!DOCTYPE html>
<html lang="pt-PT"{attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>pulso — latência medida de hora a hora</title>
<meta name="description" content="Página de estado gerada pelo pulso: latência TCP de alguns sítios, medida de hora a hora.">
<style>{CSS}</style>
</head>
<body>
<main>
<header>{TILE}<div><h1>pulso</h1><p class="lema">Quanto tempo demora a chegar lá.</p></div></header>
<p class="quando">{when}</p>
{body}
<footer>
<p>Cada valor é a mediana do tempo de abertura de uma ligação TCP à porta 443, em cinco tentativas.
As medições partem dos servidores do GitHub Actions, por isso não representam a latência de casa de ninguém.
As marcas amarelas na base de um gráfico assinalam medições sem resposta.</p>
<p>Página gerada pelo <a href="https://github.com/yurancarrelo/pulso">pulso</a>, sem JavaScript.</p>
</footer>
</main>
</body>
</html>
"""
