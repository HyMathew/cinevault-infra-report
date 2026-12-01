# Feu amont OpenSSL (`Alpine 3.24/main x86_64`)

## Constat amont au 1er décembre 2026

CineVault retient Alpine `3.24/main` (`x86_64`), avec un gel visé le 7 décembre 2026. Le 1er décembre 2026, le mainteneur Alpine a publié `openssl 3.5.9-r2` (commit `aports` `451182c954b0df3bb2cfa3072612dddd3563dbe1`).

| Avis CVE | Version indiquée (SECDB `v3.24` et `edge`) | Statut au 1er déc. |
| --- | --- | --- |
| `CVE-2026-107493` | `3.5.9-r2` | Documenté |
| `CVE-2026-124709` | `3.5.9-r2` | Documenté |
| `CVE-2026-107494` | Aucune version corrigée indiquée | Ouvert |
| `CVE-2026-121482` | Aucune version corrigée indiquée | Ouvert |
| `CVE-2026-84786` | Aucune version corrigée indiquée | Ouvert |

Sources amont de référence :

- Paquet Alpine : `https://pkgs.alpinelinux.org/package/v3.24/main/x86_64/openssl`
- Base de sécurité Alpine : `https://secdb.alpinelinux.org/v3.24/main.json`
- Commit `aports` : `451182c954b0df3bb2cfa3072612dddd3563dbe1`

## Contrôle hors ligne de la base capturée

[check_openssl_secdb.py](../../scripts/check_openssl_secdb.py) lit uniquement un fichier JSON Alpine SECDB capturé localement par l'opérateur et fourni explicitement en argument :

```bash
python scripts/check_openssl_secdb.py path/to/v3.24-main.json
```

Le script utilise la bibliothèque standard Python, n'effectue aucun appel réseau et n'introduit aucun comparateur de versions :

- calcule le SHA-256 du fichier d'entrée (`input_sha256`) ;
- contrôle `distroversion` (`v3.24`), `reponame` (`main`) et la présence de `x86_64` dans `archs` lorsque ces champs sont présents ;
- extrait le paquet `openssl` et son dictionnaire `secfixes`, puis associe les cinq CVE aux chaînes de version déclarées (`documented_versions`) et liste les avis sans trace (`missing_advisories`) ;
- retourne `0` uniquement pour une base valide couvrant 5/5 avis (`upstream_coverage_complete`), `1` si le fichier est absent, malformé, hors cible ou partiel (`upstream_coverage_partial` / `secdb_invalid`), et `2` sur erreur d'arguments CLI.

## Portée et limite du gate

Ce contrôle couvre uniquement l'état déclaré dans la SECDB amont (`scope: "upstream_alpine_secdb_coverage_only"`). Le champ `release_gate_cleared` vaut toujours `false`, y compris avec un retour `0`.

Un constat complet en SECDB ne remplace ni le paquet effectivement publié sur le miroir Alpine, ni la préparation vérifiée des verrous via [prepare_openssl_locks.py](../../scripts/prepare_openssl_locks.py), ni les passages CI, scans et attestations sur les deux images exactes (API et Web).

## Tests hors ligne

[test_openssl_secdb.py](../../tests/test_openssl_secdb.py) vérifie avec `unittest` les cas 2/5, 5/5 (avec métadonnées Alpine et sur fixture minimale), fichier absent, JSON ou schéma invalide, et divergence de branche, dépôt ou architecture.
