"""Orchestrator: runs the semantic file processing pipeline.

Flow:
1. Inspect file → FileProfile
2. Semantic match (LLM) → column mapping
3. Dynamic extraction engine → JSON data
4. Validate → ValidationReport
5. Convert to Excel
"""

import json
import subprocess
import sys
from pathlib import Path

from semap.ontology import get_ontology, Ontology
from semap.ontologies.ontology_papers import get_papers_ontology
from semap.semantic_matcher import semantic_match
from semap.extraction_engine import extract


def inspect_file(filepath: str) -> dict:
    """Inspect a file and return its profile as a dict."""
    path = Path(filepath)
    suffix = path.suffix.lower()
    
    if suffix == ".csv":
        df = pd_read_csv(path)
    elif suffix == ".json":
        df = pd_read_json(path)
    elif suffix == ".jsonl":
        df = pd_read_jsonl(path)
    elif suffix in (".xlsx", ".xls"):
        df = pd_read_excel(path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")
    
    columns = []
    for col in df.columns:
        col_data = df[col]
        sample = col_data.dropna().head(5).astype(str).tolist()
        try:
            unique_count = int(col_data.nunique())
        except TypeError:
            unique_count = int(col_data.astype(str).nunique())
        columns.append({
            "name": str(col),
            "dtype": str(col_data.dtype),
            "sample_values": sample,
            "null_count": int(col_data.isna().sum()),
            "unique_count": unique_count,
        })
    
    return {
        "filename": path.name,
        "columns": columns,
        "row_count": int(len(df)),
    }


def pd_read_csv(path: Path):
    import pandas as pd
    return pd.read_csv(path)

def pd_read_json(path: Path):
    import pandas as pd
    return pd.read_json(path)

def pd_read_jsonl(path: Path):
    import pandas as pd
    import json as json_lib
    records = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json_lib.loads(line))
    return pd.DataFrame(records)

def pd_read_excel(path: Path):
    import pandas as pd
    return pd.read_excel(path)


def validate(data: list[dict], ontology: Ontology) -> dict:
    """Validate data against the ontology. Returns a report dict."""
    issues = []
    
    if not data:
        return {
            "passed": False,
            "total_rows": 0,
            "issues": [{"field": "*", "row": 0, "issue": "No data rows", "severity": "error"}],
            "summary": "Empty output",
        }
    
    # Check required fields
    for row_idx, row in enumerate(data):
        for field in ontology.fields:
            if field.required and field.name not in row:
                issues.append({
                    "field": field.name,
                    "row": row_idx,
                    "issue": f"Missing required field '{field.name}'",
                    "severity": "error",
                })
            elif field.name in row and row[field.name] is not None:
                value = row[field.name]
                # Check validation rules
                validation = field.validation
                if "min" in validation and isinstance(value, (int, float)):
                    if value < validation["min"]:
                        issues.append({
                            "field": field.name,
                            "row": row_idx,
                            "issue": f"Value {value} below minimum {validation['min']}",
                            "severity": "error",
                        })
                if "max" in validation and isinstance(value, (int, float)):
                    if value > validation["max"]:
                        issues.append({
                            "field": field.name,
                            "row": row_idx,
                            "issue": f"Value {value} above maximum {validation['max']}",
                            "severity": "error",
                        })
                if "pattern" in validation and isinstance(value, str):
                    import re
                    if not re.match(validation["pattern"], value):
                        issues.append({
                            "field": field.name,
                            "row": row_idx,
                            "issue": f"Value '{value}' does not match pattern '{validation['pattern']}'",
                            "severity": "error",
                        })
    
    # Deduplicate
    seen = set()
    unique_issues = []
    for issue in issues:
        key = (issue["field"], issue["issue"][:50])
        if key not in seen:
            seen.add(key)
            unique_issues.append(issue)
    
    errors = [i for i in unique_issues if i["severity"] == "error"]
    passed = len(errors) == 0
    
    return {
        "passed": passed,
        "total_rows": len(data),
        "issues": unique_issues,
        "summary": f"{len(data)} rows, {len(errors)} errors",
    }


def convert_to_excel(data: list[dict], ontology: Ontology, output_path: str) -> str:
    """Convert data to Excel using the ontology field order."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, Border, Side
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Data"
    
    header_font = Font(bold=True, size=11)
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )
    
    # Header
    for col_idx, field in enumerate(ontology.fields, start=1):
        cell = ws.cell(row=1, column=col_idx, value=field.name)
        cell.font = header_font
        cell.border = thin_border
    
    # Data
    for row_idx, row in enumerate(data, start=2):
        for col_idx, field in enumerate(ontology.fields, start=1):
            value = row.get(field.name)
            if isinstance(value, list):
                value = "|".join(str(v) for v in value)
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = thin_border
    
    # Column widths
    for col_idx, field in enumerate(ontology.fields, start=1):
        max_len = len(field.name)
        for row in data[:20]:
            val = str(row.get(field.name, ""))
            max_len = max(max_len, len(val))
        ws.column_dimensions[ws.cell(row=1, column=col_idx).column_letter].width = min(max_len + 2, 50)
    
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def process_file(
    source_path: str,
    domain: str,
    output_path: str,
) -> dict:
    """Process a source file into the target format.
    
    Args:
        source_path: Path to the source file.
        domain: The domain (e.g., "products", "papers").
        output_path: Where to write the output Excel file.
    
    Returns:
        Dict with status, mapping, validation, output_path.
    """
    # Get the ontology for the domain
    if domain == "papers":
        ontology = get_papers_ontology()
    else:
        ontology = get_ontology(domain)
    """Process a source file into the target format.
    
    Args:
        source_path: Path to the source file.
        domain: The domain (e.g., "products").
        output_path: Where to write the output Excel file.
    
    Returns:
        Dict with status, mapping, validation, output_path.
    """
    result = {
        "status": "pending",
        "source": source_path,
        "output": output_path,
        "mapping": None,
        "validation": None,
    }
    
    # Step 1: Inspect
    print(f"[1/4] Inspecting: {source_path}")
    profile = inspect_file(source_path)
    print(f"      Columns: {len(profile['columns'])}, Rows: {profile['row_count']}")
    
    # Step 2: Semantic match
    print(f"[2/4] Semantic matching (LLM)")
    if domain == "papers":
        ontology = get_papers_ontology()
    else:
        ontology = get_ontology(domain)
    mapping = semantic_match(profile["columns"], ontology)
    result["mapping"] = mapping
    matched = sum(1 for v in mapping.values() if v is not None)
    print(f"      Matched {matched}/{len(mapping)} columns")
    
    # Step 3: Extract
    print(f"[3/4] Extracting data")
    data = extract(source_path, mapping)
    print(f"      Extracted {len(data)} rows")
    
    # Step 4: Validate
    print(f"[4/4] Validating")
    report = validate(data, ontology)
    result["validation"] = report
    print(f"      {report['summary']}")
    
    if report["passed"]:
        convert_to_excel(data, ontology, output_path)
        result["status"] = "success"
        print(f"      Output: {output_path}")
    else:
        result["status"] = "validation_failed"
        print(f"      Validation failed: {len([i for i in report['issues'] if i['severity'] == 'error'])} errors")
    
    return result


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python orchestrator.py <source_file> <domain> <output.xlsx>")
        sys.exit(1)
    
    source = sys.argv[1]
    domain = sys.argv[2]
    output = sys.argv[3]
    
    result = process_file(source, domain, output)
    
    print(f"\nResult: {result['status']}")
    print(json.dumps(result, indent=2, default=str))
