"""Turns a survey workbook into data/elections/<state>/survey.json, which pipeline/elections.py publishes.

  python pipeline/elections_import.py uttar-pradesh survey.xlsx 2026-12-15

The workbook needs a sheet "AC Wise Vote Share" with one row per seat: "AC No", "Sample (n)", a column per party
("BJP %", "SP %", ... or "BSP", "ASP", ...) and "Undecided % (of all)". Alliance totals, leader and margin are worked out here,
so formulas in the workbook are not trusted. Seat ranges and chances come from its "Summary" sheet when it has them.
The Newswalas forecast (elections_forecast.py) is worked out again from the new survey.

Demographic cuts (gender, age, caste, ...): add a sheet named "Cut: Gender" (any name after "Cut:") with the columns
"AC No", "Group", "Sample (n)" and the same party columns. Every seat page then shows that cut; nothing else has to change.

The workbook itself stays out of the repository, which is public."""
import datetime as dt
import json
import os
import sys

import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTY = {"BJP": "BJP", "AD(S)": "AD(S)", "RLD": "RLD", "SBSP": "SBSP", "NISHAD": "NISHAD", "SP": "SP", "INC": "INC", "BSP": "BSP",
         "ASP": "ASP", "AIMIM": "AIMIM", "JDL": "JDL", "AD(K)": "AD(K)", "Others": "OTH"}
MIN_GROUP = 50  # a cut with fewer interviews in a seat is left out: too few people to say anything


def table(ws):
    rows = [r for r in ws.iter_rows(values_only=True) if any(c is not None for c in r)]
    return [dict(zip([str(h).strip() for h in rows[0]], r)) for r in rows[1:]]


def shares(row, where):
    v = {}
    for col, key in PARTY.items():
        x = row.get(col + " %", row.get(col))
        if x is None:
            continue
        if not isinstance(x, (int, float)) or not 0 <= x <= 100:
            raise SystemExit(f"{where}: {col} is {x!r}, not a percentage")
        if x:
            v[key] = round(x, 2)
    if abs(sum(v.values()) - 100) > 0.5:
        raise SystemExit(f"{where}: party shares add up to {sum(v.values()):.2f}, not 100")
    return v


def main(state, path, date):
    wb = openpyxl.load_workbook(path, data_only=True)
    folder = os.path.join(ROOT, "data", "elections", state)
    known = {s["no"] for s in json.load(open(os.path.join(folder, "seats.json"), encoding="utf-8"))["seats"]}
    out = {"date": date, "seats": {}, "cuts": {}}
    for r in table(wb["AC Wise Vote Share"]):
        no = r["AC No"]
        out["seats"][str(no)] = {"n": r["Sample (n)"], "v": shares(r, f"seat {no}"), "u": round(r.get("Undecided % (of all)") or 0, 1)}
    got = {int(k) for k in out["seats"]}
    if got != known:
        raise SystemExit(f"seats missing: {sorted(known - got)}, unknown: {sorted(got - known)}")
    for ws in wb.worksheets:
        if ws.title.lower().startswith("cut:"):
            cut = out["cuts"][ws.title[4:].strip()] = {}
            for r in table(ws):
                if (r["Sample (n)"] or 0) >= MIN_GROUP:
                    cut.setdefault(str(r["AC No"]), []).append([str(r["Group"]), r["Sample (n)"], shares(r, f"{ws.title}, seat {r['AC No']}")])
    if "Summary" in wb.sheetnames:
        rng, chance = {}, {}
        for r in wb["Summary"].iter_rows(values_only=True):
            if r[0] in ("NDA", "PDA") and len(r) > 6 and isinstance(r[5], (int, float)) and isinstance(r[6], (int, float)):
                rng[r[0]] = [r[5], r[6]]
            for who in ("NDA", "PDA"):
                if r[0] == f"Chance of {who} majority %":
                    chance[who] = r[1]
            if str(r[0]).startswith("Chance that neither"):
                chance["none"] = r[1]
        out["range"], out["chance"] = rng, chance
    line = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(folder, "survey.json"), "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(f'"{k}":{line(v)}' for k, v in out.items() if k != "seats")
                + ',\n"seats":{\n' + ",\n".join(f'"{k}":{line(v)}' for k, v in out["seats"].items()) + "\n}}\n")
    import elections_forecast
    elections_forecast.main(state, dt.date.today().isoformat())
    print(f"{len(got)} seats, {sum(s['n'] for s in out['seats'].values()):,} interviews, cuts: {', '.join(out['cuts']) or 'none'}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
