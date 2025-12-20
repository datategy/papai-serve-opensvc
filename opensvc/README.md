# OpenSVC - déploiement & gestion papAI / papai-serve (MLOps)

Ce dossier contient le **livrable** de démonstration: des **configurations OpenSVC** (JSON/INI) et des **scripts** permettant de **déployer et opérer**:

- **`papai-serve` (MLOps)**: interface modèle, instances modèles, services de support (DB/broker/artefacts)
- (optionnel) **papAI plateforme**: core / frontend / keycloak / spark (squelette OpenSVC)

## Références docs

Les liens ci-dessous correspondent à la documentation OpenSVC (non incluse dans ce repo, souvent disponible localement dans un dossier de référence):

- `agent.service.container.docker` (services docker)
- `agent.service.container.docker.multi_containers` (multi-containers + netns)
- `agent.secrets` (`secrets_environment`)
- `agent.configs` (`configs_environment`)

## Principe

OpenSVC accepte une configuration de service:

- en **INI** (sections `[DEFAULT]`, `[container#1]`, …)
- ou en **JSON** (clés `"DEFAULT"`, `"container#1"`, …)

Les containers Docker sont décrits via `container#X` avec `type=docker`, `image=...` et surtout `run_args` qui permet de passer directement les options Docker (`-p`, `-v`, `-e`, `--net=...`, …).

## Arborescence

- **`opensvc/mlops/`**: papai-serve (module MLOps) sur OpenSVC
- **`opensvc/mlops-pipeline/`**: pipeline d’inférence (ingestion/embeddings/vector/LLM) sur OpenSVC
- **`opensvc/observability/`**: observabilité (métriques/dashboards) sur OpenSVC
- **`opensvc/security/`**: sécurité & IAM (Keycloak, patterns secrets/configs, proxy TLS)
- **`opensvc/papai-platform/`**: squelette papAI plateforme sur OpenSVC
- **`opensvc/use-cases/`**: scénarios “réalistes” (ex: core sur K8s, inférence sur OpenSVC)
