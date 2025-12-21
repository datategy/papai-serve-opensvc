# Architecture papai-serve (MLOps) – core (K8s/OpenSVC) + edge (OpenSVC)

Ce document formalise la “grande idée” de `papai-serve` (MLOps) telle que vous la décrivez:

- **Zone papAI (blue box)**: UI + registry + orchestration “métier”
  - peut tourner **sur Kubernetes**
  - ou **sur OpenSVC** (si vous déployez la plateforme papAI via OpenSVC)
- **Zone edge (red box)**: déploiement d’inférence **sur OpenSVC**
  - **model interface** (API `/predict`, API keys, fan‑out/aggregation)
  - **model instances** (pool, versions v1/v2/…, polling/majority/etc.)
  - **DB** (prédictions + feedback, selon votre configuration)

## Diagramme (simplifié)

```mermaid
flowchart LR
  subgraph PAPAI["papAI (K8s ou OpenSVC)"]
    UI["papAI UI"]
    CORE["papAI core / registry"]
    BUILDER["MLOps builder service"]
    ANALYZER["MLOps analyzer service"]
    UI --> CORE
    CORE --> BUILDER
    CORE --> ANALYZER
  end

  subgraph EDGE["Edge (OpenSVC)"]
    REG["Image registry (souvent côté client)"]
    AGENT["MLOps agent (Jenkins/GitLab)"]
    IFACE["model interface (/predict)"]
    DB["DB (predictions/feedback)"]
    INST1["model instance v1"]
    INST2["model instance v2"]
    AGENT --> REG
    AGENT --> IFACE
    AGENT --> INST1
    AGENT --> INST2
    IFACE --> INST1
    IFACE --> INST2
    IFACE --> DB
  end

  BUILDER --> AGENT
  USER["User"] --> IFACE
  IFACE --> PAPAI
```

## Mapping OpenSVC proposé (edge)

Pour rendre l’opération simple et observable:

- **1 déploiement = 1 service OpenSVC** (ex: `papai-deploy/<deployment_id>`)
- ressources typiques:
  - `container#0` pause (netns)
  - `ip#0` netns (VIP) si besoin
  - `container#X` postgres (optionnel selon stockage)
  - `container#Y` model-interface
  - `container#Z..` model-instance(s)

## Ce que le repo fournit

Dans `opensvc/mlops/`:

- un renderer OpenSVC (`render_mlops_service.py`) pour produire le service edge (netns/host)
- un générateur de `model-interface/config.yaml` (`scripts/render_model_interface_config.py`)
- un script bootstrap pour générer/poser les fichiers attendus sur le node (`scripts/bootstrap_service_files.sh`)
- des templates INI “review-friendly” pour audit/validation


