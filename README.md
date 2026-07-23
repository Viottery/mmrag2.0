<div align="center">

# mmRAG2

**A content-boundary benchmark for multimodal Retrieval-Augmented Generation (RAG)**

从“能否答对”进一步追问：一个 RAG 系统能否先识别正确知识源，再检索可用证据，最后生成有依据的答案？

</div>

---

## ✨ Project at a glance

mmRAG2 is a paper/thesis companion benchmark for evaluating **routing-aware multimodal RAG** across heterogeneous knowledge sources: open-domain QA, science, finance, legal data, tables, charts, PDFs, document images, and graph-style resources.

Instead of treating every sample as an isolated QA item, mmRAG2 treats each dataset as a **content space** with its own topical, structural, and modality boundary. This makes it possible to evaluate whether a model understands *where evidence should come from* before it tries to retrieve or answer.

```text
User question
   ↓
Source routing
   ↓
Evidence retrieval
   ↓
Grounded generation
   ↓
Answer evaluation
```

## 🧭 What mmRAG2 helps you evaluate

| Capability | Question answered |
|---|---|
| Source routing | Can the system choose the right dataset or knowledge source from the query alone? |
| Retrieval | Can it find evidence that is actually usable for answering? |
| Generation | Can it answer faithfully using the retrieved evidence? |
| End-to-end RAG | Which router/retriever/generator combinations work best together? |
| Open-world routing | Can it handle unseen, growing, or candidate-conditioned source labels? |
| Multimodal robustness | What changes when text, tables, charts, PDFs, images, and graph-like data are mixed? |

## 📦 What is in this repository

| Area | Description | Main location |
|---|---|---|
| Dataset registry | 24 candidate datasets grouped by domain and modality | `configs/datasets.yaml` |
| Boundary specs | Versioned content-boundary and routing YAML files | `data/processed/boundaries/` |
| Query filtering | Two-stage selection for routeable and context-independent questions | `configs/query_context_independent_filtering_formal_complete_current.yaml` |
| Evaluation suites | Routing, retrieval, generation, RAG matrix, open-world routing, and RAG V2 | `experiments/` |
| Documentation | Project guide, reproducibility guide, methods, results, and audit notes | `docs/` |
| Data tooling | CLI and Python access layer for local artifacts | `scripts/mmrag_data.py`, `src/mmrag/data/` |

> Large raw datasets and generated outputs are intentionally not committed. They should be regenerated or obtained according to upstream dataset terms.

## 📊 Current audited snapshot

Local audit date: `2026-05-14`.

| Metric | Value |
|---|---:|
| Registered candidate datasets | 24 |
| Boundary/routing YAML specs | 29 |
| Formal sources after filtering | 17 |
| Candidate queries entering stage 2 | 448,974 |
| Query clusters | 12,010 |
| Selected benchmark queries | 9,435 |
| LLM judgments recorded during filtering | 19,924 |

The audited local workspace also contained large generated assets: about `342G` under `data/raw/`, `5.9G` under `data/processed/`, and `15G` under `outputs/`. These are runtime artifacts, not lightweight source files.

## 🗂 Repository layout

```text
configs/                   Dataset registry and experiment/filtering configs
data/processed/boundaries/ Small versioned boundary specs; large data is ignored
docs/                      Main documentation hub
experiments/               Paper evaluation suites and open-router experiments
outputs/                   Local generated results, ignored by git
scripts/                   Data, filtering, evaluation, rendering, and audit commands
src/mmrag/                 Python package for registry, access, filtering, and evaluation
README_data_prep.md        Data preparation guide
```

## 🚀 Quick start

### 1. Install

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -e .
python3 -m pip install -r requirements.txt
```

Conda users can use `environment.yml` instead.

### 2. Configure optional API access

LLM-backed filtering, generation, and judging use OpenAI-compatible chat endpoints.

```bash
cp .env.example .env
# Fill OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL, and related variables.
```

Do not commit `.env`.

### 3. Inspect local data status

```bash
python3 scripts/mmrag_data.py doctor
python3 scripts/mmrag_data.py list
python3 scripts/mmrag_data.py audit
```

### 4. Run a lightweight experiment check

```bash
sh scripts/paper_eval_v1/smoke_test_all.sh
```

### 5. Run larger suites when data and APIs are ready

```bash
SEEDS="42 43 44" SAMPLE_PER_SOURCE=250 MAX_SOURCES=0 \
  sh scripts/paper_eval_v1/run_full_all.sh outputs/paper_eval_v1_full

sh scripts/paper_eval_v1/run_open_world_all.sh

SAMPLE_PER_SOURCE=80 MAX_SOURCES=6 sh scripts/paper_eval_v2/run_rag_v2_shard_1.sh
```

Read `docs/REPRODUCIBILITY.md` before launching expensive or API-backed runs.

## 🧩 Dataset scope

| Group | Example datasets | Typical evidence |
|---|---|---|
| Wiki / open-domain | `natural_questions`, `wikitablequestions`, `lc_quad_2`, `qald_9_plus` | text, tables, graph-style QA |
| Science / biomedical | `bioasq`, `scifact`, `scirgen_geo`, `scidqa`, `chemlit_qa` | papers, scientific facts, tables |
| Finance | `omnieval`, `finragbench_v`, `fintextqa` | reports, tables, charts, PDFs |
| Legal | `open_australian_legal_qa`, `barexam_qa`, `housing_qa`, `lexrag`, `legalbench_rag` | statutes, cases, legal QA |
| PDF / multimodal | `spiqa`, `pdf_mvqa`, `scigraphqa`, `chartqa`, `docvqa`, `dochop_qa`, `mrag_bench` | PDFs, document images, charts, mixed media |

## 🧪 Experiment families

| Suite | User-facing question | Start here |
|---|---|---|
| E0 | Are selected records traceable and usable? | `experiments/paper_eval_v1/E0_data_audit/` |
| E1-E4 | Does filtering improve routeability and controllable routing risk? | `experiments/paper_eval_v1/` |
| E5-E6 | What happens under cross-domain or cross-modal mixtures? | `experiments/paper_eval_v1/` |
| E7-E10 | How do retrievers, generators, and full RAG pipelines behave? | `experiments/paper_eval_v1/` |
| E11-E12 | How reliable are evaluators and what errors dominate? | `experiments/paper_eval_v1/` |
| E17-E20 | How does candidate-conditioned open-world routing behave? | `experiments/paper_eval_v1/` |
| RAG V2 | How does stricter text-only RAG perform with forced-answer prompts? | `docs/PAPER_EVAL_RAG_V2_EXECUTION_GUIDE.md` |

## ✅ Current takeaways

The audited local synthesis supports these high-level observations:

1. Two-stage query filtering improves query-only routeability.
2. `tfidf_svm` is a strong and stable routing baseline.
3. Cross-domain and cross-modal mixtures reveal failure modes hidden by single-domain tests.
4. End-to-end RAG quality is shaped by retrieval coverage, document usability, and strict lexical metrics.
5. LLM-as-Judge often credits semantically valid answers that EM/F1 undercount.
6. Open-world routing remains difficult, while profile-aware bi-encoders are a promising direction.

Regenerate results if datasets, prompts, model endpoints, or filtering thresholds change.

## 📚 Where to read next

| Goal | Document |
|---|---|
| Navigate all docs | `docs/README.md` |
| Reproduce the artifact | `docs/REPRODUCIBILITY.md` |
| Prepare or inspect datasets | `README_data_prep.md` |
| Understand current results | `docs/PAPER_EVAL_RESULTS_SYNTHESIS_2026-05-13.md` |
| Check release readiness | `docs/PROJECT_STATUS.md` |
