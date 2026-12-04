"""Service layer for MCP and API."""

from .audit_service import audit_solidity
from .dataset_service import (
    get_dataset_contract,
    get_dataset_contract_async,
    search_contract_dataset,
    search_contract_dataset_async,
)
from .shariah_service import check_shariah_compliance

__all__ = [
    "audit_solidity",
    "check_shariah_compliance",
    "get_dataset_contract",
    "get_dataset_contract_async",
    "search_contract_dataset",
    "search_contract_dataset_async",
]
