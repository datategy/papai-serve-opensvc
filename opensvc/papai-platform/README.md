# papAI plateforme sur OpenSVC (squelette)

Objectif: fournir un squelette cohérent (déploiement + ops) pour la **plateforme papAI** sur OpenSVC, complémentaire au module `papai-serve` (MLOps).

Ce dossier ne contient **pas** les services applicatifs eux‑mêmes (code), uniquement:
- des **templates** de services OpenSVC (docker)
- un **renderer** (YAML) pour standardiser la configuration
- un **runbook** de gestion day‑2

## Composants (à adapter à votre réalité)

- **Keycloak** (IAM)
- **papAI core API**
- **Frontend**
- **Spark** (si utilisé)
- **Postgres / MinIO / Vault** (selon votre stack)

## Fichiers

- `values.example.yaml`: valeurs (images, ports, env, storage)
- `render_papai_platform.py`: génère une config OpenSVC **en YAML** (lisible)
- `templates/`: YAML lisibles pour revue (inspiration)

## Usage

```bash
python3 opensvc/papai-platform/render_papai_platform.py --mode netns --values opensvc/papai-platform/values.example.yaml --format yaml > /tmp/papai-platform.opensvc.yaml
python3 opensvc/mlops/scripts/opensvc_yaml_to_json.py /tmp/papai-platform.opensvc.yaml > /tmp/papai-platform.json
cat /tmp/papai-platform.json | om papai-dev/platform deploy --config=- --provision --local
```


