# Précontrôle hors ligne des reçus de sources (Magnum Opus)

[check_magnum_opus_preflight.py](../../scripts/check_magnum_opus_preflight.py) vérifie hors ligne la cohérence d’identité et la fraîcheur par fichier de trois reçus JSON déjà produits par les outils amont face à un fichier candidat **Web / API / infra**. Le script utilise uniquement la bibliothèque standard Python et n’exécute ni Docker, ni SSH, ni Git, ni GitHub CLI (`gh`), ni aucune requête réseau.

## Portée et limites

Ce contrôle porte uniquement sur des **reçus de sources** déjà générés :

- `scope` vaut `"offline_source_receipt_consistency_check"` ;
- `data_restore_proven` vaut toujours `false` : le reçu d’intégration atteste le triplet source vérifié, pas une restauration de données MongoDB ou JSON ;
- `deployment_authorized` vaut toujours `false`, y compris lorsque `passed` vaut `true` (code de retour `0`) : ce contrôle n’autorise ni n’exécute un déploiement RemoteLabz.

Le script ne revalide pas ce que les outils amont contrôlent déjà : signatures Sigstore, archives `image-audit` / `image-verified-provenance`, empreintes internes des manifests OCI ou métriques détaillées des nœuds Swarm.

## Formats réels attendus en entrée

Les quatre chemins doivent désigner des fichiers réguliers distincts (les liens symboliques, doublons de chemins, clés JSON dupliquées et constantes `NaN`/`Infinity` sont refusés).

| Entrée CLI | Source réelle | Champs vérifiés | Ce qui n’est ni exigé ni inventé |
| --- | --- | --- | --- |
| `--candidate` | Marqueur candidat | `commits` (`web`, `api`, `infra` en SHA-1 40 hex distincts) et `expected_digests` (`api`, `web` en `sha256:<64-hex>` distincts) | Aucun champ supplémentaire (`schema`, profil cible, etc.) |
| `--image-pair-receipt` | Sortie JSON de [check_staging_image_pair.py](../../scripts/check_staging_image_pair.py) | `passed: true`, `verified_at_utc` récent non futur, `images` (`api`, `web` avec `passed: true`, `registry_reference`, `registry_subject_digest`, `provenance.signature_verified: true`, `provenance.source_commit`, `provenance.source_ref == refs/heads/quality/cinevault-v2`), `compose_environment` aligné sur les rôles et deux digests distincts | Vérification cryptographique, archives internes (`artifacts`), couches ou manifest de build |
| `--readiness-receipt` | Sortie JSON de [check_swarm_readiness.py](../../scripts/check_swarm_readiness.py) (`assess --min-docker-free-mib ...`) | `passed: true`, `checked_at_utc` récent non futur, `minimum_docker_free_mib` entier positif (`>=` au plancher CLI si fourni), `checks` tous `true` dont `web_disk`, `api_disk` et `manager_disk`, `nodes` avec les clés exactes `web`, `api`, `manager` | `infra_commit`, `deployment_disk_budget_established`, réévaluation des métriques RAM/CPU/disque ou topologie interne des nœuds |
| `--integration-receipt` | Reçu d’intégration du tuple source | `scope` non vide, `verified_at_utc` récent non futur, `manifest_sha256`, `receipt_sha256`, `verifier_sha256` (64 hex), `commits` (`web`, `api`, `infra`) égaux au candidat, et `passed` non faux s’il est présent | Aucune preuve de sauvegarde ou de restauration de données |

### Format du candidat (`--candidate`)

```json
{
  "commits": {
    "web": "<sha-git-40-hex>",
    "api": "<sha-git-40-hex>",
    "infra": "<sha-git-40-hex>"
  },
  "expected_digests": {
    "api": "sha256:<64-hex>",
    "web": "sha256:<64-hex>"
  }
}
```

## Commande CLI et codes de retour

```bash
python scripts/check_magnum_opus_preflight.py \
  --candidate path/to/candidate.json \
  --image-pair-receipt path/to/image-pair.json \
  --readiness-receipt path/to/readiness.json \
  --integration-receipt path/to/integration.json \
  --min-docker-free-mib 4096
```

Options complémentaires :

- `--now-utc` : horodatage ISO 8601 UTC de référence pour une évaluation déterministe (défaut : heure UTC courante).
- `--max-age-hours` : âge maximal autorisé par reçu en heures (défaut : `24`).
- `--min-docker-free-mib` : plancher optionnel comparé à `minimum_docker_free_mib` émis par readiness.

Codes de retour :

- `0` : `PREFLIGHT_RECEIPTS_CONSISTENT` (`passed: true`, `data_restore_proven: false`, `deployment_authorized: false`, `errors: []`) avec preuve de fraîcheur par fichier (`receipts.<nom>.sha256`, `timestamp_utc`, `age_seconds`).
- `1` : `PREFLIGHT_BLOCKED` (`passed: false`, `errors` non vide) en cas d’identité divergente, de preuve historique v1 (`6a86f2e` API, `f3d10cb` Web ou branche `refs/heads/master`/`main`), de politique disque absente ou fausse, d’horodatage ancien/futur/non-UTC, d’échec amont ou de reçu illisible.
- `2` : erreur d’arguments CLI (`argparse`).

## Tests synthétiques

[test_magnum_opus_preflight.py](../../tests/test_magnum_opus_preflight.py) exécute des tests paramétrés synthétiques courts calés sur les formats réels (incluant un reçu readiness produit directement par `check_swarm_readiness.assess` sans `infra_commit` ni `deployment_disk_budget_established`) :

- succès complet avec preuve de fraîcheur par fichier et plancher `--min-docker-free-mib` ;
- identité divergente (commit, digest, inversion de rôles, digests dupliqués, commit `infra` différent) ;
- identité historique v1 (préfixes `6a86f2e`/`f3d10cb` et `source_ref` hors `refs/heads/quality/cinevault-v2`) ;
- horodatage ancien, futur ou sans fuseau UTC ;
- échec amont (`passed: false`, politique disque absente ou contrôle disque `false`) ;
- reçu non lisible (fichier absent, JSON invalide, clé dupliquée, racine non-objet, chemin réutilisé).

Ces tests synthétiques valident uniquement le script hors ligne. Ils ne remplacent ni la publication signée des images applicatives 2.1, ni une collecte réelle sur les trois VM RemoteLabz ([deployment-profiles.md](../deployment-profiles.md)), ni une restauration isolée de données.
