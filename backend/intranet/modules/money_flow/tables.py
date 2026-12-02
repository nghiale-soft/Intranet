from sqlalchemy import (JSON, BigInteger, Column, Date, DateTime, ForeignKey, Index,
                        Integer, LargeBinary, MetaData, String, Table, Text, UniqueConstraint)

metadata = MetaData()


def ident():
    return Column("id", String(36), primary_key=True)


def fk(name, table, *, nullable=False, primary_key=False):
    return Column(name, String(36), ForeignKey(f"{table}.id", ondelete="CASCADE"),
                  nullable=nullable, primary_key=primary_key)


def timestamp(name):
    return Column(name, DateTime(timezone=True), nullable=False)


cases = Table("analysis_cases", metadata, ident(), Column("name", String(160), nullable=False))
files = Table("import_files", metadata, ident(), fk("case_id", "analysis_cases"),
              Column("filename", String(255), nullable=False), Column("sha256", String(64), nullable=False),
              Column("content", LargeBinary, nullable=False), UniqueConstraint("case_id", "sha256"))
accounts = Table("accounts", metadata, ident(), fk("case_id", "analysis_cases"),
                 Column("bank_code", String(255), nullable=False), Column("account_code", String(255), nullable=False),
                 Column("display_name", Text), UniqueConstraint("case_id", "bank_code", "account_code"))
statements = Table("statements", metadata, ident(), fk("file_id", "import_files"), fk("account_id", "accounts"),
                   Column("source_id", String(255), nullable=False), Column("period_from", Date, nullable=False),
                   Column("period_to", Date, nullable=False), Column("currency", String(3)),
                   Column("opening_balance", BigInteger), Column("closing_balance", BigInteger))
entries = Table("statement_entries", metadata, ident(), fk("statement_id", "statements"),
                Column("source_id", String(255), nullable=False), timestamp("occurred_at"),
                Column("source_timestamp", String(255), nullable=False), Column("direction", String(3), nullable=False),
                Column("kind", String(32), nullable=False), Column("status", String(32), nullable=False),
                Column("amount", BigInteger, nullable=False), Column("currency", String(3), nullable=False),
                Column("balance_after", BigInteger), Column("reference", Text), Column("reversal_reference", Text),
                Column("description", Text), Column("counterparty", JSON), fk("counterparty_id", "accounts", nullable=True),
                UniqueConstraint("statement_id", "source_id"))
groups = Table("reconciliation_groups", metadata, ident(), fk("case_id", "analysis_cases"),
               fk("review_entry_id", "statement_entries"), Column("status", String(32), nullable=False))
candidates = Table("reconciliation_candidates", metadata, fk("group_id", "reconciliation_groups", primary_key=True),
                   fk("entry_id", "statement_entries", primary_key=True))
transfers = Table("transfers", metadata, ident(), fk("case_id", "analysis_cases"),
                  fk("sender", "accounts", nullable=True), fk("receiver", "accounts", nullable=True),
                  Column("amount", BigInteger, nullable=False), Column("currency", String(3), nullable=False),
                  timestamp("occurred_at"), Column("reference", Text), Column("status", String(32), nullable=False))
Index("transfers_sender_time", transfers.c.case_id, transfers.c.sender, transfers.c.occurred_at)
Index("transfers_receiver_time", transfers.c.case_id, transfers.c.receiver, transfers.c.occurred_at)
sources = Table("transfer_sources", metadata, fk("transfer_id", "transfers", primary_key=True),
                fk("entry_id", "statement_entries", primary_key=True), UniqueConstraint("entry_id"))
alerts = Table("alerts", metadata, ident(), fk("case_id", "analysis_cases"), fk("account_id", "accounts"),
               Column("rule_id", String(64), nullable=False), timestamp("window_start"), timestamp("window_end"),
               Column("incoming", BigInteger, nullable=False), Column("outgoing", BigInteger, nullable=False),
               Column("counterparty_count", BigInteger, nullable=False), Column("status", String(16), nullable=False))
alert_transfers = Table("alert_transfers", metadata, fk("alert_id", "alerts", primary_key=True),
                        fk("transfer_id", "transfers", primary_key=True))
vouchers = Table(
    "payment_vouchers",
    metadata,
    ident(),
    fk("case_id", "analysis_cases"),
    fk("file_id", "import_files"),
    fk("entry_id", "statement_entries", nullable=True),
    Column("doc_type", String(32), nullable=False),
    Column("voucher_no", String(120), nullable=False),
    timestamp("issue_date"),
    Column("debit_bank_code", String(64), nullable=False),
    Column("debit_bank_name", Text),
    Column("debit_account", String(128), nullable=False),
    Column("debit_name", Text),
    Column("debit_address", Text),
    Column("credit_bank_code", String(64), nullable=False),
    Column("credit_bank_name", Text),
    Column("credit_account", String(128), nullable=False),
    Column("credit_name", Text),
    Column("credit_address", Text),
    Column("credit_id_number", String(64)),
    Column("amount", BigInteger, nullable=False),
    Column("currency", String(3), nullable=False),
    Column("amount_in_words", Text),
    Column("fee_type", String(32)),
    Column("fee_amount", BigInteger),
    Column("remarks", Text),
    Column("raw_text", Text),
    Column("extracted_json", JSON),
)
Index("vouchers_case_no", vouchers.c.case_id, vouchers.c.voucher_no)

bank_mappings = Table(
    "bank_mappings",
    metadata,
    Column("source_bank_code", String(64), primary_key=True),
    Column("bank_code", String(32), nullable=False),
    Column("template_code", String(32), nullable=False),
    Column("branch_name", Text, nullable=False),
    Column("account_prefix", String(32), nullable=False),
    Column("display_order", Integer, nullable=False, default=0),
)
