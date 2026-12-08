"""Batch test: run the semantic pipeline against all MaDI-Bench domains."""

import json
import sys
from pathlib import Path
from orchestrator import process_file

# All source files per domain
DOMAINS = {
    "games": ["dbpedia.csv", "metacritic.csv", "sales.csv"],
    "companies": ["dbpedia.csv", "forbes.csv", "fullcontact.csv"],
    "music": ["discogs.csv", "lastfm.csv", "musicbrainz.csv"],
    "products": ["dataset_1.json", "dataset_2.json", "dataset_3.json", "dataset_4.json"],
    "papers": ["crossref.jsonl", "dblp.jsonl", "open_alex.jsonl"],
}

# Map domains to ontology domains (only "products" has an ontology for now)
DOMAIN_ONTOLOGY = {
    "games": "products",  # Temporary: use products ontology
    "companies": "products",
    "music": "products",
    "products": "products",
    "papers": "products",
}

TEST_DATA = Path("test_data/full")
OUTPUT = Path("output/batch_semantic")


def run_batch():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    
    results = {}
    total_files = 0
    passed = 0
    failed = 0
    
    for domain, files in DOMAINS.items():
        ontology_domain = DOMAIN_ONTOLOGY.get(domain, "products")
        domain_results = []
        
        for filename in files:
            source_path = TEST_DATA / domain / filename
            if not source_path.exists():
                print(f"SKIP {domain}/{filename}: file not found")
                continue
            
            total_files += 1
            output_path = OUTPUT / f"{domain}_{Path(filename).stem}_output.xlsx"
            
            print(f"\n{'='*60}")
            print(f"Processing: {domain}/{filename}")
            print(f"{'='*60}")
            
            try:
                result = process_file(
                    str(source_path),
                    ontology_domain,
                    str(output_path),
                )
                status = result["status"]
                if status == "success":
                    passed += 1
                else:
                    failed += 1
                domain_results.append({
                    "file": filename,
                    "status": status,
                    "rows": result["validation"]["total_rows"] if result["validation"] else 0,
                    "matched_columns": sum(1 for v in (result.get("mapping") or {}).values() if v),
                })
            except Exception as e:
                failed += 1
                domain_results.append({
                    "file": filename,
                    "status": "error",
                    "error": str(e)[:200],
                })
                print(f"ERROR: {e}")
        
        results[domain] = domain_results
    
    # Summary
    print(f"\n{'='*60}")
    print(f"BATCH SUMMARY (Semantic Pipeline)")
    print(f"{'='*60}")
    print(f"Total files: {total_files}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Pass rate: {passed/total_files*100:.1f}%")
    
    for domain, domain_results in results.items():
        domain_passed = sum(1 for r in domain_results if r["status"] == "success")
        print(f"\n{domain}: {domain_passed}/{len(domain_results)} passed")
        for r in domain_results:
            status_icon = "✓" if r["status"] == "success" else "✗"
            rows = r.get("rows", 0)
            matched = r.get("matched_columns", 0)
            print(f"  {status_icon} {r['file']} ({rows} rows, {matched} cols matched)")
    
    # Save results
    with open(OUTPUT / "batch_results.json", "w") as f:
        json.dump(results, f, indent=2)
    
    return results


if __name__ == "__main__":
    run_batch()
