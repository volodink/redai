"""Check offline mapping from normative requirement IDs to GitHub issue groups."""
import json
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    requirements = json.loads((root / "REQUIREMENTS.yaml").read_text(encoding="utf-8"))
    mapping = json.loads((root / "docs/requirements-map.json").read_text(encoding="utf-8"))
    declared = {req["id"]: req["scope"] for req in requirements["requirements"]}
    assert len(declared) == len(requirements["requirements"]), "Duplicate requirement IDs"
    covered: set[str] = set()
    seen_issues: set[int] = set()
    for issue in mapping["issues"]:
        number = issue["issue"]
        assert isinstance(number, int) and number > 0 and number not in seen_issues
        seen_issues.add(number)
        ids = issue["requirements"]
        assert ids and len(ids) == len(set(ids)), f"Invalid requirement list for #{number}"
        for req_id in ids:
            assert req_id in declared, f"Unknown requirement {req_id}"
            assert issue["scope"] == declared[req_id], f"Scope mismatch for {req_id}"
            covered.add(req_id)
    assert covered == set(declared), f"Missing coverage: {set(declared) - covered}"
    print(f"Traceability: {len(covered)} requirements across {len(seen_issues)} issue groups")


if __name__ == "__main__":
    main()
