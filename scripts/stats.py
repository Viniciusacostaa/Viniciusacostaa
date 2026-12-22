#!/usr/bin/env python3
"""Gera os cartões de estatísticas e linguagens (roda no GitHub Actions)."""
import json, os, sys, urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "Viniciusacostaa")
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{totalCommitContributions totalPullRequestContributions
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
  nodes{languages(first:10){edges{size node{name}}}}}}}"""
THEMES = {"dark": ("#11161f", "#2a2f3d", "#d7dae0", "#8b93a3", "#a78bfa"),
          "light": ("#faf9fd", "#d8d4e6", "#1f2430", "#5b6272", "#5b21b6")}

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(str(data["errors"]))
    return data["data"]["user"]

def resumo(u):
    c = u["contributionsCollection"]
    melhor = atual = 0
    for w in c["contributionCalendar"]["weeks"]:
        for d in w["contributionDays"]:
            atual = atual + 1 if d["contributionCount"] else 0
            melhor = max(melhor, atual)
    stats = [("Contribuições (12 meses)", c["contributionCalendar"]["totalContributions"]),
             ("Commits (12 meses)", c["totalCommitContributions"]),
             ("Pull requests (12 meses)", c["totalPullRequestContributions"]),
             ("Repositórios públicos", u["repositories"]["totalCount"]),
             ("Maior sequência (dias)", melhor)]
    total = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            total[e["node"]["name"]] = total.get(e["node"]["name"], 0) + e["size"]
    soma = sum(total.values()) or 1
    langs = [(n, v * 100 / soma) for n, v in sorted(total.items(), key=lambda i: -i[1])[:5]]
    return stats, langs

def card(nome, tema, titulo, corpo):
    bg, line, _, _, accent = THEMES[tema]
    (OUT / f"{nome}-{tema}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="414" height="210" viewBox="0 0 414 210" font-family="ui-monospace,Consolas,monospace" font-size="13">'
        f'<rect x=".5" y=".5" width="413" height="209" rx="10" fill="{bg}" stroke="{line}"/>'
        f'<text x="22" y="34" fill="{accent}" font-size="16">{titulo}</text>{corpo}</svg>', encoding="utf-8")

def render(stats, langs):
    OUT.mkdir(parents=True, exist_ok=True)
    for tema, (_, line, text, muted, accent) in THEMES.items():
        s = "".join(f'<text x="22" y="{68+i*30}" fill="{muted}">{escape(k)}</text>'
                    f'<text x="392" y="{68+i*30}" fill="{text}" text-anchor="end">{v}</text>' for i, (k, v) in enumerate(stats))
        card("stats", tema, "Estatísticas", s)
        l = ""
        for i, (n, p) in enumerate(langs):
            y = 62 + i * 30
            valor = "—" if p is None else f"{p:.1f}%"
            l += (f'<text x="22" y="{y+6}" fill="{text}">{escape(n)}</text>'
                  f'<rect x="138" y="{y-3}" width="190" height="8" rx="4" fill="{line}"/>'
                  f'<rect x="138" y="{y-3}" width="{1.9*(p or 0):.0f}" height="8" rx="4" fill="{accent}"/>'
                  f'<text x="392" y="{y+6}" fill="{muted}" text-anchor="end">{valor}</text>')
        card("langs", tema, "Linguagens mais usadas", l)

if __name__ == "__main__":
    if "--demo" in sys.argv:  # prévia sem números inventados
        render([(k, "—") for k in ["Contribuições (12 meses)", "Commits (12 meses)", "Pull requests (12 meses)", "Repositórios públicos", "Maior sequência (dias)"]],
               [(n, None) for n in ["C#", "TypeScript", "C++", "CSS", "HTML"]])
    else:
        render(*resumo(fetch()))
