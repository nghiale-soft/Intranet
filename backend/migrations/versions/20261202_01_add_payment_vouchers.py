"""add payment_vouchers table

Revision ID: 20261202_01
Revises: cabcb769cca1
Create Date: 2026-12-02 09:08:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261202_01"
down_revision = "cabcb769cca1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "payment_vouchers",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("case_id", sa.String(length=36), sa.ForeignKey("analysis_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_id", sa.String(length=36), sa.ForeignKey("import_files.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entry_id", sa.String(length=36), sa.ForeignKey("statement_entries.id", ondelete="CASCADE"), nullable=True),
        sa.Column("doc_type", sa.String(length=32), nullable=False),
        sa.Column("voucher_no", sa.String(length=120), nullable=False),
        sa.Column("issue_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("debit_bank_code", sa.String(length=64), nullable=False),
        sa.Column("debit_bank_name", sa.Text(), nullable=True),
        sa.Column("debit_account", sa.String(length=128), nullable=False),
        sa.Column("debit_name", sa.Text(), nullable=True),
        sa.Column("debit_address", sa.Text(), nullable=True),
        sa.Column("credit_bank_code", sa.String(length=64), nullable=False),
        sa.Column("credit_bank_name", sa.Text(), nullable=True),
        sa.Column("credit_account", sa.String(length=128), nullable=False),
        sa.Column("credit_name", sa.Text(), nullable=True),
        sa.Column("credit_address", sa.Text(), nullable=True),
        sa.Column("credit_id_number", sa.String(length=64), nullable=True),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("amount_in_words", sa.Text(), nullable=True),
        sa.Column("fee_type", sa.String(length=32), nullable=True),
        sa.Column("fee_amount", sa.BigInteger(), nullable=True),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=True),
        sa.Column("extracted_json", sa.JSON(), nullable=True),
    )
    op.create_index("vouchers_case_no", "payment_vouchers", ["case_id", "voucher_no"])


def downgrade():
    op.drop_index("vouchers_case_no", table_name="payment_vouchers")
    op.drop_table("payment_vouchers")
