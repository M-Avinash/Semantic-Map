"""Dynamic Extraction Engine.

A single, reusable script that reads a source file, applies a semantic mapping,
and outputs JSON conforming to the target schema.

Usage:
    python extraction_engine.py <source_file> <mapping.json>

The mapping.json is a dict: {"source_column": "target_field", ...}
"""

import json
import sys
import pandas as pd
from pathlib import Path


def extract(source_path: str, mapping: dict[str, str]) -> list[dict]:
    """Extract data from a source file using a semantic mapping.
    
    Args:
        source_path: Path to the source file (CSV, JSON, JSONL, Excel).
        mapping: Dict mapping source column → target field.
    
    Returns:
        List of dicts, one per row, with target field names.
    """
    path = Path(source_path)
    suffix = path.suffix.lower()
    
    # Read the source file
    if suffix == ".csv":
        df = pd.read_csv(path)
    elif suffix == ".json":
        df = pd.read_json(path)
    elif suffix == ".jsonl":
        records = []
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
        df = pd.DataFrame(records)
    elif suffix in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")
    
    # Build the reverse mapping: target_field → source_column
    reverse_mapping = {}
    for src, tgt in mapping.items():
        if tgt is not None:
            reverse_mapping[tgt] = src
    
    # Extract rows
    results = []
    for _, row in df.iterrows():
        record = {}
        for target_field, source_col in reverse_mapping.items():
            value = row.get(source_col)
            # Handle NaN and special types
            if isinstance(value, (list, dict)):
                record[target_field] = value
            elif value is None:
                record[target_field] = None
            elif isinstance(value, float) and pd.isna(value):
                record[target_field] = None
            elif isinstance(value, (int, float)):
                record[target_field] = value
            else:
                # Convert to string, handle "nan" strings
                str_val = str(value).strip()
                if str_val.lower() in ("nan", "none", "null", ""):
                    record[target_field] = None
                else:
                    # Try to convert to number if it looks like one
                    try:
                        num_val = float(str_val)
                        import math
                        if math.isinf(num_val) or math.isnan(num_val):
                            record[target_field] = None
                        elif num_val == int(num_val) and abs(num_val) < 1e15:
                            record[target_field] = int(num_val)
                        else:
                            record[target_field] = num_val
                    except (ValueError, TypeError, OverflowError):
                        record[target_field] = str_val
        results.append(record)
    
    return results


def main():
    if len(sys.argv) < 3:
        print("Usage: python extraction_engine.py <source_file> <mapping.json>")
        sys.exit(1)
    
    source_path = sys.argv[1]
    mapping_path = sys.argv[2]
    
    with open(mapping_path) as f:
        mapping = json.load(f)
    
    results = extract(source_path, mapping)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
