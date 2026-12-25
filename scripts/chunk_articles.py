
from pathlib import Path
import json
import statistics
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "data" / "processed" / "articles_clean.jsonl"
OUTPUT_FILE = ROOT / "data" / "processed" / "chunks.jsonl"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE = 220
OVERLAP = 40
STEP_SIZE = CHUNK_SIZE - OVERLAP

print("Loading tokenizer...")
model = SentenceTransformer(MODEL_NAME)
tokenizer = model.tokenizer

total_articles = 0
total_chunks = 0
failed_articles = 0
token_counts = []
seen_chunk_ids = set()

with INPUT_FILE.open("r", encoding="utf-8") as source, \
     OUTPUT_FILE.open("w", encoding="utf-8") as destination:

    for line in source:
        try:
            article = json.loads(line)

            pmcid = article["pmcid"]
            title = article["title"]
            body = article["body"]

            token_ids = tokenizer.encode(
                body,
                add_special_tokens=False
            )

            if not token_ids:
                failed_articles += 1
                continue

            total_articles += 1
            start = 0
            chunk_number = 1

            while start < len(token_ids):
                end = min(start + CHUNK_SIZE, len(token_ids))

                chunk_tokens = token_ids[start:end]

                chunk_text = tokenizer.decode(
                    chunk_tokens,
                    skip_special_tokens=True
                )

                chunk_id = f"{pmcid}_chunk_{chunk_number:04d}"

                if chunk_id in seen_chunk_ids:
                    raise ValueError(f"Duplicate chunk ID: {chunk_id}")

                seen_chunk_ids.add(chunk_id)

                chunk = {
                    "chunk_id": chunk_id,
                    "pmcid": pmcid,
                    "title": title,
                    "chunk_number": chunk_number,
                    "text": chunk_text,
                    "token_count": len(chunk_tokens)
                }

                destination.write(
                    json.dumps(chunk, ensure_ascii=False) + "\n"
                )

                token_counts.append(len(chunk_tokens))
                total_chunks += 1

                if end == len(token_ids):
                    break

                start += STEP_SIZE
                chunk_number += 1

        except Exception as error:
            failed_articles += 1
            print("Failed article:", error)

print("\nTOKEN-AWARE CHUNKING SUMMARY")
print("Articles processed:", total_articles)
print("Failed articles:", failed_articles)
print("Total chunks created:", total_chunks)

if token_counts:
    print("Average tokens per chunk:", round(statistics.mean(token_counts)))
    print("Minimum tokens:", min(token_counts))
    print("Maximum tokens:", max(token_counts))
    print("Chunks exceeding 220 tokens:", sum(
        count > CHUNK_SIZE for count in token_counts
    ))

print("Duplicate chunk IDs:", total_chunks - len(seen_chunk_ids))
print("Output file:", OUTPUT_FILE)
