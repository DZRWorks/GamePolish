"""Validate GamePolish v0.4 JSONL and summarize one or two rounds offline."""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

LABELS = {
    "A": "Art consistency", "B": "Light, colour and depth", "C": "Detail and finish",
    "D": "Visual identity", "E": "Focal composition", "F": "Legibility",
    "G": "Player actions", "H": "Goals and stakes", "I": "State and feedback",
    "J": "Coverage across frames",
}
AXES = "".join(LABELS)
GROUPS = {"craft": "ABCD", "clarity": "EF", "play": "GHI", "coverage": "J"}
TOTAL_GAP = 10
AXIS_GAP = 3
BASE = {"id", "rater", "frames", "blind"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_keys(pairs):
    obj = {}
    for k, v in pairs:
        require(k not in obj, f"duplicate JSON key {k!r}")
        obj[k] = v
    return obj


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def validate(row):
    require(isinstance(row, dict) and BASE <= row.keys(), "expected id, rater, frames, blind")
    for key in ("id", "rater"):
        v = row[key]
        require(has_text(v) and not any(c.isspace() for c in v), f"invalid {key}")
    n = row["frames"]
    require(type(n) is int and 0 <= n <= 3, "frames must be an integer from 0 to 3")
    require(type(row["blind"]) is bool, "blind must be a boolean")
    if n < 2:
        require(row.keys() == BASE | {"status", "reason"}
                and row["status"] == "insufficient" and has_text(row["reason"]),
                "under two frames requires insufficient and reason, without scores")
        return
    require(row.keys() == BASE | set(AXES) | {"action", "check"}, "expected A through J, action and check (rescore legacy records)")
    require(has_text(row["action"]) and has_text(row["check"]), "missing action or check")
    for axis in AXES:
        cell = row[axis]
        require(isinstance(cell, list) and len(cell) == 3, f"{axis}: use [score, frames, evidence]")
        score, refs, evidence = cell
        require(type(score) is int and 0 <= score <= 10, f"{axis}: expected integer 0..10")
        require(isinstance(refs, list) and refs
                and all(type(i) is int and 1 <= i <= n for i in refs)
                and len(set(refs)) == len(refs), f"{axis}: invalid frame references")
        require(has_text(evidence), f"{axis}: missing visual evidence")


def read_round(path):
    rows = {}
    rater = None
    with path.open(encoding="utf-8-sig") as source:
        for number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line, object_pairs_hook=unique_keys)
                validate(row)
                require(row["id"] not in rows, f"duplicate id {row['id']}")
                require(rater is None or row["rater"] == rater, "mixed raters in one file")
                rater = row["rater"]
                rows[row["id"]] = row
            except ValueError as exc:
                raise ValueError(f"{path}:{number}: {exc}") from exc
    require(rows, f"{path}: empty round")
    return rater, rows


def summarize(item, records, expected):
    valid = [r for r in records if r["frames"] >= 2]
    totals = {r["rater"]: sum(r[k][0] for k in AXES) for r in valid}
    out = {"id": item, "scale": 100, "totals": totals, "scores": None,
           "groups": None, "total": None, "blind_total": None,
           "review_reasons": [], "records": records}
    reasons = out["review_reasons"]
    if len(records) != expected:
        reasons.append("missing_rating")
    if len(valid) != len(records):
        reasons.append("insufficient_frames")
    if len({r["frames"] for r in records}) > 1:
        reasons.append("frame_count_mismatch")
    if reasons:
        out["status"] = "incomplete" if valid else "insufficient"
        return out

    scores = {k: sum(r[k][0] for r in valid) / expected for k in AXES}
    groups = {name: sum(scores[k] for k in keys) for name, keys in GROUPS.items()}
    blind = all(r["blind"] for r in valid)
    total = sum(scores.values())
    out.update(scores=scores, total=total, groups=groups,
               blind_total=total if blind else None)
    if expected == 1:
        out["status"] = "single" if blind else "informed_single"
        return out

    a, b = valid
    x, y = totals.values()
    if abs(x - y) >= TOTAL_GAP:
        reasons.append("total_gap")
    reasons.extend(f"{k}_gap" for k in AXES if abs(a[k][0] - b[k][0]) >= AXIS_GAP)
    out["status"] = "paired" if blind else "informed_pair"
    return out


def evaluate(paths):
    require(len(paths) in (1, 2), "supply one or two rounds")
    rounds = [read_round(path) for path in paths]
    require(len({name for name, _ in rounds}) == len(paths), "same rater in both rounds")
    items = sorted(set().union(*(rows.keys() for _, rows in rounds)))
    return [summarize(item, [rows[item] for _, rows in rounds if item in rows], len(rounds))
            for item in items]


def check_packet(folder, results):
    from packet import packet_info

    item, size = packet_info(folder)
    require(len(results) == 1 and results[0]["id"] == item,
            "wrong packet id: verify the original files and their order")
    for row in results[0]["records"]:
        require(row["rater"] in ("R1", "R2"), "expected R1 or R2 from packet")
        require(row["frames"] == size or row["frames"] < 2,
                "frame count differs from packet: prepare a fresh set")


def parse_date(value):
    require(isinstance(value, str), "expected YYYY-MM-DD")
    parsed = date.fromisoformat(value)
    require(parsed.isoformat() == value, "expected YYYY-MM-DD")
    return parsed


def era_view(result, item, as_of, half_life):
    """Discount only individually documented technical deductions after scoring."""
    if item is None or result["total"] is None:
        return None
    require(isinstance(item, dict)
            and set(item) == {"edition", "released", "source", "note", "gaps"}
            and all(has_text(item[k]) for k in ("edition", "source", "note")),
            "expected edition, released, source, note and gaps")
    released = parse_date(item["released"])
    require(released <= as_of, "edition had not shipped on the assessment date")
    gaps = item["gaps"]
    require(isinstance(gaps, dict) and gaps.keys() <= {"B", "C"},
            "only B and C can carry technical deductions")
    days = (as_of - released).days
    retention = 2 ** (-(days / 365.2425) / half_life)
    scores = result["scores"].copy()
    for axis, claim in gaps.items():
        require(isinstance(claim, dict) and set(claim) == {"points", "frames", "evidence", "source"}
                and has_text(claim["evidence"]) and has_text(claim["source"]),
                f"{axis}: identify points, frames, evidence and technical source")
        points = claim["points"]
        require(type(points) in (int, float) and 0 < points <= 10 - scores[axis]
                and points * 2 == int(points * 2),
                f"{axis}: use half-point steps within the actual deduction")
        refs = claim["frames"]
        cited = {i for row in result["records"] for i in row[axis][1]}
        require(isinstance(refs, list) and refs
                and all(type(i) is int and i in cited for i in refs)
                and len(set(refs)) == len(refs), f"{axis}: cite reviewed frames on this axis")
        scores[axis] += points * (1 - retention)

    total = sum(scores.values())
    return {**item, "as_of": as_of.isoformat(), "age_days": days,
            "half_life_years": half_life, "retention": retention,
            "scores": scores, "total": total, "credit": total - result["total"]}


def with_era(results, path):
    config = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    require(isinstance(config, dict) and {"as_of", "items"} <= config.keys()
            <= {"as_of", "half_life_years", "items"}, "expected as_of, items and optional half_life_years")
    as_of = parse_date(config["as_of"])
    half_life = config.get("half_life_years", 5)
    require(type(half_life) in (int, float) and 0 < half_life <= sys.float_info.max,
            "half_life_years must be positive and finite")
    items = config["items"]
    require(isinstance(items, dict) and items.keys() <= {r["id"] for r in results},
            "unknown packet id in era metadata")
    output = []
    for result in results:
        try:
            era = era_view(result, items.get(result["id"]), as_of, half_life)
        except ValueError as exc:
            raise ValueError(f"{result['id']}: {exc}") from exc
        output.append(dict(result, era=era))
    return output


def era_lines(result):
    era = result["era"]
    if era is None:
        return ["**Era-adjusted** · unavailable (missing metadata or incomplete review)", ""]
    lines = [f"**Common standard** {result['total']:g}/100 · "
             f"**Era-adjusted estimate** {era['total']:.2f}/100 (+{era['credit']:.2f})", "",
             f"{escaped(era['edition'])} · {era['released']} → {era['as_of']} · "
             f"{era['age_days']} days · {era['half_life_years']:g} year half-life · "
             f"{era['retention']:.2%} of eligible deductions retained", "",
             f"Release source · {escaped(era['source'])}", "", escaped(era["note"]), ""]
    for k, claim in era["gaps"].items():
        refs = ", ".join(map(str, claim["frames"]))
        lines += [f"- {k} · {result['scores'][k]:g} → {era['scores'][k]:.2f} "
                  f"({claim['points']:g} eligible) · frames {refs} · "
                  f"{escaped(claim['evidence'])} · {escaped(claim['source'])}"]
    return lines + ["", "Original axes and reviewer totals follow. The half-life is a model assumption.", ""]


def escaped(value):
    """Prevent model text from creating HTML, links or extra table rows."""
    import html
    import re
    text = html.escape(" ".join(value.split()))
    return re.sub(r"([\\`*_{}\[\]()|~])", r"\\\1", text)


def markdown(results):
    lines = ["# GamePolish", "", "Screenshot evidence only. Scores describe what "
             "is visible in these frames. They do not predict sales.", ""]
    for result in results:
        total = result["total"]
        verdict = "No combined score" if total is None else f"{total:g} / 100"
        lines += [f"## {escaped(result['id'])} · {verdict}", "",
                  f"**Status** · {result['status']}", ""]
        if "era" in result:
            lines += era_lines(result)
        if result["review_reasons"]:
            lines += ["**Check** · " + ", ".join(result["review_reasons"]), ""]
        if result["scores"] is not None:
            g = result["groups"]
            lines += [f"Craft {g['craft']:g}/40 · Clarity {g['clarity']:g}/20 · "
                      f"Play cues {g['play']:g}/30 · Coverage {g['coverage']:g}/10", "",
                      "| Axis | Score |", "| --- | ---: |",
                      *[f"| {k} · {LABELS[k]} | {s:g} / 10 |"
                        for k, s in result["scores"].items()], ""]
        for row in result["records"]:
            who = escaped(row["rater"])
            if row["frames"] < 2:
                lines += [f"### {who} · Insufficient frames", "", escaped(row["reason"]), ""]
                continue
            number = result["totals"][row["rater"]]
            mode = "Blind" if row["blind"] else "Informed"
            lines += [f"### {who} · {mode} · {number} / 100", "",
                      "| Axis | Score | Frames | Observation |", "| --- | ---: | --- | --- |"]
            for k in AXES:
                val, refs, evidence = row[k]
                frames = ", ".join(map(str, refs))
                lines.append(f"| {k} | {val} | {frames} | {escaped(evidence)} |")
            lines += ["", "**Priority** · " + escaped(row["action"]), "",
                      "**Retest** · " + escaped(row["check"]), ""]
    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rounds", nargs="+", type=Path, metavar="ROUND.jsonl")
    parser.add_argument("--packet", type=Path, help="verify against the original packet directory")
    parser.add_argument("--era", type=Path, help="add an era-adjusted estimate from edition metadata")
    parser.add_argument("--markdown", action="store_true", help="render an evidence report")
    parser.add_argument("--out", type=Path, help="write a new UTF-8 file (never overwrite)")
    args = parser.parse_args()
    try:
        output = evaluate(args.rounds)
        if args.packet:
            check_packet(args.packet, output)
        if args.era:
            output = with_era(output, args.era)
        if args.markdown:
            rendered = markdown(output)
        else:
            rendered = "".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n"
                               for r in output)
        if args.out:
            with args.out.open("x", encoding="utf-8", newline="\n") as f:
                f.write(rendered)
        else:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8")
            sys.stdout.write(rendered)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
