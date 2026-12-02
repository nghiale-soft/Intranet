from collections import defaultdict
from datetime import timedelta, timezone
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


def demo_alerts(case_id, transfers, unresolved_ids=None, bank_by_account=None):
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

    # Checklist-based multi-criteria detection (Rule 2+): catch large cross-bank transfers (>= 10B VND)
    # or accounts matching >= 4/6 AML criteria even outside the 60-minute rapid dispersal window.
    already_alerted = {a["account_id"] for a in alerts}
    all_accounts = set(arrivals.keys()) | set(departures.keys())
    for account in sorted(all_accounts):
        if account in already_alerted:
            continue
        inc = arrivals.get(account, [])
        out = departures.get(account, [])
        txs = [*inc, *out]
        if not txs:
            continue
        checklist = build_account_checklist(
            account,
            inc,
            out,
            rapid_match=False,
            unresolved_ids=unresolved_ids,
            bank_by_account=bank_by_account,
        )
        passed = [c for c in checklist if c["passed"]]
        max_single = max((r["amount"] for r in txs), default=0)
        structuring_count = sum(1 for r in txs if 300_000_000 <= r["amount"] < 400_000_000)
        off_hour_count = sum(1 for r in txs if _is_off_hour(r["occurred_at"]))
        total_in = sum(r["amount"] for r in inc)
        total_out = sum(r["amount"] for r in out)
        ratio = (total_out / total_in) if total_in > 0 else 0.0
        if (
            len(passed) >= 4
            or (len(passed) >= 2 and max_single >= 10_000_000_000)
            or (len(passed) >= 2 and (structuring_count >= 4 or off_hour_count >= 4))
            or (len(passed) >= 3 and total_in >= 5_000_000_000 and 0.85 <= ratio <= 1.15)
        ):
            txs_sorted = sorted(txs, key=lambda r: r["occurred_at"])
            senders = {r["sender"] for r in inc if r["sender"]}
            receivers = {r["receiver"] for r in out if r["receiver"]}
            rule = "checklist-aml-v1"
            alerts.append(dict(
                id=stable_id(case_id, rule, account, txs_sorted[0]["occurred_at"]),
                account_id=account,
                rule_id=rule,
                window_start=txs_sorted[0]["occurred_at"],
                window_end=txs_sorted[-1]["occurred_at"],
                incoming=sum(r["amount"] for r in inc),
                outgoing=sum(r["amount"] for r in out),
                counterparty_count=len(senders | receivers),
                transfers=[r["id"] for r in txs_sorted[:20]],
            ))
    return alerts


def _is_off_hour(dt) -> bool:
    local_dt = dt.astimezone(timezone(timedelta(hours=7)))
    return local_dt.hour >= 21 or local_dt.hour < 5


def _fmt_vnd_short(amount):
    if amount >= 1_000_000_000:
        return f"{amount / 1_000_000_000:,.2f} tỷ VND".replace(",", " ").replace(".", ",").replace(" ", ".")
    if amount >= 1_000_000:
        return f"{amount / 1_000_000:,.1f} triệu VND".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{amount:,} VND".replace(",", ".")


def build_account_checklist(
    account_id,
    incoming,
    outgoing,
    rapid_match=False,
    unresolved_ids=None,
    bank_by_account=None,
    linked_suspects=None,
):
    """Đánh giá 7 tiêu chí nghi ngờ gian lận / rửa tiền chuẩn Luật PCRT 2022 & TT 09/2023/TT-NHNN."""
    unresolved_ids = unresolved_ids or set()
    bank_by_account = bank_by_account or {}
    linked_suspects = linked_suspects or []
    txs = [*incoming, *outgoing]
    total_in = sum(r["amount"] for r in incoming)
    total_out = sum(r["amount"] for r in outgoing)
    max_tx = max((r["amount"] for r in txs), default=0)

    # 1. Rapid dispersal check (or pre-flagged by demo-rapid-dispersal-v1)
    if not rapid_match and incoming and outgoing:
        inc_sorted = sorted(incoming, key=lambda r: r["occurred_at"])
        out_sorted = sorted(outgoing, key=lambda r: r["occurred_at"])
        for first in inc_sorted:
            start = first["occurred_at"]
            end = start + timedelta(minutes=60)
            credits = [r for r in inc_sorted if start <= r["occurred_at"] <= end]
            if len({r["sender"] for r in credits}) >= 3:
                last_c = credits[-1]["occurred_at"]
                debits = [r for r in out_sorted if last_c < r["occurred_at"] <= end]
                if sum(r["amount"] for r in debits) * 10 >= sum(r["amount"] for r in credits) * 9:
                    rapid_match = True
                    break

    in_senders = {r["sender"] for r in incoming if r.get("sender")}
    c1_detail = (
        f"Nhận từ {len(in_senders)} nguồn và chuyển tiếp >= 90% trong cửa sổ 60 phút ({_fmt_vnd_short(total_in)} vào / {_fmt_vnd_short(total_out)} ra)."
        if rapid_match
        else f"Chưa ghi nhận gom >= 3 nguồn rồi xả >= 90% trong 60 phút ({len(in_senders)} nguồn gửi)."
    )

    # 2. Large value threshold OR Structuring (300M..399M repeated >= 4 times)
    structuring_txs = [r for r in txs if 300_000_000 <= r["amount"] < 400_000_000]
    c2_pass = max_tx >= 10_000_000_000 or (total_in + total_out) >= 50_000_000_000 or len(structuring_txs) >= 4
    if max_tx >= 10_000_000_000 or (total_in + total_out) >= 50_000_000_000:
        c2_detail = f"Giao dịch lớn nhất đạt {_fmt_vnd_short(max_tx)}, tổng lưu chuyển {_fmt_vnd_short(total_in + total_out)} (vượt ngưỡng báo cáo 400 triệu VND)."
    elif len(structuring_txs) >= 4:
        c2_detail = f"Phát hiện {len(structuring_txs)} giao dịch chia nhỏ sát ngưỡng 400 triệu VND (300–399 triệu, dấu hiệu né báo cáo)."
    else:
        c2_detail = f"Giao dịch lớn nhất {_fmt_vnd_short(max_tx)}, chưa vượt ngưỡng cảnh báo đột biến 10 tỷ VND."

    # 3. Cross-bank hopping (>= 2 ngân hàng khác nhau)
    banks = set()
    if bank_by_account.get(account_id):
        banks.add(bank_by_account[account_id])
    for r in txs:
        for side in (r.get("sender"), r.get("receiver")):
            if side and bank_by_account.get(side) and bank_by_account[side] != "UNRESOLVED":
                banks.add(bank_by_account[side])
    c3_pass = len(banks) >= 2
    bank_list = ", ".join(sorted(banks)) if banks else "1 ngân hàng"
    c3_detail = (
        f"Dòng tiền luân chuyển qua {len(banks)} ngân hàng Big 4 ({bank_list}), gây khó khăn cho truy vết đơn lẻ."
        if c3_pass
        else f"Giao dịch tập trung nội bộ ({bank_list})."
    )

    # 4. Unresolved beneficiary / cash-out
    unresolved_txs = [
        r for r in txs if r.get("sender") in unresolved_ids or r.get("receiver") in unresolved_ids
    ]
    c4_pass = len(unresolved_txs) > 0
    c4_detail = (
        f"Phát hiện {len(unresolved_txs)} giao dịch liên quan đầu mút chưa xác định số tài khoản (chi qua CCCD/tiền mặt)."
        if c4_pass
        else "100% giao dịch đều định danh đầy đủ số tài khoản ngân hàng."
    )

    # 5. High velocity (>= 6 transactions) OR Off-hour burst (>= 4 transactions in 21h..05h)
    off_hour_txs = [r for r in txs if _is_off_hour(r["occurred_at"])]
    c5_pass = len(txs) >= 6 or len(off_hour_txs) >= 4
    if len(off_hour_txs) >= 4:
        c5_detail = f"Phát hiện {len(off_hour_txs)}/{len(txs)} giao dịch thực hiện ngoài giờ hành chính (21h–05h)."
    elif len(txs) >= 6:
        c5_detail = f"Tần suất giao dịch dày đặc với {len(txs)} giao dịch đối ứng trong kỳ phân tích."
    else:
        c5_detail = f"Mới ghi nhận {len(txs)} giao dịch (dưới ngưỡng tần suất cao >= 6 GD)."

    # 6. Pass-through balance ratio (75%..125% out/in with >= 5B incoming)
    ratio = (total_out / total_in) if total_in > 0 else 0.0
    c6_pass = total_in >= 5_000_000_000 and 0.75 <= ratio <= 1.25
    c6_detail = (
        f"Tỷ lệ tiền ra / tiền vào đạt {ratio * 100:.1f}% ({_fmt_vnd_short(total_out)} / {_fmt_vnd_short(total_in)}), mang đặc trưng tài khoản trung chuyển."
        if c6_pass
        else f"Tỷ lệ tiền ra / tiền vào hiện ở mức {ratio * 100:.1f}%."
    )

    c7_pass = len(linked_suspects) > 0
    linked_preview = ", ".join(linked_suspects[:4]) + (f" (+{len(linked_suspects) - 4})" if len(linked_suspects) > 4 else "")
    c7_detail = (
        f"Có giao dịch móc nối trực tiếp với {len(linked_suspects)} tài khoản đáng ngờ khác: {linked_preview}."
        if c7_pass
        else "Chưa phát hiện giao dịch móc nối trực tiếp với tài khoản cảnh báo khác."
    )

    return [
        {
            "code": "RAPID_DISPERSAL",
            "title": "Nhận nhiều nguồn & chuyển tiếp nhanh (60 phút)",
            "legalRef": "Điều 26, 27 Luật PCRT 2022",
            "weight": 35,
            "passed": rapid_match,
            "detail": c1_detail,
        },
        {
            "code": "LARGE_VALUE_SPIKE",
            "title": "Giao dịch giá trị lớn vượt ngưỡng báo cáo",
            "legalRef": "Điều 25 Luật PCRT 2022 · QĐ 11/2023/QĐ-TTg",
            "weight": 25,
            "passed": c2_pass,
            "detail": c2_detail,
        },
        {
            "code": "MULTI_BANK_HOPPING",
            "title": "Luân chuyển dòng tiền qua nhiều ngân hàng Big 4",
            "legalRef": "Điều 27 Luật PCRT 2022",
            "weight": 20,
            "passed": c3_pass,
            "detail": c3_detail,
        },
        {
            "code": "UNRESOLVED_COUNTERPARTY",
            "title": "Giao dịch với đầu mút chưa định danh số tài khoản",
            "legalRef": "Thông tư 09/2023/TT-NHNN",
            "weight": 15,
            "passed": c4_pass,
            "detail": c4_detail,
        },
        {
            "code": "HIGH_VELOCITY",
            "title": "Tần suất giao dịch đối ứng dày đặc",
            "legalRef": "Điều 27 Luật PCRT 2022",
            "weight": 15,
            "passed": c5_pass,
            "detail": c5_detail,
        },
        {
            "code": "PASS_THROUGH_RATIO",
            "title": "Tỷ lệ tiền vào/ra cân bằng (dấu hiệu trung chuyển)",
            "legalRef": "Điều 27 Luật PCRT 2022",
            "weight": 10,
            "passed": c6_pass,
            "detail": c6_detail,
        },
        {
            "code": "LINKED_SUSPECT_NETWORK",
            "title": "Liên đới / móc nối với tài khoản đáng ngờ khác",
            "legalRef": "Điều 27 Luật PCRT 2022 · Phân tích liên đới",
            "weight": 20,
            "passed": c7_pass,
            "detail": c7_detail,
        },
    ]


def build_suspect_clusters(alert_records, transfers, name_by_account):
    """Gom các tài khoản đáng ngờ có giao dịch móc nối trực tiếp thành Cụm đường dây liên đới."""
    suspect_ids = {a["account_id"] for a in alert_records}
    if not suspect_ids:
        return []
    adj = defaultdict(set)
    cluster_txs = []
    for tr in transfers:
        s, r = tr.get("sender"), tr.get("receiver")
        if s in suspect_ids and r in suspect_ids and s != r:
            adj[s].add(r)
            adj[r].add(s)
            cluster_txs.append(tr)

    visited = set()
    clusters = []
    score_by_id = {a["account_id"]: a.get("risk_score", 0) for a in alert_records}
    for root in sorted(suspect_ids):
        if root in visited:
            continue
        comp = []
        queue = [root]
        visited.add(root)
        while queue:
            cur = queue.pop(0)
            comp.append(cur)
            for nxt in sorted(adj.get(cur, ())):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        if len(comp) < 2:
            continue
        comp_set = set(comp)
        comp_edges = [tr for tr in cluster_txs if tr["sender"] in comp_set and tr["receiver"] in comp_set]
        comp.sort(key=lambda aid: (-score_by_id.get(aid, 0), name_by_account.get(aid, aid)))
        hub_id = comp[0]
        clusters.append({
            "id": stable_id("cluster", *sorted(comp)),
            "hubAccountId": hub_id,
            "hubName": name_by_account.get(hub_id, hub_id),
            "memberIds": comp,
            "memberNames": [name_by_account.get(aid, aid) for aid in comp],
            "memberCount": len(comp),
            "transferCount": len(comp_edges),
            "totalVolumeVnd": str(sum(tr["amount"] for tr in comp_edges)),
        })
    clusters.sort(key=lambda c: (-c["memberCount"], -int(c["totalVolumeVnd"])))
    return clusters


def partition_networks(accounts_by_id, transfers, alert_account_ids):
    """Dùng Union-Find (Disjoint Set) tự động tách các giao dịch thành từng lưới độc lập."""
    if not transfers:
        return []
    parent = {}

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return parent.setdefault(x, x)

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    comp_edges = defaultdict(list)
    for tr in transfers:
        s = tr.get("sender") or f"unknown:{tr['id']}:sender"
        r = tr.get("receiver") or f"unknown:{tr['id']}:receiver"
        union(s, r)

    for tr in transfers:
        s = tr.get("sender") or f"unknown:{tr['id']}:sender"
        comp_edges[find(s)].append(tr)

    comp_nodes = defaultdict(set)
    for node_id in parent:
        comp_nodes[find(node_id)].add(node_id)

    networks = []
    for root, txs in comp_edges.items():
        node_ids = sorted(aid for aid in comp_nodes[root] if aid in accounts_by_id)
        total_vol = sum(int(tr["amount"]) for tr in txs)
        suspect_count = sum(1 for aid in node_ids if aid in alert_account_ids)
        structuring_cnt = sum(1 for tr in txs if 300_000_000 <= int(tr["amount"]) < 400_000_000)
        off_hour_cnt = sum(1 for tr in txs if _is_off_hour(tr["occurred_at"]))

        # Kiểm tra chu trình có hướng (vòng tròn A -> B -> ... -> A)
        directed = defaultdict(set)
        for tr in txs:
            if tr.get("sender") and tr.get("receiver"):
                directed[tr["sender"]].add(tr["receiver"])
        has_cycle = False
        for start_n in list(directed.keys()):
            seen_c = set()
            stack = list(directed[start_n])
            while stack:
                cur = stack.pop()
                if cur == start_n:
                    has_cycle = True
                    break
                if cur not in seen_c:
                    seen_c.add(cur)
                    stack.extend(directed.get(cur, ()))
            if has_cycle:
                break

        is_clean = suspect_count == 0 and not has_cycle and structuring_cnt < 4 and off_hour_cnt < 4
        if is_clean:
            pattern = "CLEAN"
            title = "Giao dịch sạch / Bình thường"
        elif structuring_cnt >= 4:
            pattern = "STRUCTURING"
            title = "Chia nhỏ né ngưỡng 400 triệu"
        elif off_hour_cnt >= 4:
            pattern = "OFF_HOUR"
            title = "Giao dịch Ngoài giờ (21h–05h)"
        elif suspect_count >= 10 or total_vol >= 200_000_000_000:
            pattern = "RAPID_DISPERSAL"
            title = "Đường dây Gom & Tán nhanh"
        elif has_cycle:
            pattern = "CIRCULAR_TRADING"
            title = "Vòng tròn Hóa đơn / Luân chuyển"
        else:
            pattern = "SUSPECT"
            title = "Cụm giao dịch cần rà soát"

        networks.append({
            "id": stable_id("network", *node_ids) if node_ids else root,
            "patternType": pattern,
            "title": title,
            "isClean": is_clean,
            "nodeCount": len(comp_nodes[root]),
            "edgeCount": len(txs),
            "totalVolumeVnd": str(total_vol),
            "alertCount": suspect_count,
            "accountIds": node_ids,
        })

    networks.sort(key=lambda n: (n["isClean"], -n["alertCount"], -int(n["totalVolumeVnd"])))
    for idx, net in enumerate(networks, 1):
        net["label"] = f"Lưới #{idx} · {net['title']}"
    return networks
