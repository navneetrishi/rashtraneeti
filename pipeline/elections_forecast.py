"""The Newswalas forecast: our own estimate for every seat, kept apart from the survey, which is never changed.

  python pipeline/elections_forecast.py uttar-pradesh 2026-12-29

Reads seats.json and survey.json, writes forecast.json beside them. Run it again after new survey data (elections_import.py
does this by itself). One rule runs for all seats: there are no hand-made changes to any seat, party or total, and none should
be added. If a seat looks wrong, check its survey entries or change the rule for every seat.

1. What past results lead us to expect. The survey's NDA-minus-PDA lead is fitted, across all seats, on the 2022 lead, the 2017
   lead, who led in the 2024 Lok Sabha election, whether RLD or SBSP (now with NDA) was in the top two in 2022, and the region.
   The fit gives less weight to seats that stand far out. The statewide mood therefore comes from the survey.
2. How far a seat's survey may depart from that. Seats really do move on their own: between 2017 and 2022 by about LOCAL points
   (standard deviation, measured by the same kind of fit). The rest of the scatter is treated as survey error, whose size is
   estimated from the survey itself. It has fat tails, so a seat far out of line is pulled back more than one slightly out.
3. Every other party keeps its survey share. Chances come from DRAWS simulated elections in which all seats can miss together
   (STATE points on the lead), each region together (REGION) and each seat alone. STATE and REGION are our assumptions."""
import json
import os
import sys
from math import gamma, pi

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NDA, PDA, MOVED = ("BJP", "AD(S)", "NISHAD"), ("SP", "INC"), ("RLD", "SBSP")
LOCAL, STATE, REGION, OTHER, DRAWS = 8.6, 6.0, 3.0, 4.0, 40000


def lead(top, polled, moved):
    """NDA minus PDA in points of votes polled, with RLD and SBSP on the side given for that year. None when neither side was in the top two."""
    side = lambda p: moved.get(p) or ("N" if p in NDA else "P" if p in PDA else "")
    (_, a, x), (_, b, y) = top
    a, b = side(a), side(b)
    gap = (x - y) / polled * 100
    if a == b or not (a or b):
        return None
    return gap if a == "N" or (not a and b == "P") else -gap


def fit(X, y):
    w = np.ones(len(y))
    for _ in range(100):
        r = w ** 0.5
        c, *_ = np.linalg.lstsq(X * r[:, None], y * r, rcond=None)
        e = y - X @ c
        w = np.minimum(1, 1.345 * 1.4826 * np.median(abs(e)) / np.maximum(abs(e), 1e-9))
    return X @ c, e


def main(state, date):
    folder = os.path.join(ROOT, "data", "elections", state)
    S = json.load(open(os.path.join(folder, "seats.json"), encoding="utf-8"))["seats"]
    V = [json.load(open(os.path.join(folder, "survey.json"), encoding="utf-8"))["seats"][str(s["no"])]["v"] for s in S]
    regions = sorted({s["rg"] for s in S})
    n = np.array([sum(v.get(p, 0) for p in NDA + MOVED) for v in V])
    p = np.array([sum(v.get(q, 0) for q in PDA) for v in V])
    rows = []
    for s in S:
        polled, led = s["r22"]["polled"], s["ls24"]["lead"]
        a = lead(s["r22"]["top"], polled, {"RLD": "P", "SBSP": "P"})
        b = lead(s["r17"]["top"], polled, {"SBSP": "N"})
        rows.append([1, a or 0, a is None, b or 0, b is None, any(t[1] in MOVED for t in s["r22"]["top"]), led == "NDA", led not in ("NDA", "PDA")]
                    + [s["rg"] == g for g in regions[1:]])
    expect, gap = fit(np.array(rows, float), n - p)

    grid = np.linspace(-80, 80, 3201)
    real = np.exp(-grid ** 2 / 2 / LOCAL ** 2)
    error = lambda x, s: gamma(2) / (gamma(1.5) * (3 * pi) ** 0.5 * s) * (1 + (x / s) ** 2 / 3) ** -2
    size = max(np.arange(1, 15, 0.5), key=lambda s: sum(np.log((real * error(d - grid, s)).sum()) for d in gap))
    keep, sd = [], []
    for d in gap:
        q = real * error(d - grid, size)
        q /= q.sum()
        keep.append((q * grid).sum())
        sd.append(((q * (grid - keep[-1]) ** 2).sum()) ** 0.5)
    F, sd, both = expect + np.array(keep), np.array(sd), n + p
    F = np.clip(F, -both, both)

    rnd = np.random.default_rng(2027)
    at = np.array([regions.index(s["rg"]) for s in S])
    Z = F + rnd.normal(0, STATE, (DRAWS, 1)) + rnd.normal(0, REGION, (DRAWS, len(regions)))[:, at] + rnd.normal(0, 1, (DRAWS, len(S))) * sd
    rest = [{k: x for k, x in v.items() if k not in NDA + MOVED + PDA} for v in V]
    third = np.array([max([x for k, x in r.items() if k != "OTH"] or [0]) for r in rest]) + rnd.normal(0, OTHER, (DRAWS, len(S)))
    a, b = (both + Z) / 2, (both - Z) / 2
    wn, wp = (a > b) & (a > third), (b >= a) & (b > third)
    N, P, maj = wn.sum(1), wp.sum(1), len(S) // 2 + 1
    pc = lambda x: int(round(float(x) * 100))
    ch = {"NDA": pc((N >= maj).mean()), "PDA": pc((P >= maj).mean())}
    ch["none"] = 100 - ch["NDA"] - ch["PDA"]
    out = {"date": date, "range": {"NDA": [int(x) for x in np.percentile(N, [100 / 6, 500 / 6])], "PDA": [int(x) for x in np.percentile(P, [100 / 6, 500 / 6])]}, "chance": ch}
    seats = {}
    for i, s in enumerate(S):
        v = {"NDA": round((both[i] + F[i]) / 2, 1), "PDA": round((both[i] - F[i]) / 2, 1), **{k: round(x, 1) for k, x in rest[i].items()}}
        seats[str(s["no"])] = {"v": v, "c": {"NDA": pc(wn[:, i].mean()), "PDA": pc(wp[:, i].mean())}}
    line = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(folder, "forecast.json"), "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(f'"{k}":{line(v)}' for k, v in out.items()) + ',\n"seats":{\n' + ",\n".join(f'"{k}":{line(v)}' for k, v in seats.items()) + "\n}}\n")
    print(f"survey error size {size}, half the seats kept within {np.median(abs(F - (n - p))):.1f} points of the survey, lead changes side in {int(((F > 0) != (n > p)).sum())} seats", out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
