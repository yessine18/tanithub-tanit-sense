# TanitHub × Tanit-Sense — Agent Ecosystem & Skill Matrix

> **Scope:** Canonical registry and knowledge navigation graph connecting all specialized agent personas and domain skills within the TanitHub × Tanit-Sense demand-sensing ecosystem.  
> **Authority:** Principal Software Architect & CTO-level Technical Lead  
> **Graph Integrity:** Bi-directional link hub for Obsidian, GitHub, and local agent tooling.

---

## 1. Ecosystem Architecture & Navigation Graph

The Tanit-Sense engineering foundation divides responsibilities across **9 Specialized Agent Personas** powered by **13 Progressive-Disclosure Custom Skills**.

```mermaid
graph TD
    subgraph Agents ["Specialized Agent Personas (.agents/profiles/)"]
        PA["Principal Architect<br/>(principal_architect.md)"]
        BE["Backend Engineer<br/>(backend_engineer.md)"]
        DE["Data Engineer<br/>(data_engineer.md)"]
        MLE["Forecasting/ML Engineer<br/>(forecasting_ml_engineer.md)"]
        AIE["Agentic AI Engineer<br/>(agentic_ai_engineer.md)"]
        SE["Security Engineer<br/>(security_engineer.md)"]
        QA["QA Lead<br/>(qa_lead.md)"]
        SRE["DevOps/SRE Lead<br/>(devops_sre_lead.md)"]
        TW["Technical Writer<br/>(technical_writer.md)"]
    end

    subgraph Skills ["Custom Skill Catalogue (.agents/skills/)"]
        S_ARCH["tanit-sense-architecture-governance"]
        S_CTX["tanit-sense-project-context"]
        S_CHG["tanit-sense-change-management"]
        S_DOM["tanithub-domain-knowledge"]
        S_INT["tanithub-integration"]
        S_HITL["tanit-sense-human-approval"]
        S_RBAC["tanithub-actor-role-permissions"]
        S_SEC["tanit-sense-security-policy"]
        S_DQ["tanit-sense-data-quality"]
        S_STK["tanit-sense-stockout-awareness"]
        S_OPS["tanit-sense-deployment-operations"]
        S_FCST["tanit-sense-forecasting-policy"]
        S_ORCH["tanit-sense-agent-orchestration"]
    end

    PA --> S_ARCH
    PA --> S_CTX
    PA --> S_CHG
    PA --> S_DOM

    BE --> S_INT
    BE --> S_HITL
    BE --> S_RBAC
    BE --> S_SEC

    DE --> S_DQ
    DE --> S_STK
    DE --> S_DOM

    MLE --> S_FCST
    MLE --> S_STK
    MLE --> S_CTX

    AIE --> S_ORCH
    AIE --> S_HITL
    AIE --> S_CTX

    SE --> S_SEC
    SE --> S_RBAC

    QA --> S_FCST
    QA --> S_DQ
    QA --> S_SEC

    SRE --> S_OPS
    SRE --> S_SEC

    TW --> S_ARCH
    TW --> S_CTX
    TW --> S_DOM
```

---

## 2. Agent Personas Directory

| Agent Profile | Role Description | Primary Skills | Direct Link |
|---|---|---|---|
| **Principal Software Architect** | System boundaries, ADRs, lifecycle gates, technical governance | Architecture Governance, Project Context, Change Management, Domain Knowledge | [profiles/principal_architect.md](profiles/principal_architect.md) |
| **Backend & API Engineer** | FastAPI endpoints, SQLAlchemy ORM, Celery tasks, Redis locks | TanitHub Integration, Human Approval, RBAC Permissions, Security Policy | [profiles/backend_engineer.md](profiles/backend_engineer.md) |
| **Data Engineer & Ingestion Lead** | Intake manifests, Pydantic contracts, dé-censuration, synthetic data | Data Quality, Stockout Awareness, Domain Knowledge | [profiles/data_engineer.md](profiles/data_engineer.md) |
| **Forecasting & ML Engineer** | ADI/CV² taxonomy, Prophet+XGBoost ensemble, backtesting, MLflow | Forecasting Policy, Stockout Awareness, Project Context | [profiles/forecasting_ml_engineer.md](profiles/forecasting_ml_engineer.md) |
| **Agentic AI Engineer** | LangGraph state machine, DGX vLLM client, prompt engineering | Agent Orchestration, Human Approval, Project Context | [profiles/agentic_ai_engineer.md](profiles/agentic_ai_engineer.md) |
| **Security & Compliance Engineer** | Threat modeling, PostgreSQL RLS, OWASP mitigations, container hardening | Security Policy, RBAC Permissions | [profiles/security_engineer.md](profiles/security_engineer.md) |
| **QA & Quality Engineering Lead** | 16-category test suite, regression harnesses, CI verification gates | Forecasting Policy, Data Quality, Security Policy | [profiles/qa_lead.md](profiles/qa_lead.md) |
| **DevOps & Site Reliability Engineer (SRE)** | Docker Compose, WireGuard VPN, Prometheus/Grafana, backup/restore | Deployment Operations, Security Policy | [profiles/devops_sre_lead.md](profiles/devops_sre_lead.md) |
| **Technical Writer & Reviewer** | API documentation, runbooks, changelogs, architecture diagrams | Architecture Governance, Project Context, Domain Knowledge | [profiles/technical_writer.md](profiles/technical_writer.md) |

---

## 3. Custom Skills Catalogue

| Skill Name | Functional Capability | Authorized Agent Personas | Skill Location |
|---|---|---|---|
| `tanit-sense-agent-orchestration` | LangGraph state graph, deterministic vs. LLM node separation, tool contracts | [Agentic AI Engineer](profiles/agentic_ai_engineer.md) | [skills/tanit-sense-agent-orchestration/SKILL.md](skills/tanit-sense-agent-orchestration/SKILL.md) |
| `tanit-sense-architecture-governance` | ADR lifecycle, source-of-truth precedence, assertion classification | [Principal Architect](profiles/principal_architect.md), [Technical Writer](profiles/technical_writer.md) | [skills/tanit-sense-architecture-governance/SKILL.md](skills/tanit-sense-architecture-governance/SKILL.md) |
| `tanit-sense-change-management` | 11-step change evaluation, approval, and execution procedure | [Principal Architect](profiles/principal_architect.md) | [skills/tanit-sense-change-management/SKILL.md](skills/tanit-sense-change-management/SKILL.md) |
| `tanit-sense-data-quality` | 4 canonical CSV contracts, SHA-256 watermarks, 48h freshness circuit breakers | [Data Engineer](profiles/data_engineer.md), [QA Lead](profiles/qa_lead.md) | [skills/tanit-sense-data-quality/SKILL.md](skills/tanit-sense-data-quality/SKILL.md) |
| `tanit-sense-deployment-operations` | Docker Compose production stack, WireGuard VPN, RPO/RTO backup runbooks | [DevOps/SRE Lead](profiles/devops_sre_lead.md) | [skills/tanit-sense-deployment-operations/SKILL.md](skills/tanit-sense-deployment-operations/SKILL.md) |
| `tanit-sense-forecasting-policy` | Syntetos-Boylan ADI/CV² classification, Prophet+XGBoost ensemble, backtesting | [Forecasting/ML Engineer](profiles/forecasting_ml_engineer.md), [QA Lead](profiles/qa_lead.md) | [skills/tanit-sense-forecasting-policy/SKILL.md](skills/tanit-sense-forecasting-policy/SKILL.md) |
| `tanit-sense-human-approval` | Omnichannel restock cards, manager feedback state machine, audit logs | [Agentic AI Engineer](profiles/agentic_ai_engineer.md), [Backend Engineer](profiles/backend_engineer.md) | [skills/tanit-sense-human-approval/SKILL.md](skills/tanit-sense-human-approval/SKILL.md) |
| `tanit-sense-project-context` | Architectural invariants, hardware topology (OVH CPU + DGX Spark), 9-step model | [Principal Architect](profiles/principal_architect.md), [Forecasting/ML](profiles/forecasting_ml_engineer.md), [Agentic AI](profiles/agentic_ai_engineer.md), [Technical Writer](profiles/technical_writer.md) | [skills/tanit-sense-project-context/SKILL.md](skills/tanit-sense-project-context/SKILL.md) |
| `tanit-sense-security-policy` | OWASP Top 10 mitigations, IDOR prevention, prompt-injection defense, non-root Docker | [Security Engineer](profiles/security_engineer.md), [Backend](profiles/backend_engineer.md), [DevOps](profiles/devops_sre_lead.md), [QA Lead](profiles/qa_lead.md) | [skills/tanit-sense-security-policy/SKILL.md](skills/tanit-sense-security-policy/SKILL.md) |
| `tanit-sense-stockout-awareness` | Latent demand dé-censuration (Poisson imputation), stockout detection | [Data Engineer](profiles/data_engineer.md), [Forecasting/ML Engineer](profiles/forecasting_ml_engineer.md) | [skills/tanit-sense-stockout-awareness/SKILL.md](skills/tanit-sense-stockout-awareness/SKILL.md) |
| `tanithub-actor-role-permissions` | Actor RBAC matrix, subscription tiers (Starter, Premium, Premium Tanithub), RLS | [Backend Engineer](profiles/backend_engineer.md), [Security Engineer](profiles/security_engineer.md) | [skills/tanithub-actor-role-permissions/SKILL.md](skills/tanithub-actor-role-permissions/SKILL.md) |
| `tanithub-domain-knowledge` | Commercial workflows, C1–C5 pricing coefficients, G. Flux (+3%), ZenLogistiques | [Principal Architect](profiles/principal_architect.md), [Data Engineer](profiles/data_engineer.md), [Technical Writer](profiles/technical_writer.md) | [skills/tanithub-domain-knowledge/SKILL.md](skills/tanithub-domain-knowledge/SKILL.md) |
| `tanithub-integration` | B2B marketplace API contracts, SHA-256 Redis idempotency locks, draft POs | [Backend Engineer](profiles/backend_engineer.md) | [skills/tanithub-integration/SKILL.md](skills/tanithub-integration/SKILL.md) |

---

## 4. Bi-Directional Linking Invariants
1. Every file in `profiles/` links directly to its required skills in `skills/<skill_name>/SKILL.md` using relative Markdown links.
2. Every skill in `skills/<skill_name>/SKILL.md` maintains an **Associated Agent Profiles** section linking back to the authorized agent personas in `profiles/`.
3. Every agent profile links to collaborating peer profiles under a **Collaborative Handoffs** section.
