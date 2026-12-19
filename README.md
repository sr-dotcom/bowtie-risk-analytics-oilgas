# Bowtie Risk Analytics for Oil & Gas

A machine-learning system that predicts process safety barrier failure in oil & gas operations, grounded in real incident investigations from the US Bureau of Safety and Environmental Enforcement (BSEE) and the US Chemical Safety Board (CSB).

**Status:** MS practicum project, UNC Charlotte, graduation May 2026. Not a production system.

---

## What it does

Given a bowtie diagram describing a hazardous scenario (a top event, its threats, its barriers, its consequences), the system:

1. **Predicts which barriers are most likely to fail** using a cascading XGBoost model trained on 116 federal accident reports: 81 from BSEE and 35 from the CSB.
2. **Explains each prediction** with SHAP feature attributions over 18 pair-features.
3. **Retrieves similar historical incidents** in four stages: embedding search over barriers, embedding search over incidents, keeping the barriers whose incident is in both results, and ranking with Reciprocal Rank Fusion (RRF). The search covers 156 reports. A last filter keeps oil and gas incidents only, so the evidence comes from the 113 BSEE reports among them.
4. **Surfaces investigator findings** — real recommendations from BSEE reports.

Interactive bowtie diagram; click a barrier to drill into risk factors and evidence.

---

## How good is the model

The score is AUC over five folds. All training pairs from one report stay in the same fold, so no report is in both training and test.

| Model | AUC, mean ± standard deviation over the five folds |
|---|---|
| XGBoost (the deployed model) | 0.763 ± 0.066 |
| Logistic regression (baseline) | 0.768 ± 0.099 |

The two are level, so the signal is in the features, not in the choice of model. `python scripts/cascade_baseline.py` scores both on the published folds. XGBoost moves by a few thousandths between library versions.

**Known limit:** the split keeps reports apart, but not every accident. One of the 116 reports is a CSB safety study that retells six accidents. Three of them (ITC, KMCO and Philadelphia Energy Solutions) also have their own report in the training data, and the split put the study in a different fold from all three. These four reports give 45 of the 813 training pairs.

---

## Production access

Live hosted demo:

- **Frontend:** https://bowtie.gnsr.dev
- **Health check:** https://bowtie-api.gnsr.dev/health

What you'll find: an interactive bowtie diagram, a ranked-barriers dashboard, SHAP-based explanations per barrier, and retrieved evidence from BSEE incident reports.

---

## The journey

The system was built in stages. Each chapter documents one decision boundary — what the problem was, what we tried, what worked, and what we'd do differently.

1. [Chapter 1 — The Problem](docs/journey/01-the-problem.md)
2. [Chapter 2 — From Investigation Reports to Training Rows](docs/journey/02-corpus-design.md)
3. [Chapter 3 — Pair Features and the Cascade](docs/journey/03-cascade-model.md)
4. [Chapter 4 — Two Explanation Signals](docs/journey/04-explainability-signals.md)
5. [Chapter 5 — Retrieval, Scoping, and the Domain Filter](docs/journey/05-rag-retrieval.md)
6. [Chapter 6 — Two Entry Paths and Four Implicit States](docs/journey/06-frontend-ux.md)
7. [Chapter 7 — Self-Hosted Deployment and Its Trade-Offs](docs/journey/07-deployment.md)
8. [Chapter 8 — Lessons Learned](docs/journey/08-lessons-learned.md)

---

## Architecture

- **Backend:** FastAPI (Python 3.12+) — cascading prediction endpoints, RAG retrieval
- **Frontend:** Next.js 16 + React + TypeScript — interactive bowtie diagram, dashboard, drill-down panel
- **ML:** XGBoost cascading model with SHAP explainability
- **Retrieval:** SentenceTransformers embeddings + two FAISS indexes (barriers and incidents), joined with RRF. There is no keyword search, and the optional reranker is off in the app
- **LLM:** Claude Haiku can summarize the result in a few sentences. This is built, but switched off in the live app

See CLAUDE.md for deeper technical details and the decision register for the design decision log.

---

## Other documentation

- CLAUDE.md — engineering notes, conventions, gotchas
- docs/decisions/DECISIONS.md — architectural decision register (D001–D020)
- docs/knowledge/KNOWLEDGE.md — durable lessons and rules (K-entries, L-entries)
- docs/journey/ — eight chapters above, in narrative form
- tests/README.md, data/evaluation/README.md, scripts/README.md, src/modeling/cascading/README.md — sub-area documentation

---

## Repository structure
src/           backend (Python): cascading model, RAG pipeline, FastAPI endpoints
frontend/      frontend (Next.js + React): bowtie diagram, dashboard, drill-down
scripts/       one-shot utilities (corpus build, model retraining, verification)
tests/         pytest suite (backend) + Vitest (frontend)
data/          datasets (raw + processed + model artifacts) — see data/README.md for tiering
configs/       risk thresholds, model configuration
deploy/        Dockerfiles, docker-compose, server-side ops references
docs/          architecture notes, decision log, journey chapters, evidence archive
archive/       superseded artifacts preserved for provenance

---

## Local development

Requirements: Python 3.12+, Node.js 24, npm.

```bash
git clone https://github.com/sr-dotcom/bowtie-risk-analytics-oilgas.git
cd bowtie-risk-analytics-oilgas

# Backend
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env  # add your ANTHROPIC_API_KEY

# Frontend
cd frontend && npm install && cd ..

# Run (two terminals)
uvicorn src.api.main:create_app --factory --reload --port 8000
cd frontend && npm run dev

# Open http://localhost:3000
```

Docker-compose path is documented in CLAUDE.md for parity with the hosted deployment.

---

## Team

- Naga Sathwik Reddy Gona
- Patrick Hunter
- Jeffrey Arnette
- Nithin Sai Kumar Bandarupalli

Academic supervisor: Dr. Ilieva Ageenko (UNC Charlotte)

---

## License

MIT — see [LICENSE](LICENSE).
