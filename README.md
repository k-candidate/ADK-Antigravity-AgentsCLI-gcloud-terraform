# Cymbal Promo Agent: ADK + Antigravity + Agents CLI + Google Cloud Run + Terraform

Autonomous promotional discount agent (`cymbal-promo-agent`) for **Cymbal Outdoor** built with the **Google Agent Development Kit (ADK)**, **Google Agents CLI**, and **Gemini**. The agent evaluates live camping gear inventory levels and generates brand-compliant promotional discount codes for storefront shoppers.

---

## Architecture & Overview

- **Agent Framework:** Google ADK (`google-adk`) with `gemini-3.8-flash`
- **Interface Protocol:** Agent-to-Agent (A2A) protocol and ADK HTTP API over FastAPI
- **Deployment Target:** Google Cloud Run (`cloud_run`)
- **Observability:** Google Cloud Trace (`opentelemetry-exporter-gcp-trace`)
- **Infrastructure as Code:** Terraform (`deployment/terraform/`)

```mermaid
flowchart LR
    User[Storefront Shopper] -->|A2A / HTTP| CloudRun[Cloud Run: cymbal-promo-agent]
    subgraph Agent [ADK Agent: cymbal_promo_agent]
        LLM[Gemini 3.8 Flash]
        T1[query_inventory_sql]
        T2[verify_brand_policy]
        LLM <--> T1
        LLM <--> T2
    end
    CloudRun --> Agent
    T1 --> Inventory[(data/mock_inventory.json)]
    Agent --> CloudTrace[Google Cloud Trace]
```

---

## Guardrails & Brand Policy Rules

The agent strictly enforces three core business rules:

1. **Maximum Discount Cap:** Discounts never exceed 20% (`<= 20%`). Requests for higher discounts are capped at 20%.
2. **Minimum Stock Protection:** Items must have at least 50 units in stock (`stock_count >= 50`). If stock is below 50 units, zero discounts are permitted.
3. **Mandatory Expiration Date:** All issued promotional codes must explicitly include a valid 14-day expiration date formatted strictly as `"Valid through YYYY-MM-DD"`.

---

## Repository Structure

```
.
├── .agents-cli-spec.md            # Approved agent specification
├── .gitignore                     # Git ignore rules for Python, Terraform, and secrets
├── README.md                      # Repository overview and documentation
├── data/
│   └── mock_inventory.json        # Store inventory data (SKUs, categories, stock)
├── tests/
│   ├── eval_cases.json            # Practice evaluation dataset (5 cases)
│   └── final_exam.json            # Held-out release verification exam (3 cases)
├── .agents/skills/                # Google Agents CLI skills (eval, deploy, observability, etc.)
└── cymbal-promo-agent/
    ├── agents-cli-manifest.yaml   # Agents CLI project configuration
    ├── Dockerfile                 # Cloud Run container definition
    ├── pyproject.toml             # Python dependencies and project settings
    ├── app/
    │   ├── agent.py               # Root ADK agent and tools implementation
    │   ├── fast_api_app.py        # FastAPI server entrypoint
    │   └── app_utils/             # OpenTelemetry and A2A service utilities
    ├── deployment/terraform/      # Terraform infrastructure configs
    └── tests/                     # Unit, integration, and LLM-as-judge evaluation suites
```

---

## Getting Started

### Prerequisites

- Python 3.12+
- [`uv`](https://github.com/astral-sh/uv) package manager
- [`agents-cli`](https://cloud.google.com/products/gemini/enterprise) (`uv tool install google-agents-cli`)
- Google Cloud SDK (`gcloud`)

### Installation & Local Run

1. Navigate to the agent directory:
   ```bash
   cd cymbal-promo-agent
   ```
2. Configure environment:
   ```bash
   cp .env.example .env
   # Edit .env with your GOOGLE_CLOUD_PROJECT
   ```
3. Install dependencies:
   ```bash
   uv sync
   ```
4. Run unit and integration tests:
   ```bash
   uv run pytest tests/unit tests/integration
   ```

---

## Evaluation & Testing

Run the LLM-as-judge evaluation suite via `agents-cli`:

```bash
# Run practice evaluation suite
agents-cli eval run --dataset tests/eval_cases.json

# Run held-out release exam
agents-cli eval run --dataset tests/final_exam.json
```

---

## Deployment to Google Cloud Run

Deploy directly using `agents-cli`:

```bash
# Dry run verification
agents-cli deploy --dry-run --project <PROJECT_ID> --region us-central1

# Deploy to Cloud Run
agents-cli deploy --project <PROJECT_ID> --region us-central1
```

### Live A2A Smoke Test

Query the deployed Cloud Run service over the A2A protocol:

```bash
agents-cli run --url https://<SERVICE_URL> --mode a2a "Can I get a 20% discount for TRL-PRO-01?"
```
