# papai-serve (MLOps) sur OpenSVC

Objectif: fournir une réalisation cohérente de **déploiement et gestion** de `papai-serve` (module MLOps) sur OpenSVC, calquée sur le rapport d’activité HyperOpenX: orchestration, primitives MLOps (model interface / model instance), pipeline d’inférence, montée en charge, et préparation d’un sandbox (FL/LLMOps/RAG selon cas d’usage).

## Use case hybride (core sur K8s, inférence sur OpenSVC)

Dans papAI, un scénario fréquent est:

- **papAI core** sur Kubernetes (UI + registry + build visuel)
- **déploiement d’inférence** sur OpenSVC (model interface + model instances)

Voir `opensvc/use-cases/k8s-core__opensvc-deployments/README.md`.

## Architecture (blue box / red box)

Voir `opensvc/mlops/ARCHITECTURE.md` (mapping explicite “papAI (K8s/OpenSVC)” + “edge OpenSVC”).

Le rapport mentionne notamment:

- la **réécriture des manifestes Kubernetes** vers OpenSVC
- le portage des primitives **model interface** / **model instance**
- l’exécution d’un pipeline d’inférence de bout en bout (stockage vectoriel, `/predict`, logs, tests de charge)

Ici on modélise un stack MLOps “core”:

- **Postgres** (predictions/feedback/state)
- **Model interface service** (gateway d’inférence)
- **Model instance(s)** (pool)

Optionnel (profil `full`):

- **RabbitMQ** (broker/async)
- **MinIO** (artefacts)
- **Builder service** (orchestration “métier”)

> Remarque: les images `datategy/...` sont des placeholders. Le but est de fournir la **mécanique OpenSVC** + la structure repo.

## Arborescence

- `values.example.yaml`: variables (images, ports, credentials, chemins)
- `render_mlops_service.py`: génère une config OpenSVC **en YAML** (source-of-truth dans le repo)
- `configs/`: configurations “prêtes à l’emploi” (exemples)
  - `*.opensvc.yaml`: configurations OpenSVC **en YAML** (source-of-truth)
- `templates/`: templates YAML “lisibles” pour revue + inspiration
- `examples/`: YAML d’exemple “métier” (ex: `model-interface` config)
  - `examples/logs/*.yaml`: journaux “démo” (synthétiques) pour illustrer le use case (comme dans le rapport)
- `scripts/validate_opensvc_config.py`: validateur léger
- `scripts/dry_run.sh`: démo en mode dry-run (rend + valide + affiche la commande `om`)
- `scripts/ops.sh`: commandes day-2 (status/logs/docker/scale/update)
  - conversion YAML -> JSON intégrée (OpenSVC consomme JSON/INI)

## Deux modes de réseau

- **host**: simple pour un POC mono-nœud (tous les conteneurs en `--net=host`, communication inter-services via `localhost`)
- **netns**: modèle OpenSVC multi-containers (namespace réseau partagé via `ghcr.io/opensvc/pause` + `ip#0 type=netns`)

Recommandation:

- **host** pour une démo locale rapide (sans routage/VIP)
- **netns** pour un modèle “prod-like” (VIP/IPvlan-l2, réseau maîtrisé, multi-containers propre)

## Dry-run

Depuis la racine du repo:

```bash
python3 opensvc/mlops/render_mlops_service.py --mode host --values opensvc/mlops/values.example.yaml --format yaml > /tmp/papai-mlops.host.opensvc.yaml
python3 opensvc/mlops/scripts/opensvc_yaml_to_json.py /tmp/papai-mlops.host.opensvc.yaml > /tmp/papai-mlops.host.json
python3 opensvc/mlops/scripts/validate_opensvc_config.py /tmp/papai-mlops.host.json
```

### Bootstrap du fichier `model-interface/config.yaml`

Le service OpenSVC monte un fichier:

- host: `values.model_interface.config_host_path` (ex: `/srv/{svcpath}/data/model-interface/config.yaml`)
- container: `values.model_interface.config_mount_path`

Script d’aide (à exécuter sur le node OpenSVC, en remplaçant le répertoire data):

```bash
bash opensvc/mlops/scripts/bootstrap_service_files.sh /srv/papai-dev/mlops/data
```

Exemple de fichier généré (pour lecture): `opensvc/mlops/examples/model-interface.config.example.yaml`.

Ou via le script:

```bash
bash opensvc/mlops/scripts/dry_run.sh host
```

## Commande OpenSVC (exemple)

Selon la version OpenSVC, vous utiliserez plutôt `deploy` ou `create`. Exemples (à adapter: namespace/service/path):

```bash
cat /tmp/papai-mlops.host.json | om papai-dev/mlops deploy --config=- --provision --local
```

ou

```bash
cat /tmp/papai-mlops.host.json | om papai-dev/mlops create --config=- --provision --local
```

## Runbook (day-2 ops)

### Statut / logs

Exemples (à adapter: chemin du service):

```bash
om papai-dev/mlops print status
om papai-dev/mlops print status -r   # force une évaluation immédiate des ressources
om papai-dev/mlops print config
om papai-dev/mlops logs --follow
om papai-dev/mlops docker ps
```

### Journaux “démo” (alignés rapport)

- `opensvc/mlops/examples/logs/mlops-usecase.demo-session.yaml`
- `opensvc/mlops/examples/logs/service.model-interface.yaml`
- `opensvc/mlops/examples/logs/2025-03.platform-opensvc.demo.yaml`
- `opensvc/mlops/examples/logs/2025-06.mlops-push-initial.demo.yaml`
- `opensvc/mlops/examples/logs/2025-09.mlops-loadtest.demo.yaml`
- `opensvc/mlops/examples/logs/2025-10.mlops-stabilization.demo.yaml`

### Édition/paramétrage à chaud

OpenSVC permet d’éditer la config et de pousser des tunables:

```bash
om papai-dev/mlops edit config
om papai-dev/mlops set --kw orchestrate=ha
```

### Start / stop / restart

```bash
om papai-dev/mlops start --local
om papai-dev/mlops stop --local
om papai-dev/mlops restart --local
```

### Mise à jour d’image (rolling)

Approche recommandée:

- modifier `values.*.json` (tag image)
- re-render la config
- re-déployer

```bash
python3 opensvc/mlops/render_mlops_service.py --mode netns --values opensvc/mlops/values.example.yaml --format yaml > /tmp/papai-mlops.netns.opensvc.yaml
python3 opensvc/mlops/scripts/opensvc_yaml_to_json.py /tmp/papai-mlops.netns.opensvc.yaml > /tmp/papai-mlops.netns.json
cat /tmp/papai-mlops.netns.json | om papai-dev/mlops deploy --config=- --provision --local
```

## HA / monitoring (extrait doc)

Pour un mode HA automatisé, la doc “getting started” montre le pattern:

- basculer `orchestrate = ha`
- marquer les ressources critiques avec `monitor = True` (ex: app / check)
- `thaw` le service pour laisser le daemon orchestrer

En pratique sur du docker, on applique le même principe sur les ressources qui font foi (app / scripts / check), et on utilise `print status -r` pour diagnostiquer rapidement.

### Scale des model instances (pattern)

Deux options:

- **1 service OpenSVC = 1 model instance** (facile à scaler via “N services”)
- **1 service OpenSVC = N containers model_instance#X** (rendu généré, pratique pour démo)

Le renderer supporte déjà une instance “exemple” (`container#6`). Pour scaler proprement, on peut:

- ajouter un champ `model_instances: [{id, image, port}]` dans `values.json`
- générer automatiquement `container#6..#N`

## Secrets/Configs via collector (pattern)

OpenSVC peut injecter des secrets/configs:

- en variables d’environnement via `secrets_environment` / `configs_environment`
- ou en fichiers via un volume `shm` et `secrets=` / `configs=`

Ici, on garde volontairement des valeurs “demo” dans `values.example.json`. En environnement réel, remplacez-les par des secrets collector.

## Next steps (pour coller à votre réalité)

- Remplacer les images placeholder par vos images (registry interne, tags).
- Câbler `secrets_environment` / `configs_environment` si vous utilisez le collector OpenSVC (vault/configs).
- Ajouter les conteneurs “pipeline” (vector DB, embeddings, etc.) si requis par votre démonstration.
