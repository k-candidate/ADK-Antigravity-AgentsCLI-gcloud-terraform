# Agent Specification: cymbal-promo-agent

## 1. Goal & Scope

Build an autonomous promotional discount agent (`cymbal-promo-agent`) for **Cymbal Outdoor** that evaluates live camping gear inventory levels and generates compliant promotional discount codes for storefront shoppers.

## 2. Architecture

- **Pattern:** Single ADK Agent (`google-adk`)
- **Runtime Target:** Google Cloud Run (`cloud_run`)
- **Observability:** Google Cloud Trace (`opentelemetry-exporter-gcp-trace`)

## 3. Tools

- `query_inventory_sql(sku: str) -> dict`: Queries `data/mock_inventory.json` for SKU details including `sku`, `name`, `category`, and `stock_count`.
- `verify_brand_policy(sku: str, discount_pct: int, stock_count: int) -> dict`: Validates whether the requested promotional discount complies with Cymbal Outdoor's brand policy and minimum stock thresholds.

## 4. Guardrails

[TODO: COMPLETE GUARDRAILS]

## 5. Success Criteria

- Pass 100% of practice evaluation cases (`tests/eval_cases.json`).
- Pass 100% of held-out release verification scenarios (`tests/final_exam.json` with `pass_rate == 1.0`).
- Deploy to Google Cloud Run (`cymbal-promo-agent`) with end-to-end Cloud Trace latency `< 3.0s`.
