
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import torch

from src.generation.answer_generator import BiomedicalAnswerGenerator


question = "What causes beta-cell dysfunction in type 2 diabetes?"

for threads in [10]:
    torch.set_num_threads(threads)

    print("\n" + "=" * 55)
    print("CPU THREADS:", threads)

    start = time.perf_counter()

    generator = BiomedicalAnswerGenerator()

    load_time = time.perf_counter() - start

    start = time.perf_counter()

    result = generator.generate(
        question,
        [
            {
                "pmcid": "PMC11036452",
                "text": (
                    "Obesity, pancreatic beta cell dysfunction, "
                    "and insulin resistance are linked to type 2 "
                    "diabetes. Elevated glucose levels and inadequate "
                    "glucose sensing can contribute to beta cell failure."
                )
            }
        ],
        max_new_tokens=100
    )

    generation_time = time.perf_counter() - start

    print("MODEL LOAD:", round(load_time, 2), "seconds")
    print("GENERATION:", round(generation_time, 2), "seconds")
    print("METHOD:", result["generation_method"])

    del generator

print("\nCPU BENCHMARK COMPLETED.")
