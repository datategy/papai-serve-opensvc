# Changelog (publication)

Ce changelog décrit **la chronologie de diffusion** des réalisations sur l’année 2025.

Important:

- Les entrées ci-dessous peuvent refléter une **période de réalisation** (ex: mars 2025) même si la **publication** est postérieure.
- Les détails sont “ancrés” sur des sources (ex: `RAPPORT-DACTIVITE-Datategy-HyperOpenX.pdf`, tickets, MRs, etc.) quand disponibles.

## 2025-10 (début octobre) — Stabilisation MLOps (edge OpenSVC)

- **MLOps / papai-serve**: stabilisation des templates/configs OpenSVC (edge inference).
- **Ops**: runbooks day‑2 + exemples de logs (démonstration de flow).

## 2025-09 — Montée en charge & durcissement MLOps

- **Model instances pools**: patterns de scaling et supervision.
- **Monitoring/HA**: patterns `orchestrate=ha`, `monitor_action`, `print status -r`.

## 2025-08 — Pipeline d’inférence (E2E)

- **Démonstration E2E**: éléments de pipeline (ingestion/embedding/vector store selon le cas).
- **Traçabilité**: stockage des predictions/feedback + logs de bout en bout.

## 2025-07 — Déploiements MLOps (edge) via OpenSVC

- **Model interface**: endpoint `/predict`, API keys, fan‑out vers instances.
- **Model instance**: exécution modèles en containers OpenSVC (netns).

## 2025-06 — Push initial MLOps (edge OpenSVC)

- **Primitives MLOps**: portage “model interface / model instance” vers OpenSVC.
- **Gouvernance**: début des workflows associés (déploiement, journalisation, supervision).

## 2025-05 — Plateforme papAI sur OpenSVC (itération)

- **Services base**: consolidation du packaging OpenSVC (core / frontend / keycloak / spark).
- **Réseau/stockage**: alignement avec les spécifications OpenSVC (netns, volumes).

## 2025-03 — Plateforme papAI sur OpenSVC (première diffusion)

- **Déploiement papAI** sur OpenSVC (core / frontend / keycloak / spark), en alternative à Kubernetes.
- **Objectif**: démontrer la compatibilité d’orchestration sur infra souveraine (OVH/on‑prem).
