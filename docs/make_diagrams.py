"""Regenerate the four RedDrop diagrams (needs Graphviz `dot` and matplotlib).

    python docs/make_diagrams.py
"""

from __future__ import annotations

import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "DejaVu Sans"
HEAD = f'bgcolor="white"; node [fontname="{FONT}", fontsize=11]; edge [fontname="{FONT}", fontsize=9, color="#54657a"];'

USE_CASE = f"""digraph usecase {{ rankdir=LR; {HEAD}
  don [label="Donor", shape=box, style="rounded,filled", fillcolor="#FDE7EA"];
  stf [label="Blood bank staff", shape=box, style="rounded,filled", fillcolor="#E6E6E6"];
  hos [label="Hospital", shape=box, style="rounded,filled", fillcolor="#DDF1FA"];
  node [shape=ellipse, style=filled, fillcolor="white", color="#C8102E"];
  a1 [label="Book a slot or a blood drive"]; a2 [label="Answer RapidPass"]; a3 [label="Follow the Blood Journey"]; a4 [label="See vitals and badges"];
  node [color="#212529"];
  b1 [label="Screen and collect"]; b2 [label="Test and release units"]; b3 [label="Watch stock and cold chain"]; b4 [label="Approve, crossmatch, issue"]; b5 [label="Plan drives and campaigns"];
  node [color="#0077A8"];
  c1 [label="Request blood"]; c2 [label="Follow delivery"];
  don -> a1; don -> a2; don -> a3; don -> a4; stf -> b1; stf -> b2; stf -> b3; stf -> b4; stf -> b5; hos -> c1; hos -> c2;
}}"""

DATA_FLOW = f"""digraph dfd {{ rankdir=LR; {HEAD}
  user [label="Donor, staff or hospital", shape=box];
  web [label="Browser app\\n(HTML, CSS, JS)", shape=ellipse, style=filled, fillcolor="#FDE7EA"];
  api [label="JSON API", shape=ellipse, style=filled, fillcolor="#E6E6E6"];
  hub [label="RedDropHub\\nrules R1-R20", shape=ellipse, style=filled, fillcolor="#DDF1FA"];
  db [label="SQLite\\n24 tables", shape=cylinder, style=filled, fillcolor="#E3F1DA"];
  user -> web [label="clicks"]; web -> api [label="fetch"]; api -> hub [label="call"]; hub -> db [label="SQL"]; db -> hub; hub -> api; api -> web [label="JSON"];
}}"""

ACTIVITY = f"""digraph act {{ rankdir=TB; {HEAD} node [shape=box, style="rounded,filled", fillcolor="white", color="#C8102E"];
  subgraph cluster_u {{ label="Staff"; style=filled; fillcolor="#F0F0F0"; a1 [label="Check in and screen"]; a2 [label="Collect the bag"]; a3 [label="Enter test results"]; a4 [label="Approve and crossmatch"]; a5 [label="Issue and deliver"]; }}
  subgraph cluster_s {{ label="System"; style=filled; fillcolor="#FDE7EA"; b1 [label="R4-R6: vitals pass or defer"]; b2 [label="R9: three units in quarantine"]; b3 [label="R10: reactive discards, clear releases"]; b4 [label="R13-R15: first to expire, compatible, reserved"]; b5 [label="R17-R18: crossmatch, status flow"]; }}
  a1 -> b1 -> a2 -> b2 -> a3 -> b3 -> a4 -> b4 -> a5 -> b5;
}}"""

def render_dot(name: str, src: str) -> None:
    path = os.path.join(HERE, name + ".dot")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(src)
    subprocess.run(["dot", "-Tpng", "-Gdpi=130", path, "-o", os.path.join(HERE, name + ".png")], check=True)


def sequence() -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    actors = ["Staff", "Browser", "API", "RedDropHub", "SQLite"]
    msgs = [(0, 1, "press Approve and reserve"), (1, 2, "POST /api/request/approve"), (2, 3, "approve()"), (3, 4, "read available units (first to expire first)"), (4, 3, "rows"), (3, 3, "check compatibility and Rh"), (3, 4, "UPDATE units SET reserved"), (3, 2, "reserved count"), (2, 1, "JSON"), (1, 0, "toast and updated request")]
    fig, ax = plt.subplots(figsize=(11, 7))
    for i, a in enumerate(actors):
        ax.text(i, 0.3, a, ha="center", fontsize=11, bbox=dict(boxstyle="round", fc="#FDE7EA", ec="#C8102E"))
        ax.plot([i, i], [0, -len(msgs) - 0.5], color="#9ca3af", lw=1, ls="--")
    for n, (a, b, t) in enumerate(msgs):
        y = -n - 0.5
        ax.annotate("", xy=(b, y), xytext=(a, y), arrowprops=dict(arrowstyle="->", color="#C8102E"))
        ax.text((a + b) / 2, y + 0.1, t, ha="center", fontsize=9)
    ax.set_xlim(-0.5, 4.5)
    ax.set_ylim(-len(msgs) - 1, 1)
    ax.axis("off")
    fig.savefig(os.path.join(HERE, "03-sequence-diagram.png"), dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    render_dot("01-use-case-diagram", USE_CASE)
    render_dot("02-activity-diagram", ACTIVITY)
    render_dot("04-data-flow-diagram", DATA_FLOW)
    sequence()
