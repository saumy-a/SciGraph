# Failure examples: llm_predictions_gold_v1.json

## 2005.11401v4: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks

- MISSED: 'knowledge-intensive NLP tasks' (Task)
- EXTRA: 'parametric seq2seq models' (Method)
- EXTRA: 'task-specific retrieve-and-extract architectures' (Method)
- MISSED REL: (RAG) -USED_FOR-> (knowledge-intensive NLP tasks)
- EXTRA REL: (RAG) -IMPROVES-> (parametric seq2seq models)
- EXTRA REL: (RAG) -IMPROVES-> (task-specific retrieve-and-extract architectures)

## 2102.04643v1: Efficient Retrieval Augmented Generation from Unstructured Knowledge for Task-Oriented Dialog

- MISSED: 'task-oriented dialog' (Task)
- EXTRA: 'Task-oriented Conversational Modeling with Unstructured Knowledge Access' (Task)
- MISSED REL: (Retrieval Augmented Generation) -USED_FOR-> (task-oriented dialog)
- MISSED REL: (Dense Knowledge Retrieval) -USED_FOR-> (task-oriented dialog)
- EXTRA REL: (Dense Knowledge Retrieval) -USED_FOR-> (Task-oriented Conversational Modeling with Unstructured Knowledge Access)
- EXTRA REL: (Retrieval Augmented Generation) -USED_FOR-> (Task-oriented Conversational Modeling with Unstructured Knowledge Access)

## 2204.03985v2: KGI: An Integrated Framework for Knowledge Intensive Language Tasks

- MISSED: 'retrieval augmented generation' (Method)
- MISSED: 'knowledge-intensive language tasks' (Task)
- MISSED: 'accuracy' (Metric)
- MISSED REL: (retrieval augmented generation) -USED_FOR-> (knowledge-intensive language tasks)
- MISSED REL: (retrieval augmented generation) -USED_FOR-> (slot filling)
- MISSED REL: (retrieval augmented generation) -USED_FOR-> (open domain question answering)
- MISSED REL: (retrieval augmented generation) -USED_FOR-> (dialogue)
- MISSED REL: (retrieval augmented generation) -USED_FOR-> (fact-checking)

## 2305.15344v1: Learning Answer Generation using Supervision from Automatic Question Answering Evaluators

- MISSED: 'AS2' (Method)
- MISSED: 'GenQA' (Method)
- MISSED: 'answering accuracy' (Metric)
- EXTRA: 'Answer Sentence Selection (AS2)' (Method)
- EXTRA: 'Generation-based QA (GenQA)' (Method)
- EXTRA: 'Generation-based QA' (Task)
- MISSED REL: (GenQA) -IMPROVES-> (AS2)
- EXTRA REL: (Answer Sentence Selection (AS2)) -USED_FOR-> (sentence-level extractive QA)
- EXTRA REL: (Generation-based QA (GenQA)) -USED_FOR-> (Generation-based QA)

## 2403.04317v2: Online Adaptation of Language Models with a Memory of Amortized Contexts

- MISSED: 'MAC' (Method)
- MISSED: 'RAGs' (Method)
- MISSED: 'online learning' (Task)
- MISSED: 'online adaptation' (Task)
- EXTRA: 'Memory of Amortized Contexts (MAC)' (Method)
- EXTRA: 'retrieval augmented generations (RAGs)' (Method)
- MISSED REL: (MAC) -USED_FOR-> (online adaptation)
- EXTRA REL: (Memory of Amortized Contexts (MAC)) -IMPROVES-> (retrieval augmented generations (RAGs))

## 2506.17644v1: Measuring and Augmenting Large Language Models for Solving Capture-the-Flag Challenges

- MISSED: 'RAG' (Method)
- MISSED: 'CTF challenge solving' (Task)
- MISSED: 'CTF problem-solving' (Task)
- EXTRA: 'Retrieval Augmented Generation (RAG)' (Method)
- EXTRA: 'Capture-the-Flag (CTF) competitions' (Task)
- EXTRA: 'AIxCC competition' (Dataset)
- EXTRA: 'picoCTF2024' (Dataset)
- MISSED REL: (CTFAgent) -USED_FOR-> (CTF problem-solving)
- EXTRA REL: (CTFAgent) -USED_FOR-> (Capture-the-Flag (CTF) competitions)
- EXTRA REL: (CTFAgent) -EVALUATED_ON-> (picoCTF2024)

## 2611.39967v1: ViBES: Learning Budgeted Multimodal Evidence Selection for Agentic Reasoning

- MISSED: 'answer accuracy' (Metric)
- MISSED: 'AUROC' (Metric)
- EXTRA: 'average answer accuracy' (Metric)
- EXTRA: 'trajectory-level correctness-discrimination AUROC' (Metric)
- EXTRA REL: (ViBES-Lens) -USED_FOR-> (evidence-grounded reasoning)

## 2104.08610v1: Zero-shot Slot Filling with DPR and RAG

- MISSED: 'RAG' (Method)
- MISSED: 'KGI0' (Method)
- MISSED: 'automatic knowledge base population' (Task)
- MISSED: 'KILT' (Dataset)
- MISSED: 'zsRE' (Dataset)
- EXTRA: 'Retrieval Augmented Generation (RAG)' (Method)
- EXTRA: 'KGI0 system' (Method)
- EXTRA: 'knowledge base population' (Task)
- EXTRA: 'KILT benchmark' (Dataset)
- EXTRA: 'zsRE dataset' (Dataset)
- MISSED REL: (RAG) -USED_FOR-> (slot filling)
- MISSED REL: (RAG) -EVALUATED_ON-> (KILT)
- MISSED REL: (KGI0) -USED_FOR-> (slot filling)
- MISSED REL: (KGI0) -EVALUATED_ON-> (KILT)
- MISSED REL: (KGI0) -EVALUATED_ON-> (T-REx)
- MISSED REL: (KGI0) -EVALUATED_ON-> (zsRE)
- EXTRA REL: (Retrieval Augmented Generation (RAG)) -USED_FOR-> (slot filling)
- EXTRA REL: (KGI0 system) -USED_FOR-> (slot filling)
- EXTRA REL: (Retrieval Augmented Generation (RAG)) -EVALUATED_ON-> (KILT benchmark)
- EXTRA REL: (KGI0 system) -EVALUATED_ON-> (T-REx)
- EXTRA REL: (KGI0 system) -EVALUATED_ON-> (zsRE dataset)
- EXTRA REL: (KGI0 system) -IMPROVES-> (Retrieval Augmented Generation (RAG))

## 2210.04873v2: CORE: A Retrieve-then-Edit Framework for Counterfactual Data Generation

- MISSED: 'CORE' (Method)
- MISSED: 'CDA' (Method)
- EXTRA: 'COunterfactual Generation via Retrieval and Editing (CORE)' (Method)
- EXTRA: 'Counterfactual data augmentation (CDA)' (Method)
- MISSED REL: (CORE) -USED_FOR-> (natural language inference)
- MISSED REL: (CORE) -USED_FOR-> (sentiment analysis)
- EXTRA REL: (COunterfactual Generation via Retrieval and Editing (CORE)) -USED_FOR-> (natural language inference)
- EXTRA REL: (COunterfactual Generation via Retrieval and Editing (CORE)) -USED_FOR-> (sentiment analysis)

## 2311.04177v1: Enhancing LLM Intelligence with ARM-RAG: Auxiliary Rationale Memory for Retrieval Augmented Generation

- EXTRA: 'Retrieval Augmented Generation' (Method)

## 2501.14733v1: LLM as HPC Expert: Extending RAG Architecture for HPC Data

- MISSED: 'HyCE' (Method)
- MISSED: 'RAG' (Method)
- EXTRA: 'Hypothetical Command Embeddings (HyCE)' (Method)
- EXTRA: 'Retrieval-Augmented Generation (RAG)' (Method)

## 2508.05660v1: Open-Source Agentic Hybrid RAG Framework for Scientific Literature Review

- MISSED: 'DPO' (Method)
- MISSED: 'Context Recall' (Metric)
- MISSED: 'Faithfulness' (Metric)
- MISSED: 'Precision' (Metric)
- MISSED: 'Answer Relevance' (Metric)
- EXTRA: 'Hybrid Retrieval Augmented Generation (RAG)' (Method)
- EXTRA: 'Neo4j' (Method)
- EXTRA: 'FAISS' (Method)
- EXTRA: 'Instruction-Tuned Agent' (Method)
- EXTRA: 'Direct Preference Optimization (DPO)' (Method)
- EXTRA: 'scientific discovery' (Task)
- EXTRA REL: (Hybrid Retrieval Augmented Generation (RAG)) -USED_FOR-> (scientific discovery)
- EXTRA REL: (GraphRAG) -USED_FOR-> (scientific discovery)
- EXTRA REL: (VectorRAG) -USED_FOR-> (scientific discovery)
- EXTRA REL: (Instruction-Tuned Agent) -USED_FOR-> (scientific discovery)
- EXTRA REL: (Llama-3.3-70B) -USED_FOR-> (scientific discovery)
- EXTRA REL: (Direct Preference Optimization (DPO)) -USED_FOR-> (scientific discovery)

## 2612.01132v1: Mitigating Knowledge Conflicts in Retrieval-Augmented Generation via Inference-Time Representation Editing

- MISSED: 'CARE' (Method)
- MISSED: 'Question Answering' (Task)
- EXTRA: 'Conflict-Aware Representation Editing (CARE)' (Method)
- EXTRA: 'Retrieval-Augmented Generation (RAG)' (Method)
- EXTRA: 'Question Answering (QA)' (Task)
- MISSED REL: (CARE) -USED_FOR-> (Question Answering)
- EXTRA REL: (Conflict-Aware Representation Editing (CARE)) -USED_FOR-> (Question Answering (QA))

## 2112.08688v2: Evidentiality-guided Generation for Knowledge-Intensive NLP Tasks

- MISSED: 'Retrieval-augmented generation' (Method)
- MISSED: 'silver evidentiality mining' (Method)
- MISSED: 'knowledge-intensive NLP tasks' (Task)
- MISSED REL: (Retrieval-augmented generation) -USED_FOR-> (knowledge-intensive NLP tasks)
- MISSED REL: (Retrieval-augmented generation) -USED_FOR-> (open question answering)
- MISSED REL: (Retrieval-augmented generation) -USED_FOR-> (fact verification)
- EXTRA REL: (evidentiality-guided generator) -USED_FOR-> (open question answering)
- EXTRA REL: (evidentiality-guided generator) -USED_FOR-> (fact verification)

## 2209.14290v1: FiD-Light: Efficient and Effective Retrieval-Augmented Text Generation

- MISSED: 'text generation' (Task)
- MISSED: 'provenance retrieval' (Task)
- MISSED: 'knowledge intensive tasks' (Task)
- MISSED: 'query latency' (Metric)
- MISSED: 'top-ranked provenance precision' (Metric)
- MISSED REL: (FiD-Light) -USED_FOR-> (text generation)
- MISSED REL: (FiD-Light) -USED_FOR-> (provenance retrieval)

## 2310.09089v2: Qilin-Med: Multi-stage Knowledge Injection Advanced Medical Large Language Model

- MISSED: 'SFT' (Method)
- MISSED: 'DCPT' (Method)
- MISSED: 'DPO' (Method)
- MISSED: 'RAG' (Method)
- EXTRA: 'Domain-specific Continued Pre-training (DCPT)' (Method)
- EXTRA: 'Supervised Fine-tuning (SFT)' (Method)
- EXTRA: 'Direct Preference Optimization (DPO)' (Method)
- EXTRA: 'Retrieval Augmented Generation (RAG)' (Method)
- MISSED REL: (Baichuan-7B) -EVALUATED_ON-> (CMExam)
- MISSED REL: (Qilin-Med-RAG) -IMPROVES-> (Qilin-Med)

## 2406.11460v1: TRACE the Evidence: Constructing Knowledge-Grounded Reasoning Chains for Retrieval-Augmented Generation

- MISSED: 'multi-hop reasoning' (Task)
- EXTRA: 'KG Generator' (Method)
- EXTRA: 'Autoregressive Reasoning Chain Constructor' (Method)
- MISSED REL: (TRACE) -USED_FOR-> (multi-hop reasoning)

## 2505.17447v1: LeTS: Learning to Think-and-Search via Process-and-Outcome Reward Hybridization

- MISSED: 'RAG' (Method)
- EXTRA: 'outcome-supervised reinforcement learning' (Method)
- EXTRA: 'retrieval-augmented generation' (Task)
- EXTRA REL: (LeTS) -USED_FOR-> (retrieval-augmented generation)

## 2611.41053v1: A Multi-Layer Reference-Free Completeness Framework for Retrieval Tuning in ESG KPI Extraction

- MISSED: 'RAG' (Method)
- MISSED: 'response-level completeness' (Metric)
- MISSED: 'field-level completeness' (Metric)
- MISSED: 'disclosure-conditional completeness' (Metric)
- MISSED: 'output completeness' (Metric)
- MISSED: 'factual accuracy' (Metric)
- EXTRA: 'Retrieval-augmented generation (RAG)' (Method)
- EXTRA: 'multi-layer completeness framework' (Method)
- MISSED REL: (RAG) -USED_FOR-> (ESG KPI extraction)
- EXTRA REL: (Retrieval-augmented generation (RAG)) -USED_FOR-> (ESG KPI extraction)
- EXTRA REL: (multi-layer completeness framework) -USED_FOR-> (ESG KPI extraction)

## 2109.07263v2: End-to-End Learning of Flowchart Grounded Task-Oriented Dialogs

- MISSED: 'retrieval-augmented generation' (Method)
- MISSED: 'task-oriented dialogs' (Task)
- EXTRA: 'task-oriented dialogs (TOD)' (Task)
- MISSED REL: (FloNet) -USED_FOR-> (task-oriented dialogs)
- MISSED REL: (retrieval-augmented generation) -USED_FOR-> (task-oriented dialogs)
- EXTRA REL: (FloNet) -USED_FOR-> (task-oriented dialogs (TOD))
- EXTRA REL: (FloNet) -EVALUATED_ON-> (FloDial)
