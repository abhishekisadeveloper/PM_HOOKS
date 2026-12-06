from enum import Enum

from pydantic import BaseModel


class ScopeCategory(str, Enum):
    IN_SCOPE = "IN_SCOPE"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"


class ScopeClassification(BaseModel):
    category: ScopeCategory
    reason: str
