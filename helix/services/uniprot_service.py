"""
UniProt REST service: resolves gene symbols and Ensembl IDs to STRING
protein IDs using the UniProt ID mapping API.
"""
import asyncio
import logging
from typing import Dict, List

import aiohttp

logger = logging.getLogger(__name__)

UNIPROT_SEARCH_URL = "https://rest.uniprot.org/uniprotkb/search"
# STRING uses Ensembl protein IDs (ENSP...) prefixed with the taxid.
# UniProt cross-references contain the mapping.


async def resolve_gene_to_string(
    gene_symbol: str,
    session: aiohttp.ClientSession | None = None,
) -> List[str]:
    """
    Query UniProt to map a gene symbol → Ensembl protein IDs usable in STRING.
    Returns IDs without the 9606. prefix.
    """
    params = {
        "query": f"gene_exact:{gene_symbol} AND organism_id:9606",
        "fields": "xref_string",
        "format": "json",
        "size": "5",
    }

    owns_session = session is None
    if owns_session:
        session = aiohttp.ClientSession()
    try:
        async with session.get(
            UNIPROT_SEARCH_URL,
            params=params,
            timeout=aiohttp.ClientTimeout(total=15),
        ) as resp:
            if resp.status != 200:
                logger.warning("UniProt lookup failed for %s (HTTP %d)", gene_symbol, resp.status)
                return []
            data = await resp.json()
    finally:
        if owns_session:
            await session.close()

    string_ids: List[str] = []
    for result in data.get("results", []):
        for xref in result.get("uniProtKBCrossReferences", []):
            if xref.get("database") == "STRING":
                raw_id = xref.get("id", "")
                string_ids.append(raw_id.replace("9606.", ""))
    return string_ids


async def batch_resolve(
    gene_symbols: List[str],
    concurrency: int = 5,
) -> Dict[str, List[str]]:
    """
    Concurrently resolve a list of gene symbols → {symbol: [ensembl_protein_ids]}.
    Rate-limited by concurrency semaphore.
    """
    sem = asyncio.Semaphore(concurrency)
    result: Dict[str, List[str]] = {}

    async def _resolve_one(sym: str) -> None:
        async with sem:
            ids = await resolve_gene_to_string(sym)
            result[sym] = ids

    async with aiohttp.ClientSession() as _:
        await asyncio.gather(*[_resolve_one(s) for s in gene_symbols])

    logger.info("UniProt batch resolve: %d/%d genes mapped",
                sum(1 for v in result.values() if v), len(gene_symbols))
    return result
