from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional

from helix.services import open_targets

router = APIRouter()


class SearchRequest(BaseModel):
    query: str  # Disease name or gene name


class SearchResponse(BaseModel):
    query: str
    disease_id: Optional[str] = None      # EFO ID from Open Targets
    genes: List[str]
    source: str


@router.post("/search", response_model=SearchResponse)
async def search_disease(request: SearchRequest):
    """
    Resolve a disease name → EFO ID → list of associated gene symbols
    via Open Targets GraphQL.
    """
    result = await open_targets.resolve_disease(request.query)
    return SearchResponse(
        query=request.query,
        disease_id=result.get("disease_id"),
        genes=result.get("gene_symbols", []),
        source="open_targets",
    )
