"""Build the static exhibit from the archived model. Run with Python 3."""
import json
import math
from collections import Counter, defaultdict
from datetime import date
from html import escape
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "WCLIVE" / "cache"


def read(name):
    return json.loads((CACHE / (name + ".json")).read_text())


def name(country):
    return escape({"IR Iran": "Iran"}.get(country, country))


def probabilities(match):
    values = match["pre_match_probabilities"]
    return [values[key] for key in ("home_win", "draw", "away_win")]


def percents(match):
    # Largest remainders keep the three displayed values at exactly 100.0%.
    scaled = [p * 1000 for p in probabilities(match)]
    tenths = [math.floor(value) for value in scaled]
    order = sorted(range(3), key=lambda i: scaled[i] - tenths[i], reverse=True)
    for i in order[:1000 - sum(tenths)]:
        tenths[i] += 1
    return [f"{value / 10:.1f}%" for value in tenths]


def validate(teams, matches, fixtures):
    groups = defaultdict(set)
    for team in teams:
        groups[team["group"]].add(team["country"])
    if set(groups) != set("ABCDEFGHIJKL") or len({t["country"] for t in teams}) != 48 or len(teams) != 48:
        raise ValueError("Expected 48 distinct teams in groups A through L")
    schedule = {m["match_id"]: (m["group"], m["team_a"], m["team_b"]) for m in fixtures}
    seen_ids = set()
    pairs = defaultdict(Counter)
    for match in matches:
        group, home, away = (match[k] for k in ("group", "home", "away"))
        key = match["match_id"]
        if key in seen_ids or schedule.get(key) != (group, home, away):
            raise ValueError(f"Fixture identity mismatch: {key}")
        seen_ids.add(key)
        values = probabilities(match)
        if not all(0 <= p <= 1 for p in values) or not math.isclose(sum(values), 1, abs_tol=0.00001):
            raise ValueError(f"Invalid forecast: {key}")
        pairs[group][frozenset((home, away))] += 1
    if seen_ids != set(schedule) or len(schedule) != len(fixtures):
        raise ValueError("Schedule and baseline IDs differ")
    for group, countries in groups.items():
        if len(countries) != 4 or pairs[group] != Counter(map(frozenset, combinations(countries, 2))):
            raise ValueError(f"Incomplete round robin: {group}")


def group_panel(group, matches):
    rows = []
    points = Counter()
    for match in matches:
        home, away = match["home"], match["away"]
        win, draw, lose = probabilities(match)
        points[home] += 3 * win + draw
        points[away] += 3 * lose + draw
        cells = "".join(f"<td>{p}</td>" for p in percents(match))
        rows.append(f'<tr><th scope="row">{name(home)} <small>vs</small> {name(away)}</th>{cells}</tr>')
    bars = []
    for team, value in sorted(points.items(), key=lambda item: (-item[1], item[0])):
        bars.append(f'<li><span>{name(team)}</span><i aria-hidden="true"><b style="width:{value / 9 * 100:.2f}%"></b></i><strong>{value:.2f}</strong></li>')
    return f"""<details id="group-{group}"{' open' if group == 'A' else ''}>
<summary><strong>Group {group}</strong><span>{' · '.join(name(t) for t in sorted(points))}</span></summary>
<div class="panel"><section><h3>Expected points</h3><p>Across three matches, out of nine.</p><ul class="bars">{''.join(bars)}</ul></section>
<section><h3>Match forecasts</h3><table><thead><tr><th scope="col">Match</th><th scope="col">Team 1 win</th><th scope="col">Draw</th><th scope="col">Team 2 win</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></section></div></details>"""


def build():
    matches = read("derived/fixture_model_baselines")
    teams = read("derived/team_strengths")
    validate(teams, matches, read("fixtures_master"))
    closest = min(matches, key=lambda m: abs(probabilities(m)[0] - probabilities(m)[2]))
    labels = (name(closest["home"]), "Draw", name(closest["away"]))
    legend = []
    segments = []
    for i, (label, pct) in enumerate(zip(labels, percents(closest))):
        legend.append(f'<div class="outcome c{i}"><dt>{label}</dt><dd>{pct}</dd></div>')
        segments.append(f'<i class="s{i}" style="width:{pct}"></i>')
    panels = [group_panel(g, [m for m in matches if m["group"] == g]) for g in "ABCDEFGHIJKL"]
    stamp = date.fromisoformat(read("master_cache")["metadata"]["generated_at"][:10])
    template = Path(__file__).with_name("template.html").read_text()
    replacements = {"DATE": stamp.strftime("%B %d, %Y"), "MATCH": f'{labels[0]} <em>vs</em> {labels[2]}',
                    "GROUP": escape(closest["group"]), "BAR": "".join(segments),
                    "LEGEND": "".join(legend), "PANELS": "\n".join(panels)}
    for key, value in replacements.items():
        template = template.replace("{{" + key + "}}", value)
    (ROOT / "index.html").write_text(template)


if __name__ == "__main__":
    build()
