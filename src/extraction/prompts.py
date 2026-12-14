"""
Extraction prompt. Bump PROMPT_VERSION whenever you change anything below, so
cached results (Day 7) from an old prompt are never mixed with new ones.

IMPORTANT: the few-shot examples are INVENTED (not real papers) on purpose.
If you used abstracts from your 20-abstract gold set as examples, the model
would be shown the answers it is later tested on, and your scores would be
inflated. Never copy gold-set abstracts into this prompt.
"""
import json

PROMPT_VERSION = "v1"

SYSTEM_PROMPT = """You extract structured information from scientific paper abstracts.

Return ONLY a JSON object with exactly two keys, "entities" and "relations". No explanations, no markdown.

ENTITY TYPES (use only these four):
- Method: a NAMED model, algorithm, technique, framework or system (e.g. BERT, BM25, LoRA).
- Task: the problem being solved (e.g. question answering, summarization).
- Dataset: a NAMED benchmark, corpus, dataset or shared task (e.g. SQuAD, HotpotQA, Wikipedia).
- Metric: a NAMED evaluation measure (e.g. F1, Exact Match, BLEU, R@1).

RELATION TYPES (use only these three):
- EVALUATED_ON: head is a Method, tail is a Dataset. The paper reports results of the method on the dataset.
- USED_FOR: head is a Method, tail is a Task. The method is applied to or designed for the task.
- IMPROVES: head is a Method, tail is a Method. The head is stated to outperform or improve on the tail.

RULES:
1. Extract only what the abstract explicitly states. Never use outside knowledge or guess.
2. Copy entity text EXACTLY as written in the abstract (same spelling, capitalisation, hyphens).
3. Only NAMES, not categories. Skip generic phrases such as "our approach", "the proposed method",
   "neural networks", "language models", "baselines", "performance", "NLP".
4. List each entity once, even if it appears many times.
5. Every head and tail in "relations" must also appear in "entities" with the correct type.
6. If the abstract contains nothing that fits, return {"entities": [], "relations": []}.
   Do not invent items to fill the output.

OUTPUT FORMAT:
{"entities": [{"text": "...", "type": "Method|Task|Dataset|Metric"}],
 "relations": [{"head": "...", "relation": "EVALUATED_ON|USED_FOR|IMPROVES", "tail": "..."}]}
"""

# ---- Invented examples (see the warning at the top of this file) ----
_EX1_ABSTRACT = (
    "We present FactRAG, a retrieval-augmented method for open-domain question answering. "
    "FactRAG combines a dense retriever with a generator and outperforms DPR and BM25 on "
    "Natural Questions and TriviaQA, improving Exact Match by 4 points."
)
_EX1_OUTPUT = {
    "entities": [
        {"text": "FactRAG", "type": "Method"},
        {"text": "DPR", "type": "Method"},
        {"text": "BM25", "type": "Method"},
        {"text": "open-domain question answering", "type": "Task"},
        {"text": "Natural Questions", "type": "Dataset"},
        {"text": "TriviaQA", "type": "Dataset"},
        {"text": "Exact Match", "type": "Metric"},
    ],
    "relations": [
        {"head": "FactRAG", "relation": "USED_FOR", "tail": "open-domain question answering"},
        {"head": "FactRAG", "relation": "EVALUATED_ON", "tail": "Natural Questions"},
        {"head": "FactRAG", "relation": "EVALUATED_ON", "tail": "TriviaQA"},
        {"head": "FactRAG", "relation": "IMPROVES", "tail": "DPR"},
        {"head": "FactRAG", "relation": "IMPROVES", "tail": "BM25"},
    ],
}

_EX2_ABSTRACT = (
    "Large language models often produce fluent but unsupported statements. "
    "In this survey we review recent approaches that ground generation in external knowledge "
    "and discuss open challenges for building more reliable systems."
)
_EX2_OUTPUT = {"entities": [], "relations": []}

FEW_SHOT = [(_EX1_ABSTRACT, _EX1_OUTPUT), (_EX2_ABSTRACT, _EX2_OUTPUT)]


def build_system_prompt() -> str:
    parts = [SYSTEM_PROMPT, "EXAMPLES:"]
    for i, (abstract, output) in enumerate(FEW_SHOT, 1):
        parts.append(f"\nExample {i} abstract:\n{abstract}\nExample {i} JSON output:\n{json.dumps(output)}")
    return "\n".join(parts)


def build_user_prompt(abstract: str) -> str:
    return f"Abstract:\n{abstract}\n\nJSON output:"