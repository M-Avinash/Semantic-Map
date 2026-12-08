# Semap

Semantic column mapping for heterogeneous tabular data.

Semap normalizes data from multiple sources with different column headers into a single target schema. Instead of writing a per-file extraction script with hardcoded column mappings, Semap uses an LLM to semantically match source columns to target fields based on a domain ontology.

## The Problem

You have data from 10 different vendors. Each vendor uses different column names for the same concept:

| Concept | Vendor A | Vendor B | Vendor C | Vendor D |
|---------|----------|----------|----------|----------|
| Employee ID | `EmpID` | `staff_number` | `employee_no` | `worker_id` |
| Gross Pay | `Gross` | `total_earnings` | `gross_salary` | `pay_gross` |
| Net Pay | `Net` | `take_home` | `net_salary` | `pay_net` |

Writing a per-file extraction script for each vendor is brittle. Adding a new vendor means writing a new script. Changing a column name means updating the script.

Semap solves this with **semantic matching**. The LLM understands that `EmpID`, `staff_number`, `employee_no`, and `worker_id` all mean the same thing. No hardcoded mappings. No per-file scripts.

## How It Works

```
Source File (CSV/JSON/JSONL/Excel)
    ↓
1. Inspect → FileProfile (column names, types, sample values)
    ↓
2. Semantic Match (LLM + Ontology) → Column Mapping
    ↓    {"EmpID": "employee_id", "Gross": "gross_pay", ...}
3. Extract (reusable engine) → Normalized JSON
    ↓
4. Validate (ontology rules) → Pass/Fail + Issues
    ↓
5. Convert → Formatted Excel
```

**Step 1: Inspect** (deterministic)
Reads the source file and profiles its columns: names, data types, sample values, null counts. No LLM.

**Step 2: Semantic Match** (LLM)
The LLM receives the file profile and the domain ontology. It matches each source column to a target field based on semantic meaning, not string similarity. `mfr` → `brand` because the ontology says `brand` has synonyms including `manufacturer` and `mfr`.

**Step 3: Extract** (deterministic)
A single reusable Python script reads the source file, applies the column mapping, and outputs normalized JSON. No per-file code generation.

**Step 4: Validate** (deterministic)
Checks the output against the ontology: required fields present, types correct, value ranges valid, patterns matched.

**Step 5: Convert** (deterministic)
Writes the validated data to a formatted Excel file with the target schema's column order.

## Quick Start

```bash
# Install dependencies
pip install pandas openpyxl openai pydantic

# Run the pipeline
python -m semap.orchestrator <source_file> <domain> <output.xlsx>

# Examples
python -m semap.orchestrator data/crossref.jsonl papers output/crossref.xlsx
python -m semap.orchestrator data/dataset_1.json products output/products.xlsx
```

## Adding a New Domain

1. Create an ontology file in `semap/ontologies/`:

```python
# semap/ontologies/ontology_payroll.py
from semap.ontology import Ontology, OntologyField, FieldCategory

PAYROLL_ONTOLOGY = Ontology(
    domain="payroll",
    description="Employee payroll data",
    fields=[
        OntologyField(
            name="employee_id",
            category=FieldCategory.IDENTIFIER,
            description="Unique employee identifier",
            synonyms=["EmpID", "staff_number", "employee_no", "worker_id"],
            semantic_hints=["unique ID", "employee number"],
            required=True,
        ),
        OntologyField(
            name="gross_pay",
            category=FieldCategory.CURRENCY,
            description="Total earnings before deductions",
            synonyms=["Gross", "total_earnings", "gross_salary"],
            semantic_hints=["pay before tax", "total pay"],
            required=True,
            validation={"min": 0},
        ),
        # ... more fields
    ],
)
```

2. Register it in `semap/orchestrator.py`:

```python
from semap.ontologies.ontology_payroll import PAYROLL_ONTOLOGY

# In process_file():
if domain == "payroll":
    ontology = PAYROLL_ONTOLOGY
```

That's it. No code changes to the extraction engine, validator, or converter.

## Project Structure

```
semap/
├── __init__.py              # Public API
├── ontology.py              # Ontology, OntologyField, FieldCategory (base classes)
├── semantic_matcher.py      # LLM-driven column matching
├── extraction_engine.py     # Reusable data extraction (mapping → JSON)
├── orchestrator.py          # Pipeline: inspect → match → extract → validate → convert
└── ontologies/
    ├── __init__.py
    ├── ontology_papers.py   # Papers domain (crossref, DBLP, OpenAlex)
    └── ontology.py          # Products domain (hardware products)
```

## Supported Input Formats

- CSV (`.csv`)
- JSON (`.json`) — array of objects
- JSON Lines (`.jsonl`) — one JSON object per line
- Excel (`.xlsx`, `.xls`)

## LLM Configuration

Semap works with any OpenAI-compatible API: local LLMs (llama.cpp, vLLM, Ollama) or the OpenAI API (GPT-4o, GPT-4, etc.).

### Config File

Create `semap_config.json` in the project root:

**Local LLM (llama.cpp, vLLM, Ollama):**
```json
{
  "provider": "local",
  "model": "qwen3.8-27b",
  "api_key": "local-token-ignored",
  "base_url": "http://127.0.0.1:8080/v1",
  "temperature": 0.1,
  "max_tokens": 2000
}
```

**OpenAI API:**
```json
{
  "provider": "openai",
  "model": "gpt-4o",
  "api_key": "sk-your-openai-key",
  "base_url": "https://api.openai.com/v1",
  "temperature": 0.1,
  "max_tokens": 2000
}
```

### Environment Variables

Override any config value with environment variables:

```bash
export SEMAP_PROVIDER="openai"
export SEMAP_MODEL="gpt-4o"
export SEMAP_API_KEY="sk-your-openai-key"
export SEMAP_BASE_URL="https://api.openai.com/v1"
```

Priority: environment variables > config file > defaults.

## Testing

```bash
# Run the batch test against MaDI-Bench data
python batch_test.py
```

## Results

Tested against the [MaDI-Bench](https://github.com/wbsg-uni-mannheim/MaDI-Bench) dataset:

| Domain | Rows | Source Formats | Column Variants → Target Fields | Errors |
|--------|------|----------------|--------------------------------|--------|
| Papers | 182,059 | 3 JSONL | 34 → 12 | 0 |
| Products | 3,012 | 4 JSON | 25 → 25 | 0 |

## Design Principles

1. **Ontology-driven, not script-driven.** The LLM produces a column mapping (JSON dict), not a Python script. The extraction engine is a single reusable program.
2. **No hardcoded mappings.** Adding a new source format requires zero code changes.
3. **Validation is separate from extraction.** The extraction engine passes values through. The validator flags problems. No silent data transformation.
4. **Domain ontologies are plain Python.** No OWL, no RDF, no Turtle. Just dataclasses with synonyms and validation rules.

## Roadmap

- [ ] Learning loop: ontology grows with new column headers (LLM-mapped columns become permanent synonyms after validation)
- [ ] Confidence scores: LLM reports match confidence, low-confidence mappings flagged for human review
- [ ] Mathematical validation rules: accounting formulas (net_pay = gross_pay - deductions)
- [ ] Batch processing: process multiple files in parallel
- [ ] MongoDB integration: read source data directly from MongoDB
- [ ] More domain ontologies: payroll, healthcare, finance
