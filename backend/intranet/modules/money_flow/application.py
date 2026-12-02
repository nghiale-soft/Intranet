from typing import Protocol

from .pdf_input import parse_pdf_statement
from .voucher_input import is_voucher_pdf, parse_voucher_image, parse_voucher_json, parse_voucher_pdf
from .xml_input import parse_statement


class StatementRepository(Protocol):
    def import_statement(self, case_id: str, filename: str, content: bytes, statement: dict) -> dict: ...
    def import_vouchers(self, case_id: str, filename: str, content: bytes, voucher_items: list[dict]) -> dict: ...


def import_xml(repo: StatementRepository, case_id: str, filename: str, content: bytes) -> dict:
    return repo.import_statement(case_id, filename, content, parse_statement(content))


def import_pdf(repo: StatementRepository, case_id: str, filename: str, content: bytes) -> dict:
    if is_voucher_pdf(content):
        return repo.import_vouchers(case_id, filename, content, parse_voucher_pdf(content, filename=filename))
    return repo.import_statement(case_id, filename, content, parse_pdf_statement(content))


def import_image(repo: StatementRepository, case_id: str, filename: str, content: bytes) -> dict:
    return repo.import_vouchers(case_id, filename, content, parse_voucher_image(filename, content))


def import_json(repo: StatementRepository, case_id: str, filename: str, content: bytes) -> dict:
    return repo.import_vouchers(case_id, filename, content, parse_voucher_json(content))
