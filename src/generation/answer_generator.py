
from pathlib import Path
import re

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM


ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = ROOT / "models" / "Qwen2.5-0.5B-Instruct"

INSUFFICIENT_EVIDENCE = (
    "The available biomedical literature evidence is insufficient "
    "to provide a reliable answer."
)


class BiomedicalAnswerGenerator:

    def __init__(self):

        if not MODEL_PATH.exists():
            raise FileNotFoundError(MODEL_PATH)

        print("Loading biomedical answer generation model...")

        self.tokenizer = AutoTokenizer.from_pretrained(
            str(MODEL_PATH),
            local_files_only=True
        )

        self.model = AutoModelForCausalLM.from_pretrained(
            str(MODEL_PATH),
            local_files_only=True,
            dtype=torch.float32,
            low_cpu_mem_usage=True
        )

        self.model.eval()
        self.model.to("cpu")

        print("Answer generation model loaded successfully.")

    @staticmethod
    def extractive_answer(evidence, query):

        selected = []
        seen = set()

        query_words = set(
            re.findall(r"[a-zA-Z]{3,}", query.lower())
        )

        stopwords = {
            "what", "does", "how", "why", "which", "when",
            "where", "the", "and", "for", "with", "from",
            "into", "about", "this", "that", "their",
            "there", "type", "diabetes", "play", "role",
            "cause", "causes", "contribute", "contributes",
            "are", "was", "were", "has", "have", "had",
            "its", "can", "may", "will", "would", "could"
        }

        query_keywords = query_words - stopwords

        term_groups = {
            "inflammation": {
                "inflammation", "inflammatory", "cytokine",
                "cytokines", "immune", "immunity"
            },
            "insulin": {
                "insulin", "secretion", "secretory"
            },
            "resistance": {
                "resistance", "resistant", "insensitivity"
            },
            "beta": {
                "beta", "cell", "cells", "islet", "islets"
            },
            "dysfunction": {
                "dysfunction", "failure", "impairment",
                "impaired", "deficiency", "deterioration"
            },
            "glucose": {
                "glucose", "hyperglycemia", "hyperglycaemia",
                "glycemic", "glycaemic"
            },
            "obesity": {
                "obesity", "obese", "adiposity"
            },
            "oxidative": {
                "oxidative", "oxidation", "reactive", "oxygen"
            },
            "genetic": {
                "genetic", "gene", "genes", "genetics",
                "epigenetic"
            },
            "treatment": {
                "treatment", "therapy", "therapeutic",
                "medication", "medications", "drug", "drugs"
            }
        }

        expanded_keywords = set(query_keywords)

        for group, variations in term_groups.items():

            if group in query_keywords:
                expanded_keywords.update(variations)

        causal_question = bool(
            query_words.intersection({
                "cause", "causes", "caused", "contribute",
                "contributes", "contributing", "lead", "leads",
                "result", "results", "trigger", "triggers"
            })
        )

        insulin_resistance_question = (
            "insulin" in query_keywords
            and "resistance" in query_keywords
        )

        treatment_question = bool(
            query_words.intersection({
                "treatment", "therapy", "medication",
                "medications", "drug", "drugs"
            })
        )

        causal_patterns = re.compile(
            r"\b(cause[sd]?|lead[s]? to|result[s]? in|"
            r"trigger[s]?|induce[s]?|contribute[s]? to|"
            r"promote[s]?|impair[s]?|reduce[s]?)\b",
            re.IGNORECASE
        )

        # Mechanisms relevant to insulin resistance.
        mechanism_patterns = {
            "insulin_receptor_signalling": (
                r"insulin receptor.{0,100}"
                r"(?:signaling|signalling|activation|"
                r"autophosphorylation|deactivation)"
            ),
            "irs1_jnk1": (
                r"(?:irs[- ]?1|insulin responsive substrate)"
                r".{0,120}(?:jnk|activation|signaling|signalling)"
                r"|jnk[- ]?1.{0,120}irs[- ]?1"
            ),
            "hepatic_glucose_production": (
                r"hepatic gluconeogenesis|"
                r"hepatic glucose production|"
                r"glycogenolysis"
            ),
            "peripheral_glucose_uptake": (
                r"decreased glucose uptake|"
                r"reduced glucose uptake|"
                r"decreased.{0,30}glucose uptake|"
                r"peripheral tissues"
            ),
            "inflammation": (
                r"inflammatory state|inflammation|"
                r"inflammatory pathway"
            )
        }

        for item in evidence:

            text = item.get("text", "")
            pmcid = item.get("pmcid")

            if not text.strip() or not pmcid:
                continue

            # Split evidence into candidate sentences.
            sentences = re.split(
                r"(?<=[.!?])\s+|\s+(?=historically\b)",
                text,
                flags=re.IGNORECASE
            )

            # Remove incomplete or malformed sentences.
            clean_sentences = []

            for candidate in sentences:

                candidate = candidate.strip()

                if not candidate:
                    continue

                candidate = re.sub(
                    r"^[,;:\-\s]+",
                    "",
                    candidate
                ).strip()

                # Reject unmatched brackets.
                if candidate.count("(") != candidate.count(")"):
                    continue

                if candidate.count("[") != candidate.count("]"):
                    continue

                # Reject incomplete punctuation.
                if candidate.endswith((",", ";", ":", "-", "—")):
                    continue

                # Reject very short fragments.
                if len(candidate.split()) < 10:
                    continue

                clean_sentences.append(candidate)

            sentences = clean_sentences

            continuation_starts = {
                "contribute", "contributes", "contributing",
                "develops", "leading", "resulting", "which",
                "that", "thereby", "thus"
            }

            for sentence in sentences:

                sentence = sentence.strip()

                if not sentence:
                    continue

                if sentence.split()[0].lower() in continuation_starts:
                    continue

                if len(sentence.split()) < 10:
                    continue

                sentence_lower = sentence.lower()

                sentence_words = set(
                    re.findall(r"[a-zA-Z]{3,}", sentence_lower)
                )

                overlap = sentence_words.intersection(
                    expanded_keywords
                )

                score = len(overlap)

                # Score specific insulin-resistance mechanisms.
                if insulin_resistance_question:

                    for pattern in mechanism_patterns.values():

                        if re.search(pattern, sentence_lower):
                            score += 5

                    # Avoid prioritizing beta-cell-only passages.
                    beta_cell_only = (
                        bool(re.search(
                            r"beta.cell|pancreatic beta",
                            sentence_lower
                        ))
                        and not re.search(
                            r"insulin receptor|irs[- ]?1|jnk|"
                            r"glucose uptake|gluconeogenesis|"
                            r"glycogenolysis",
                            sentence_lower
                        )
                    )

                    if beta_cell_only:
                        score -= 4

                important_phrases = [
                    "beta cell", "beta-cell",
                    "insulin resistance",
                    "insulin secretion",
                    "beta cell failure",
                    "beta-cell failure",
                    "inflammatory pathway",
                    "inflammatory response"
                ]

                for phrase in important_phrases:

                    if phrase in sentence_lower:

                        phrase_words = set(
                            re.findall(r"[a-zA-Z]{3,}", phrase)
                        )

                        if phrase_words.intersection(expanded_keywords):
                            score += 2

                # Beta-cell progression patterns.
                progression_patterns = [
                    r"beta cells? adapt.{0,100}insulin resistance",
                    r"beta cells?.{0,100}excessive.{0,40}insulin",
                    r"beta.cell dysfunction.{0,40}(?:occurs|develops|follows).{0,30}after insulin resistance",
                    r"insulin resistance.{0,60}(?:precedes|leads to|contributes to).{0,40}beta.cell dysfunction",
                    r"impaired insulin secretion",
                    r"failure of pancreatic.{0,30}cells",
                    r"feedback loops?.{0,100}insulin secretion",
                    r"progressive.{0,40}beta.cell"
                ]

                if any(
                    re.search(pattern, sentence_lower)
                    for pattern in progression_patterns
                ):

                    if not insulin_resistance_question:
                        score += 5

                excluded_sentence = (
                    "polygenic risk score" in sentence_lower
                    or "prs derived from" in sentence_lower
                    or "prs is constructed" in sentence_lower
                    or "prs constructed" in sentence_lower
                    or "baseline beta" in sentence_lower
                    or "rate of diabetes progression" in sentence_lower
                    or "prospective studies examined" in sentence_lower
                    or "homa" in sentence_lower
                )

                if excluded_sentence:
                    continue

                if causal_question and causal_patterns.search(sentence):
                    score += 2

                diagnostic_terms = {
                    "medication", "medications", "therapy",
                    "therapeutic", "treatment", "drug", "drugs",
                    "c-peptide", "secretagogue"
                }

                if not treatment_question:

                    if sentence_words.intersection(diagnostic_terms):

                        if not causal_patterns.search(sentence):
                            score -= 3

                if score < 2:
                    continue

                key = re.sub(
                    r"\s+", " ", sentence.lower()
                ).strip()

                if key in seen:
                    continue

                seen.add(key)

                selected.append({
                    "text": sentence,
                    "pmcid": pmcid,
                    "score": score
                })

        selected.sort(
            key=lambda x: x["score"],
            reverse=True
        )

        # Prefer different source articles.
        diverse_selected = []
        used_sources = set()

        for item in selected:

            if item["pmcid"] not in used_sources:

                diverse_selected.append(item)
                used_sources.add(item["pmcid"])

            if len(diverse_selected) == 3:
                break

        selected = diverse_selected

        if not selected:
            return INSUFFICIENT_EVIDENCE, []

        answer_parts = []

        for item in selected:

            sentence = item["text"]

            sentence = re.sub(
                r"\[\s*\d+(?:\s*[-–,]\s*\d+)*\s*\]",
                "",
                sentence
            )

            sentence = re.sub(
                r"\s+\d+(?:\s*[,–-]\s*\d+)*(?=[.!?]?$)",
                "",
                sentence
            )

            sentence = re.sub(
                r"\s*\(\s*\d+(?:\s*[,–-]\s*\d+)*\s*\)",
                "",
                sentence
            )

            sentence = re.sub(
                r"\s+([.,;:!?])", r"\1", sentence
            )

            sentence = re.sub(
                r"\s+", " ", sentence
            ).strip()

            answer_parts.append(
                sentence + f" [{item['pmcid']}]"
            )

        citations = list(dict.fromkeys(
            item["pmcid"] for item in selected
        ))

        answer = (
            "Retrieved evidence relevant to the question indicates:\n"
            + "\n".join(answer_parts)
        )

        return answer, citations

    def generate(
        self,
        query: str,
        evidence: list,
        max_new_tokens: int = 256
    ):

        if not query or not query.strip():
            raise ValueError("Question cannot be empty.")

        valid_evidence = [
            item for item in evidence
            if item.get("pmcid")
            and item.get("text")
            and item["text"].strip()
        ]

        if not valid_evidence:

            return {
                "answer": INSUFFICIENT_EVIDENCE,
                "citations": [],
                "available_sources": [],
                "unsupported_citations": [],
                "generation_method": "INSUFFICIENT_EVIDENCE"
            }

        available_sources = list(dict.fromkeys(
            item["pmcid"] for item in valid_evidence
        ))

        context = "\n\n".join(
            f"SOURCE: {item['pmcid']}\n"
            f"EVIDENCE: {item['text'][:1200]}"
            for item in valid_evidence
        )

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a careful biomedical research assistant. "
                    "Answer the research question using only the supplied evidence. "
                    "Identify the mechanisms that directly answer the question. "
                    "Prioritize specific molecular and physiological mechanisms "
                    "over general descriptions of diabetes. "
                    "For insulin resistance questions, distinguish impaired insulin "
                    "receptor signalling, IRS-1 signalling defects, JNK-1 activity, "
                    "reduced peripheral glucose uptake, increased hepatic glucose "
                    "production, and inflammation when these are supported by evidence. "
                    "Do not include a mechanism unless the supplied evidence supports it. "
                    "Do not confuse insulin resistance with pancreatic beta-cell dysfunction. "
                    "Do not invent causal relationships or add textbook knowledge. "
                    "Write 3 to 5 concise scientific sentences. "
                    "Every factual sentence MUST end with a citation "
                    "in the exact format [PMC1234567]. "
                    "Use only PMCIDs explicitly listed in the supplied evidence. "
                    "Place the citation immediately after each factual sentence. "
                    "Never omit citations, invent citations, or use uncited claims. "
                    "Do not produce headings, numbered lists, or markdown formatting. "
                    "Finish the answer within the available token budget. "
                    "Copy the PMCID exactly from the corresponding evidence source. "
                    "Never invent or guess a citation. "
                    "Use multiple citations when a sentence combines evidence from "
                    "multiple sources. "
                    "If the evidence is insufficient, clearly state that limitation."
                )
            },
            {
                "role": "user",
                "content": (
                    f"QUESTION:\n{query}\n\n"
                    f"BIOMEDICAL EVIDENCE:\n{context}\n\n"
                    "Provide the scientific explanation, not just "
                    "a list of source identifiers."
                )
            }
        ]

        prompt = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )

        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=4096
        )

        with torch.inference_mode():

            output = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                repetition_penalty=1.1,
                eos_token_id=self.tokenizer.eos_token_id,
                pad_token_id=self.tokenizer.pad_token_id
            )

        generated_tokens = output[0][
            inputs["input_ids"].shape[1]:
        ]

        print("GENERATED TOKEN COUNT:", generated_tokens.shape[0])
        print("LAST TOKEN ID:", int(generated_tokens[-1]))
        print("MAX NEW TOKENS:", max_new_tokens)

        answer = self.tokenizer.decode(
            generated_tokens,
            skip_special_tokens=True
        ).strip()

        print("\nRAW QWEN ANSWER:")
        print(answer)
        print("END RAW ANSWER\n")

        cited_ids = re.findall(
            r"\[(PMC\d{7,9})\]",
            answer,
            flags=re.IGNORECASE
        )

        cited_ids = [
            citation.upper()
            for citation in cited_ids
        ]

        available_source_set = set(available_sources)

        unsupported_citations = [
            citation
            for citation in cited_ids
            if citation not in available_source_set
        ]

        valid_citations = list(dict.fromkeys(
            citation
            for citation in cited_ids
            if citation in available_source_set
        ))

        words = re.findall(
            r"\b[a-zA-Z]{3,}\b",
            answer
        )

        # Record validation failures without weakening safety checks.
        validation_failures = []

        if len(words) < 25:
            validation_failures.append("ANSWER_TOO_SHORT")

        if not valid_citations:
            validation_failures.append("NO_VALID_RETRIEVED_CITATION")

        if unsupported_citations:
            validation_failures.append("UNSUPPORTED_CITATION")

        print("VALIDATION FAILURES:", validation_failures)

        # Preserve strict citation and answer-length validation.
        if validation_failures:

            fallback_answer, fallback_citations = (
                self.extractive_answer(valid_evidence, query)
            )

            return {
                "answer": fallback_answer,
                "citations": fallback_citations,
                "available_sources": available_sources,
                "unsupported_citations": unsupported_citations,
                "validation_failures": validation_failures,
                "generation_method": "EXTRACTIVE_FALLBACK"
            }

        return {
            "answer": answer,
            "citations": valid_citations,
            "available_sources": available_sources,
            "unsupported_citations": [],
            "validation_failures": [],
            "generation_method": "QWEN_GENERATION"
        }
