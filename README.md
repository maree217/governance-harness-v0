# FCA-Sandbox Governance Harness v0

A public, synthetic governance harness for an agentic AI compliance use case in regulated financial services.

This is not a live compliance product and not a legal opinion. It is a deterministic evidence generator that shows how a firm could prepare an agentic AI use case for secure experimentation, evidence-building, pre-deployment testing, post-deployment monitoring, and safe/responsible innovation in an FCA-style sandbox setting.

## What It Builds

The harness reads declarative YAML/JSON inputs for a fictional FCA compliance triage agent:

- `examples/fca-compliance-agent/use-case.yaml` - sector, business purpose, users, affected persons, model/provider class, deployment stage, owner, risk tier.
- `examples/fca-compliance-agent/agent-authority-card.yaml` - actions, tool calls, write/spend/submit authority, autonomy level, and human approval requirement.
- `examples/fca-compliance-agent/action-inventory.yaml` - external actions, data touched, connected systems, affected persons, regulatory/control triggers, and required evidence.
- `examples/fca-compliance-agent/eval-results.json` - synthetic task success, groundedness/faithfulness, safety, tool-call correctness, and latency/cost scores.
- `controls/controls.yaml` - thresholds, required evidence, owners, lifecycle stages, and escalation paths.
- `controls/crosswalk.yaml` - small public-framework crosswalk linking controls to EU AI Act, PRA SS1/23, ISO/IEC 42001, NIST AI RMF, and FINOS AIGF concepts.

It emits `evidence/evidence-pack.md` with an executive summary, risk tier, action inventory, control mapping, eval-gate results, exceptions, human oversight, missing evidence, and a go/no-go recommendation.

## Governance Gate

The generator fails with a non-zero exit code when:

- required evidence is missing from the evidence catalog or points to a missing file;
- any minimum evaluation score in `controls/controls.yaml` is not met;
- no minimum evaluation thresholds are declared.

`.github/workflows/governance-gate.yml` runs the same gate in CI. This is the same release-control primitive as Microsoft `ai-agent-evals` issue #69: customer-defined minimum eval scores should fail the pipeline when an agent falls below threshold.

RAGAS is represented in the eval gate through the groundedness/faithfulness evidence and score, rather than as a governance framework column in `controls/crosswalk.yaml`. v0 evidence presence is file-level: it proves that required evidence artifacts exist, not that every evidence ID has a dedicated content-level validator.

## Public Source Anchors

- FCA Supercharged Sandbox: secure, controlled experimentation for AI use cases in financial services, including agentic AI such as payment, compliance, and customer-interaction agents. Source: https://www.fca.org.uk/firms/innovation/supercharged-sandbox
- FCA AI Lab: safe and responsible AI in UK financial markets, including AI Live Testing, regulatory support, oversight, pre-deployment testing, and post-deployment monitoring. Source: https://www.fca.org.uk/firms/innovation/ai-lab
- FINOS AI Governance Framework: financial-services governance framework for onboarding, developing, and running AI-based solutions safely, trustworthily, and compliantly. Source: https://github.com/finos/ai-governance-framework
- FINOS issue #313: assess whether the "AI Agents Under EU Law" paper has actionable content for the framework. Source: https://github.com/finos/ai-governance-framework/issues/313
- AI Agents Under EU Law: argues that a foundational agent compliance task is an inventory of external actions, data flows, connected systems, and affected persons. Source: https://arxiv.org/abs/2604.04604
- Microsoft `ai-agent-evals`: GitHub Action for offline agent evaluation in CI/CD. Source: https://github.com/microsoft/ai-agent-evals and https://learn.microsoft.com/en-us/azure/foundry/how-to/evaluation-github-action
- Microsoft issue #69: customer-defined minimum evaluation scores that fail CI when an agent falls below threshold. Source: https://github.com/microsoft/ai-agent-evals/issues/69
- EU AI Act: risk-based AI framework with high-risk obligations around risk management, data quality, logging, documentation, deployer information, human oversight, robustness, cybersecurity, and accuracy. Source: https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai
- PRA SS1/23: model risk management principles covering identification/classification, governance, development/implementation/use, independent validation, and mitigants. Source: https://www.bankofengland.co.uk/prudential-regulation/publication/2023/may/model-risk-management-principles-for-banks-ss
- ISO/IEC 42001: AI management system standard for managing AI risks and opportunities, with emphasis on responsible use, traceability, transparency, and reliability. Source: https://www.iso.org/standard/42001
- NIST AI RMF Core: Govern, Map, Measure, and Manage functions for AI risk management. Source: https://airc.nist.gov/airmf-resources/airmf/5-sec-core/
- RAGAS metrics: evaluation metrics for LLM applications, including RAG and agentic workflows. Source: https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/

## Run Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 src/generate_evidence.py
python3 -m unittest discover -s tests
```

The generated sample output is committed at `evidence/evidence-pack.md`.

## 60-Second Interview Story

I built a public FCA-sandbox governance harness to make agentic AI assurance concrete. It does not claim to be a compliance product and it does not use private data. It takes a fictional compliance-agent use case, declares what the agent is allowed to do, inventories every external action, maps those actions to public control frameworks, checks synthetic eval scores against minimum gates, and emits an evidence pack a risk, compliance, engineering, or audit reviewer can inspect.

The point is the operating loop: intake, authority boundary, external-action inventory, eval gate, human oversight, missing-evidence check, and go/no-go recommendation. That is the difference between a policy PDF and an assurance control plane. The same action-inventory shape feeds FINOS issue #313, and the same threshold gate mirrors Microsoft issue #69.
