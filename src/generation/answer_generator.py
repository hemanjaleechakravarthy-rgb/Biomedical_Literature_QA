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

        for item in evidence:

            text = item.get("text", "")
            pmcid = item.get("pmcid")

            if not text.strip() or not pmcid:
                continue

            sentences = re.split(
                r"(?<=[.!?])\s+|\s+(?=historically\b)",
                text,
                flags=re.IGNORECASE
            )

            # Reject obvious sentence fragments at chunk boundaries.
            continuation_starts = {
                "contribute", "contributes", "contributing", "develops",
                "leading", "resulting", "which", "that",
                "thereby", "thus"
            }

            for sentence in sentences:

                sentence = sentence.strip()

                if not sentence:
                    continue

                if sentence.split()[0].lower() in continuation_starts:
                    continue

                if len(sentence.split()) < 10:
                    continue

                sentence_words = set(
                    re.findall(r"[a-zA-Z]{3,}", sentence.lower())
                )

                overlap = sentence_words.intersection(
                    expanded_keywords
                )

                score = len(overlap)

                sentence_lower = sentence.lower()

                                # Give additional weight to important biomedical phrases.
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

                # Prioritize direct beta-cell progression mechanisms.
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
                    score += 5

                # Prefer direct mechanistic evidence over generic
                # genetic risk-score descriptions.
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

                for phrase in important_phrases:

                    if phrase in sentence_lower:

                        phrase_words = set(
                            re.findall(r"[a-zA-Z]{3,}", phrase)
                        )

                        if phrase_words.intersection(expanded_keywords):
                            score += 2

                # Prefer mechanistic evidence for causal questions.
                if causal_question and causal_patterns.search(sentence):
                    score += 2

                # Avoid selecting treatment or diagnostic details
                # when the question is not about treatment.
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

        # Rank evidence by relevance.
        selected.sort(
            key=lambda x: x["score"],
            reverse=True
        )

        # Prefer evidence from different biomedical articles.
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

            # Remove original article reference numbers.
            sentence = re.sub(
                r"\[\s*\d+(?:\s*[-–,]\s*\d+)*\s*\]",
                "",
                sentence
            )

            # Remove trailing unbracketed article reference numbers.
            sentence = re.sub(
                r"\s+\d+(?:\s*[,–-]\s*\d+)*(?=[.!?]?$)",
                "",
                sentence
            )

            # Remove parenthesized article reference numbers.
            sentence = re.sub(
                r"\s*\(\s*\d+(?:\s*[,–-]\s*\d+)*\s*\)",
                "",
                sentence
            )

            # Clean whitespace around punctuation.
            sentence = re.sub(r"\s+([.,;:!?])", r"\1", sentence)
            sentence = re.sub(r"\s+", " ", sentence).strip()

            # Append the RAG source citation.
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
        max_new_tokens: int = 128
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
                    "Answer the question using only the supplied biomedical evidence. "
                    "Write 2 to 4 concise scientific sentences. "
                    "Explain the biological mechanism only when directly supported "
                    "by the evidence. Distinguish beta-cell dysfunction from "
                    "insulin resistance; do not treat them as the same process. "
                    "Do not add general textbook knowledge, assumptions, or "
                    "unsupported causal relationships. "
                    "Every factual sentence must end with a citation in the exact "
                    "format [PMC followed by its source number]. "
                    "Use only PMCID identifiers explicitly provided in the evidence. "
                    "Never invent or guess a citation. "
                    "If the evidence does not support an answer, clearly state "
                    "that the available evidence is insufficient."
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

        # Extract citations in strict PMC format.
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

        # Reject incomplete, short, or incorrectly cited answers.
        if (
            len(words) < 25
            or not valid_citations
            or unsupported_citations
        ):

            fallback_answer, fallback_citations = (
                self.extractive_answer(valid_evidence, query)
            )

            return {
                "answer": fallback_answer,
                "citations": fallback_citations,
                "available_sources": available_sources,
                "unsupported_citations": unsupported_citations,
                "generation_method": "EXTRACTIVE_FALLBACK"
            }

        return {
            "answer": answer,
            "citations": valid_citations,
            "available_sources": available_sources,
            "unsupported_citations": [],
            "generation_method": "QWEN_GENERATION"
        }
