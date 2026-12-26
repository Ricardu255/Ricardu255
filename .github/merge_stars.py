"""Render a stable pixel sky from the GitHub search count supplied on stdin."""
import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.etree import ElementTree

# Leave the lettering, clock tower and crescent clear in both layouts.
FIRST = [(238, 17), (253, 9), (262, 27), (284, 18), (301, 8),
         (313, 23), (325, 12), (353, 10), (363, 24), (405, 25)]


def positions():
    yield from FIRST
    # Add successively smaller lights without moving any existing stars.
    points = [(x, y) for x in range(6, 428)
              for y in range(4, 12 if x < 234 else 38)
              if not (331 <= x <= 354 or 373 <= x <= 401 and y <= 33)]
    random.Random(255).shuffle(points)
    placed = list(FIRST)
    for spacing in (12, 8, 6, 4, 2, 1):
        for x, y in points:
            if all((x - a)**2 + (y - b)**2 >= spacing**2 for a, b in placed):
                placed.append((x, y))
                yield x, y


def phase_for(hour):
    if 5 <= hour < 8:
        return "dawn"
    if 8 <= hour < 17:
        return "day"
    if 17 <= hour < 19:
        return "dusk"
    return "night"


def render(template, result, phase="night"):
    count = result.get("total_count")
    if result.get("incomplete_results") is not False or type(count) is not int or count < 0:
        raise ValueError("Incomplete GitHub search. Keeping the previous sky.")

    layers = [f'<g id="merge-stars" data-count="{count}" shape-rendering="crispEdges">']
    if count >= 4:
        points = " ".join(f"{x},{y}" for x, y in FIRST[:4])
        layers.append(f'<polyline points="{points}" fill="none" stroke="#dbbcff" '
                      'stroke-width=".7" stroke-dasharray="1.5 1" opacity=".8" shape-rendering="geometricPrecision"/>')
    sky = positions()
    for n in range(1, count + 1):
        x, y = next(sky)
        gold = n == 5 or n % 10 == 0
        color = "#ffcf59" if gold else "#cfabff"
        r = 5 if n == 5 else 4 if n <= 10 else 3 if gold else 2
        if gold and 10 <= n <= 100:
            layers.append(f'<circle cx="{x}" cy="{y}" r="{r + 2}" fill="#ffcf70" opacity=".18"/>')
        if n > 100 or (n > 30 and not gold and n % 3):
            shape = f'<rect width="1" height="1" fill="{color}"/>'
        else:
            shape = (f'<path fill="{color}" d="M{-r} 0H{r + 1}v1H{-r}zM0 {-r}h1V{r + 1}H0z'
                     'M-1 -1h3v3h-3z"/><rect width="1" height="1" fill="#fffbe3"/>')
        layers.append(f'<g class="spark" transform="translate({x} {y})" '
                      f'style="animation-delay:-{n * 7 % 36 / 10}s">{shape}</g>')
    layers.append("</g>")
    marker = "<!-- MERGE_STARS -->"
    if template.count(marker) != 1:
        raise ValueError("Missing or duplicate star layer")
    svg = template.replace(marker, "\n".join(layers))
    svg = svg.replace('data-phase="night"', f'data-phase="{phase}"')
    ElementTree.fromstring(svg)
    return svg


if __name__ == "__main__":
    source = Path("assets/night.svg").read_text(encoding="utf-8")
    hour = datetime.now(timezone(timedelta(hours=8))).hour
    sys.stdout.buffer.write(render(source, json.load(sys.stdin), phase_for(hour)).encode("utf-8"))
