"""semap: Semantic Column Mapping for Heterogeneous Tabular Data.

Normalizes data from multiple sources with different column headers
into a single target schema using LLM-driven semantic matching.
"""

from semap.orchestrator import process_file
from semap.ontology import Ontology, OntologyField, FieldCategory

__version__ = "0.1.0"
__all__ = ["process_file", "Ontology", "OntologyField", "FieldCategory"]
