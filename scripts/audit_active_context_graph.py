
import json
from pathlib import Path
from collections import Counter

import networkx as nx


ROOT = Path(__file__).resolve().parent.parent

GRAPH_PATH = (
    ROOT
    / "data/knowledge_graph/biomedical_kg_with_ev0134_ev0167_context.graphml"
)

EVIDENCE_PATH = ROOT / "evaluation/scientific_evidence_review.json"

REPORT_PATH = ROOT / "evaluation/active_context_graph_audit_report.json"

REQUIRED_FIELDS = [
    "pmcid",
    "chunk_id",
    "scientific_review_status",
    "source_verification_status",
]


def main():
    # --------------------------------------------------
    # 1. Load graph and evidence review records
    # --------------------------------------------------

    G = nx.read_graphml(GRAPH_PATH)

    records = json.loads(
        EVIDENCE_PATH.read_text(encoding="utf-8")
    )

    evidence = {
        r["evidence_id"]: r
        for r in records
        if isinstance(r, dict) and r.get("evidence_id")
    }

    graph_evidence = {
        attrs["evidence_id"]: (node_id, attrs)
        for node_id, attrs in G.nodes(data=True)
        if attrs.get("node_type") == "EVIDENCE"
        and attrs.get("evidence_id")
    }

    errors = []
    warnings = []
    checks = {}

    def check(name, passed, details=None):
        checks[name] = {
            "passed": bool(passed),
            "details": details or {},
        }

        if not passed:
            errors.append(name)

    # --------------------------------------------------
    # 2. Evidence count and identity checks
    # --------------------------------------------------

    check(
        "evidence_record_count",
        len(evidence) == 370,
        {
            "actual": len(evidence),
            "expected": 370,
        },
    )

    check(
        "graph_evidence_node_count",
        len(graph_evidence) == len(evidence),
        {
            "graph": len(graph_evidence),
            "records": len(evidence),
        },
    )

    check(
        "evidence_id_sets_match",
        set(evidence) == set(graph_evidence),
        {
            "missing_graph_ids": sorted(
                set(evidence) - set(graph_evidence)
            ),
            "missing_record_ids": sorted(
                set(graph_evidence) - set(evidence)
            ),
        },
    )

    # --------------------------------------------------
    # 3. Metadata and chunk provenance checks
    # --------------------------------------------------

    metadata_errors = []
    chunk_errors = []
    missing_chunks = []
    link_errors = []

    for eid, record in evidence.items():

        if eid not in graph_evidence:
            continue

        node_id, attrs = graph_evidence[eid]

        for field in REQUIRED_FIELDS:

            if str(record.get(field) or "") != str(
                attrs.get(field) or ""
            ):
                metadata_errors.append({
                    "evidence_id": eid,
                    "field": field,
                    "record": record.get(field),
                    "graph": attrs.get(field),
                })

        expected_chunk = (
            "CHUNK:" + str(record.get("chunk_id", ""))
        )

        if expected_chunk not in G:
            missing_chunks.append({
                "evidence_id": eid,
                "expected_chunk": expected_chunk,
            })

        incoming = [
            (u, a)
            for u, v, a in G.in_edges(node_id, data=True)
            if a.get("relationship_type") == "HAS_EVIDENCE"
        ]

        if len(incoming) != 1:

            link_errors.append({
                "evidence_id": eid,
                "incoming_has_evidence_links": len(incoming),
            })

        elif incoming[0][0] != expected_chunk:

            chunk_errors.append({
                "evidence_id": eid,
                "expected": expected_chunk,
                "actual": incoming[0][0],
            })

    check(
        "evidence_metadata_consistency",
        not metadata_errors,
        {
            "count": len(metadata_errors),
            "examples": metadata_errors[:20],
        },
    )

    check(
        "source_chunk_nodes_exist",
        not missing_chunks,
        {
            "count": len(missing_chunks),
            "examples": missing_chunks[:20],
        },
    )

    check(
        "one_has_evidence_link_per_record",
        not link_errors,
        {
            "count": len(link_errors),
            "examples": link_errors[:20],
        },
    )

    check(
        "evidence_chunk_provenance",
        not chunk_errors,
        {
            "count": len(chunk_errors),
            "examples": chunk_errors[:20],
        },
    )

    # --------------------------------------------------
    # 4. Scientific and source verification status
    # --------------------------------------------------

    review_counts = Counter(
        r.get("scientific_review_status", "MISSING")
        for r in evidence.values()
    )

    source_status_counts = Counter(
        r.get("source_verification_status") or "MISSING"
        for r in evidence.values()
    )

    check(
        "scientific_review_status_present",
        all(
            r.get("scientific_review_status")
            for r in evidence.values()
        ),
        {
            "counts": dict(review_counts),
        },
    )

    missing_source_status = [
        r
        for r in evidence.values()
        if not r.get("source_verification_status")
    ]

    invalid_missing_status = [
        r
        for r in missing_source_status
        if (
            r.get("scientific_review_status")
            != "REJECTED_AS_STANDALONE"
            or r.get("source_context_verified") is not False
        )
    ]

    check(
        "source_verification_status_present_for_non_rejected_records",
        not invalid_missing_status,
        {
            "missing_status_count": len(missing_source_status),
            "missing_status_ids": [
                r["evidence_id"]
                for r in missing_source_status
            ],
            "invalid_missing_status_ids": [
                r["evidence_id"]
                for r in invalid_missing_status
            ],
            "source_status_counts": dict(source_status_counts),
        },
    )

    if missing_source_status and not invalid_missing_status:

        warnings.append(
            "Rejected records have missing source-verification "
            "statuses and explicitly unverified source context. "
            "Their original metadata was preserved."
        )

    # --------------------------------------------------
    # 5. EV_0214 corrected provenance validation
    # --------------------------------------------------

    ev = evidence.get("EV_0214", {})

    ev_node = graph_evidence.get("EV_0214")

    ev_ok = (
        ev.get("chunk_id") == "PMC10337633_chunk_0049"
        and ev_node is not None
        and ev_node[1].get("chunk_id")
        == "PMC10337633_chunk_0049"
        and G.has_edge(
            "CHUNK:PMC10337633_chunk_0049",
            "EVIDENCE:EV_0214",
        )
        and not G.has_edge(
            "CHUNK:PMC10337633_chunk_0050",
            "EVIDENCE:EV_0214",
        )
    )

    check(
        "EV_0214_corrected_provenance",
        ev_ok,
        {
            "expected_chunk": "PMC10337633_chunk_0049",
            "actual_chunk": ev.get("chunk_id"),
        },
    )

    # --------------------------------------------------
    # 6. Duplicate relationship signature check
    # --------------------------------------------------

    edge_signatures = [
        (u, v, attrs.get("relationship_type"))
        for u, v, attrs in G.edges(data=True)
    ]

    duplicate_count = (
        len(edge_signatures)
        - len(set(edge_signatures))
    )

    check(
        "no_duplicate_relationship_signatures",
        duplicate_count == 0,
        {
            "duplicate_count": duplicate_count,
        },
    )

    # --------------------------------------------------
    # 7. Build audit report
    # --------------------------------------------------

    report = {
        "audit_name": "Active EV0167 Context Graph Audit",

        "graph_path": str(
            GRAPH_PATH.relative_to(ROOT)
        ),

        "graph_statistics": {
            "nodes": G.number_of_nodes(),
            "edges": G.number_of_edges(),

            "node_types": dict(
                Counter(
                    attrs.get("node_type", "MISSING")
                    for _, attrs in G.nodes(data=True)
                )
            ),

            "relationship_types": dict(
                Counter(
                    attrs.get("relationship_type", "MISSING")
                    for _, _, attrs in G.edges(data=True)
                )
            ),
        },

        "evidence_records": len(evidence),

        "graph_evidence_nodes": len(graph_evidence),

        "review_status_counts": dict(review_counts),

        "source_status_counts": dict(source_status_counts),

        "checks": checks,

        "errors": errors,

        "warnings": warnings,

        "error_count": len(errors),

        "warning_count": len(warnings),

        "overall_status": (
            "PASS" if not errors else "FAIL"
        ),
    }

    # --------------------------------------------------
    # 8. Save report
    # --------------------------------------------------

    REPORT_PATH.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # --------------------------------------------------
    # 9. Print audit summary
    # --------------------------------------------------

    passed_checks = sum(
        result["passed"]
        for result in checks.values()
    )

    print("=" * 60)
    print("ACTIVE CONTEXT GRAPH AUDIT")
    print("=" * 60)

    print("Status:", report["overall_status"])

    print("Nodes:", G.number_of_nodes())

    print("Edges:", G.number_of_edges())

    print("Evidence records:", len(evidence))

    print("Evidence nodes:", len(graph_evidence))

    print(
        "Checks passed:",
        passed_checks,
        "/",
        len(checks),
    )

    print("Errors:", len(errors))

    print("Warnings:", len(warnings))

    print("\nINDIVIDUAL CHECKS:")

    for name, result in checks.items():

        status = "PASS" if result["passed"] else "FAIL"

        print(status, name)

    if warnings:

        print("\nWARNINGS:")

        for warning in warnings:
            print("-", warning)

    if errors:

        print("\nERRORS:")

        for error in errors:
            print("-", error)

    print("\nReport:", REPORT_PATH)


if __name__ == "__main__":
    main()
