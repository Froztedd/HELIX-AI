"""
Open Targets Platform GraphQL client (replaces DisGeNET for disease→gene resolution).

Open Targets is CC0 licensed, requires no registration, and has a rich GraphQL API
that integrates GWAS, OMIM, UniProt, and Reactome for gene-disease associations.
"""
import logging
from typing import List, Dict, Optional

import aiohttp

logger = logging.getLogger(__name__)

OPEN_TARGETS_URL = "https://api.platform.opentargets.org/api/v4/graphql"

SEARCH_DISEASE_QUERY = """
query SearchDisease($query: String!) {
  search(queryString: $query, entityNames: ["disease"], page: { index: 0, size: 5 }) {
    hits { id name entity description }
  }
}
"""

DISEASE_TARGETS_QUERY = """
query DiseaseTargets($efoId: String!, $size: Int!) {
  disease(efoId: $efoId) {
    id
    name
    associatedTargets(page: { index: 0, size: $size }) {
      rows {
        target {
          id
          approvedSymbol
          approvedName
        }
        score
      }
    }
  }
}
"""


async def _post_graphql(query: str, variables: dict) -> dict:
    """Send a GraphQL POST to Open Targets and return the JSON response."""
    async with aiohttp.ClientSession() as session:
        async with session.post(
            OPEN_TARGETS_URL,
            json={"query": query, "variables": variables},
            headers={"Content-Type": "application/json"},
            timeout=aiohttp.ClientTimeout(total=30),
        ) as resp:
            resp.raise_for_status()
            data = await resp.json()
            if "errors" in data:
                logger.warning("Open Targets GraphQL errors: %s", data["errors"])
            return data.get("data", {})


async def search_disease(disease_name: str) -> Optional[Dict]:
    """
    Search Open Targets for a disease by name.
    Returns {"id": "EFO_0000249", "name": "Alzheimer disease", ...} or None.
    """
    data = await _post_graphql(SEARCH_DISEASE_QUERY, {"query": disease_name})
    hits = data.get("search", {}).get("hits", [])
    # Filter to disease entities only
    for hit in hits:
        if hit.get("entity") == "disease":
            return {"id": hit["id"], "name": hit["name"],
                    "description": hit.get("description", "")}
    # Fall back to first hit if none are typed "disease"
    if hits:
        return {"id": hits[0]["id"], "name": hits[0]["name"],
                "description": hits[0].get("description", "")}
    return None


async def get_disease_genes(efo_id: str, max_genes: int = 15) -> List[Dict]:
    """
    Return the top max_genes gene records associated with the given EFO disease ID,
    sorted by Open Targets association score descending.
    Each element: {"symbol": "APP", "name": "Amyloid Beta Precursor Protein",
                   "ensembl_id": "ENSG00000142192", "score": 0.87}
    """
    data = await _post_graphql(DISEASE_TARGETS_QUERY, {"efoId": efo_id, "size": max_genes})
    disease = data.get("disease")
    if not disease:
        return []
    rows = disease.get("associatedTargets", {}).get("rows", [])
    genes = []
    for row in rows:
        target = row.get("target", {})
        genes.append({
            "symbol": target.get("approvedSymbol", ""),
            "name": target.get("approvedName", ""),
            "ensembl_id": target.get("id", ""),
            "score": row.get("score", 0.0),
        })
    return genes


async def resolve_disease(disease_name: str, max_genes: int = 15) -> Dict:
    """
    Convenience wrapper: disease name → {disease_id, disease_name, genes, gene_symbols}.
    """
    disease = await search_disease(disease_name)
    if not disease:
        return {"disease_id": None, "disease_name": disease_name, "genes": [], "gene_symbols": []}

    genes = await get_disease_genes(disease["id"], max_genes)
    return {
        "disease_id": disease["id"],
        "disease_name": disease["name"],
        "genes": genes,
        "gene_symbols": [g["symbol"] for g in genes],
    }
