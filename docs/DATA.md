# Data Sources, Licensing and Management

## 1. Primary Data Source

**Source:** PubMed Central (PMC) Open Access Subset

**Official source:** https://pmc.ncbi.nlm.nih.gov/tools/openftlist/

**Selected domain:** Type 2 Diabetes Mellitus (T2DM)

The project will use eligible full-text biomedical research articles from the PMC Open Access Subset. Article selection will consider disease relevance, publication type, language, and reuse permissions.

## 2. Data Collection Status

- Preliminary article identification and licence screening have started.

- Initial metadata is maintained in `data/raw/corpus_profile.csv`.

- `data/raw/pdfs/` stores original PDF documents.

- `data/raw/metadata/` stores acquisition and licence records.

- Actual PDF collection and document profiling are pending.

- The 50-document sample profile is not yet complete.

## 3. Article Selection Policy

Articles will be screened using the following criteria:

1. Relevance to Type 2 Diabetes Mellitus.

2. Full-text availability through an eligible source.

3. Publication type and scientific relevance.

4. Suitability for the English-language corpus.

5. Explicit reuse permissions for intended project activities.

Corrections, retractions, irrelevant articles, and unsuitable publication types will be excluded or separately identified.

## 4. Licensing and Permissions

Every article must be checked individually because PMC Open Access articles do not all have identical reuse permissions.

For each selected article, record:

- Paper ID and title.

- PMCID and DOI, when available.

- Authors and publication year.

- Exact licence name and version.

- Licence or copyright statement URL.

- Date of licence verification.

- Permitted uses and applicable restrictions.

- Attribution and redistribution requirements.

Free-to-read access does not automatically grant permission to modify or redistribute an article.

Articles with non-commercial restrictions will only be used within the permitted non-commercial scope. Articles with no-derivatives restrictions will not be adapted or redistributed unless the applicable licence permits the intended activity.

Unclear permissions will be marked as pending and excluded from processing until resolved.

## 5. Source and Licence Verification

Verification sources:

- PMC article full-text pages.

- Article-specific copyright and licence statements.

- PMC Open Access Subset documentation.

- Applicable Creative Commons licence terms.

Licence information and its verification date will be recorded for every selected article.

## 6. Document Storage and Processing

| Directory | Purpose |

|---|---|

| `data/raw/pdfs/` | Original downloaded PDFs |

| `data/raw/metadata/` | Source, licence and acquisition metadata |

| `data/processed/` | Extracted and cleaned text |

| `data/vector_db/` | Generated retrieval indexes |

Original documents will be preserved wherever permitted. Extracted passages will retain source identifiers for traceability.

## 7. Corpus Profiling

The initial sample will contain 50 documents.

Each document will be profiled for:

- File format.

- Page count.

- Presence of scanned pages.

- Number of tables.

- Number of figures.

- Document language.

The results will be maintained in `data/raw/corpus_profile.csv`. Unavailable or unverified values will not be estimated.

## 8. Privacy and Public Trace Policy

The project will use publicly available research literature and will not intentionally collect patient-identifiable personal information.

Public evaluation traces will contain only permitted, non-sensitive information. Restricted article extracts, credentials, and personal data will not be exposed in public traces.

## 9. Responsible Use

This system is intended for biomedical literature research and education.

It is not designed to:

- Diagnose individual patients.

- Prescribe medication.

- Recommend individual treatment plans.

- Replace qualified medical professionals.

Generated answers must be grounded in retrieved evidence, include traceable citations, and communicate uncertainty when evidence is insufficient.

## 10. Current Limitations

The corpus has not yet been fully downloaded or profiled.

Licence verification, document acquisition, and the 50-document sample assessment remain ongoing tasks.

The final corpus size and eligible article count will be reported only after screening and verification.
