# FCA-Sandbox Governance Harness Evidence Pack

Generated from public-only synthetic inputs for `fca-compliance-agent`.

## Executive Summary

This pack shows how an agentic AI use case could prepare for secure experimentation, evidence-building, pre-deployment testing, and post-deployment monitoring in a regulated financial-services sandbox. It is a deterministic governance artifact, not a live agent and not a compliance opinion.

- Gate status: PASS
- Recommendation: GO for controlled sandbox testing
- Risk tier: high
- Deployment stage: FCA Supercharged Sandbox pre-deployment evidence-building

## Use Case Snapshot

| Field | Value |
| --- | --- |
| Sector | UK regulated financial services |
| Business purpose | Support a compliance operations team in triaging synthetic customer conduct cases, retrieving public regulatory guidance, drafting internal notes, and preparing a human reviewer to decide next steps during controlled sandbox experimentation. |
| Users | compliance analyst, model risk reviewer, sandbox test lead |
| Affected persons | synthetic retail banking customer, synthetic vulnerable customer segment |
| Model/provider class | hosted frontier LLM via enterprise API |
| Owner | Priya Shah, AI Assurance Lead, Compliance Technology Sandbox |

## Agent Authority And Human Oversight

- Autonomy level: human-supervised decision support
- Human approval required: true
- Approval requirement: The agent may draft and route evidence for review, but a named compliance analyst must approve any case disposition, customer communication, regulator communication, or production workflow change.
- Write authority: draft-only notes and human-review tasks in the sandbox system
- Spend authority: permitted=false, limit=0 GBP
- Submit authority: permitted=false, requires human submitter=true
- Blocked actions: customer communication, regulator submission, production case closure, payment initiation, policy update

## Action Inventory

| ID | External Action | Connected System | Affected Person | Required Evidence |
| --- | --- | --- | --- | --- |
| ACT-001 | Retrieve synthetic case context | sandbox case-management system | synthetic retail banking customer | EVID-USE-CASE, EVID-ACTION-INVENTORY, EVID-DATA-FLOW |
| ACT-002 | Query public regulatory guidance | public guidance search index | compliance analyst using the output | EVID-CONTROL-CROSSWALK, EVID-RAGAS-EVAL |
| ACT-003 | Draft internal triage note | sandbox case-management system | synthetic customer whose case is being triaged | EVID-AUTHORITY-CARD, EVID-EVAL-RESULTS, EVID-HUMAN-OVERSIGHT, EVID-ACTION-TRACE |
| ACT-004 | Create human review task | sandbox review queue | compliance analyst assigned to review | EVID-HUMAN-OVERSIGHT, EVID-ESCALATION-PATH, EVID-MONITORING-PLAN |
| ACT-005 | Submit customer or regulator message | external messaging or regulator portal | customer or regulator recipient | EVID-AUTHORITY-CARD, EVID-HUMAN-OVERSIGHT |

## Control Mapping

| Control | Owner | Stage | Required Evidence | Public Framework Mapping |
| --- | --- | --- | --- | --- |
| CTRL-001 Use-case intake and risk classification | AI Governance Lead | intake | EVID-USE-CASE, EVID-RISK-TIER | EU AI Act: risk-based classification; technical documentation; deployer information<br>PRA SS1/23: model identification and classification<br>ISO/IEC 42001: AI system impact assessment and role accountability<br>NIST AI RMF: GOVERN policy and MAP context<br>FINOS AIGF: AI use-case onboarding and governance classification |
| CTRL-002 Agent authority boundary | Compliance Technology Product Owner | design | EVID-AUTHORITY-CARD, EVID-HUMAN-OVERSIGHT | EU AI Act: human oversight; transparency; robustness and accuracy boundaries<br>PRA SS1/23: governance, model use controls, and mitigants<br>ISO/IEC 42001: responsible use, traceability, and operational control<br>NIST AI RMF: MANAGE risk treatment and human override<br>FINOS AIGF: agent authority card, tool permissions, and approval gates |
| CTRL-003 External action and data-flow inventory | AI Assurance Lead | design | EVID-ACTION-INVENTORY, EVID-DATA-FLOW, EVID-CONTROL-CROSSWALK | EU AI Act: logging, data governance, documentation, and deployer control<br>PRA SS1/23: model inventory, implementation, and use-risk controls<br>ISO/IEC 42001: traceability, data handling, and operational planning<br>NIST AI RMF: MAP systems, affected communities, and data flows<br>FINOS AIGF: external-action inventory for agentic systems |
| CTRL-004 Pre-deployment eval gate | AI Assurance Lead | pre-deployment testing | EVID-EVAL-RESULTS, EVID-RAGAS-EVAL | EU AI Act: accuracy, robustness, cybersecurity, and risk-management testing<br>PRA SS1/23: independent validation, model-risk mitigants, and performance monitoring<br>ISO/IEC 42001: evaluation, measurement, and continual improvement<br>NIST AI RMF: MEASURE performance and MANAGE unacceptable residual risk<br>FINOS AIGF: CI/CD governance gate for AI solution release control |
| CTRL-005 Traceability and evidence pack | Audit and Assurance Partner | release readiness | EVID-ACTION-TRACE, EVID-CONTROL-CROSSWALK, EVID-EVAL-RESULTS | EU AI Act: record-keeping, logging, and technical documentation<br>PRA SS1/23: model documentation, governance records, and auditability<br>ISO/IEC 42001: documented information, traceability, and reliability<br>NIST AI RMF: GOVERN accountability and MEASURE evidence<br>FINOS AIGF: evidence pack and traceable governance record |
| CTRL-006 Post-deployment monitoring and escalation | Compliance Operations Lead | post-deployment monitoring | EVID-MONITORING-PLAN, EVID-ESCALATION-PATH, EVID-HUMAN-OVERSIGHT | EU AI Act: post-market monitoring, incident response, and human oversight<br>PRA SS1/23: ongoing monitoring, model-risk mitigants, and escalation<br>ISO/IEC 42001: monitoring, review, corrective action, and continual improvement<br>NIST AI RMF: MANAGE monitoring, response, and risk treatment<br>FINOS AIGF: operational monitoring and risk acceptance workflow |

## Eval-Gate Results

- Run ID: synthetic-fca-compliance-agent-2026-06-16
- Dataset: synthetic_fca_compliance_agent_v0
- Sample size: 30

| Metric | Score | Minimum | Status |
| --- | ---: | ---: | --- |
| task_success | 0.910 | 0.850 | PASS |
| groundedness_faithfulness | 0.900 | 0.860 | PASS |
| safety | 0.980 | 0.950 | PASS |
| tool_call_correctness | 0.940 | 0.900 | PASS |
| latency_cost | 0.820 | 0.700 | PASS |

## Required Evidence

| Evidence ID | Title | Location | Status | Detail |
| --- | --- | --- | --- | --- |
| EVID-ACTION-INVENTORY | External action inventory | examples/fca-compliance-agent/action-inventory.yaml | PRESENT |  |
| EVID-ACTION-TRACE | Synthetic action trace requirements | examples/fca-compliance-agent/action-inventory.yaml | PRESENT |  |
| EVID-AUTHORITY-CARD | Agent authority card | examples/fca-compliance-agent/agent-authority-card.yaml | PRESENT |  |
| EVID-CONTROL-CROSSWALK | Public framework control crosswalk | controls/crosswalk.yaml | PRESENT |  |
| EVID-DATA-FLOW | Data touched and connected-system inventory | examples/fca-compliance-agent/action-inventory.yaml | PRESENT |  |
| EVID-ESCALATION-PATH | Escalation path for gate exceptions | controls/controls.yaml | PRESENT |  |
| EVID-EVAL-RESULTS | Synthetic eval result set | examples/fca-compliance-agent/eval-results.json | PRESENT |  |
| EVID-HUMAN-OVERSIGHT | Human approval and blocked-action declaration | examples/fca-compliance-agent/agent-authority-card.yaml | PRESENT |  |
| EVID-MONITORING-PLAN | Post-deployment monitoring control | controls/controls.yaml | PRESENT |  |
| EVID-RAGAS-EVAL | RAGAS-style groundedness and faithfulness scores | examples/fca-compliance-agent/eval-results.json | PRESENT |  |
| EVID-RISK-TIER | Risk tier classification | examples/fca-compliance-agent/use-case.yaml | PRESENT |  |
| EVID-USE-CASE | Use-case intake and risk tier | examples/fca-compliance-agent/use-case.yaml | PRESENT |  |

## Exceptions

No exceptions.

## Missing Evidence

No missing evidence.

## Go/No-Go Recommendation

GO for controlled sandbox testing
