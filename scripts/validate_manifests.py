"""Offline YAML, JSON, and Kubernetes manifest sanity validator (used in CI and locally)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def validate_yaml_files() -> list[str]:
    errors: list[str] = []
    targets = list(ROOT.rglob("*.yaml")) + list(ROOT.rglob("*.yml"))
    for path in sorted(targets):
        if ".git" in path.parts:
            continue
        try:
            docs = list(yaml.safe_load_all(path.read_text(encoding="utf-8")))
            for i, doc in enumerate(docs):
                if doc is None:
                    continue
                if "k8s" in path.parts or "gitops" in path.parts:
                    if not isinstance(doc, dict) or "apiVersion" not in doc or "kind" not in doc:
                        errors.append(f"{path.relative_to(ROOT)} [doc {i}]: missing apiVersion or kind")
        except Exception as exc:
            errors.append(f"{path.relative_to(ROOT)}: YAML parse error — {exc}")
    return errors


def validate_json_files() -> list[str]:
    errors: list[str] = []
    for path in sorted(ROOT.rglob("*.json")):
        if ".git" in path.parts:
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{path.relative_to(ROOT)}: JSON parse error — {exc}")
    return errors


def main() -> int:
    errors = validate_yaml_files() + validate_json_files()
    if errors:
        print("Validation FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("All YAML and JSON manifests validated cleanly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
