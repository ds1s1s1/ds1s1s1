"""Draws assets/stats-dark.svg and assets/stats-light.svg from public GitHub data."""
import collections, json, os, urllib.request

USER = "ds1s1s1"
QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{contributionCalendar{totalContributions}}
 pullRequests(states:MERGED){totalCount}
 repositories(first:100,isFork:false,privacy:PUBLIC,ownerAffiliations:OWNER){nodes{
  releases{totalCount} languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""
THEMES = {
    "dark": dict(bg="#10141d", line="#2a2f3a", big="#f3efe6", small="#a9a394"),
    "light": dict(bg="#ffffff", line="#d1d9e0", big="#1f2328", small="#59636e"),
}
SKIP = {"HTML", "CSS", "Batchfile", "Dockerfile"}


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"u": USER}}).encode()
    headers = {"Authorization": "bearer " + os.environ["GH_TOKEN"], "User-Agent": "profile-stats"}
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com/graphql", body, headers), timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def draw(user, t):
    repos = user["repositories"]["nodes"]
    numbers = [
        (user["contributionsCollection"]["contributionCalendar"]["totalContributions"], "Contributions this year"),
        (user["pullRequests"]["totalCount"], "Merged pull requests"),
        (sum(r["releases"]["totalCount"] for r in repos), "Releases"),
    ]
    size, color = collections.Counter(), {}
    for r in repos:
        for e in r["languages"]["edges"]:
            if e["node"]["name"] not in SKIP:
                size[e["node"]["name"]] += e["size"]
                color[e["node"]["name"]] = e["node"]["color"] or "#888888"
    top = size.most_common(5)
    total = sum(n for _, n in top)
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 196" width="840" height="196" '
        "font-family=\"'Segoe UI',Ubuntu,'Helvetica Neue',sans-serif\">",
        f'<rect x=".5" y=".5" width="839" height="195" rx="12" fill="{t["bg"]}" stroke="{t["line"]}"/>',
        '<clipPath id="c"><rect x="32" y="118" width="776" height="10" rx="5"/></clipPath>',
    ]
    for i, (n, label) in enumerate(numbers):
        x = 32 + i * 268
        out.append(f'<text x="{x}" y="60" font-size="34" font-weight="700" fill="{t["big"]}">{n:,}</text>')
        out.append(f'<text x="{x}" y="86" font-size="15" fill="{t["small"]}">{label}</text>')
    x = 32.0
    for i, (name, n) in enumerate(top):
        w = 776 * n / total
        out.append(f'<rect clip-path="url(#c)" x="{x:.1f}" y="118" width="{max(w - 3, 1):.1f}" height="10" fill="{color[name]}"/>')
        lx = 32 + i * 158
        out.append(f'<circle cx="{lx + 5}" cy="158" r="5" fill="{color[name]}"/>')
        out.append(
            f'<text x="{lx + 17}" y="163" font-size="15" fill="{t["big"]}">{name} '
            f'<tspan fill="{t["small"]}">{100 * n / total:.0f}%</tspan></text>'
        )
        x += w
    return "\n".join(out) + "\n</svg>\n"


if __name__ == "__main__":
    user = fetch()
    assert user["repositories"]["nodes"], "no repositories returned"
    for name, theme in THEMES.items():
        with open(f"assets/stats-{name}.svg", "w", encoding="utf-8", newline="\n") as f:
            f.write(draw(user, theme))
