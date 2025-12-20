# Use case: papAI core sur Kubernetes, déploiements (model interface / model instance) sur OpenSVC

Ce use case correspond à un scénario courant dans papAI:

- **papAI core** (UI + registry + définition de déploiement) tourne sur **Kubernetes**
- les **déploiements d’inférence** (primitives MLOps) sont exécutés sur **OpenSVC**:
  - **model interface** (endpoint public `/predict`, gestion des API keys, fan‑out)
  - **model instance(s)** (serveurs modèles)

## Pourquoi ce split ?

- Kubernetes reste adapté pour une plateforme “product” UI/registry et l’orchestration de workloads de build/training.
- OpenSVC apporte un mode d’orchestration “ops-friendly” et portable (edge/multi-sites) pour les workloads d’inférence, avec netns, HA, supervision et commandes day‑2 simples.

## Variante: papAI core aussi sur OpenSVC

Dans certaines installations, la zone papAI peut également être portée par OpenSVC (ex: déploiement “on-prem / souverain / edge”).
Dans ce cas:
- la logique “core” peut être dans `opensvc/papai-platform/` (squelette)
- et les déploiements d’inférence restent sur OpenSVC, mais idéalement séparés par service (1 déploiement = 1 service)

## Flux fonctionnel (simplifié)

1. Dans **papAI core (K8s)**, l’utilisateur crée un déploiement (nom, description, tags).
2. papAI génère un **API key** associée au déploiement (visible une seule fois).
3. papAI provisionne (ou demande de provisionner) un service OpenSVC “deployment” contenant:
   - `model-interface`
   - `model-instance#N`
4. papAI affiche l’URL publique de l’interface modèle (ex: `https://…/predict`) + le statut du déploiement.

## Mapping OpenSVC recommandé

- 1 déploiement papAI = 1 service OpenSVC (ex: `papai-deploy/<deployment_id>`)
- `model-interface` et `model-instance(s)` dans le même service (netns partagé) pour simplifier le réseau et la supervision.

## Artefacts dans ce repo

- `opensvc/mlops/` fournit les patterns génériques (netns, secrets/configs, ops).
- À partir de ces patterns, on peut produire un “service template par déploiement” (renderer + INI).

## À compléter selon votre implémentation

- Comment papAI core déclenche le déploiement OpenSVC (API interne, job, webhook, operator, etc.)
- Le format exact de la “deployment definition” (liste modèles, weights, timeouts, stratégie d’aggregation, stockage traces)
- La gestion des secrets (collector OpenSVC ou vault externe)


