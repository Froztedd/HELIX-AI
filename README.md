# HELIX: AI-Native Drug Repurposing Platform 🧬

**HELIX** is an AI-native drug repurposing platform redefining the search for existing drug candidates that can treat new diseases. It unifies high-performance graph-based protein network traversal with deep LLM-powered multi-agent analysis to evaluate drug efficacy, safety, and biomedical literature.

## ✨ The Vision

Traditional drug discovery takes decades and billions of dollars. Drug repurposing speeds this up by finding new uses for FDA-approved drugs. **HELIX** automates this by treating human biology as a vast interconnected graph.
Instead of manually sifting through millions of interactions, you type a disease name (e.g., "Alzheimer's Disease"), and instantly watch an animated swarm of intelligent agents search the human protein-protein interaction (PPI) network to discover convergence drug targets in less than 5 seconds. Then, an array of specialized AI agents structurally analyze the findings to output a clinical-grade medical report.

---

## 🏰 Architecture Overview

HELIX operates across a highly parallelized pipeline that combines retrieval and intelligent generation (Agentic RAG):

```mermaid
graph TD
    A[Disease Search] -->|Open Targets API| B(10-20 Seed Genes)
    B -->|UniProt IDs| C[Graph Swarm Engine: NetworkX PPI Graph]
    C -->|Biased Random Walks| D{Agent Convergence Detection}
    D -->|Top Proteins| E[DGIdb API: Map to FDA Drugs]
    E --> F[LLM Multi-Agent System]
    F --> |Analyze| G(Mechanism Agent)
    F --> |Analyze| H(Safety Agent)
    F --> |Analyze| I(Literature RAG Agent)
    G & H & I --> J[Synthesis Agent]
    J --> K((Final Ranked Drug Report \n Grade A-F))
```

### 1. Graph Swarm Engine (Candidate Retrieval)
A high-performance Python backend powered by **NetworkX** and **Asyncio**. It uses 50 parallel biased random walkers distributed across five biological logic channels. These walkers run simultaneously over the *STRING Database* (>20,000 human protein nodes, ~250,000 edges) to find convergence targets. The biological walkers map to:
*   **Topological Walkers:** Track combined scoring and prefer hub proteins (highly connected targets).
*   **Co-expression Walkers:** Track mRNA co-expression patterns.
*   **Evolutionary Walkers:** Track phylogenetic co-occurrence (conserved genes).
*   **Pathway Walkers:** Track curated pathway connections.
*   **Experimental Walkers:** Track lab-validated ground truths.

Once convergence is detected across multiple logic channels, the system cross-references these candidate proteins strictly with the **Drug-Gene Interaction Database (DGIdb)** to find previously FDA-approved interactions.

### 2. LangGraph Multi-Agent System (AI Analysis)
After rapid retrieval, the candidate proteins and their associated drugs are passed to a state-of-the-art multi-agent pipeline built with **LangGraph**. Four specialized LLM agents process the data deeply:
*   **Mechanism Analyst:** Utilizes Bio KB to logically deduce exactly *why* a specific drug mechanism might impact the disease.
*   **Safety Analyst:** Evaluates known toxicities, off-target interactions, and severe contraindications against the target demographic.
*   **Literature RAG Validator:** Searches real-time **PubMed E-Utilities**, fetching and embedding abstracts to validate the clinical hypothesis.
*   **Synthesis Agent:** Receives inputs from all three agents, detects contradictions, synthesizes the findings into a cohesive narrative, and outputs a final FDA-style grading (A through F). 

---

## 📊 Data Sources Utilized
*   **Open Targets Platform:** Used for disease-to-gene resolution based on GWAS, OMIM, and genetic associations.
*   **STRING v12.0:** The primary graph layer — the world's largest database of known/predicted protein-protein interactions.
*   **DGIdb (Drug-Gene Interaction Database):** A centralized lookup mapping genes to potential modulating FDA-approved drugs.
*   **UniProt API:** Accurate standardization of Ensembl and UniProt gene IDs.
*   **PubMed:** Live National Library of Medicine abstracts for Evidence Validation (RAG layer).

---

## 🛠️ Technology Stack
*   **Backend:** Python 3.12, FastAPI, NetworkX, Asyncio, Pandas
*   **AI Orchestration:** LangGraph, Anthropic Claude API / Google Gemini 2.5
*   **Frontend UI:** React, Vite, TypeScript, D3.js (Canvas-based force-directed animation)
*   **Live Data Transport:** WebSockets (for 60fps graph animations) & Server-Sent Events (SSE for streaming token generation)

---

## 🚀 Setup & Local Execution Guide

### Prerequisites
- **Python 3.12+**
- **Node.js & npm** (Tested on v20+)
- **API Key** from Google (Gemini) or Anthropic (Claude) to power the generative AI analysts.

### 1. Clone the Repository
```bash
git clone https://github.com/Froztedd/HELIX.git
cd HELIX
```

### 2. Backend Setup
Create your virtual environment, activate it, and install all Python dependencies.
```bash
python -m venv .venv

# On Mac/Linux:
source .venv/bin/activate
# On Windows:
# .venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Generate Environment Variables
Copy over the placeholder environment file and edit it to include your LLM API Keys (Gemini/Claude).
```bash
cp .env.example .env
```
*(Open `.env` and add your required keys).*

### 4. Download and Prepare Datasets (Crucial Step)
HELIX requires local graph initialization to function at sub-second speeds. First, download the raw graph datasets (STRING/DGIdb). Second, preprocess the graphs into memory-optimized Parquet files.
```bash
# Downloads STRING and DGIdb files into the /data/ folder
python -m helix.scripts.download_data --data-dir data/

# Compiles and optimizes the Graph configurations (reduces 2GB -> fast load times)
python -m helix.scripts.preprocess --data-dir data/
```

### 5. Frontend Setup
In a new terminal window (or split screen), navigate to the `frontend/` directory and install the React dependencies.
```bash
cd frontend
npm install
```

### 6. Run the Platform ⚡
Start both the backend server and frontend user interface simultaneously.

**Terminal 1: Start the Backend (FastAPI)**
```bash
# Ensure you are at the project root and your venv is activated
uvicorn helix.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2: Start the Frontend (Vite/React)**
```bash
cd frontend
npm run dev
```

**Access HELIX:**
*   Frontend Application: `http://localhost:5173`
*   Backend API Interface (Swagger UI): `http://localhost:8000/docs`

---
## 💡 Usage Example
1. Open the UI (`http://localhost:5173`).
2. Search for `"Alzheimer's Disease"` or `"Breast Cancer"` in the central bar.
3. Click **"Launch Swarm"**. Over 50 parallel agents will render and zip across the 20,000-node visual D3 network map searching for targets.
4. Once convergence finishes (targets glow), click **"Analyze with AI"**.
5. Watch in real-time as the mechanism, safety, and synthesis agents stream their clinical reasoning logs on the right side!

## 📜 Notice & Limitations
This system serves as an advanced *in-silico* hypothesis-generation tool. The medical grades (A-F), drug hypotheses, and textual safety interactions generated by the LLM agents **must require human expert and experimental/clinical validation**. It is intended strictly for research and exploration of advanced computational pharmacology patterns.
