"""Validate Game Polish Eval v0.2 JSONL and summarize one or two rounds offline."""

import argparse
import json
import sys
from pathlib import Path

AXES = "ABCD"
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
    require(row.keys() == BASE | set(AXES) | {"action", "check"}, "wrong scoring fields")
    require(has_text(row["action"]) and has_text(row["check"]), "missing action or check")
    for axis in AXES:
        cell = row[axis]
        require(isinstance(cell, list) and len(cell) == 3, f"{axis}: use [score, frames, evidence]")
        score, refs, evidence = cell
        require(type(score) is int and 0 <= score <= 3, f"{axis}: expected integer 0..3")
        require(isinstance(refs, list) and refs
                and all(type(i) is int and 1 <= i <= n for i in refs)
                and len(set(refs)) == len(refs), f"{axis}: invalid frame references")
        if score == 3 and axis in "ABC":
            require(len(refs) >= 2, f"{axis}: top score needs evidence across frames")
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
    out = {"id": item, "totals": totals, "scores": None, "total": None,
           "review_reasons": [], "records": records}
    reasons = out["review_reasons"]
    if len(records) < expected:
        reasons.append("missing_rating")
    if len(valid) < len(records):
        reasons.append("insufficient_frames")
    if len({r["frames"] for r in records}) > 1:
        reasons.append("frame_count_mismatch")
    if not all(r["blind"] for r in records):
        reasons.append("unblinded")
    if not valid:
        out["status"] = "insufficient"
        return out
    if expected == 2 and reasons:
        out["status"] = "incomplete"
        return out
    scores = {k: sum(r[k][0] for r in valid) / len(valid) for k in AXES}
    out.update(scores=scores, total=sum(scores.values()))
    if expected == 1:
        out["status"] = "single" if not reasons else "informed_single"
        return out
    a, b = valid
    x, y = totals.values()
    if (x >= 9) != (y >= 9):
        reasons.append("crosses_9")
    if abs(x - y) >= 2:
        reasons.append("total_gap")
    reasons.extend(f"{k}_gap" for k in AXES if abs(a[k][0] - b[k][0]) >= 2)
    out["status"] = "review" if reasons else "paired"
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


def escaped(value):
    """Prevent model text from creating HTML, links or extra table rows."""
    import html
    import re
    text = html.escape(" ".join(value.split()))
    return re.sub(r"([\\`*_{}\[\]()|~])", r"\\\1", text)


def markdown(results):
    labels = dict(A="Art direction", B="Purposeful details", C="Visual hierarchy",
                  D="Interaction cues")
    lines = ["# Game Polish Eval", "", "Screenshot evidence only. Scores describe what "
             "is visible in these frames. They do not predict sales.", ""]
    for result in results:
        total = result["total"]
        verdict = "No combined score" if total is None else f"{total:g} / 12"
        lines += [f"## {escaped(result['id'])} · {verdict}", "",
                  f"**Status** · {result['status']}", ""]
        if result["review_reasons"]:
            lines += ["**Check** · " + ", ".join(result["review_reasons"]), ""]
        if result["scores"] is not None:
            lines += ["| Axis | Score |", "| --- | ---: |",
                      *[f"| {k} · {labels[k]} | {s:g} / 3 |"
                        for k, s in result["scores"].items()], ""]
        for row in result["records"]:
            who = escaped(row["rater"])
            if row["frames"] < 2:
                lines += [f"### {who} · Insufficient frames", "", escaped(row["reason"]), ""]
                continue
            number = result["totals"][row["rater"]]
            mode = "Blind" if row["blind"] else "Informed"
            lines += [f"### {who} · {mode} · {number} / 12", "",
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
    parser.add_argument("--markdown", action="store_true", help="render an evidence report")
    parser.add_argument("--out", type=Path, help="write a new UTF-8 file (never overwrite)")
    args = parser.parse_args()
    try:
        output = evaluate(args.rounds)
        if args.packet:
            check_packet(args.packet, output)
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
