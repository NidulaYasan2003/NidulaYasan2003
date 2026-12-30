"""Build public GitHub profile artwork using Python's standard library."""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

OUT = Path("assets")
QUERY = """query($login:String!) {
  user(login:$login) {
    contributionsCollection {
      totalCommitContributions totalPullRequestContributions
      totalPullRequestReviewContributions
      contributionCalendar { weeks { contributionDays { weekday contributionCount } } }
    }
  }
}"""

def fetch():
    payload = {"query": QUERY, "variables": {"login": "NidulaYasan2003"}}
    request = Request("https://api.github.com/graphql", data=json.dumps(payload).encode(),
        headers={"Authorization":"Bearer " + os.environ["GH_TOKEN"], "Content-Type":"application/json"})
    with urlopen(request, timeout=40) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError(result["errors"][0]["message"])
    return result["data"]["user"]["contributionsCollection"]

def canvas(width, height, title):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><title>{title}</title>'

def trophies(data, active, preview=False):
    stats = [("Commits", data["totalCommitContributions"], "#5fe6cd"),
             ("Pull requests", data["totalPullRequestContributions"], "#91baff"),
             ("PR reviews", data["totalPullRequestReviewContributions"], "#bca4ff"),
             ("Active days", active, "#ffd078")]
    svg = canvas(1000, 184, "GitHub activity over the past year")
    svg += '<style>@media(prefers-reduced-motion:no-preference){@keyframes lift{50%{transform:translateY(-5px)}}.cup{animation:lift 3s ease-in-out infinite}}</style>'
    for i,(label,count,color) in enumerate(stats):
        svg += f'''<g transform="translate({i*252} 0)" font-family="DejaVu Sans,sans-serif" text-anchor="middle">
<rect width="244" height="184" rx="18" fill="#101f39"/>
<g transform="translate(122 47)" fill="{color}"><g class="cup" style="animation-delay:-{i*.55}s">
<path d="M-21-22H21Q21 8 4 11V21H16V27H-16V21H-4V11Q-21 8-21-22"/>
<path d="M-20-15H-32Q-32 4-14 4M20-15H32Q32 4 14 4" fill="none" stroke="{color}" stroke-width="4"/>
<path d="M0-16 3-9 11-9 5-4 7 4 0 0-7 4-5-4-11-9-3-9Z" fill="#101f39"/>
</g></g>
<text x="122" y="124" font-size="41" font-weight="bold" fill="#fff">{'···' if preview else format(int(count), ',')}</text>
<text x="122" y="159" font-size="21" fill="{color}">{label}</text></g>'''
    return svg + "</svg>"

def snake(weeks, preview=False):
    cells = [(22+18*i,60+18*d["weekday"],d["contributionCount"])
             for i,w in enumerate(weeks)
             for d in sorted(w["contributionDays"],key=lambda d:d["weekday"],reverse=bool(i%2))]
    width = 26+18*len(weeks)
    svg = canvas(width,226,"Contribution snake • one column per week")
    svg += f'<rect width="{width}" height="226" rx="16" fill="#0b162b"/>'
    cells.sort(key=lambda c:(c[1], c[0] if ((c[1]-60)//18)%2==0 else -c[0]))
    title = "SNAKE PREVIEW" if preview else "CONTRIBUTIONS"
    total = "Awaiting first refresh" if preview else f"{sum(c[2] for c in cells):,} in the past year"
    svg += f'<g font-family="monospace" font-size="17"><text x="18" y="31" fill="#7cf4db" letter-spacing="2">{title}</text><text x="{width-18}" y="31" text-anchor="end" fill="#c1c7ff">{total}</text></g>'
    path = "M" + " L".join(f"{x} {y}" for x,y,_ in cells)
    if not preview:
        counts = [sum(day["contributionCount"] for day in week["contributionDays"]) for week in weeks]
        for i,n in enumerate(counts):
            h=round(24*n/max(1,max(counts)))+2
            svg+=f'<rect x="{15+18*i}" y="{213-h}" width="14" height="{h}" rx="2" fill="#9285fb"/>'
    rules, dots = [], []
    for i,(x,y,n) in enumerate(cells):
        color = ["#21314b","#37447e","#7066d5","#41b6ce","#73f3d9"][min(4,n.bit_length())]
        if n:
            t = 90*i/max(1,len(cells)-1)
            rules.append(f'@keyframes eat{i}{{0%,{t:.3f}%{{fill:{color}}}{t+.1:.3f}%,95%{{fill:#21314b}}100%{{fill:{color}}}}}.d{i}{{animation:eat{i} 30s linear infinite}}')
        dots.append(f'<rect class="d{i}" x="{x-7}" y="{y-7}" width="14" height="14" rx="3" fill="{color}"/>')
    svg += '<style>@media(prefers-reduced-motion:no-preference){' + ''.join(rules) + '}@media(prefers-reduced-motion:reduce){.runner{display:none}}</style>'
    svg += ''.join(dots) + '<g class="runner">'
    for j in range(11,-1,-1):
        delay = j*27/max(1,len(cells)-1)
        svg += f'<g visibility="hidden"><set attributeName="visibility" to="visible" begin="{delay:.4f}s" dur="indefinite"/><animateMotion path="{path}" dur="30s" begin="{delay:.4f}s" repeatCount="indefinite" calcMode="linear" keyPoints="0;1;1" keyTimes="0;0.9;1"/>'
        svg += f'<circle r="{9-j*.5}" fill="{"#ffdf89" if j==0 else ["#ff938b","#e17ea9","#b885e8","#867bea"][min(3,j//3)]}"/>'
        if j==0:
            svg += '<circle cx="-3" cy="-1" r="1.6"/><circle cx="3" cy="-1" r="1.6"/>'
        svg += '</g>'
    return svg + '</g></svg>'

def build(data, preview=False):
    weeks = data["contributionCalendar"]["weeks"]
    if not weeks or not any(w["contributionDays"] for w in weeks):
        raise ValueError("Empty calendar")
    active = sum(d["contributionCount"]>0 for w in weeks for d in w["contributionDays"])
    OUT.mkdir(exist_ok=True)
    (OUT/"trophies.svg").write_text(trophies(data,active,preview),encoding="utf-8")
    (OUT/"snake.svg").write_text(snake(weeks,preview),encoding="utf-8")

if __name__ == "__main__":
    build(fetch())
