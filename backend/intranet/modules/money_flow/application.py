from typing import Protocol

from .xml_input import parse_statement


class StatementRepository(Protocol):
    def import_statement(self, case_id: str, filename: str, content: bytes, statement: dict) -> dict: ...


def import_xml(repo: StatementRepository, case_id: str, filename: str, content: bytes) -> dict:
    return repo.import_statement(case_id, filename, content, parse_statement(content))
