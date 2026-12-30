"""The Newswalas forecast for a state where we have no survey of our own (Punjab, Uttarakhand and Goa, December 2026).

  python pipeline/elections_forecast_polls.py punjab 2026-12-29

Reads votes.json (votes by side in every seat, 2017 to 2024) and polls.json (published polls by other agencies), writes
forecast.json. One rule runs for all seats: no seat and no seat total is ever set or adjusted by hand. When a survey of our own arrives, import it (elections_import.py) and use elections_forecast.py instead.

1. The statewide share of each side is an average of the polls in polls.json. A newer poll counts for more: the weight halves
   every HALF days before the date of the forecast. Sample sizes are not used, because most agencies did not publish them.
   The shares are never set by hand or chosen to reach a number of seats.
2. How far a seat stands from the state average is carried over from its last two elections, the 2022 assembly and the 2024
   Lok Sabha. How much to carry over is measured on the round before: the 2022 result fitted on 2017 and the 2019 Lok Sabha.
   In Punjab that is little, because seats moved a great deal, so the forecast keeps most seats fairly close together.
   Sides that are allies now are added together in every past election ("order" in votes.json; "own" says how many of the sides
   every poll gives a figure for, and the rest of the vote is split as in the polls that name the smaller sides).
   The smaller sides named in "small" in votes.json do badly in, or stay out of, Lok Sabha elections. For them only the assembly
   elections are used, each with a measure of its own (2022 fitted on 2017).
   In Punjab BSP fought the 2022 election with SAD; its votes there are moved to the others up to what it polled alone in 2024.
3. Chances come from DRAWS simulated elections. All seats can miss together (STATE points on each side's share), each region
   together (REGION) and each seat alone (LOCAL, the scatter left by the fit in step 2). STATE and REGION are our assumptions.
   'expect' is the average number of seats in those elections, rounded so that the sides add up to all the seats. The pages
   show it as the projected seats. It is not a count of the seats where a side is ahead: not every lead turns into a win.
   'regions' and 'moves' (from the winner of 2022 to 2027) are the same average split up, rounded to add up to 'expect'.
   'Others' are many small parties and independents. Where votes.json has "one" (the part of the other votes that went to the
   strongest of them in 2022), that candidate can win the seat; without it, as in Punjab, others win nothing.
   'range' holds the middle half of the simulated elections, 'wide' the middle two thirds, 'chance' is that of a majority.

scenario.json, where a state has one, is a "what if": "move" is an assumed change in points to the statewide shares, chosen by the
editor and not found by any poll. The same rule is run again on the shifted shares and the result is written into that file. It
never touches forecast.json, and the page shows it apart from the forecast and calls it a scenario."""
import datetime as dt
import itertools
import json
import os
import sys

import numpy as np

import elections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE, REGION, HALF, DRAWS = 5.0, 3.0, 60, 40000


def add_up(x, rows, cols):
    """Round a table of averages up or down so that its rows and columns come to the given totals, staying as close as possible."""
    low = np.floor(x + 1e-9).astype(int)
    pick = [np.array(p) for p in itertools.product((0, 1), repeat=x.shape[1])]
    options = [[(low[i] + p, float(((low[i] + p - x[i]) ** 2).sum())) for p in pick if (low[i] + p).sum() == rows[i]] for i in range(len(rows))]
    best = min((c for c in itertools.product(*options) if (sum(o[0] for o in c) == cols).all()), key=lambda c: sum(o[1] for o in c))
    return [[int(v) for v in o[0]] for o in best]


def hundred(x, places=1):
    """Round shares so that they still add up to 100."""
    f = 10 ** places
    low = np.floor(np.array(x) * f + 1e-9).astype(int)
    for i in np.argsort(low - np.array(x) * f)[:100 * f - low.sum()]:
        low[i] += 1
    return [int(v) if places == 0 else int(v) / f for v in low]


def main(state, date, shift=None):
    folder = os.path.join(ROOT, "data", "elections", state)
    read = lambda f: json.load(open(os.path.join(folder, f), encoding="utf-8"))
    S, V, polls = read("seats.json")["seats"], read("votes.json"), read("polls.json")["polls"]
    K = V["order"]
    own = V.get("own", 3)
    three = K[:own]
    votes = {y: np.array([V["seats"][str(s["no"])][y] for s in S], float) for y in ("2017", "2019", "2022", "2024")}
    weight = votes["2022"].sum(1)
    share = {y: v / v.sum(1, keepdims=True) * 100 for y, v in votes.items()}
    mean = lambda x: (x * weight[:, None]).sum(0) / weight.sum()
    dev = lambda x: x - mean(x)

    small = V.get("small", [])
    fit = [i for i, k in enumerate(three) if k not in small]
    old = [np.concatenate([dev(share[y])[:, i] for i in fit]) for y in ("2017", "2019", "2022")]
    keep, *_ = np.linalg.lstsq(np.c_[old[0], old[1]], old[2], rcond=None)
    left = float((old[2] - old[0] * keep[0] - old[1] * keep[1]).std())
    local = (left ** 2 - REGION ** 2) ** 0.5

    now = share["2022"].copy()
    if state == "punjab":
        bsp = np.array([V["seats"][str(s["no"])]["bsp"] for s in S], float)
        move = np.minimum(bsp[:, 0] / weight, bsp[:, 1] / votes["2024"].sum(1)) * 100
        now[:, K.index("NDA")] -= move
        now[:, K.index("OTH")] += move
    one = np.array([V["seats"][str(s["no"])].get("one", 0) for s in S], float)
    rivals = K if one.any() else K[:-1]      # who can win a seat

    day = dt.date.fromisoformat
    use = np.array([0.5 ** ((day(date) - day(p["date"])).days / HALF) for p in polls])
    use /= use.sum()
    target = {k: sum(w * p["v"][k] for w, p in zip(use, polls)) for k in three}
    rest, minor = 100 - sum(target.values()), K[own:-1]
    split = [(w, p["v"]) for w, p in zip(use, polls) if all(p["v"][k] is not None for k in minor)]
    whole = sum(w * sum(v[k] for k in K[own:]) for w, v in split)
    part = [sum(w * v[k] for w, v in split) / whole for k in minor]
    target = np.array([*target.values(), *(rest * x for x in part), rest * (1 - sum(part))])

    if shift:
        assert abs(sum(shift.values())) < 1e-9, "a scenario only moves votes between sides"
        target = target + np.array([shift.get(k, 0) for k in K])
    P = target + dev(now) * keep[0] + dev(share["2024"]) * keep[1]
    for i in (K.index(k) for k in small):
        a, b = dev(share["2017"])[:, i], dev(now)[:, i]
        P[:, i] = target[i] + b * (a @ b) / (a @ a)
    for _ in range(100):
        P = np.clip(P, 0.3, None)
        P = P / P.sum(1, keepdims=True) * 100
        P += target - mean(P)
    P = P / P.sum(1, keepdims=True) * 100

    rnd = np.random.default_rng(2027)
    regions = sorted({s["rg"] for s in S})
    at = np.array([regions.index(s["rg"]) for s in S])
    size = np.minimum(1, (P * (100 - P) / (25 * 75)) ** 0.5)   # a side moves by less where it is small
    won, seats = np.zeros((DRAWS, len(K)), int), np.zeros((len(S), len(K)))
    for a in range(0, DRAWS, 5000):
        Z = P + (rnd.normal(0, STATE, (5000, 1, len(K))) + rnd.normal(0, REGION, (5000, len(regions), len(K)))[:, at] + rnd.normal(0, local, (5000, len(S), len(K)))) * size
        Z[..., -1] = Z[..., -1] * one if one.any() else -99
        w = Z.argmax(2)
        for i in range(len(K)):
            won[a:a + 5000, i] = (w == i).sum(1)
            seats[:, i] += (w == i).sum(0)
    maj = len(S) // 2 + 1
    pc = lambda x: int(round(float(x) * 100))
    big = rivals
    m = won.mean(0)[:len(big)]
    e = np.floor(m).astype(int)
    for i in np.argsort(e - m)[:len(S) - e.sum()]:
        e[i] += 1
    prob = seats[:, :len(big)] / DRAWS
    elections.lineup(state)
    main_sides = list(elections.LINE["main"])
    was = [elections.side_of(s["r22"]["top"][0][1]) for s in S]
    was = np.array([k if k in main_sides else "X" for k in was])
    groups = main_sides + ["X"]
    to = np.array([[k if k in main_sides else "X"][0] == g for k in big for g in groups]).reshape(len(big), len(groups)).astype(float)
    table = np.array([prob[at == i].sum(0) for i in range(len(regions))])
    by_region = add_up(table, [int((at == i).sum()) for i in range(len(regions))], e)
    table = np.array([prob[was == g].sum(0) @ to for g in groups])
    moves = add_up(table, [int((was == g).sum()) for g in groups], (e @ to).astype(int))
    chance = {k: pc((won[:, i] >= maj).mean()) for i, k in enumerate(big) if k != "OTH"}
    chance["none"] = 100 - sum(chance.values())
    band = lambda lo, hi: {k: [int(x) for x in np.percentile(won[:, i], [lo, hi])] for i, k in enumerate(big)}
    out = {"date": date, "expect": dict(zip(big, map(int, e))), "range": band(25, 75), "wide": band(100 / 6, 500 / 6),
           "chance": chance, "share": dict(zip(K, hundred(target))), "weights": hundred(use * 100, 0)}
    out["regions"] = {g: dict(zip(big, x)) for g, x in zip(regions, by_region)}
    out["moves"] = {g: dict(zip(groups, x)) for g, x in zip(groups, moves)}
    assert sum(out["expect"].values()) == len(S), "the projected seats must add up"
    for k, (lo, hi) in out["range"].items():
        assert lo <= out["expect"][k] <= hi, f"{k}: the projection is outside its range"
    if shift:
        was = read("forecast.json")["share"]
        out = {"move": shift, "date": date, "share": {k: round(was[k] + shift.get(k, 0), 1) for k in K}, **{k: out[k] for k in ("expect", "range", "chance")}}
        with open(os.path.join(folder, "scenario.json"), "w", encoding="utf-8") as f:
            f.write("{" + ",\n".join(f'"{k}":{json.dumps(v)}' for k, v in out.items()) + "}\n")
        return print("scenario", out)
    line = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    body = {}
    for i, s in enumerate(S):
        v = [round(float(x), 1) for x in P[i]]
        top = int(P[i][:-1].argmax())
        while max(x for j, x in enumerate(v[:-1]) if j != top) >= v[top]:      # a tie made by rounding: keep the side that is ahead in front
            v[top] = round(v[top] + 0.1, 1)
        v[-1] = round(100 - sum(v[:-1]), 1)
        solo = {"o": round(float(P[i][-1] * one[i]), 1)} if one.any() else {}      # what the strongest of the others would get
        body[str(s["no"])] = {**solo, "v": dict(zip(K, v)), "c": {k: pc(seats[i, j] / DRAWS) for j, k in enumerate(big)}}
    with open(os.path.join(folder, "forecast.json"), "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(f'"{k}":{line(v)}' for k, v in out.items()) + ',\n"seats":{\n' + ",\n".join(f'"{k}":{line(v)}' for k, v in body.items()) + "\n}}\n")
    lead = [K[int(i)] for i in np.c_[P[:, :-1], P[:, -1] * one].argmax(1)]
    print(f"carried over: {keep.round(2)}, scatter left {left:.1f}, leads {({k: lead.count(k) for k in big})}", out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
    what_if = os.path.join(ROOT, "data", "elections", sys.argv[1], "scenario.json")
    if os.path.exists(what_if):
        main(*sys.argv[1:], json.load(open(what_if, encoding="utf-8"))["move"])
