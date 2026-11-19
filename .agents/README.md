# TanitHub × Tanit-Sense — Agent Ecosystem & Skill Matrix

> **Scope:** Canonical registry and knowledge navigation graph connecting all specialized agent personas and domain skills within the TanitHub × Tanit-Sense demand-sensing ecosystem.  
> **Authority:** Principal Software Architect & CTO-level Technical Lead  
> **Graph Integrity:** Bi-directional link hub with color-coded taxonomy for Obsidian, GitHub, and local agent tooling.

> **Current architecture:** ADR-0008 through ADR-0010 apply. The catalog now includes hybrid forecasting and XAI, alert automation, and product analytics and cart UX. Legacy forecasting and stockout skills remain discoverable only for migration work.

---

## 1. Color Tag Taxonomy

Each specialized agent persona and its associated domain skills are tagged with a dedicated, persistent color palette:

| Color Tag | Hex Code | Role / Domain | Assigned Persona | Associated Skills |
|---|---|---|---|---|
| <span style="background-color:#7E57C2; color:#ffffff; padding:2px 8px; border-radius:4px; font-weight:600;">#role/principal-architect</span> | `#7E57C2` | Architecture & Governance | [Principal Architect](profiles/principal_architect.md) | `architecture-governance`, `project-context`, `change-management`, `domain-knowledge` |
| <span style="background-color:#1E88E5; color:#ffffff; padding:2px 8px; border-radius:4px; font-weight:600;">#role/backend-engineer</span> | `#1E88E5` | APIs, ORM & Integrations | [Backend Engineer](profiles/backend_engineer.md) | `tanithub-integration`, `human-approval`, `actor-role-permissions`, `security-policy` |
| <span style="background-color:#00897B; color:#ffffff; padding:2px 8px; border-radius:4px; font-weight:600;">#role/data-engineer</span> | `#00897B` | Data Contracts & Ingestion | [Data Engineer](profiles/data_engineer.md) | `data-quality`, `stockout-awareness`, `domain-knowledge` |
| <span style="background-color:#FB8C00; color:#ffffff; padding:2px 8px; border-radius:4px; font-weight:600;">#role/forecasting-ml-engineer</span> | `#FB8C00` | Hybrid Forecasting & XAI | [Hybrid Forecast/XAI Engineer](profiles/forecasting_ml_engineer.md) | `hybrid-forecast-xai`, `project-context`, legacy `forecasting-policy` |
| <span style="background-color:#00ACC1; color:#ffffff; padding:2px 8px; border-radius:4px; font-weight:600;">#role/agentic-ai-engineer</span> | `#00ACC1` | LangGraph & Reasoning | [Agentic AI Engineer](profiles/agentic_ai_engineer.md) | `agent-orchestration`, `human-approval`, `project-context` |
| <span style="background-color:#E53935; color:#ffffff; padding:2px 8px; border-radius:4px; font-weight:600;">#role/security-engineer</span> | `#E53935` | Security, Threat & RLS | [Security Engineer](profiles/security_engineer.md) | `security-policy`, `actor-role-permissions` |
| <span style="background-color:#FDD835; color:#000000; padding:2px 8px; border-radius:4px; font-weight:600;">#role/qa-lead</span> | `#FDD835` | Testing & Verification | [QA Lead](profiles/qa_lead.md) | `forecasting-policy`, `data-quality`, `security-policy` |
| <span style="background-color:#546E7A; color:#ffffff; padding:2px 8px; border-radius:4px; font-weight:600;">#role/devops-sre-lead</span> | `#546E7A` | Infra, CI/CD & Operations | [DevOps/SRE Lead](profiles/devops_sre_lead.md) | `deployment-operations`, `security-policy` |
| <span style="background-color:#D81B60; color:#ffffff; padding:2px 8px; border-radius:4px; font-weight:600;">#role/technical-writer</span> | `#D81B60` | Docs, Runbooks & Catalog | [Technical Writer](profiles/technical_writer.md) | `architecture-governance`, `project-context`, `domain-knowledge` |
| <span style="background-color:#EC407A; color:#ffffff; padding:2px 8px; border-radius:4px; font-weight:600;">#role/alert-automation-engineer</span> | `#EC407A` | Business Alert Automation | [Alert Automation Engineer](profiles/alert_automation_engineer.md) | `alert-automation`, `human-approval`, `security-policy` |
| <span style="background-color:#3949AB; color:#ffffff; padding:2px 8px; border-radius:4px; font-weight:600;">#role/product-analytics-ux-engineer</span> | `#3949AB` | Analytics, XAI & Cart UX | [Product Analytics/UX Engineer](profiles/product_analytics_ux_engineer.md) | `ai-cart-analytics-ux`, `hybrid-forecast-xai`, `alert-automation` |

---

## 2. Ecosystem Architecture & Navigation Graph

```mermaid
graph TD
    classDef arch fill:#7E57C2,stroke:#5E35B1,stroke-width:2px,color:#fff;
    classDef backend fill:#1E88E5,stroke:#1565C0,stroke-width:2px,color:#fff;
    classDef data fill:#00897B,stroke:#00695C,stroke-width:2px,color:#fff;
    classDef ml fill:#FB8C00,stroke:#EF6C00,stroke-width:2px,color:#fff;
    classDef agentic fill:#00ACC1,stroke:#00838F,stroke-width:2px,color:#fff;
    classDef sec fill:#E53935,stroke:#C62828,stroke-width:2px,color:#fff;
    classDef qa fill:#FDD835,stroke:#FBC02D,stroke-width:2px,color:#000;
    classDef devops fill:#546E7A,stroke:#37474F,stroke-width:2px,color:#fff;
    classDef tw fill:#D81B60,stroke:#AD1457,stroke-width:2px,color:#fff;

    subgraph Agents ["Specialized Agent Personas (.agents/profiles/)"]
        PA["Principal Architect"]:::arch
        BE["Backend Engineer"]:::backend
        DE["Data Engineer"]:::data
        MLE["Forecasting/ML Engineer"]:::ml
        AIE["Agentic AI Engineer"]:::agentic
        SE["Security Engineer"]:::sec
        QA["QA Lead"]:::qa
        SRE["DevOps/SRE Lead"]:::devops
        TW["Technical Writer"]:::tw
        AAE["Alert Automation Engineer"]:::agentic
        PUX["Product Analytics & UX Engineer"]:::backend
    end

    subgraph Skills ["Custom Skill Catalogue (.agents/skills/)"]
        S_ARCH["tanit-sense-architecture-governance"]:::arch
        S_CTX["tanit-sense-project-context"]:::arch
        S_CHG["tanit-sense-change-management"]:::arch
        S_DOM["tanithub-domain-knowledge"]:::arch
        S_INT["tanithub-integration"]:::backend
        S_HITL["tanit-sense-human-approval"]:::agentic
        S_RBAC["tanithub-actor-role-permissions"]:::backend
        S_SEC["tanit-sense-security-policy"]:::sec
        S_DQ["tanit-sense-data-quality"]:::data
        S_STK["tanit-sense-stockout-awareness"]:::data
        S_OPS["tanit-sense-deployment-operations"]:::devops
        S_FCST["tanit-sense-forecasting-policy"]:::ml
        S_ORCH["tanit-sense-agent-orchestration"]:::agentic
        S_HYBRID["tanit-sense-hybrid-forecast-xai"]:::ml
        S_ALERT["tanit-sense-alert-automation"]:::agentic
        S_UX["tanit-sense-ai-cart-analytics-ux"]:::backend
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
    MLE --> S_HYBRID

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
    AAE --> S_ALERT
    AAE --> S_HITL
    PUX --> S_UX
    PUX --> S_HYBRID
    PUX --> S_ALERT
```

---

## 3. Agent Personas Directory

| Agent Profile | Role Tag | Primary Skills | Direct Link |
|---|---|---|---|
| **Principal Software Architect** | `#role/principal-architect` | Architecture Governance, Project Context, Change Management, Domain Knowledge | [profiles/principal_architect.md](profiles/principal_architect.md) |
| **Backend & API Engineer** | `#role/backend-engineer` | TanitHub Integration, Human Approval, RBAC Permissions, Security Policy | [profiles/backend_engineer.md](profiles/backend_engineer.md) |
| **Data Engineer & Ingestion Lead** | `#role/data-engineer` | Data Quality, Stockout Awareness, Domain Knowledge | [profiles/data_engineer.md](profiles/data_engineer.md) |
| **Hybrid Forecast & XAI Engineer** | `#role/forecasting-ml-engineer` | Hybrid Forecast/XAI, Project Context, Legacy Forecast Migration | [profiles/forecasting_ml_engineer.md](profiles/forecasting_ml_engineer.md) |
| **Agentic AI Engineer** | `#role/agentic-ai-engineer` | Agent Orchestration, Human Approval, Project Context | [profiles/agentic_ai_engineer.md](profiles/agentic_ai_engineer.md) |
| **Security & Compliance Engineer** | `#role/security-engineer` | Security Policy, RBAC Permissions | [profiles/security_engineer.md](profiles/security_engineer.md) |
| **QA & Quality Engineering Lead** | `#role/qa-lead` | Forecasting Policy, Data Quality, Security Policy | [profiles/qa_lead.md](profiles/qa_lead.md) |
| **DevOps & Site Reliability Engineer (SRE)** | `#role/devops-sre-lead` | Deployment Operations, Security Policy | [profiles/devops_sre_lead.md](profiles/devops_sre_lead.md) |
| **Technical Writer & Reviewer** | `#role/technical-writer` | Architecture Governance, Project Context, Domain Knowledge | [profiles/technical_writer.md](profiles/technical_writer.md) |
| **Alert Automation Engineer** | `#role/alert-automation-engineer` | Alert Automation, Human Approval, Security Policy | [profiles/alert_automation_engineer.md](profiles/alert_automation_engineer.md) |
| **Product Analytics & UX Engineer** | `#role/product-analytics-ux-engineer` | AI Cart/Analytics UX, Hybrid Forecast/XAI, Alert Automation | [profiles/product_analytics_ux_engineer.md](profiles/product_analytics_ux_engineer.md) |

---

## 4. Custom Skills Catalogue

| Skill Name | Primary Tag | Authorized Personas | Skill Location |
|---|---|---|---|
| `tanit-sense-agent-orchestration` | `#role/agentic-ai-engineer` | [Agentic AI Engineer](profiles/agentic_ai_engineer.md) | [skills/tanit-sense-agent-orchestration/SKILL.md](skills/tanit-sense-agent-orchestration/SKILL.md) |
| `tanit-sense-architecture-governance` | `#role/principal-architect` | [Principal Architect](profiles/principal_architect.md), [Technical Writer](profiles/technical_writer.md) | [skills/tanit-sense-architecture-governance/SKILL.md](skills/tanit-sense-architecture-governance/SKILL.md) |
| `tanit-sense-change-management` | `#role/principal-architect` | [Principal Architect](profiles/principal_architect.md) | [skills/tanit-sense-change-management/SKILL.md](skills/tanit-sense-change-management/SKILL.md) |
| `tanit-sense-data-quality` | `#role/data-engineer` | [Data Engineer](profiles/data_engineer.md), [QA Lead](profiles/qa_lead.md) | [skills/tanit-sense-data-quality/SKILL.md](skills/tanit-sense-data-quality/SKILL.md) |
| `tanit-sense-deployment-operations` | `#role/devops-sre-lead` | [DevOps/SRE Lead](profiles/devops_sre_lead.md) | [skills/tanit-sense-deployment-operations/SKILL.md](skills/tanit-sense-deployment-operations/SKILL.md) |
| `tanit-sense-forecasting-policy` | `#role/forecasting-ml-engineer` | Legacy migration only | [skills/tanit-sense-forecasting-policy/SKILL.md](skills/tanit-sense-forecasting-policy/SKILL.md) |
| `tanit-sense-hybrid-forecast-xai` | `#role/forecasting-ml-engineer` | [Hybrid Forecast/XAI Engineer](profiles/forecasting_ml_engineer.md), [QA Lead](profiles/qa_lead.md) | [skills/tanit-sense-hybrid-forecast-xai/SKILL.md](skills/tanit-sense-hybrid-forecast-xai/SKILL.md) |
| `tanit-sense-alert-automation` | `#role/alert-automation-engineer` | [Alert Automation Engineer](profiles/alert_automation_engineer.md), [Backend](profiles/backend_engineer.md), [QA Lead](profiles/qa_lead.md) | [skills/tanit-sense-alert-automation/SKILL.md](skills/tanit-sense-alert-automation/SKILL.md) |
| `tanit-sense-ai-cart-analytics-ux` | `#role/product-analytics-ux-engineer` | [Product Analytics/UX Engineer](profiles/product_analytics_ux_engineer.md), [QA Lead](profiles/qa_lead.md) | [skills/tanit-sense-ai-cart-analytics-ux/SKILL.md](skills/tanit-sense-ai-cart-analytics-ux/SKILL.md) |
| `tanit-sense-human-approval` | `#role/agentic-ai-engineer` | [Agentic AI Engineer](profiles/agentic_ai_engineer.md), [Backend Engineer](profiles/backend_engineer.md) | [skills/tanit-sense-human-approval/SKILL.md](skills/tanit-sense-human-approval/SKILL.md) |
| `tanit-sense-project-context` | `#role/principal-architect` | [Principal Architect](profiles/principal_architect.md), [ML](profiles/forecasting_ml_engineer.md), [Agentic AI](profiles/agentic_ai_engineer.md), [Tech Writer](profiles/technical_writer.md) | [skills/tanit-sense-project-context/SKILL.md](skills/tanit-sense-project-context/SKILL.md) |
| `tanit-sense-security-policy` | `#role/security-engineer` | [Security Engineer](profiles/security_engineer.md), [Backend](profiles/backend_engineer.md), [DevOps](profiles/devops_sre_lead.md), [QA Lead](profiles/qa_lead.md) | [skills/tanit-sense-security-policy/SKILL.md](skills/tanit-sense-security-policy/SKILL.md) |
| `tanit-sense-stockout-awareness` | `#role/data-engineer` | Legacy migration and BI-method review only | [skills/tanit-sense-stockout-awareness/SKILL.md](skills/tanit-sense-stockout-awareness/SKILL.md) |
| `tanithub-actor-role-permissions` | `#role/backend-engineer` | [Backend Engineer](profiles/backend_engineer.md), [Security Engineer](profiles/security_engineer.md) | [skills/tanithub-actor-role-permissions/SKILL.md](skills/tanithub-actor-role-permissions/SKILL.md) |
| `tanithub-domain-knowledge` | `#role/principal-architect` | [Principal Architect](profiles/principal_architect.md), [Data Engineer](profiles/data_engineer.md), [Technical Writer](profiles/technical_writer.md) | [skills/tanithub-domain-knowledge/SKILL.md](skills/tanithub-domain-knowledge/SKILL.md) |
| `tanithub-integration` | `#role/backend-engineer` | [Backend Engineer](profiles/backend_engineer.md) | [skills/tanithub-integration/SKILL.md](skills/tanithub-integration/SKILL.md) |

---

## 5. Bi-Directional Linking & Obsidian Graph Integration
1. Every file in `profiles/` links directly to its required skills in `skills/<skill_name>/SKILL.md` using relative Markdown links.
2. Every skill in `skills/<skill_name>/SKILL.md` maintains an **Associated Agent Profiles** section linking back to the authorized agent personas in `profiles/`.
3. Every agent profile links to collaborating peer profiles under a **Collaborative Handoffs** section.
4. Obsidian's Graph View (`.obsidian/graph.json`) is configured with matching `colorGroups` so each agent and its associated skills light up in their respective role color.
5. Custom CSS snippet (`.obsidian/snippets/tag-colors.css`) styles hashtag pills dynamically across editing, reading, and tag panes.
