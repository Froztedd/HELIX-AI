"""
Protein info tool: fetches functional description for a gene from UniProt.
"""
import logging
from typing import Optional, List

import aiohttp

logger = logging.getLogger(__name__)

UNIPROT_SEARCH = "https://rest.uniprot.org/uniprotkb/search"


async def get_function(gene_symbol: str) -> Optional[str]:
    """Return the UniProt functional description for a human gene."""
    params = {
        "query": f"gene_exact:{gene_symbol} AND organism_id:9606",
        "fields": "protein_name,cc_function",
        "format": "json",
        "size": "1",
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                UNIPROT_SEARCH, params=params, timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
        results = data.get("results", [])
        if not results:
            return None
        entry = results[0]
        # Extract protein name
        name = ""
        pn = entry.get("proteinDescription", {}).get("recommendedName", {})
        if pn:
            name = pn.get("fullName", {}).get("value", "")
        # Extract function comments
        functions = []
        for comment in entry.get("comments", []):
            if comment.get("commentType") == "FUNCTION":
                for txt in comment.get("texts", []):
                    functions.append(txt.get("value", ""))
        func_text = " ".join(functions)
        return f"{name}: {func_text}" if func_text else name or None
    except Exception as e:
        logger.warning("UniProt function lookup failed for %s: %s", gene_symbol, e)
        return None


async def get_pathway_membership(gene_symbol: str) -> List[str]:
    """Return pathway annotations for a gene from UniProt cross-references."""
    params = {
        "query": f"gene_exact:{gene_symbol} AND organism_id:9606",
        "fields": "xref_reactome,xref_kegg",
        "format": "json",
        "size": "1",
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                UNIPROT_SEARCH, params=params, timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                if resp.status != 200:
                    return []
                data = await resp.json()
        results = data.get("results", [])
        if not results:
            return []
        pathways = []
        for xref in results[0].get("uniProtKBCrossReferences", []):
            db = xref.get("database", "")
            if db in ("Reactome", "KEGG"):
                props = xref.get("properties", [])
                name = next((p.get("value", "") for p in props if p.get("key") == "PathwayName"), "")
                pathways.append(f"{db}: {xref.get('id', '')} {name}".strip())
        return pathways
    except Exception as e:
        logger.warning("UniProt pathway lookup failed for %s: %s", gene_symbol, e)
        return []
