"""
DrugTargetMapper: loads DGIdb interactions into a fast in-memory lookup
dict, then maps convergence proteins to FDA-approved drug candidates.
"""
import logging
from typing import Dict, List, Any

from helix.data.loaders import dgidb_loader

logger = logging.getLogger(__name__)


class DrugTargetMapper:
    def __init__(self, interactions_path: str):
        """
        Load DGIdb interactions file and build protein→drugs lookup.
        """
        self.protein_to_drugs: Dict[str, List[Dict[str, Any]]] = dgidb_loader.load(interactions_path)
        logger.info("DrugTargetMapper ready: %d genes with drug interactions",
                     len(self.protein_to_drugs))

    def lookup(self, gene_name: str) -> List[Dict[str, Any]]:
        """
        Return list of drug records for the given gene/protein name.
        Each record: {drug_name, interaction_type, fda_approved, pmids}
        """
        return self.protein_to_drugs.get(gene_name.upper(), [])

    def lookup_convergence(self, convergence: dict, id_mapper=None) -> dict:
        """
        Enrich convergence results with drug data.
        convergence: {protein_id: {types_converged, confidence, ...}}
        Returns: {protein_id: {**convergence_data, gene_symbol, drugs: [...]}}
        """
        enriched = {}
        for protein_id, conv_data in convergence.items():
            gene = protein_id
            if id_mapper:
                gene = id_mapper.string_to_gene(protein_id) or protein_id

            drugs = self.lookup(gene)
            enriched[protein_id] = {
                **conv_data,
                "gene_symbol": gene,
                "drugs": drugs,
            }
        return enriched
