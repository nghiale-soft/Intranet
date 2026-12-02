from hashlib import sha256
from uuid import uuid4

from sqlalchemy import case, delete, func, insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from . import tables as t
from .domain import build_account_checklist, build_suspect_clusters, demo_alerts, partition_networks, reconcile, stable_id


class PostgresRepository:
    def __init__(self, engine):
        self.engine = engine

    def create_case(self, name):
        item = dict(id=str(uuid4()), name=name)
        with self.engine.begin() as conn:
            conn.execute(t.cases.insert().values(item))
        return item

    @staticmethod
    def require_case(conn, case_id, lock=False):
        query = select(t.cases.c.id).where(t.cases.c.id == case_id)
        if conn.scalar(query.with_for_update() if lock else query) is None:
            raise LookupError("Không tìm thấy hồ sơ.")

    @staticmethod
    def account(conn, case_id, identity):
        bank, code, name = identity
        record = dict(id=stable_id(case_id, bank, code), case_id=case_id, bank_code=bank,
                      account_code=code, display_name=name)
        statement = pg_insert(t.accounts).values(record)
        conn.execute(statement.on_conflict_do_update(
            index_elements=[t.accounts.c.id],
            set_={"display_name": func.coalesce(t.accounts.c.display_name, statement.excluded.display_name)}))
        return record["id"]

    def import_statement(self, case_id, filename, content, statement):
        digest = sha256(content).hexdigest()
        with self.engine.begin() as conn:
            self.require_case(conn, case_id, lock=True)
            previous = conn.scalar(select(t.files.c.id).where(t.files.c.case_id == case_id, t.files.c.sha256 == digest))
            if previous:
                return dict(id=previous, duplicate=True, entryCount=len(statement["entries"]))
            file_id = str(uuid4())
            conn.execute(t.files.insert().values(id=file_id, case_id=case_id, filename=filename,
                                                sha256=digest, content=content))
            owner = self.account(conn, case_id, statement["owner"])
            data = {k: v for k, v in statement.items() if k not in {"owner", "entries"}}
            conn.execute(t.statements.insert().values(id=file_id, file_id=file_id, account_id=owner, **data))
            for row in statement["entries"]:
                identity = row["counter_identity"]
                normalized = {k: v for k, v in row.items() if k != "counter_identity"}
                conn.execute(t.entries.insert().values(id=stable_id(file_id, row["source_id"]), statement_id=file_id,
                    counterparty_id=self.account(conn, case_id, identity) if identity else None, **normalized))
            self.rebuild_projection(conn, case_id)
        return dict(id=file_id, duplicate=False, entryCount=len(statement["entries"]))

    def import_vouchers(self, case_id, filename, content, voucher_items):
        digest = sha256(content).hexdigest()
        with self.engine.begin() as conn:
            self.require_case(conn, case_id, lock=True)
            previous = conn.scalar(select(t.files.c.id).where(t.files.c.case_id == case_id, t.files.c.sha256 == digest))
            if previous:
                return dict(id=previous, duplicate=True, entryCount=len(voucher_items))
            file_id = str(uuid4())
            conn.execute(t.files.insert().values(id=file_id, case_id=case_id, filename=filename,
                                                sha256=digest, content=content))
            # Upsert each unique account only once per batch
            acc_cache: dict[tuple[str, str], str] = {}
            for item in voucher_items:
                c = item["canonical"]
                for side in (c["debit"], c["credit"]):
                    key = (side["bankCode"], side["accountCode"])
                    if key not in acc_cache:
                        acc_cache[key] = self.account(conn, case_id, (side["bankCode"], side["accountCode"], side.get("holderName")))

            stmt_rows, entry_rows, voucher_rows = [], [], []
            for idx, item in enumerate(voucher_items):
                c = item["canonical"]
                when = item["occurredAt"]
                d, cr = c["debit"], c["credit"]
                debit_id = acc_cache[(d["bankCode"], d["accountCode"])]
                credit_id = acc_cache[(cr["bankCode"], cr["accountCode"])]
                stmt_id = stable_id(file_id, "voucher-stmt", str(idx))
                entry_id = stable_id(file_id, "voucher-entry", str(idx))
                voucher_id = stable_id(file_id, "voucher", str(idx))
                stmt_rows.append(dict(
                    id=stmt_id, file_id=file_id, account_id=debit_id,
                    source_id=c["voucherNo"], period_from=when.date(), period_to=when.date(),
                    currency=c["currency"], opening_balance=None, closing_balance=None,
                ))
                entry_rows.append(dict(
                    id=entry_id, statement_id=stmt_id, source_id=c["voucherNo"],
                    occurred_at=when, source_timestamp=c["issueDate"],
                    direction="OUT", kind="TRANSFER", status="POSTED",
                    amount=int(c["amount"]), currency=c["currency"], balance_after=None,
                    reference=c["voucherNo"], reversal_reference=None,
                    description=c.get("remarks"),
                    counterparty={
                        "bankCode": cr["bankCode"], "accountId": cr["accountCode"],
                        "displayName": cr.get("holderName"), "docType": c.get("docType", "PAYMENT_ORDER"),
                    },
                    counterparty_id=credit_id,
                ))
                voucher_rows.append(dict(
                    id=voucher_id, case_id=case_id, file_id=file_id, entry_id=entry_id,
                    doc_type=c.get("docType", "PAYMENT_ORDER"), voucher_no=c["voucherNo"],
                    issue_date=when,
                    debit_bank_code=d["bankCode"], debit_bank_name=d.get("bankName"),
                    debit_account=d["accountCode"], debit_name=d.get("holderName"), debit_address=d.get("address"),
                    credit_bank_code=cr["bankCode"], credit_bank_name=cr.get("bankName"),
                    credit_account=cr["accountCode"], credit_name=cr.get("holderName"),
                    credit_address=cr.get("address"), credit_id_number=cr.get("idNumber"),
                    amount=int(c["amount"]), currency=c["currency"],
                    amount_in_words=c.get("amountInWords"),
                    fee_type=c.get("feeType"), fee_amount=c.get("feeAmount"),
                    remarks=c.get("remarks"), raw_text=item.get("rawText"), extracted_json=c,
                ))
            if stmt_rows:
                conn.execute(insert(t.statements), stmt_rows)
                conn.execute(insert(t.entries), entry_rows)
                conn.execute(insert(t.vouchers), voucher_rows)
            self.rebuild_projection(conn, case_id)
        return dict(id=file_id, duplicate=False, entryCount=len(voucher_items))

    def import_voucher_files_batch(self, case_id, file_entries):
        """Bulk-import multiple individual single-page voucher PDFs in 1 transaction."""
        with self.engine.begin() as conn:
            self.require_case(conn, case_id, lock=True)
            acc_cache: dict[tuple[str, str], str] = {}
            file_rows, stmt_rows, entry_rows, voucher_rows = [], [], [], []
            for filename, content, voucher_items in file_entries:
                digest = sha256(content).hexdigest()
                file_id = str(uuid4())
                file_rows.append(dict(id=file_id, case_id=case_id, filename=filename, sha256=digest, content=content))
                for idx, item in enumerate(voucher_items):
                    c = item["canonical"]
                    when = item["occurredAt"]
                    d, cr = c["debit"], c["credit"]
                    for side in (d, cr):
                        key = (side["bankCode"], side["accountCode"])
                        if key not in acc_cache:
                            acc_cache[key] = self.account(conn, case_id, (side["bankCode"], side["accountCode"], side.get("holderName")))
                    debit_id = acc_cache[(d["bankCode"], d["accountCode"])]
                    credit_id = acc_cache[(cr["bankCode"], cr["accountCode"])]
                    stmt_id = stable_id(file_id, "voucher-stmt", str(idx))
                    entry_id = stable_id(file_id, "voucher-entry", str(idx))
                    voucher_id = stable_id(file_id, "voucher", str(idx))
                    stmt_rows.append(dict(
                        id=stmt_id, file_id=file_id, account_id=debit_id,
                        source_id=c["voucherNo"], period_from=when.date(), period_to=when.date(),
                        currency=c["currency"], opening_balance=None, closing_balance=None,
                    ))
                    entry_rows.append(dict(
                        id=entry_id, statement_id=stmt_id, source_id=c["voucherNo"],
                        occurred_at=when, source_timestamp=c["issueDate"],
                        direction="OUT", kind="TRANSFER", status="POSTED",
                        amount=int(c["amount"]), currency=c["currency"], balance_after=None,
                        reference=c["voucherNo"], reversal_reference=None,
                        description=c.get("remarks"),
                        counterparty={
                            "bankCode": cr["bankCode"], "accountId": cr["accountCode"],
                            "displayName": cr.get("holderName"), "docType": c.get("docType", "PAYMENT_ORDER"),
                        },
                        counterparty_id=credit_id,
                    ))
                    voucher_rows.append(dict(
                        id=voucher_id, case_id=case_id, file_id=file_id, entry_id=entry_id,
                        doc_type=c.get("docType", "PAYMENT_ORDER"), voucher_no=c["voucherNo"],
                        issue_date=when,
                        debit_bank_code=d["bankCode"], debit_bank_name=d.get("bankName"),
                        debit_account=d["accountCode"], debit_name=d.get("holderName"), debit_address=d.get("address"),
                        credit_bank_code=cr["bankCode"], credit_bank_name=cr.get("bankName"),
                        credit_account=cr["accountCode"], credit_name=cr.get("holderName"),
                        credit_address=cr.get("address"), credit_id_number=cr.get("idNumber"),
                        amount=int(c["amount"]), currency=c["currency"],
                        amount_in_words=c.get("amountInWords"),
                        fee_type=c.get("feeType"), fee_amount=c.get("feeAmount"),
                        remarks=c.get("remarks"), raw_text=item.get("rawText"), extracted_json=c,
                    ))
            if file_rows:
                conn.execute(insert(t.files), file_rows)
                conn.execute(insert(t.statements), stmt_rows)
                conn.execute(insert(t.entries), entry_rows)
                conn.execute(insert(t.vouchers), voucher_rows)
            self.rebuild_projection(conn, case_id)
        return len(voucher_rows)

    def list_vouchers(self, case_id):
        v, f = t.vouchers.c, t.files.c
        with self.engine.connect() as conn:
            self.require_case(conn, case_id)
            rows = conn.execute(
                select(v, f.filename).select_from(t.vouchers.join(t.files))
                .where(v.case_id == case_id).order_by(v.issue_date, v.voucher_no)
            ).mappings()
            return [
                dict(
                    id=r["id"], fileId=r["file_id"], filename=r["filename"],
                    docType=r["doc_type"], voucherNo=r["voucher_no"],
                    issueDate=r["issue_date"].isoformat(),
                    debitBankCode=r["debit_bank_code"], debitBankName=r["debit_bank_name"],
                    debitAccount=r["debit_account"], debitName=r["debit_name"], debitAddress=r["debit_address"],
                    creditBankCode=r["credit_bank_code"], creditBankName=r["credit_bank_name"],
                    creditAccount=r["credit_account"], creditName=r["credit_name"],
                    creditAddress=r["credit_address"], creditIdNumber=r["credit_id_number"],
                    amountMinor=str(r["amount"]), currency=r["currency"],
                    amountInWords=r["amount_in_words"], feeType=r["fee_type"],
                    feeAmount=str(r["fee_amount"]) if r["fee_amount"] is not None else None,
                    remarks=r["remarks"], rawText=r["raw_text"], extractedJson=r["extracted_json"],
                )
                for r in rows
            ]

    @staticmethod
    def rebuild_projection(conn, case_id):
        e, s, f = t.entries.c, t.statements.c, t.files.c
        query = select(e.id, e.reference, e.direction, e.currency, e.amount, e.occurred_at.label("time"),
                       case((e.direction == "OUT", s.account_id), else_=e.counterparty_id).label("sender"),
                       case((e.direction == "IN", s.account_id), else_=e.counterparty_id).label("receiver")
                       ).select_from(t.entries.join(t.statements).join(t.files)).where(f.case_id == case_id, e.kind == "TRANSFER"
                       ).order_by(e.occurred_at, e.id)
        entries = [dict(row, case_id=case_id) for row in conn.execute(query).mappings()]
        transfers, groups = reconcile(entries)
        for table in (t.alerts, t.transfers, t.groups):
            conn.execute(delete(table).where(table.c.case_id == case_id))
        if transfers:
            conn.execute(insert(t.transfers), [dict(case_id=case_id, **{k: v for k, v in tr.items() if k != "sources"}) for tr in transfers])
            src_rows = [dict(transfer_id=tr["id"], entry_id=i) for tr in transfers for i in tr["sources"]]
            if src_rows:
                conn.execute(insert(t.sources), src_rows)
        for credit, candidates in groups:
            group_id = stable_id(case_id, "reconcile", credit)
            conn.execute(t.groups.insert().values(id=group_id, case_id=case_id, review_entry_id=credit, status="needs_review"))
            conn.execute(insert(t.candidates), [dict(group_id=group_id, entry_id=i) for i in candidates])
        acc_rows = conn.execute(
            select(t.accounts.c.id, t.accounts.c.account_code, t.accounts.c.bank_code)
            .where(t.accounts.c.case_id == case_id)
        ).mappings().all()
        unresolved_ids = {r["id"] for r in acc_rows if not r["account_code"]}
        bank_by_account = {r["id"]: (r["bank_code"] or "UNRESOLVED") for r in acc_rows}
        for alert in demo_alerts(case_id, transfers, unresolved_ids=unresolved_ids, bank_by_account=bank_by_account):
            record = {k: v for k, v in alert.items() if k != "transfers"}
            conn.execute(t.alerts.insert().values(case_id=case_id, status="NEW", **record))
            conn.execute(insert(t.alert_transfers), [dict(alert_id=alert["id"], transfer_id=i) for i in alert["transfers"]])

    def graph(
        self,
        case_id,
        start=None,
        end=None,
        focus=None,
        depth=3,
        limit=300,
        alert_id=None,
        account_ids=None,
        min_amount=None,
        bank_code=None,
    ):
        with self.engine.connect() as conn:
            self.require_case(conn, case_id)
            a, x = t.accounts.c, t.transfers.c
            accounts = {r["id"]: r for r in conn.execute(select(t.accounts).where(a.case_id == case_id)).mappings()}
            owners = set(conn.scalars(select(t.statements.c.account_id).join(t.files).where(t.files.c.case_id == case_id)))
            query = select(t.transfers).where(x.case_id == case_id)
            if alert_id:
                alert = select(t.alerts.c.id).where(t.alerts.c.case_id == case_id, t.alerts.c.id == alert_id)
                if conn.scalar(alert) is None:
                    raise LookupError("Không tìm thấy cảnh báo.")
                query = query.where(x.id.in_(select(t.alert_transfers.c.transfer_id)
                                    .where(t.alert_transfers.c.alert_id == alert_id)))
            if start is not None:
                query = query.where(x.occurred_at >= start)
            if end is not None:
                query = query.where(x.occurred_at < end)
            if min_amount is not None and min_amount > 0:
                query = query.where(x.amount >= int(min_amount))
            rows = list(conn.execute(query.order_by(x.occurred_at, x.id)).mappings())
            counts = dict(conn.execute(select(t.sources.c.transfer_id, func.count()).join(t.transfers)
                           .where(x.case_id == case_id).group_by(t.sources.c.transfer_id)).all())
        if account_ids:
            acc_set = set(account_ids)
            rows = [r for r in rows if r["sender"] in acc_set or r["receiver"] in acc_set]
        if bank_code and bank_code != "ALL":
            rows = [
                r
                for r in rows
                if (r["sender"] and accounts.get(r["sender"], {}).get("bank_code") == bank_code)
                or (r["receiver"] and accounts.get(r["receiver"], {}).get("bank_code") == bank_code)
            ]
        if focus:
            if focus not in accounts:
                raise LookupError("Không tìm thấy tài khoản trong hồ sơ.")
            frontier, visited = {focus}, {focus}
            selected = {}
            for _ in range(depth):
                layer = [r for r in rows if r["sender"] in frontier or r["receiver"] in frontier]
                selected.update((r["id"], r) for r in layer)
                frontier = {r[key] for r in layer for key in ("sender", "receiver") if r[key]} - visited
                if not frontier:
                    break
                visited.update(frontier)
            rows = list(selected.values())
        nodes, edges = {}, []
        if focus:
            nodes[focus] = dict(id=focus, label=accounts[focus]["display_name"] or accounts[focus]["account_code"],
                                accountCode=accounts[focus]["account_code"], bankCode=accounts[focus]["bank_code"],
                                coverage="has_statement" if focus in owners else "counterparty_only")
        for row in rows[:limit]:
            ends = {}
            for side in ("sender", "receiver"):
                account = row[side]
                node_id = account or f"unknown:{row['id']}:{side}"
                ends[side] = node_id
                if account:
                    detail = accounts[account]
                    nodes[node_id] = dict(id=node_id, label=detail["display_name"] or detail["account_code"],
                                          accountCode=detail["account_code"], bankCode=detail["bank_code"],
                                          coverage="has_statement" if account in owners else "counterparty_only")
                else:
                    nodes[node_id] = dict(id=node_id, label="Chưa xác định", bankCode="UNRESOLVED", coverage="unresolved")
            edges.append({"data": dict(id=row["id"], source=ends["sender"], target=ends["receiver"],
                reference=row["reference"], amountMinor=str(row["amount"]), currency=row["currency"],
                occurredAt=row["occurred_at"].isoformat(), reconciliationStatus=row["status"],
                sourceEntryCount=counts[row["id"]])})
        return dict(elements=dict(nodes=[{"data": item} for item in nodes.values()], edges=edges),
                    meta=dict(truncated=len(rows) > limit))

    def transfer_detail(self, case_id, transfer_id):
        with self.engine.connect() as conn:
            row = conn.execute(select(t.transfers).where(t.transfers.c.id == transfer_id,
                               t.transfers.c.case_id == case_id)).mappings().one_or_none()
            if row is None:
                raise LookupError("Không tìm thấy giao dịch.")
            lines = conn.execute(select(t.entries, t.files.c.filename, t.files.c.id.label("import_id"))
                                 .select_from(t.sources.join(t.entries).join(t.statements).join(t.files))
                                 .where(t.sources.c.transfer_id == transfer_id)).mappings()
            return dict(id=transfer_id, reference=row["reference"], amountMinor=str(row["amount"]),
                        currency=row["currency"], occurredAt=row["occurred_at"].isoformat(),
                        reconciliationStatus=row["status"],
                        sources=[dict(filename=e["filename"], importId=e["import_id"], sourceId=e["source_id"],
                                      direction=e["direction"], description=e["description"], timestamp=e["source_timestamp"])
                                 for e in lines])

    def source_file(self, case_id, import_id):
        with self.engine.connect() as conn:
            row = conn.execute(select(t.files.c.filename, t.files.c.content)
                               .where(t.files.c.id == import_id, t.files.c.case_id == case_id)).one_or_none()
            if row is None:
                raise LookupError("Không tìm thấy XML nguồn.")
            return row

    def alerts(self, case_id, alert_id=None):
        with self.engine.connect() as conn:
            self.require_case(conn, case_id)
            acc_rows = conn.execute(
                select(t.accounts.c.id, t.accounts.c.account_code, t.accounts.c.bank_code, t.accounts.c.display_name)
                .where(t.accounts.c.case_id == case_id)
            ).mappings().all()
            unresolved_ids = {r["id"] for r in acc_rows if not r["account_code"]}
            bank_by_account = {r["id"]: (r["bank_code"] or "UNRESOLVED") for r in acc_rows}
            name_by_account = {r["id"]: (r["display_name"] or r["account_code"] or "Chưa xác định") for r in acc_rows}

            all_transfers = conn.execute(
                select(
                    t.transfers.c.id,
                    t.transfers.c.sender,
                    t.transfers.c.receiver,
                    t.transfers.c.amount,
                    t.transfers.c.currency,
                    t.transfers.c.occurred_at,
                    t.transfers.c.reference,
                    t.transfers.c.status,
                ).where(t.transfers.c.case_id == case_id)
            ).mappings().all()

            suspect_ids = set(
                conn.scalars(select(t.alerts.c.account_id).where(t.alerts.c.case_id == case_id)).all()
            )

            query = select(t.alerts, t.accounts.c.account_code, t.accounts.c.display_name).join(t.accounts).where(t.alerts.c.case_id == case_id)
            if alert_id:
                query = query.where(t.alerts.c.id == alert_id)
            results = []
            for row in conn.execute(query.order_by(t.alerts.c.window_start, t.alerts.c.id)).mappings():
                evidence = conn.execute(select(t.transfers.c.id, t.transfers.c.reference)
                    .join(t.alert_transfers).where(t.alert_transfers.c.alert_id == row["id"])
                    .order_by(t.transfers.c.occurred_at, t.transfers.c.id)).mappings()
                acc_id = row["account_id"]
                inc = [dict(tr) for tr in all_transfers if tr["receiver"] == acc_id]
                out = [dict(tr) for tr in all_transfers if tr["sender"] == acc_id]
                peer_ids = {tr["sender"] for tr in inc if tr["sender"] in suspect_ids and tr["sender"] != acc_id} | {
                    tr["receiver"] for tr in out if tr["receiver"] in suspect_ids and tr["receiver"] != acc_id
                }
                linked_names = sorted(name_by_account.get(pid, pid) for pid in peer_ids)
                checklist = build_account_checklist(
                    acc_id,
                    inc,
                    out,
                    rapid_match=(row["rule_id"] == "demo-rapid-dispersal-v1"),
                    unresolved_ids=unresolved_ids,
                    bank_by_account=bank_by_account,
                    linked_suspects=linked_names,
                )
                matched = [c for c in checklist if c["passed"]]
                risk_score = sum(c["weight"] for c in matched)
                max_score = sum(c["weight"] for c in checklist)
                severity = "HIGH" if len(matched) >= 4 or risk_score >= 70 else "MEDIUM"
                reason_text = (
                    "Nhận tiền từ nhiều đối ứng rồi chuyển tiếp nhanh"
                    if row["rule_id"] == "demo-rapid-dispersal-v1"
                    else f"Đạt {len(matched)}/{len(checklist)} tiêu chí kiểm tra gian lận (giá trị lớn / đa ngân hàng)"
                )
                summary_text = (
                    f"Tài khoản {row['display_name'] or row['account_code']} Positive {len(matched)}/{len(checklist)} tiêu chí "
                    f"({risk_score}/{max_score} điểm rủi ro): "
                    + "; ".join(c["title"] for c in matched)
                    + "."
                )
                results.append(dict(
                    id=row["id"],
                    status=row["status"],
                    ruleId=row["rule_id"],
                    accountCode=row["account_code"],
                    accountLabel=row["display_name"],
                    reason=reason_text,
                    summary=summary_text,
                    severity=severity,
                    riskScore=risk_score,
                    maxScore=max_score,
                    matchedCount=len(matched),
                    totalRules=len(checklist),
                    checklist=checklist,
                    windowStart=row["window_start"].isoformat(),
                    windowEnd=row["window_end"].isoformat(),
                    incomingVnd=str(row["incoming"]),
                    outgoingVnd=str(row["outgoing"]),
                    counterpartyCount=row["counterparty_count"],
                    evidence=[dict(e) for e in evidence],
                ))
            if alert_id and not results:
                raise LookupError("Không tìm thấy cảnh báo.")
            return results[0] if alert_id else results

    def alert_clusters(self, case_id):
        with self.engine.connect() as conn:
            self.require_case(conn, case_id)
            acc_rows = conn.execute(
                select(t.accounts.c.id, t.accounts.c.account_code, t.accounts.c.display_name)
                .where(t.accounts.c.case_id == case_id)
            ).mappings().all()
            name_by_account = {r["id"]: (r["display_name"] or r["account_code"] or "Chưa xác định") for r in acc_rows}
            alert_rows = conn.execute(
                select(t.alerts.c.account_id, t.alerts.c.incoming, t.alerts.c.outgoing)
                .where(t.alerts.c.case_id == case_id)
            ).mappings().all()
            alert_records = [
                {"account_id": r["account_id"], "risk_score": int(r["incoming"]) + int(r["outgoing"])}
                for r in alert_rows
            ]
            transfers = [
                dict(tr)
                for tr in conn.execute(
                    select(t.transfers.c.sender, t.transfers.c.receiver, t.transfers.c.amount)
                    .where(t.transfers.c.case_id == case_id)
                ).mappings().all()
            ]
            return build_suspect_clusters(alert_records, transfers, name_by_account)

    def networks(self, case_id, start=None, end=None):
        with self.engine.connect() as conn:
            self.require_case(conn, case_id)
            acc_rows = conn.execute(select(t.accounts).where(t.accounts.c.case_id == case_id)).mappings().all()
            accounts_by_id = {r["id"]: dict(r) for r in acc_rows}
            alert_ids = set(
                conn.scalars(select(t.alerts.c.account_id).where(t.alerts.c.case_id == case_id)).all()
            )
            q = select(t.transfers).where(t.transfers.c.case_id == case_id)
            if start is not None:
                q = q.where(t.transfers.c.occurred_at >= start)
            if end is not None:
                q = q.where(t.transfers.c.occurred_at < end)
            txs = [dict(r) for r in conn.execute(q.order_by(t.transfers.c.occurred_at, t.transfers.c.id)).mappings().all()]
            voucher_cnt = conn.scalar(
                select(func.count()).select_from(t.vouchers).where(t.vouchers.c.case_id == case_id)
            ) or 0
        nets = partition_networks(accounts_by_id, txs, alert_ids)
        return {
            "networks": nets,
            "transferCount": len(txs),
            "accountCount": len(accounts_by_id),
            "voucherCount": int(voucher_cnt),
        }

    def re_evaluate_alerts(self, case_id, account_ids=None):
        with self.engine.begin() as conn:
            self.require_case(conn, case_id)
            self.rebuild_projection(conn, case_id)

        with self.engine.connect() as conn:
            acc_rows = conn.execute(
                select(t.accounts.c.id, t.accounts.c.account_code, t.accounts.c.bank_code, t.accounts.c.display_name)
                .where(t.accounts.c.case_id == case_id)
                .order_by(t.accounts.c.display_name, t.accounts.c.account_code)
            ).mappings().all()
            unresolved_ids = {r["id"] for r in acc_rows if not r["account_code"]}
            bank_by_account = {r["id"]: (r["bank_code"] or "UNRESOLVED") for r in acc_rows}
            name_by_account = {r["id"]: (r["display_name"] or r["account_code"] or "Chưa xác định") for r in acc_rows}

            alert_rows = conn.execute(
                select(t.alerts.c.account_id, t.alerts.c.rule_id).where(t.alerts.c.case_id == case_id)
            ).mappings().all()
            alert_rule_by_acc = {r["account_id"]: r["rule_id"] for r in alert_rows}
            suspect_ids = set(alert_rule_by_acc.keys())

            all_transfers = [
                dict(tr)
                for tr in conn.execute(
                    select(
                        t.transfers.c.id,
                        t.transfers.c.sender,
                        t.transfers.c.receiver,
                        t.transfers.c.amount,
                        t.transfers.c.currency,
                        t.transfers.c.occurred_at,
                        t.transfers.c.reference,
                        t.transfers.c.status,
                    ).where(t.transfers.c.case_id == case_id)
                ).mappings().all()
            ]

            target_set = set(account_ids) if account_ids else None
            evaluations = []
            for acc in acc_rows:
                acc_id = acc["id"]
                if not acc["account_code"]:
                    continue
                if target_set is not None and acc_id not in target_set:
                    continue
                inc = [tr for tr in all_transfers if tr["receiver"] == acc_id]
                out = [tr for tr in all_transfers if tr["sender"] == acc_id]
                peer_ids = {tr["sender"] for tr in inc if tr["sender"] in suspect_ids and tr["sender"] != acc_id} | {
                    tr["receiver"] for tr in out if tr["receiver"] in suspect_ids and tr["receiver"] != acc_id
                }
                linked_names = sorted(name_by_account.get(pid, pid) for pid in peer_ids)
                checklist = build_account_checklist(
                    acc_id,
                    inc,
                    out,
                    rapid_match=(alert_rule_by_acc.get(acc_id) == "demo-rapid-dispersal-v1"),
                    unresolved_ids=unresolved_ids,
                    bank_by_account=bank_by_account,
                    linked_suspects=linked_names,
                )
                matched = [c for c in checklist if c["passed"]]
                risk_score = sum(c["weight"] for c in matched)
                max_score = sum(c["weight"] for c in checklist)
                is_alert = acc_id in suspect_ids
                severity = "HIGH" if is_alert and (len(matched) >= 4 or risk_score >= 70) else ("MEDIUM" if is_alert else "LOW")
                evaluations.append({
                    "accountId": acc_id,
                    "accountCode": acc["account_code"],
                    "accountLabel": acc["display_name"] or acc["account_code"],
                    "bankCode": acc["bank_code"],
                    "isAlert": is_alert,
                    "severity": severity,
                    "riskScore": risk_score,
                    "maxScore": max_score,
                    "matchedCount": len(matched),
                    "totalRules": len(checklist),
                    "checklist": checklist,
                })
            return evaluations

    def voucher_chat_summary(self, case_id):
        with self.engine.connect() as conn:
            self.require_case(conn, case_id)
            by_bank = conn.execute(
                select(
                    t.vouchers.c.debit_bank_code,
                    func.count(t.vouchers.c.id).label("cnt"),
                    func.coalesce(func.sum(t.vouchers.c.amount), 0).label("total"),
                )
                .where(t.vouchers.c.case_id == case_id)
                .group_by(t.vouchers.c.debit_bank_code)
                .order_by(func.count(t.vouchers.c.id).desc())
            ).mappings().all()
            top_vouchers = conn.execute(
                select(
                    t.vouchers.c.voucher_no,
                    t.vouchers.c.debit_bank_code,
                    t.vouchers.c.debit_name,
                    t.vouchers.c.credit_name,
                    t.vouchers.c.amount,
                    t.vouchers.c.currency,
                    t.vouchers.c.remarks,
                )
                .where(t.vouchers.c.case_id == case_id)
                .order_by(t.vouchers.c.amount.desc())
                .limit(20)
            ).mappings().all()
            return {
                "byBank": [
                    {"bankCode": r["debit_bank_code"], "count": int(r["cnt"]), "totalMinor": int(r["total"])}
                    for r in by_bank
                ],
                "topVouchers": [dict(r) for r in top_vouchers],
            }

    def is_duplicate_file(self, case_id, content):
        digest = sha256(content).hexdigest()
        with self.engine.connect() as conn:
            self.require_case(conn, case_id)
            row = conn.execute(
                select(t.files.c.id).where(t.files.c.case_id == case_id, t.files.c.sha256 == digest)
            ).one_or_none()
            return row is not None

    def reset_demo_extras(self, case_id, base_filenames):
        with self.engine.begin() as conn:
            self.require_case(conn, case_id)
            if base_filenames:
                extra_rows = conn.execute(
                    select(t.files.c.id).where(
                        t.files.c.case_id == case_id,
                        ~t.files.c.filename.in_(base_filenames),
                    )
                ).scalars().all()
            else:
                extra_rows = []
            if not extra_rows:
                return 0
            conn.execute(t.files.delete().where(t.files.c.id.in_(extra_rows)))
            self.rebuild_projection(conn, case_id)
            return len(extra_rows)

    def bank_mappings(self):
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(
                    t.bank_mappings.c.source_bank_code,
                    t.bank_mappings.c.bank_code,
                    t.bank_mappings.c.template_code,
                    t.bank_mappings.c.branch_name,
                    t.bank_mappings.c.account_prefix,
                    t.bank_mappings.c.display_order,
                ).order_by(t.bank_mappings.c.display_order.asc(), t.bank_mappings.c.source_bank_code.asc())
            ).mappings().all()
            return [
                {
                    "sourceBankCode": r["source_bank_code"],
                    "bankCode": r["bank_code"],
                    "templateCode": r["template_code"],
                    "branchName": r["branch_name"],
                    "accountPrefix": r["account_prefix"],
                    "displayOrder": r["display_order"],
                }
                for r in rows
            ]

    def legal_docs(self, ref=None):
        from ..chatbot.knowledge import list_knowledge, search_knowledge

        if ref and ref.strip():
            hits = search_knowledge(self.engine, ref.strip(), limit=4)
            if hits:
                return hits
        return [
            {
                "id": str(r["id"]),
                "docCode": r["doc_code"],
                "title": r["title"],
                "articleRef": r["article_ref"],
                "content": r["content"],
            }
            for r in list_knowledge(self.engine)
        ]
