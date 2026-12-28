
import json
import re
import unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
EVAL = BASE / "evaluation"

REVIEW_FILE = EVAL / "scientific_evidence_review.json"
ARTICLES_FILE = BASE / "data" / "processed" / "articles_clean.jsonl"
OUTPUT_FILE = EVAL / "held_evidence_source_verification.json"


VERIFIED = {
    "EV_0029": {
        "source_context": (
            "Long-term complications of type 2 diabetes mellitus lead to "
            "retinopathy, neuropathy and nephropathy, [ 11 ] and increase "
            "the risk of cardiovascular events by more than twofold [ 14 ] "
            "which heightens the risk of mortality and deteriorates the "
            "quality of life."
        ),
        "evidence_type": "BACKGROUND_IN_REVIEW_PROTOCOL",
        "limitation": (
            "Protocol background statement; not a completed study result."
        )
    },

    "EV_0089": {
        "source_context": (
            "During the development of CAD, the CRP level is elevated "
            "in addition to chronic inflammation, which is a well-established "
            "feature [ 28 , 29 ], and it is positively associated with serum "
            "NGAL level even after adjustment for several confounders [ 30 ]."
        ),
        "evidence_type": "LITERATURE_REPORTED_ASSOCIATION",
        "limitation": (
            "Association reported in the article's discussion."
        )
    },

    "EV_0134": {
        "source_context": (
            "Sixty-one serum metabolites and forty-six urine metabolites "
            "were identified as potential biomarkers related to diabetic "
            "nephropathy involved in nine serum pathways and twelve urine "
            "pathways, with significant differences in serum and urine "
            "metabolism, respectively [ 30 ]. Using the online software "
            "MetaboAnalyst 5.0, the metabolic pathways related to these "
            "metabolites were reported [ 31 ], and potential metabolites "
            "were identified for the monitoring of diabetic nephropathy, "
            "e.g., serum citrate, creatinine, arginine and its derivatives, "
            "plasma histidine, methionine and arginine, and urine "
            "oxide-3-hydroxyisovalerate, citrate, and hydroxypropionate "
            "derivatives, respectively."
        ),
        "evidence_type": "METABOLOMICS_BIOMARKER_FINDINGS",
        "limitation": (
            "Preserve the original study's biomarker and subgroup context."
        )
    },

    "EV_0196": {
        "source_context": (
            "In addition to this, it has been reported that modifying the "
            "composition of the intestinal microbiota improves insulin "
            "sensitivity [20] and that a low abundance of Lactobacillus, "
            "Prevotella, Bacteroides, Desulfovibrio, and Oxalobacter spp "
            "promotes metabolic disorders such as insulin resistance (IR) [21]."
        ),
        "evidence_type": "LITERATURE_REPORTED_ASSOCIATION",
        "limitation": (
            "Cited background evidence; do not infer causation."
        )
    },

    "EV_0220": {
        "source_context": (
            "Research conducted in developed countries has also demonstrated "
            "significant associations between advanced age and DPN, as in "
            "Qatar [21] and China [30]."
        ),
        "evidence_type": "LITERATURE_REPORTED_ASSOCIATION",
        "limitation": (
            "Association; not proof that age alone causes DPN."
        )
    },

    "EV_0244": {
        "source_context": (
            "A American study [50] revealed that individuals with higher "
            "TG/HDL-C had significantly higher BP, a more adverse lipid "
            "profile and was more insulin resistant as assessed by HOMA-IR."
        ),
        "evidence_type": "LITERATURE_REPORTED_ASSOCIATION",
        "limitation": (
            "Previously reported population finding; retain its attribution."
        )
    },

    "EV_0256": {
        "source_context": (
            "It was testified that components in WSZYF, like resveratrol "
            "and 2-styrene glucoside [15, 16], had the effects on improving "
            "insulin sensitivity."
        ),
        "evidence_type": "CITED_COMPONENT_EFFECTS",
        "limitation": (
            "The article also investigates T2DM rat and cell models; "
            "do not present this as established human clinical efficacy."
        )
    },

    "EV_0258": {
        "source_context": (
            "Moreover, Kim et al. [60] have demonstrated increased CTRP1 "
            "expression in rats injected with tumour necrosis factor-α or "
            "interleukin-1β, suggesting that it is possible that the "
            "pro-inflammatory state that typically characterises T2DM [61] "
            "may contribute to increased CTRP1 expression and secretion."
        ),
        "evidence_type": "ANIMAL_STUDY_FINDING",
        "limitation": (
            "Rat experiment; not direct proof of the same mechanism in humans."
        )
    },

    "EV_0341": {
        "source_context": (
            "Empagliflozin significantly decreased LV volumes in stable "
            "HFrEF patients [73, 82], as well as in acute MI within 72 h "
            "post PCI [43]."
        ),
        "evidence_type": "REVIEWED_CLINICAL_STUDY_FINDINGS",
        "limitation": (
            "These populations must not be conflated with all T2DM patients. "
            "The article states that evidence supporting LVEDV improvement "
            "in T2DM patients is lacking."
        )
    }
}


def normalize_text(text):
    """
    Normalize Unicode and compare word sequences while ignoring
    punctuation, capitalization and whitespace differences.
    """
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.findall(r"\w+", text, flags=re.UNICODE)


def main():
    if not REVIEW_FILE.exists():
        raise FileNotFoundError(
            f"Scientific review file not found: {REVIEW_FILE}"
        )

    if not ARTICLES_FILE.exists():
        raise FileNotFoundError(
            f"Processed articles file not found: {ARTICLES_FILE}"
        )

    review = json.loads(REVIEW_FILE.read_text(encoding="utf-8"))

    articles = [
        json.loads(line)
        for line in ARTICLES_FILE.open(encoding="utf-8")
        if line.strip()
    ]

    article_map = {
        article["pmcid"]: article
        for article in articles
    }

    held = {
        item["evidence_id"]: item
        for item in review
        if item["scientific_review_status"]
        == "HOLD_FOR_SOURCE_VERIFICATION"
    }

    if set(held) != set(VERIFIED):
        raise ValueError(
            "Held evidence IDs do not match verification list.\n"
            f"Missing: {set(held) - set(VERIFIED)}\n"
            f"Unexpected: {set(VERIFIED) - set(held)}"
        )

    output = []
    failures = []

    for evidence_id, verification in VERIFIED.items():

        original = held[evidence_id]
        pmcid = original["pmcid"]

        if pmcid not in article_map:
            failures.append(
                f"{evidence_id}: source article {pmcid} is missing"
            )
            continue

        article = article_map[pmcid]

        expected_tokens = normalize_text(
            verification["source_context"]
        )

        article_tokens = normalize_text(
            article.get("body", "")
        )

        # Verify that the complete expected word sequence occurs
        # continuously in the source article.
        found = False

        for start in range(
            len(article_tokens) - len(expected_tokens) + 1
        ):
            if article_tokens[
                start:start + len(expected_tokens)
            ] == expected_tokens:
                found = True
                break

        if not found:
            failures.append(
                f"{evidence_id}: source passage not found in {pmcid}"
            )
            continue

        output.append({
            "evidence_id": evidence_id,
            "pmcid": pmcid,
            "article_title": article["title"],
            "original_evidence": (
                original.get("original_evidence_sentence")
                or original.get("original_evidence", "")
            ),
            "verified_source_context": verification["source_context"],
            "source_context_verified": True,
            "verification_method": "NORMALIZED_TOKEN_SEQUENCE",
            "evidence_type": verification["evidence_type"],
            "scientific_limitation": verification["limitation"],
            "verification_status": (
                "SOURCE_CONTEXT_VERIFIED_PENDING_SCIENTIFIC_REVIEW"
            )
        })

    print("\nHELD EVIDENCE SOURCE VERIFICATION")
    print("=" * 50)
    print("Records inspected:", len(held))
    print("Source passages verified:", len(output))
    print("Source verification failures:", len(failures))

    if failures:
        print("\nFAILURE DETAILS")
        for failure in failures:
            print("-", failure)

        print(
            "\nNo verification report written. "
            "Inspect the failed source passages first."
        )
        raise SystemExit(1)

    OUTPUT_FILE.write_text(
        json.dumps(output, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\nRESULT: ALL SOURCE CHECKS PASSED")
    print("Pending scientific review:", len(output))
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
