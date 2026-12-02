# Feu amont OpenSSL (`Alpine 3.24/main x86_64`)

## Constat amont au 2 décembre 2026

CineVault retient Alpine `3.24/main` (`x86_64`), avec un gel visé le 7 décembre 2026.

Le 1er décembre 2026, Alpine avait publié `openssl 3.5.9-r2` (commit `aports` `451182c954b0df3bb2cfa3072612dddd3563dbe1`), qui documentait uniquement `CVE-2026-107493` et `CVE-2026-124709` ; les trois autres avis restaient ouverts.

Le 2 décembre 2026 à 07 h 23 min 59 UTC, le contrôle hors ligne de la capture `openssl-secdb-20261202-v3.24-input.json` (SHA-256 `caacd53f921197b9e46d16bfadd0ac466c310a97e637ec89bd6f2a5d98845dcc`), issue de `v3.24/main` avec `x86_64` présent dans `archs`, relève les cinq avis documentés (`status: "upstream_coverage_complete"`, `complete_upstream_coverage: true`, `missing_advisories: []`, `errors: []`, `release_gate_cleared: false`). Les deux premiers avis restent rattachés à `3.5.9-r2` et les trois suivants à `3.5.10-r0`, ce qui porte la version OpenSSL cible des verrous à `3.5.10-r0`.

| Avis CVE | État au 1er déc. 2026 | Version SECDB `v3.24/main` au 2 déc. 2026 | Statut au 2 déc. 2026 |
| --- | --- | --- | --- |
| `CVE-2026-107493` | Documenté (`3.5.9-r2`) | `3.5.9-r2` | Documenté |
| `CVE-2026-124709` | Documenté (`3.5.9-r2`) | `3.5.9-r2` | Documenté |
| `CVE-2026-107494` | Ouvert | `3.5.10-r0` | Documenté |
| `CVE-2026-121482` | Ouvert | `3.5.10-r0` | Documenté |
| `CVE-2026-84786` | Ouvert | `3.5.10-r0` | Documenté |

Sources amont officielles :

- [Base de sécurité Alpine `v3.24/main`](https://secdb.alpinelinux.org/v3.24/main.json)
- [Paquet Alpine `openssl` (`v3.24/main x86_64`)](https://pkgs.alpinelinux.org/package/v3.24/main/x86_64/openssl)
- [Paquet Alpine `libffi` (`v3.24/main x86_64`)](https://pkgs.alpinelinux.org/package/v3.24/main/x86_64/libffi)
- [Dépôt Alpine `v3.24/main`](https://dl-cdn.alpinelinux.org/alpine/v3.24/main)
- Commit `aports` historique (`3.5.9-r2`, 1er décembre 2026) : `451182c954b0df3bb2cfa3072612dddd3563dbe1`

## Signatures amont et candidats locaux du 2 décembre 2026

### Bibliothèques OpenSSL `3.5.10-r0` sur huit architectures

Depuis les commits de départ API `d988eb6d818290a6dac775257c85820888f148d4` et Web `90a796204c63cfa3a5f2e41f7912b19743b79a99`, la proposition de verrous (`status: "verified_lock_proposal"`) a authentifié les seize archives `libcrypto3-3.5.10-r0.apk` et `libssl3-3.5.10-r0.apk` sur huit architectures (`aarch64`, `armhf`, `armv7`, `ppc64le`, `riscv64`, `s390x`, `x86` et `x86_64`) à partir du dépôt [Alpine `v3.24/main`](https://dl-cdn.alpinelinux.org/alpine/v3.24/main), avec les clés de la base épinglée `alpine:3.24@sha256:3f4d6b32e26703c6082839234f43769d5046b3ac7c910033911d1e71d8cd630a`.

Les neuf fichiers de verrous (`api/docker/alpine-runtime/x86_64.sha256` et les huit fichiers `web/docker/alpine-runtime/<arch>.sha256`) ont été actualisés. En `x86_64`, `libcrypto3-3.5.10-r0.apk` a le SHA-256 `4d83ddbbfb98473a7a203abcef0388a1ded210d9e08d9605cc3efb1f5904c817` et `libssl3-3.5.10-r0.apk` le SHA-256 `f854b75592662f5cf4057386deda2af70b88cf24c688ab516c45bb08039534a4`.

### Retrait de `libffi 3.8.1-r0` et passage à `libffi 3.8.2-r0` signé

Le 2 décembre 2026 à 07 h 30 min 51 UTC, le retrait de `libffi-3.8.1-r0.apk` du miroir `v3.24/main` a été traité en vérifiant `libffi-3.8.2-r0.apk` sur les huit mêmes architectures avec la même base épinglée `alpine:3.24@sha256:3f4d6b32e26703c6082839234f43769d5046b3ac7c910033911d1e71d8cd630a`. Chaque archive porte `signature: "verified"` et conserve l'ABI `libffi.so.8` (`upstream_lock_receipt_sha256` : `78d496a98a896daf3ada1f8e31f02ef62f2377d9503dfdba9bfaa63468230eb5` ; en `x86_64` : `626b8ca00072038446b7d3a369fa466e185f1d0de10125c00873768a65eeb368`, 21 171 octets).

Les neuf fichiers de verrous ont intégré cette seule mise à jour en conservant la base Alpine et les autres dépendances verrouillées. Le verrou `x86_64` commun à l'API et au Web porte le SHA-256 `04ecac9047085aa1fdc7f34e934e3772434fa2184cd108fafe92b684e3cf0a96`.

### Images signées et contrôles locaux

Le premier scan des images avec OpenSSL corrigé a fait ressortir un avis distinct, `CVE-2026-140044`, dans les trois paquets BusyBox. Alpine indique `1.37.0-r32` et les 24 archives `busybox`, `busybox-binsh` et `ssl_client` ont été authentifiées sur les huit architectures. Le verrou `x86_64` final commun porte le SHA-256 `a97c80845eb6999fedafcf498ceb3d5d7d006707868caf39b1f60ec187590a6a`. [SECDB Alpine](https://secdb.alpinelinux.org/v3.24/main.json)

| Image | Commit | Manifeste OCI des deux constructions sans cache |
| --- | --- | --- |
| API | `95b49ded7e815fbb093fded0e5c4b8b47b9069a5` | `sha256:bd116d101cac3f21f514bf7c622a01b8a32b555ebbff69462094f6d84fcbc0c2` |
| Web | `42ee8f2fb1ad58a60ea15bd9fa5177ea47e185c8` | `sha256:3f794d6148c17d908b6ef4611a6d819834e57880d78a71471fde9b7eb793e580` |

Les deux images exécutent le service en tant que `10001:10001`. Python charge OpenSSL 3.5.10. Syft et Grype ont analysé les archives liées à chaque manifeste et à son blob de configuration exact. Dans la base v6.1.10 du 2 décembre à 06 h 27 UTC, Grype retourne 0 au seuil High. Chaque image conserve neuf avis Medium, deux Low et un Negligible. Les exercices RT0705 A/B/C et le parcours Enterprise de migration MongoDB et de connexion en HTTPS ont abouti dans deux bancs jetables. [Reçu du couple local](../../evidence/public/application-images-grype-local-20261202.json)

## Chemin de qualification maintenable

1. **Vérifier SECDB hors ligne** : capturer [`v3.24/main.json`](https://secdb.alpinelinux.org/v3.24/main.json) et exécuter [check_openssl_secdb.py](../../scripts/check_openssl_secdb.py). Exiger `upstream_coverage_complete` et `missing_advisories: []` avant de générer des verrous ; `release_gate_cleared` reste `false`.
2. **Proposer les verrous OpenSSL** : exécuter [prepare_openssl_locks.py](../../scripts/prepare_openssl_locks.py) sur les clones API et Web avec la version cible (`3.5.10-r0`). L'outil télécharge sans redirection depuis [Alpine `v3.24/main`](https://dl-cdn.alpinelinux.org/alpine/v3.24/main), vérifie `apk verify` sur les huit architectures avec les clés de la base Alpine épinglée, contrôle `.PKGINFO` et la dépendance `libcrypto3=<version>`, puis écrit une proposition isolée et son `receipt.json`.
3. **Préserver la base et les dépendances** : conserver l'image de base `alpine:3.24@sha256:...` épinglée et les autres paquets verrouillés. Si un paquet tiers verrouillé est retiré du miroir amont (cas de `libffi-3.8.1-r0.apk`), authentifier son remplaçant signé (`libffi-3.8.2-r0.apk`) sur les huit architectures avec la même base épinglée, vérifier la continuité d'ABI (`libffi.so.8`) et mettre à jour uniquement cette entrée dans les neuf fichiers de verrous.
4. **Vérifier les images locales par SHA** : construire les deux candidats `linux/amd64` depuis les commits retenus et relier l’archive source, le verrou APK, le manifeste OCI et son blob de configuration. Comparer les digests issus de deux constructions indépendantes sans cache décrite dans le [guide de staging](../staging-mongodb.md#reproduire-une-image-applicative-en-local).
5. **Contrôler le runtime non-root** : vérifier sur les deux images l'utilisateur `10001:10001`, les paquets effectivement installés (OpenSSL `3.5.10-r0`, `libffi 3.8.2-r0` et les trois paquets BusyBox `1.37.0-r32`) et la version OpenSSL exposée par Python (`OpenSSL 3.5.10 1 Dec 2026`).
6. **Assembler SBOM et scan du couple exact** : produire l'inventaire Syft et le rapport Grype rattachés au même manifeste OCI et au même blob de configuration pour les deux images exactes (API et Web), avec une base de vulnérabilités datée.
7. **Contrôler la CI** : lancer le workflow `tests.yml` de chaque dépôt applicatif avec `candidate_commit` égal au SHA complet retenu (suites applicatives, contrat MongoDB côté API, build, contrôle de santé, scan et publication sous `sha-<commit>`), et conserver `image-audit` et `image-verified-provenance` du même run et de la même tentative.
8. **Contrôler les digests du registre** : vérifier la concordance entre les archives scannées, les digests publiés sur GHCR ([spécification OCI Distribution](https://github.com/opencontainers/distribution-spec/blob/main/spec.md)) et [.github/qualification-sources.json](../../.github/qualification-sources.json) avec [verify_registry_image.py](../../scripts/verify_registry_image.py), [check_staging_image_release.py](../../scripts/check_staging_image_release.py) et [check_staging_image_pair.py](../../scripts/check_staging_image_pair.py).
9. **Contrôler l'attestation** : valider la signature Sigstore et la provenance via [`gh attestation verify`](https://cli.github.com/manual/gh_attestation_verify) et les scripts Infra (`provenance.signature_verified=true`, dépôt officiel, workflow `tests.yml`, commit, ref, `runInvocationURI` de la tentative exacte et runner hébergé par GitHub).
10. **Ouvrir le feu de staging** : n'exporter `CINEVAULT_STAGE_API_IMAGE` et `CINEVAULT_STAGE_WEB_IMAGE` par digest et ne démarrer le [staging MongoDB sur Swarm](../staging-mongodb.md#vérifier-les-images-du-registre) qu'après réussite de `check_staging_image_pair.py`, du précontrôle Swarm et des scans à jour des images support.

## Couple Magnum Opus du 2 décembre

Le Web `4d7496c` et l’API `95b49de` ont reproduit chacun leur manifeste OCI `linux/amd64` sur deux constructions locales indépendantes sans cache. La base Grype du 2 décembre à 06:27 UTC relève pour chaque image 9 Medium, 2 Low et 1 Negligible. Le rejeu A/B/C de RT0705 confirme la persistance JSON après recréation de l’API. Le même couple a également réussi la migration et l’accès authentifié sous TLS 1.3 avec le serveur MongoDB dédié et Caddy. [Reçu du couple local](../../evidence/public/converged-images-local-20261202.json).

### Mise à jour du couple après les corrections de Séance

Le Web `eff8ed1` et l’API `95b49de` ont reproduit sans cache leurs manifestes locaux. Le nouveau Web passe le même seuil Grype, le rejeu A/B/C et les parcours TLS avec MongoDB dédié. Les tests de la file et du stock par support ont aussi été rejoués dans les deux moteurs de persistance sur l’API identique. [Reçu du couple actualisé](../../evidence/public/screening-convergence-local-20261202.json).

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

## Portée et limites des preuves

Le contrôle SECDB couvre uniquement l'état déclaré dans la base de sécurité amont (`scope: "upstream_alpine_secdb_coverage_only"`). Le champ `release_gate_cleared` vaut toujours `false`, y compris avec un retour `0`.

Le reçu prouve les contrôles d’exécution des deux images locales exactes. La CI, la publication GHCR, les attestations Sigstore du registre et l’intégration sur Swarm restent des étapes distinctes. Les builds historiques concernés restent archivés.

## Tests hors ligne

[test_openssl_secdb.py](../../tests/test_openssl_secdb.py) vérifie avec `unittest` les cas 2/5, 5/5 (avec métadonnées Alpine et sur fixture minimale), fichier absent, JSON ou schéma invalide, et divergence de branche, dépôt ou architecture.
