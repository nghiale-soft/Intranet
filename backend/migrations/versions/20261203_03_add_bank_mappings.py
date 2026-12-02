"""add bank_mappings table and seed Big 4 mappings

Revision ID: 20261203_03
Revises: 20261202_02
Create Date: 2026-12-03 00:30:00
"""

from alembic import op

revision = "20261203_03"
down_revision = "20261202_02"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS bank_mappings (
            source_bank_code VARCHAR(64) PRIMARY KEY,
            bank_code VARCHAR(32) NOT NULL,
            template_code VARCHAR(32) NOT NULL,
            branch_name TEXT NOT NULL,
            account_prefix VARCHAR(32) NOT NULL,
            display_order INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    op.execute(
        """
        INSERT INTO bank_mappings (source_bank_code, bank_code, template_code, branch_name, account_prefix, display_order)
        VALUES
            ('MOCK-NH01', 'VTB', 'VIETINBANK', 'VietinBank - CN Đà Nẵng', '109001234', 1),
            ('MOCK-NH02', 'BIDV', 'BIDV', 'BIDV - CN Hải Vân', '56110000123', 2),
            ('MOCK-NH03', 'VCB', 'VIETCOMBANK', 'Vietcombank - CN Đà Nẵng', '0041000', 3),
            ('MOCK-NH04', 'AGRIBANK', 'AGRIBANK', 'Agribank - CN TP. Đà Nẵng', '2000206123', 4),
            ('MOCK-NH05', 'AGRIBANK', 'AGRIBANK', 'Agribank - CN Nam Đà Nẵng', '2000206456', 5),
            ('VTB', 'VTB', 'VIETINBANK', 'VietinBank - CN Đà Nẵng', '109001234', 10),
            ('BIDV', 'BIDV', 'BIDV', 'BIDV - CN Hải Vân', '56110000123', 11),
            ('VCB', 'VCB', 'VIETCOMBANK', 'Vietcombank - CN Đà Nẵng', '0041000', 12),
            ('AGRIBANK', 'AGRIBANK', 'AGRIBANK', 'Agribank - CN TP. Đà Nẵng', '2000206123', 13)
        ON CONFLICT (source_bank_code) DO NOTHING
        """
    )


def downgrade():
    op.execute("DROP TABLE IF EXISTS bank_mappings")
