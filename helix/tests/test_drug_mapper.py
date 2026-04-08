"""
Tests for DrugTargetMapper.
Uses a temporary DGIdb-format TSV file fixture.
"""
import os
import tempfile

import pytest

from helix.core.drug_mapper import DrugTargetMapper


@pytest.fixture
def sample_dgidb_tsv():
    """Create a temporary DGIdb TSV file for testing."""
    content = (
        "gene_name\tdrug_name\tinteraction_types\tpmids\tapproved\n"
        "GSK3B\tLITHIUM\tinhibitor\t12345678\ttrue\n"
        "GSK3B\tTIDEGLUSIB\tinhibitor\t23456789\tfalse\n"
        "BACE1\tDONEPEZIL\tinhibitor\t34567890\ttrue\n"
        "TP53\tNUTLIN-3\tbinder\t45678901\tfalse\n"
    )
    with tempfile.NamedTemporaryFile(mode="w", suffix=".tsv", delete=False) as f:
        f.write(content)
        path = f.name
    yield path
    os.unlink(path)


def test_drug_mapper_lookup_known_gene(sample_dgidb_tsv):
    """GSK3B should have Lithium as a known drug hit."""
    mapper = DrugTargetMapper(sample_dgidb_tsv)
    drugs = mapper.lookup("GSK3B")
    assert len(drugs) == 2
    drug_names = [d["drug_name"] for d in drugs]
    assert "LITHIUM" in drug_names


def test_drug_mapper_returns_empty_for_unknown_gene(sample_dgidb_tsv):
    """Lookup for an unknown gene should return [] not raise."""
    mapper = DrugTargetMapper(sample_dgidb_tsv)
    drugs = mapper.lookup("NONEXISTENT_GENE")
    assert drugs == []


def test_drug_mapper_fda_approved_flag(sample_dgidb_tsv):
    """Approved drugs should have fda_approved == True."""
    mapper = DrugTargetMapper(sample_dgidb_tsv)
    drugs = mapper.lookup("GSK3B")
    lithium = [d for d in drugs if d["drug_name"] == "LITHIUM"][0]
    assert lithium["fda_approved"] is True
    tideglusib = [d for d in drugs if d["drug_name"] == "TIDEGLUSIB"][0]
    assert tideglusib["fda_approved"] is False


def test_drug_mapper_case_insensitive(sample_dgidb_tsv):
    """Lookup should be case-insensitive."""
    mapper = DrugTargetMapper(sample_dgidb_tsv)
    assert len(mapper.lookup("gsk3b")) == 2
    assert len(mapper.lookup("Gsk3b")) == 2
