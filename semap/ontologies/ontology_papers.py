"""Papers domain ontology.

Defines target fields, synonyms, semantic descriptions, and validation rules
for scholarly publication data (crossref, DBLP, OpenAlex).
"""

from semap.ontology import Ontology, OntologyField, FieldCategory


PAPERS_ONTOLOGY = Ontology(
    domain="papers",
    description="Scholarly publication data (articles, conference papers, theses)",
    fields=[
        OntologyField(
            name="id",
            category=FieldCategory.IDENTIFIER,
            description="Stable source-prefixed record identifier",
            synonyms=["id", "record_id", "doi", "arxiv_id", "dblp_key", "work_id"],
            semantic_hints=["unique identifier", "primary key", "DOI"],
            required=True,
        ),
        OntologyField(
            name="type",
            category=FieldCategory.ENUM,
            description="Publication type (article, conference-paper, thesis, etc.)",
            synonyms=["type", "work_type", "entry_type", "work_kind", "publication_type", "doc_type"],
            semantic_hints=["what kind of publication", "article vs conference vs thesis"],
            required=False,
            examples=["article", "conference-paper", "thesis", "book-chapter"],
        ),
        OntologyField(
            name="title",
            category=FieldCategory.NAME,
            description="Title of the scholarly work",
            synonyms=["title", "title_text", "publication_title", "display_title", "paper_title", "name"],
            semantic_hints=["the name of the paper", "what the work is called"],
            required=True,
        ),
        OntologyField(
            name="authors",
            category=FieldCategory.LIST,
            description="Ordered list of author display names",
            synonyms=["authors", "contributor_names", "author_list", "authors_list", "creators", "writers"],
            semantic_hints=["who wrote the paper", "list of author names"],
            required=True,
        ),
        OntologyField(
            name="publication_year",
            category=FieldCategory.NUMERIC,
            description="Year in which the scholarly work was published",
            synonyms=["publication_year", "issued_year", "pub_year", "year_published", "year", "date"],
            semantic_hints=["when it was published", "year of publication"],
            required=True,
            validation={"min": 1900, "max": 2026},
        ),
        OntologyField(
            name="journal",
            category=FieldCategory.NAME,
            description="Journal, conference, proceedings, or source display name",
            synonyms=["journal", "container_title", "venue_name", "source_name", "publisher_name", "proceedings"],
            semantic_hints=["where it was published", "journal name", "conference name"],
            required=False,
        ),
        OntologyField(
            name="volume",
            category=FieldCategory.NAME,
            description="Publication volume",
            synonyms=["volume", "volume_id", "volume_no", "volume_tag", "vol"],
            semantic_hints=["volume number", "which volume"],
            required=False,
        ),
        OntologyField(
            name="issue",
            category=FieldCategory.NAME,
            description="Publication issue or number",
            synonyms=["issue", "issue_id", "issue_no", "issue_tag", "number"],
            semantic_hints=["issue number", "which issue"],
            required=False,
        ),
        OntologyField(
            name="first_page",
            category=FieldCategory.NAME,
            description="First page of the publication page range",
            synonyms=["first_page", "page_first", "page_start", "start_page", "firstPage"],
            semantic_hints=["starting page", "first page number"],
            required=False,
        ),
        OntologyField(
            name="last_page",
            category=FieldCategory.NAME,
            description="Last page of the publication page range",
            synonyms=["last_page", "page_last", "page_finish", "end_page", "lastPage"],
            semantic_hints=["ending page", "last page number"],
            required=False,
        ),
        OntologyField(
            name="referenced_works_count",
            category=FieldCategory.NUMERIC,
            description="Number of referenced works (citations in the paper)",
            synonyms=["referenced_works_count", "reference_total", "refs_count", "references_count", "citation_count"],
            semantic_hints=["how many references", "number of cited works in this paper"],
            required=False,
            validation={"min": 0},
        ),
        OntologyField(
            name="cited_by_count",
            category=FieldCategory.NUMERIC,
            description="Number of citing works (how many times this paper was cited)",
            synonyms=["cited_by_count", "cited_total", "citations_count", "cited_count", "impact_factor"],
            semantic_hints=["how many times cited", "citation count", "impact"],
            required=False,
            validation={"min": 0},
        ),
    ],
)


def get_papers_ontology() -> Ontology:
    return PAPERS_ONTOLOGY
