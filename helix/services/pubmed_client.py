"""
PubMed E-Utilities client (Tier 2 RAG).

Used by the Literature RAG Agent to retrieve and parse biomedical abstracts.
"""
import logging
import xml.etree.ElementTree as ET

import aiohttp
from typing import List, Dict

from helix.config import settings

logger = logging.getLogger(__name__)

BASE = settings.pubmed_api_base


async def search(query: str, max_results: int = 20) -> List[str]:
    """Search PubMed, return up to max_results PMIDs."""
    params = {
        "db": "pubmed",
        "term": query,
        "retmax": str(max_results),
        "retmode": "json",
        "sort": "relevance",
    }
    if settings.pubmed_api_key:
        params["api_key"] = settings.pubmed_api_key

    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{BASE}/esearch.fcgi",
            params=params,
            timeout=aiohttp.ClientTimeout(total=15),
        ) as resp:
            if resp.status != 200:
                logger.warning("PubMed esearch failed: HTTP %d", resp.status)
                return []
            data = await resp.json()

    return data.get("esearchresult", {}).get("idlist", [])


async def fetch_abstracts(pmids: List[str]) -> List[Dict[str, str]]:
    """Fetch abstracts for a list of PMIDs. Returns [{pmid, title, abstract}, ...]."""
    if not pmids:
        return []

    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "rettype": "abstract",
        "retmode": "xml",
    }
    if settings.pubmed_api_key:
        params["api_key"] = settings.pubmed_api_key

    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{BASE}/efetch.fcgi",
            params=params,
            timeout=aiohttp.ClientTimeout(total=30),
        ) as resp:
            if resp.status != 200:
                logger.warning("PubMed efetch failed: HTTP %d", resp.status)
                return []
            xml_text = await resp.text()

    results: List[Dict[str, str]] = []
    try:
        root = ET.fromstring(xml_text)
        for article in root.findall(".//PubmedArticle"):
            pmid_el = article.find(".//PMID")
            title_el = article.find(".//ArticleTitle")
            abstract_parts = article.findall(".//AbstractText")

            pmid = pmid_el.text if pmid_el is not None else ""
            title = title_el.text if title_el is not None else ""
            abstract = " ".join(
                (part.text or "") for part in abstract_parts
            )
            results.append({"pmid": pmid, "title": title or "", "abstract": abstract})
    except ET.ParseError:
        logger.error("Failed to parse PubMed XML response")

    return results
