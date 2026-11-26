from collections import defaultdict
from datetime import timedelta
from json import dumps
from uuid import NAMESPACE_URL, uuid5


def stable_id(*parts):
    return str(uuid5(NAMESPACE_URL, dumps(parts, default=str)))


def reconcile(entries):
    by_ref = defaultdict(list)
    for row in entries:
        if row["reference"]:
            by_ref[row["reference"]].append(row)
    used = set()
    transfers, groups = [], []

    def signature(row):
        return row["sender"], row["receiver"], row["currency"], row["amount"]

    def add(sources, matched=False):
        row = sources[0]
        capture = signature(row)
        siblings = [r for r in by_ref[row["reference"]] if signature(r) == capture and r["time"] == row["time"]]
        unique_by_side = len({r["direction"] for r in siblings}) == len(siblings)
        key = (row["reference"], *capture, row["time"]) if row["reference"] and all(capture[:2]) and unique_by_side else (row["id"],)
        transfers.append(dict(id=stable_id(row["case_id"], *key), sender=row["sender"],
                              receiver=row["receiver"], amount=row["amount"], currency=row["currency"],
                              occurred_at=row["time"], reference=row["reference"],
                              status="matched" if matched else "one_sided", sources=[r["id"] for r in sources]))
        used.update(r["id"] for r in sources)

    for row in entries:
        if row["id"] in used:
            continue
        if row["reference"] and row["sender"] and row["receiver"]:
            exact = [r for r in by_ref[row["reference"]]
                     if r["id"] not in used and signature(r) == signature(row) and r["time"] == row["time"]]
            if len(exact) == 2 and {r["direction"] for r in exact} == {"IN", "OUT"}:
                add(sorted(exact, key=lambda r: r["direction"], reverse=True), True)

    for row in entries:
        if row["id"] in used or row["reference"] or row["direction"] != "IN":
            continue
        if row["sender"] and row["receiver"]:
            candidates = [r for r in entries if r["id"] not in used and r["direction"] == "OUT"
                          and signature(r) == signature(row) and timedelta(0) <= row["time"] - r["time"] <= timedelta(minutes=3)]
            if candidates:
                groups.append((row["id"], [r["id"] for r in candidates]))
                used.add(row["id"])
    candidates_ids = {candidate for _, candidates in groups for candidate in candidates}
    for row in entries:
        if row["id"] not in used:
            add([row])
            if row["id"] in candidates_ids:
                transfers[-1]["status"] = "needs_review"
    return transfers, groups


def demo_alerts(case_id, transfers):
    arrivals, departures = defaultdict(list), defaultdict(list)
    for row in transfers:
        if row["status"] != "needs_review" and row["currency"] == "VND" and row["sender"] and row["receiver"] and row["sender"] != row["receiver"]:
            arrivals[row["receiver"]].append(row)
            departures[row["sender"]].append(row)
    alerts = []
    for account, incoming in arrivals.items():
        incoming.sort(key=lambda row: row["occurred_at"])
        outgoing = sorted(departures[account], key=lambda row: row["occurred_at"])
        covered_until = None
        for first in incoming:
            start = first["occurred_at"]
            if covered_until and start <= covered_until:
                continue
            end = start + timedelta(minutes=60)
            credits = [r for r in incoming if start <= r["occurred_at"] <= end]
            senders = {r["sender"] for r in credits}
            if len(senders) < 3:
                continue
            last_credit = credits[-1]["occurred_at"]
            debits = [r for r in outgoing if last_credit < r["occurred_at"] <= end]
            total_in = sum(r["amount"] for r in credits)
            total_out = sum(r["amount"] for r in debits)
            if total_out * 10 < total_in * 9:
                continue
            rule = "demo-rapid-dispersal-v1"
            alerts.append(dict(id=stable_id(case_id, rule, account, start), account_id=account,
                               rule_id=rule, window_start=start, window_end=end, incoming=total_in,
                               outgoing=total_out, counterparty_count=len(senders),
                               transfers=[r["id"] for r in [*credits, *debits]]))
            covered_until = end
    return alerts
