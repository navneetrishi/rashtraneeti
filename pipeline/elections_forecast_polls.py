"""The Newswalas forecast for a state where we have no survey of our own (Punjab, December 2026).

  python pipeline/elections_forecast_polls.py punjab 2026-12-29

Reads votes.json (votes by side in every seat, 2017 to 2024) and polls.json (published polls by other agencies), writes
forecast.json. One rule runs for all seats: no seat and no seat total is ever set or adjusted by hand. When a survey of our own arrives, import it (elections_import.py) and use elections_forecast.py instead.

1. The statewide share of each side is the plain average of the polls in polls.json. 'judgement' in that file, if there, replaces
   the average for the sides it names with the editor's own view; the side in 'rest' takes what is left of 100 and any other
   side keeps the poll average. The pages then say so and show the poll average beside it. Seats follow from the shares by the rule below, whatever
   they come to: never choose shares to reach a number of seats.
2. How far a seat stands from the state average is carried over from its last two elections, the 2022 assembly and the 2024
   Lok Sabha. How much to carry over is measured on the round before: the 2022 result fitted on 2017 and the 2019 Lok Sabha.
   In Punjab that is little, because seats moved a great deal, so the forecast keeps most seats fairly close together.
   BSP fought the 2022 election with SAD; its votes there are moved to the others up to what it polled alone in 2024.
3. Chances come from DRAWS simulated elections. All seats can miss together (STATE points on each side's share), each region
   together (REGION) and each seat alone (LOCAL, the scatter left by the fit in step 2). STATE and REGION are our assumptions.
   'expect' is the average number of seats in those elections. It differs from a count of leads: a side that is just ahead in
   many close seats will lose some of them. The pages show the count of leads with 'range' and 'chance' beside it, and give
   'expect' and 'wide' in the method section. 'range' holds the middle half of the simulated elections, 'wide' the middle
   two thirds."""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE, REGION, DRAWS = 5.0, 3.0, 40000


def main(state, date):
    folder = os.path.join(ROOT, "data", "elections", state)
    read = lambda f: json.load(open(os.path.join(folder, f), encoding="utf-8"))
    S, V, polls_file = read("seats.json")["seats"], read("votes.json"), read("polls.json")
    polls = polls_file["polls"]
    K = V["order"]
    three = K[:3]
    votes = {y: np.array([V["seats"][str(s["no"])][y] for s in S], float) for y in ("2017", "2019", "2022", "2024")}
    bsp = np.array([V["seats"][str(s["no"])]["bsp"] for s in S], float)
    weight = votes["2022"].sum(1)
    share = {y: v / v.sum(1, keepdims=True) * 100 for y, v in votes.items()}
    mean = lambda x: (x * weight[:, None]).sum(0) / weight.sum()
    dev = lambda x: x - mean(x)

    old = [np.concatenate([dev(share[y])[:, i] for i in range(len(three))]) for y in ("2017", "2019", "2022")]
    keep, *_ = np.linalg.lstsq(np.c_[old[0], old[1]], old[2], rcond=None)
    left = float((old[2] - old[0] * keep[0] - old[1] * keep[1]).std())
    local = (left ** 2 - REGION ** 2) ** 0.5

    now = share["2022"].copy()
    move = np.minimum(bsp[:, 0] / weight, bsp[:, 1] / votes["2024"].sum(1)) * 100
    now[:, K.index("NDA")] -= move
    now[:, K.index("OTH")] += move

    target = {k: np.mean([p["v"][k] for p in polls]) for k in three}
    split = [p["v"] for p in polls if p["v"]["PAN"] is not None]
    rest, pan = 100 - sum(target.values()), sum(v["PAN"] for v in split) / sum(v["PAN"] + v["OTH"] for v in split)
    target = np.array([*target.values(), rest * pan, rest * (1 - pan)])

    poll, own = target, polls_file.get("judgement")
    if own:
        target = np.array([own["v"].get(k, x) for k, x in zip(K, poll)])
        r = K.index(own["rest"])
        target[r] += 100 - target.sum()

    P = target + dev(now) * keep[0] + dev(share["2024"]) * keep[1]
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
        Z[..., -1] = -99                       # 'others' are many small parties and independents, not one contender
        w = Z.argmax(2)
        for i in range(len(K)):
            won[a:a + 5000, i] = (w == i).sum(1)
            seats[:, i] += (w == i).sum(0)
    maj = len(S) // 2 + 1
    pc = lambda x: int(round(float(x) * 100))
    big = K[:-1]
    m = won.mean(0)[:-1]
    e = np.floor(m).astype(int)
    for i in np.argsort(e - m)[:len(S) - e.sum()]:
        e[i] += 1
    chance = {k: pc((won[:, i] >= maj).mean()) for i, k in enumerate(big)}
    chance["none"] = 100 - sum(chance.values())
    band = lambda lo, hi: {k: [int(x) for x in np.percentile(won[:, i], [lo, hi])] for i, k in enumerate(big)}
    shares = lambda t: {k: round(float(x), 1) for k, x in zip(K, t)}
    out = {"date": date, "expect": dict(zip(big, map(int, e))), "range": band(25, 75), "wide": band(100 / 6, 500 / 6),
           "chance": chance, "share": shares(target), **({"polls": shares(poll), "judged": [k for k in K[:-1] if k in own["v"] or k == own["rest"]]} if own else {})}
    line = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    body = {}
    for i, s in enumerate(S):
        v = [round(float(x), 1) for x in P[i]]
        top = int(P[i][:-1].argmax())
        while max(x for j, x in enumerate(v[:-1]) if j != top) >= v[top]:      # a tie made by rounding: keep the side that is ahead in front
            v[top] = round(v[top] + 0.1, 1)
        v[-1] = round(100 - sum(v[:-1]), 1)
        body[str(s["no"])] = {"v": dict(zip(K, v)), "c": {k: pc(seats[i, j] / DRAWS) for j, k in enumerate(big)}}
    with open(os.path.join(folder, "forecast.json"), "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(f'"{k}":{line(v)}' for k, v in out.items()) + ',\n"seats":{\n' + ",\n".join(f'"{k}":{line(v)}' for k, v in body.items()) + "\n}}\n")
    lead = [K[int(i)] for i in P[:, :-1].argmax(1)]
    print(f"carried over: {keep.round(2)}, scatter left {left:.1f}, leads {({k: lead.count(k) for k in big})}", out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
