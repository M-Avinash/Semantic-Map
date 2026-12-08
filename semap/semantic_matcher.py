"""Semantic Matcher: LLM-driven column-to-field matching.

Given a file profile (column names + sample values) and an ontology,
the LLM semantically matches each source column to a target field.

Supports local LLMs (llama.cpp, vLLM, Ollama) and OpenAI API.
Configuration via semap_config.json or environment variables.
"""

import json
from semap.ontology import Ontology
from semap.config import get_llm_config, create_client


def semantic_match(
    columns: list[dict],
    ontology: Ontology,
) -> dict[str, str]:
    """Semantically match source columns to target fields using the LLM.
    
    Args:
        columns: List of column info dicts (name, sample_values, dtype).
        ontology: The target ontology.
    
    Returns:
        Dict mapping source column name → target field name.
        Unmatched columns map to None.
    """
    config = get_llm_config()
    client = create_client(config)
    
    prompt = _build_prompt(columns, ontology)
    
    response = client.chat.completions.create(
        model=config.model,
        messages=[
            {"role": "system", "content": _system_prompt()},
            {"role": "user", "content": prompt},
        ],
        temperature=config.temperature,
        max_tokens=config.max_tokens,
    )
    
    result_text = response.choices[0].message.content.strip()
    
    # Extract JSON from the response
    mapping = _parse_mapping(result_text)
    
    return mapping


def _system_prompt() -> str:
    return """You are a semantic column matcher. Your job is to match source data columns to target schema fields based on their meaning, not just their names.

Rules:
1. Match columns based on SEMANTIC MEANING, not string similarity.
2. "Mfr" means "manufacturer" which means "brand" — match it to "brand".
3. "amt" means "amount" which means "price" — match it to "price".
4. Use the sample values to disambiguate. If a column has values like "USD", "EUR", it's a currency field.
5. If a column doesn't match any target field, map it to null.
6. Output a JSON object: {"source_column": "target_field", ...}
7. Only output JSON. No explanation."""


def _build_prompt(columns: list[dict], ontology: Ontology) -> str:
    parts = []
    
    parts.append("## Source Columns")
    for col in columns:
        samples = col.get("sample_values", [])[:3]
        parts.append(f"- {col['name']} (samples: {samples})")
    
    parts.append("\n## Target Fields")
    for field in ontology.fields:
        syns = ", ".join(field.synonyms[:5])
        hints = ", ".join(field.semantic_hints[:3])
        parts.append(f"- {field.name}: {field.description} (synonyms: {syns}, hints: {hints})")
    
    parts.append("\nMatch each source column to a target field based on semantic meaning. Output JSON.")
    
    return "\n".join(parts)


def _parse_mapping(text: str) -> dict[str, str]:
    """Parse the LLM response into a mapping dict."""
    # Try to find JSON in the response
    if "{" in text and "}" in text:
        json_start = text.index("{")
        json_end = text.rindex("}") + 1
        json_str = text[json_start:json_end]
        try:
            mapping = json.loads(json_str)
            # Convert "null" strings to None
            return {k: v if v != "null" else None for k, v in mapping.items()}
        except json.JSONDecodeError:
            pass
    
    # Fallback: return empty mapping
    return {}


if __name__ == "__main__":
    import sys
    from semap.ontology import get_ontology
    
    # Test with a sample column list
    columns = [
        {"name": "mfr", "sample_values": ["WD", "Seagate"], "dtype": "object"},
        {"name": "name", "sample_values": ["WD Red 2TB"], "dtype": "object"},
        {"name": "amt", "sample_values": ["1053.39"], "dtype": "object"},
        {"name": "cur", "sample_values": ["SEK"], "dtype": "object"},
    ]
    
    ontology = get_ontology("products")
    mapping = semantic_match(columns, ontology)
    print(json.dumps(mapping, indent=2))
