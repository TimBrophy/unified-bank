# Demo Plan: Unified Bank — FSI Platform Consolidation

**Created**: 2026-08-24  
**Status**: Planning complete — ready for build

---

## Interview Output Contract

**Audience**: Platform owners and technical decision-makers in FSI evaluating Elastic for platform consolidation — they already run observability tooling and AML/fraud detection systems.

**Positioning**: Augment, not replace. The existing fraud detection system generates alerts; Elastic provides the investigation intelligence, unified analytics, and observability layer on top of it. One platform, two use cases their teams currently pay separate vendors for.

**Top 3 wow moments**:
1. Trigger a live fraud scenario → watch it surface simultaneously in the Kibana AML analytics dashboard AND the observability service map. Same platform, both signals at once.
2. The Agent Builder fraud analyst synthesises an investigation summary from correlated data in seconds — what previously required an analyst pivoting across multiple siloed systems.
3. Navigate from an AML alert → into the APM service map showing the upstream fraud detection gateway's health → back to analytics. One Elasticsearch deployment, two completely different use cases, zero context switching.

**Main demo paths**:

1. **AML Investigation path**: Open the React fraud UI → browse alert queue (legacy experience, no AI) → open a case → pivot to Kibana → AML analytics dashboard → open Agent Builder fraud analyst → ask it to investigate the case
2. **Platform breadth path**: Kibana service map → banking microservices topology → trigger service interruption scenario → watch APM surface the degradation → correlate with alert volume spike in the AML dashboard
3. **Live fraud scenario path**: Trigger fraud scenario from demo controls → alert volume spikes in Kibana dashboard → Agent Builder fraud analyst surfaces the emerging pattern

**Minimum bar if time runs short**: React fraud UI + Kibana AML analytics dashboard + Agent Builder fraud analyst with one demonstration query.

**Out of scope**: React app with embedded agent (future education project), Cloud Run deployment, external KYC as a standalone feature, auth on the fraud UI.

**Delivery**: Local Docker Compose, spin up on demand. Points at Elastic Cloud Serverless (Observability type).

---

## Architecture

### Elastic Cloud Serverless
- **Type**: Observability project (lights up APM, logs, metrics natively)
- **Provisioned**: via Cloud API using org-level EC key from `.secrets/cloud.env`
- **Indices**: `aml-alerts`, `kyc-profiles`, `aml-cases`
- **OTLP endpoint**: managed endpoint receives telemetry from OTel Collector → ECS conversion → APM/logs/metrics UI

### Docker Compose (local)
| Service | Purpose |
|---------|---------|
| `fraud-ui` | React demo-starter — legacy fraud investigation interface |
| `backend` | FastAPI — serves AML/KYC data, scenario controller API |
| `otel-collector` | Receives OTLP from microservices, routes to Elastic managed OTLP |
| `core-banking-api` | Python microservice, OTel-instrumented |
| `payment-processor` | Python microservice, OTel-instrumented |
| `card-auth-service` | Python microservice, OTel-instrumented |
| `customer-portal` | Python microservice, OTel-instrumented |
| `fraud-detection-gateway` | Python microservice — simulates the upstream AML detection system, generates alert feed |

### Scenario Controller
REST endpoints on the FastAPI backend:
- `POST /api/scenarios/fraud` — spikes transaction volume + generates a cluster of new AML alerts with correlated suspicious patterns
- `POST /api/scenarios/outage` — degrades payment-processor (high latency, elevated error rate)
- `POST /api/scenarios/reset` — returns all services to baseline

### React Fraud UI (the "before" state)
Two-panel layout:
- **Left**: Alert queue — data table, sortable by risk score/type/date, basic status filters
- **Centre**: Case detail — raw transaction data, triggering rule, entity info, manual escalation form
- **Demo controls button**: Accessible from header, triggers scenarios without breaking immersion
- Deliberately no AI synthesis, no cross-system correlation — this is what the audience recognises as today's reality

### Kibana (the "after" state — pre-configured)
- **AML Analytics dashboard**: Alert volume trends, risk tier distribution, disposition rates, entity heatmap — ES|QL powered
- **Observability**: APM service map, distributed traces through payment/auth flows, log search, error rate charts
- **Agent Builder — Fraud Analyst**: Specialist persona, tools: `index_search` on `aml-alerts`, `kyc-profiles`, `aml-cases`. System prompt: domain-fluent fraud investigator who explains exposure, cites indexed data, suggests disposition.

---

## Build Tasks

### Phase 1 — Infrastructure
- [ ] Provision Elastic Cloud Serverless Observability project via Cloud API; write ES URL + scoped API key to `backend/.env`
- [ ] Configure OTel Collector (`otel-collector-config.yaml`) to route to managed OTLP endpoint with correct auth headers
- [ ] Extend `docker-compose.yml` with banking microservices + OTel collector service

### Phase 2 — Data
- [ ] Generate AML alert dataset (100 records): alert type, entity, risk score, flagging rule, detection source, timestamp — as if exported from upstream system. Index to `aml-alerts`.
- [ ] Generate KYC profile dataset (50 records): entity type, risk tier, jurisdiction, EDD status, onboarding docs. Index to `kyc-profiles`.
- [ ] Generate AML case history (75 records): prior investigations, dispositions, SAR filings. Index to `aml-cases`.

### Phase 3 — Banking Microservices
- [ ] Build 5 lightweight Python OTel services (core-banking, payment-processor, card-auth, customer-portal, fraud-detection-gateway) — each generates realistic traffic patterns, traces, and logs
- [ ] Build traffic simulator that drives realistic load across services continuously
- [ ] Build scenario controller endpoints: fraud scenario (alert spike + transaction anomaly), service outage (payment-processor degradation), reset

### Phase 4 — Fraud Investigation UI
- [ ] Build alert queue page: EuiDataGrid or EuiBasicTable, risk score badge, sortable columns, status filter tabs (Unassigned / In Progress / Escalated)
- [ ] Build case detail panel: transaction timeline, triggering rule explanation, entity summary, manual escalation form (no AI)
- [ ] Add demo controls to header: scenario trigger buttons, subtle but accessible

### Phase 5 — Kibana Configuration
- [ ] Create AML Analytics dashboard via Kibana API: alert volume (ES|QL), risk distribution, disposition rate, entity heatmap
- [ ] Verify APM service map is populated and banking services appear correctly
- [ ] Save key Discover searches: high-risk alerts, recent escalations, gateway error correlation
- [ ] Create Agent Builder fraud analyst: `index_search` tools on all three indices, system prompt with banking/AML persona, test with representative queries

### Phase 6 — Demo Narrative
- [ ] Write Kibana walkthrough script: ordered narrative beats, specific dashboard panels, agent demo queries, scenario trigger points
- [ ] Capture baseline screenshots of all Kibana views for reference
- [ ] Document scenario trigger timing — when to fire fraud scenario for maximum impact

### Phase 7 — Stability & Verification
- [ ] All Docker services start cleanly with `docker compose up`
- [ ] Telemetry flowing: verify APM service map populated, traces visible, logs searchable
- [ ] All three demo paths walkthrough end-to-end without errors
- [ ] `./dev verify-template` passes, `npx tsc --noEmit` passes

---

## Setup Flow (for a new machine)

```bash
# 1. Store Cloud org API key
echo "EC_API_KEY=your-key" > .secrets/cloud.env

# 2. Provision serverless project + configure backend/.env
./setup.sh

# 3. Start everything
docker compose up

# 4. Load demo data
python backend/scripts/load_aml_data.py

# 5. Open fraud UI
open http://localhost:3000
# Kibana URL printed by setup.sh
```
