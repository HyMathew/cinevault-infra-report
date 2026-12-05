# Évaluation RT0705 — guide d’entrée CineVault

Retrouvez les trois dépôts, les exercices A, B et C et les preuves d’exécution de **CineVault** pour la remise du **10 décembre 2026**. Le [reçu du portail documentaire](https://hymathew.github.io/cinevault-infra-report/build-receipt.json) indique la révision effectivement hébergée.

Consulter d’abord les [références de livraison et le manifeste](livraison.md) pour identifier le tuple à reproduire. L'[atlas technique](architecture-flagship.md) rassemble les schémas actuels ; cette page distingue les jalons et les preuves historiques.

## Trois dépôts publics et rôle de chacun

| Dépôt | Rôle dans l’architecture trois tiers | Références principales |
| --- | --- | --- |
| [cinevault-api](https://github.com/HyMathew/cinevault-api) | API REST Flask/Gunicorn (port interne `8000`), seule propriétaire de la persistance : JSON legacy, JSON Enterprise v2 ou MongoDB isolé (staging ou cvdemo), sélection exclusive au démarrage sans double écriture ni repli silencieux | [Contrat REST](api.md), [dictionnaire des données](data-dictionary.md), [corpus JSON](examples/README.md) |
| [cinevault-web](https://github.com/HyMathew/cinevault-web) | Présentation Flask/Jinja avec formulaires HTML (port interne `5000`), appelant l’API uniquement en HTTP/JSON sans jamais monter le stockage métier ni joindre MongoDB | [Inventaire frontend](frontend-inventory.md), [architecture](architecture.md) |
| [cinevault-infra-report](../README.md) | Manifests Compose et Docker Swarm, recettes de support staging, procédures d’exploitation, scripts de qualification et preuves publiques datées | [Profils de déploiement](deployment-profiles.md), [index des preuves](../evidence/README.md) |

## Accès de démonstration RemoteLabz (conditionnel)

**RC4 en service depuis le 5 décembre.** la démonstration durable signée cvdemo fonctionne via OpenVPN sur HTTPS 8443, distinctement de v1. Les 62 œuvres et 70 exemplaires proviennent du fonds de démonstration ; la sauvegarde chiffrée a été restaurée sur une instance indépendante. L'adresse privée, la CA et les comptes sont transmis hors Git à l'évaluateur autorisé. [Guide de démonstration](demonstration-remotelabz.md) · [preuve initiale du 3 décembre](../evidence/public/university-persistent-demo-20261203.json) · [manifeste RC4](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc4/delivery-manifest.json).


La stack stable Enterprise v1 publie l’interface Web en HTTP sur le port `8080` du nœud qui héberge le service. Depuis un poste raccordé au laboratoire par OpenVPN, `/health`, l’accueil et le catalogue ont répondu HTTP 200 sur VM1 le 1er décembre. Le port du second worker n’a pas répondu. L’API et le stockage restent sur le réseau interne. [Manifest Swarm](../stack.enterprise.yaml) · [Sonde de consultation via OpenVPN](../evidence/public/remotelabz-openvpn-web-20261201.json)

L’accès depuis le poste évaluateur dépend de ses droits et de son routage OpenVPN. La consultation du catalogue et des fiches fonctionne anonymement. Les parcours authentifiés se rejouent avec des comptes de démonstration sur une instance isolée. La procédure Compose ci-dessous permet de vérifier les deux profils JSON depuis la boucle locale si le laboratoire est injoignable.

## Preuve Swarm v1 et conditions distinctes pour la livraison

### Référence Swarm Enterprise v1.0.0 préservée

- **Déploiement vérifié le 9 novembre 2026 à 16 h 04 (Paris)** : trois VM via [stack.enterprise.yaml](../stack.enterprise.yaml), images déployées par digests GHCR immuables depuis les CI GitHub réussies — API `6a86f2e` ([CI 42536728355](https://github.com/HyMathew/cinevault-api/actions/runs/42536728355), 173 tests Windows/Ubuntu) et Web `f3d10cb` ([CI 42640090796](https://github.com/HyMathew/cinevault-web/actions/runs/42640090796), 159 tests Windows/Ubuntu).
- **Contrôles et observation récente** : 25 contrôles réussis (données, comptes, secrets, sessions préservés et métadonnées externes actives) ; relevé du 30 novembre 2026 à 22 h 04 (Paris) confirmant trois nœuds `Ready`, manager dédié en `Drain` et deux services à `1/1` ([synthèse v1](validation-current.md), [déploiement Swarm](deploiement-swarm-enterprise.md)).
- **Limites conservées explicites** : redémarrage autonome depuis le disque des VM2/3 non validé ; manager unique, une réplique API et volume local sans haute disponibilité ; pas de terminaison HTTPS publique sur les VM ; restauration après panne physique de disque non démontrée.

### Conditions distinctes pour la livraison Enterprise 2.1 / Signature

- Le laboratoire sert cvdemo RC4 et conserve la référence historique v1.0.0. Les preuves datées des clones propres, du corpus académique, du navigateur et des composants MongoDB/Caddy portent sur les révisions citées dans ces dossiers. [Qualification 2.1](quality/ENTERPRISE_21_QUALIFICATION.md) · [Profils de déploiement](deployment-profiles.md)
- **Jalon historique qualifié en staging isolé (2 décembre)** : Web `049fae6` et API `e2c22dd` publiés par digest et attestés par Sigstore ; RT0705 A/B/C réussi sur leurs images. Le [reçu public](../evidence/public/university-delivery-qualification-20261202.json) lie les preuves au tuple infra `8803d57`, y compris MongoDB + HTTPS sur les trois VM, nettoyage confirmé. Cet essai était temporaire ; la [démonstration durable ultérieure](demonstration-remotelabz.md) a été vérifiée depuis le poste opérateur. Ce reçu demeure propre au tuple du 2 décembre.
- **RC3 publiée et déployée le 4 décembre** : Le tuple de sources RC3 est Web `bdb6709`, API `5208001` (image signée issue de `e2c22dd`, écart documentaire seulement), infrastructure `30f4244`. Le [manifeste de livraison](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc3/delivery-manifest.json) fixe les commits complets, les digests, la provenance et les contrôles du périmètre universitaire. Le manifeste rapporte les exercices A/B/C réussis, les images signées, la vérification de restauration hors ligne, les deux profils Compose reconstruits depuis les clones exacts et les six services à une réplique, TLS 1.3, les contrôles par rôle et la conservation de la spécification RC2 pour le retour arrière. La revue artistique personnelle de RC3 est acquise. [Revue du scanner avant RC3](../evidence/public/final-craft-rc2-scanner-review-20261204.json). Les [trois pare-feu hôtes](firewall-remotelabz.md) sont actifs, avec refus mesurés et persistance idempotente ; leur démarrage après maintenance et l'accès évaluateur restent à vérifier. La supervision dépend du poste opérateur.

- **RC4 Auteur, en service depuis le 5 décembre.** [Manifeste, révisions et contrôles](livraison.md). Le déploiement par digest a conservé RC3 comme cible de retour arrière.

## Démonstration locale reproductible

Placer des clones publics propres de `cinevault-api` et `cinevault-web` à côté de `cinevault-infra-report`. Pour reproduire la livraison universitaire exacte, utiliser le tag `v2.1.0-rt0705.rc4` dans chacun des trois clones (et non les branches par défaut, qui conservent v1). Releases RC4 : [Web](https://github.com/HyMathew/cinevault-web/releases/tag/v2.1.0-rt0705.rc4) · [API](https://github.com/HyMathew/cinevault-api/releases/tag/v2.1.0-rt0705.rc4) · [Infrastructure](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc4). Pour le profil pédagogique JSON legacy ([compose.yaml](../compose.yaml)), définir `SECRET_KEY` (valeur aléatoire d’au moins 32 octets, hors dépôt) dans l’environnement du processus :

```sh
docker compose -f compose.yaml config --quiet
docker compose -f compose.yaml up --build --wait --wait-timeout 90
docker compose -f compose.yaml ps
docker compose -f compose.yaml logs --tail 100
```

Le Web écoute sur `http://127.0.0.1:8080` (API non publiée), le code applicatif est monté en lecture seule (`app:ro`) et `/data/films.json` persiste dans le volume nommé `cinevault-data` après `down` sans `--volumes`.

Pour le profil local Enterprise JSON v2 ([compose.yaml](../compose.yaml) + [compose.enterprise.yaml](../compose.enterprise.yaml)), arrêter le profil pédagogique avant de réutiliser le port `8080`, utiliser un projet Compose distinct (`-p cinevault-local-v2`) et trois fichiers privés de clés distincts (au moins 32 octets chacun, lisibles par UID `10001`) via `CINEVAULT_AUTH_KEY_FILE`, `CINEVAULT_WEB_KEY_FILE` et `CINEVAULT_CLIENT_CONTEXT_KEY_FILE`, puis initialiser `/data/enterprise.json` et créer le premier administrateur ([procédure complète](deploiement.md)) :

```sh
docker compose -p cinevault-local-v2 -f compose.yaml -f compose.enterprise.yaml build
docker compose -p cinevault-local-v2 -f compose.yaml -f compose.enterprise.yaml run --rm --no-deps cinevault-api python -c "from app.storage_v2 import V2Store; V2Store('/data/enterprise.json').initialize()"
docker compose -p cinevault-local-v2 -f compose.yaml -f compose.enterprise.yaml run --rm --no-deps cinevault-api python -m app.bootstrap --store /data/enterprise.json
docker compose -p cinevault-local-v2 -f compose.yaml -f compose.enterprise.yaml up --wait --wait-timeout 90
```

Les deux profils ont été rejoués le 26 novembre 2026 sous Docker Desktop depuis des clones publics propres. Le reçu donne les révisions exactes et la vérification de persistance après recréation des conteneurs. [Reçu Compose du 26 novembre](../evidence/public/compose-clean-clone-20261126.json)

## Gestes de découverte, collection et inventaire

- **Découverte et catalogue** : parcourir l’accueil `/` et le catalogue `/films` (recherche, filtres genre/année/support, nombre d’exemplaires), ouvrir une fiche œuvre `/films/<film_id>` (supports, disponibilité, synopsis, actions prêt/réservation/collection) et consulter `/decouvrir` pour les suggestions calculées côté API sans données tierces. Dans le candidat Signature qualifié en banc local, le catalogue ajoute la disponibilité à côté du nombre d’exemplaires, la recherche rapide clavier `Ctrl+K` / `⌘K` et la projection de films apparentés sur la fiche ([disponibilité catalogue](quality/SIGNATURE_CATALOGUE_AVAILABILITY.md), [fiche film](quality/SIGNATURE_FILM_DETAIL.md), [recherche rapide](quality/SIGNATURE_QUICK_SEARCH.md)).
- **Collection et suivi personnels** : gérer les entrées privées dans `/ma-collection` (`owned`, `favorite`, `watched`, `watchlist`, `custom`, sans altérer l’œuvre commune), suivre demandes, prêts et files d’attente sur `/emprunts` et `/reservations`, consulter **Mon espace** (`/mon-espace`, statistiques personnelles et catalogue) et mettre à jour **Mon profil** (`/profil`, nom affiché et mot de passe) ([bibliothèque et historique personnels](quality/SIGNATURE_PERSONAL_LIBRARY.md)).
- **Inventaire et gestion** : créer ou modifier une œuvre (`/films/nouveau`, `/films/<film_id>/modifier`), gérer les exemplaires, leur quantité et leur disponibilité (`/films/<film_id>/exemplaires/nouveau`), valider l’attribution ou le retour d’un exemplaire (`/emprunts/<loan_id>/valider`), importer ou exporter le catalogue JSON/CSV (`/transfert`) et administrer les comptes (`/administration`), avec rôles et concurrence revérifiés côté API ([inventaire frontend](frontend-inventory.md), [administration des comptes](quality/SIGNATURE_ACCOUNT_DIRECTORY.md)).

## Rendus académiques A, B et C

| Exercice RT0705 | Geste vérifiable en profil pédagogique | Preuves publiées |
| --- | --- | --- |
| Exercice A (`RT0705-REQ-019`) | Ouvrir `GET /page-simple` : HTTP `200`, page HTML « Bienvenue dans CineVault » servie par Flask sans appel métier nécessaire | [Campagne pédagogique](pedagogical-validation.md), [empreintes des six pièces](../evidence/academic-20261109/manifest.json) |
| Exercice B (`RT0705-REQ-020`) | Saisir et soumettre une œuvre sur `/films/nouveau` : traitement Python Web/API, confirmation « Film enregistré. » et fiche Jinja | [Campagne pédagogique](pedagogical-validation.md), [traçabilité RT0705](requirements/TRACEABILITY.md) |
| Exercice C (`RT0705-REQ-021`) | Contrôler l’égalité entre l’objet persisté dans `/data/films.json`, la réponse REST `/api/films` et la fiche Jinja, y compris après recréation des conteneurs | [Chaîne JSON/API/Jinja](../evidence/academic-20261109/browser-json-chain.json), [reçu Compose](../evidence/public/compose-clean-clone-20261126.json) |

Les 28 exigences du sujet RT0705 restent suivies séparément des extensions Enterprise dans [docs/requirements/TRACEABILITY.md](requirements/TRACEABILITY.md) ; les captures VS Code et les 16 contrôles Compose isolés du 9 novembre restent rattachés à ce jalon.

## Accès aux preuves JSON, MongoDB, réseau, sécurité et tests

| Domaine | Documents de référence et reçus vérifiables |
| --- | --- |
| JSON et contrat REST | [Architecture](architecture.md), [contrat API](api.md), [dictionnaire des données](data-dictionary.md), [corpus exécutable](examples/README.md) (93 échanges, 44 opérations OpenAPI, 23 tests) et [manifeste académique](examples/academic-json/manifest.json) |
| MongoDB | [ADR 0001](adr/0001-json-mongodb.md), [étude moteur exécutée](quality/MONGODB_ENGINE_STUDY.md), [services communs sur MongoDB réel](quality/MONGODB_SERVICE_CONTRACTS.md), [staging MongoDB](staging-mongodb.md), [sauvegarde portable chiffrée](operations/MONGODB_BACKUP.md) et [qualification native](quality/MONGODB_PORTABLE_BACKUP.md) (393 documents, 40 index, 31 appels partagés) |
| Réseau et exploitation | [Profils et segmentation](deployment-profiles.md) (Overlay chiffrés `interne`, `front`, `data`, `edge`, flux Swarm TCP `2377`, TCP/UDP `7946`, UDP `4789`, IPsec ESP), [observabilité](observability.md) (`X-Request-ID`, `api_request_ids`), [précontrôle 3 VM du 26 nov.](../evidence/public/swarm-predeployment-readiness-20261126.json) et [relevé du 27 nov.](../evidence/public/signature-staging-readiness-20261127.json) |
| Sécurité | [Matrice ASVS 5.0.0](security/ASVS_MATRIX.md) (345 contrôles, sans conformité globale annoncée), [écarts vérifiés](security/ASVS_FINDINGS.md), [grille défensive Signature](quality/SIGNATURE_DEFENSIVE_QUALIFICATION.md) et [audit indépendant des 24 critères](audit-final.md) |
| Tests et index des preuves | [Synthèse v1.0.0](validation-current.md), [qualification Enterprise 2.1](quality/ENTERPRISE_21_QUALIFICATION.md), [gate navigateur avec deux services réels](quality/BROWSER_PAIR_GATE.md) et [index des preuves publiques et privées](../evidence/README.md) |

### Lecture des statuts de preuve

- **Statique** : déclarations des huit manifests Compose/Swarm, modèles d’architecture, schémas, procédures et workflows CI déclarés (leur présence ne vaut pas exécution CI de la présente révision documentaire).
- **Constaté (daté et borné)** : déploiement v1.0.0 et observation RemoteLabz, profils Compose locaux sur clones propres, corpus JSON, essais de composants MongoDB/Caddy, sauvegardes/restaurations natives `age` + MongoDB et portail publié. Le [manifeste RC3](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc3/delivery-manifest.json) fixe les contrôles de la livraison du 4 décembre : CI/GHCR, signatures, A/B/C, TLS 1.3, Swarm, sauvegarde/restauration et pare-feu.
- **Non démontré / ouvert pour la livraison RC3** : accès du poste évaluateur, persistance du pare-feu au prochain redémarrage de maintenance, supervision indépendante du poste opérateur, démarrage autonome depuis le disque des VM2/3, haute disponibilité, réplication multi-hôte, restauration après panne physique de disque et analyse des couches OCI sous-jacentes de MongoDB. HTTPS est privé, accessible via OpenVPN ; aucune exposition publique Internet n'est revendiquée. La clôture exhaustive de Magnum Opus reste séparée.
