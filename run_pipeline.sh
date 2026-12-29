#!/usr/bin/env bash
# Rebuild everything downstream of the LLM extraction, in the right order.
#
# Run from the repo root:
#     bash run_pipeline.sh                      # entity resolution WITHOUT embeddings (fast)
#     EMBED_FLAG="" bash run_pipeline.sh        # entity resolution WITH embeddings (needs sentence-transformers)
#     bash run_pipeline.sh path/to/predictions.json
#
# WARNING: load_graph.py --reset wipes the Neo4j database before loading.
set -euo pipefail

PRED="${1:-data/processed/llm_predictions_full_v2.json}"
EMBED_FLAG=${EMBED_FLAG-"--no-embed"}

echo "== 1/4 Cleaning extractions =="
python src/extraction/clean_extractions.py --pred "$PRED"

echo "== 2/4 Entity resolution =="
python src/resolution/resolve_entities.py $EMBED_FLAG

echo "== 3/4 Loading the graph into Neo4j (reset) =="
echo yes | python src/graph/load_graph.py --reset

echo "== 4/4 Graph analytics =="
python src/analytics/analytics.py

echo
echo "Pipeline finished. Check that every row of the load_graph table said OK."