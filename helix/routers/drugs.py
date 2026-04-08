from fastapi import APIRouter, Request
from typing import List, Dict, Any

router = APIRouter()


@router.get("/drugs/{protein}")
async def get_drugs_for_protein(protein: str, request: Request) -> Dict[str, Any]:
    """
    Return drugs that target the given protein (gene name).
    Uses DrugTargetMapper loaded at app startup.
    """
    drug_mapper = getattr(request.app.state, "drug_mapper", None)
    if drug_mapper is None:
        return {"protein": protein, "drugs": [], "error": "Drug mapper not loaded"}

    records = drug_mapper.lookup(protein)
    drugs = [
        {
            "drug_name": d["drug_name"],
            "interaction_type": d["interaction_type"],
            "fda_approved": d["fda_approved"],
            "evidence_pmids": d.get("pmids", []),
        }
        for d in records
    ]
    return {"protein": protein, "drugs": drugs}
