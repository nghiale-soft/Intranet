from datetime import date, datetime
from xml.etree.ElementTree import ParseError

from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException


def required(element, name):
    value = element.get(name) if element is not None else None
    if not value or not value.strip() or len(value) > 255:
        raise ValueError(f"Thiếu hoặc sai thuộc tính {name}.")
    return value


def integer(value):
    number = int(value)
    if not -(2**63) <= number < 2**63:
        raise ValueError("Số tiền vượt phạm vi lưu trữ.")
    return number


def parse_statement(content):
    try:
        root = fromstring(content, forbid_dtd=True)
    except (DefusedXmlException, ParseError) as exc:
        raise ValueError("XML không hợp lệ.") from exc
    if root.tag != "statement" or root.get("schemaVersion") != "0.1" or root.get("synthetic") != "true":
        raise ValueError("Demo chỉ nhận sao kê XML v0.1 có synthetic=true.")
    account = root.find("account")
    owner = (required(account, "bankCode"), required(account, "id"), account.get("displayName"))
    period = root.find("period")
    start = date.fromisoformat(required(period, "from"))
    end = date.fromisoformat(required(period, "to"))
    if start > end:
        raise ValueError("Kỳ sao kê không hợp lệ.")
    balances = root.find("balances")
    opening = integer(required(balances, "opening")) if balances is not None else None
    closing = integer(required(balances, "closing")) if balances is not None else None
    running = opening
    seen, entries = set(), []
    for tx in root.findall("./transactions/transaction"):
        row_id = required(tx, "id")
        if row_id in seen:
            raise ValueError("Trùng mã dòng trong sao kê.")
        seen.add(row_id)
        when = datetime.fromisoformat(required(tx, "timestamp"))
        if when.utcoffset() is None or not start <= when.date() <= end:
            raise ValueError("Thời điểm phải có múi giờ và nằm trong kỳ sao kê.")
        direction, kind, status = (required(tx, k) for k in ("direction", "type", "status"))
        if direction not in {"IN", "OUT"} or kind not in {"TRANSFER", "BANK_FEE", "CASH_WITHDRAWAL", "REVERSAL"} or status != "POSTED":
            raise ValueError("Chiều, loại hoặc trạng thái giao dịch không hỗ trợ.")
        amount_node = tx.find("amount")
        currency = required(amount_node, "currency")
        if len(currency) != 3 or not currency.isascii() or not currency.isalpha() or currency.upper() != currency:
            raise ValueError("Mã tiền tệ không hợp lệ.")
        if balances is not None and balances.get("currency") != currency:
            raise ValueError("Loại tiền của giao dịch và số dư không khớp.")
        amount = integer(amount_node.text or "")
        if amount <= 0:
            raise ValueError("Số tiền phải lớn hơn 0.")
        balance_text = tx.findtext("balanceAfter")
        balance = integer(balance_text) if balance_text is not None else None
        if running is not None:
            running += amount if direction == "IN" else -amount
            if balance is not None and running != balance:
                raise ValueError(f"Số dư không khớp tại dòng {row_id}.")
        counterparty = tx.find("counterparty")
        attributes = dict(counterparty.attrib) if counterparty is not None else {}
        counter_identity = None
        if attributes.get("accountId") and attributes.get("bankCode") and attributes.get("identityStatus") != "UNRESOLVED":
            counter_identity = (required(counterparty, "bankCode"), required(counterparty, "accountId"),
                                attributes.get("displayName"))
        entries.append(dict(source_id=row_id, occurred_at=when, source_timestamp=required(tx, "timestamp"),
                            direction=direction, kind=kind, status=status, amount=amount, currency=currency,
                            reference=tx.get("reference"), reversal_reference=tx.get("reversesReference"),
                            description=tx.findtext("description"), counterparty=attributes if counterparty is not None else None,
                            counter_identity=counter_identity, balance_after=balance))
    if not entries or (closing is not None and running != closing):
        raise ValueError("Sao kê trống hoặc số dư cuối kỳ không khớp.")
    return dict(source_id=required(root, "id"), period_from=start, period_to=end,
                opening_balance=opening, closing_balance=closing,
                currency=balances.get("currency") if balances is not None else None,
                owner=owner, entries=entries)
