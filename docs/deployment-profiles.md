# Profils de déploiement CineVault

Ce guide recense les profils Compose et Docker Swarm effectivement déclarés dans ce dépôt d’infrastructure en vue de la remise GitHub du **10 décembre 2026**. Il repose sur la lecture directe des six manifests présents ([compose.yaml](../compose.yaml), [compose.enterprise.yaml](../compose.enterprise.yaml), [stack.yaml](../stack.yaml), [stack.enterprise.yaml](../stack.enterprise.yaml), [stack.mongodb-staging.yaml](../stack.mongodb-staging.yaml) et [stack.mongodb-staging.https.yaml](../stack.mongodb-staging.https.yaml)) ainsi que des recettes de support et reçus datés du projet.

Trois périmètres restent explicitement séparés :

- **Observation RemoteLabz du 30 novembre 2026 (constatée)** : trois nœuds `Ready`, manager dédié en `Drain` et stack stable Enterprise v1 active avec deux services à `1/1`. Les images qui y tournent relèvent du jalon historique **v1.0.0** (API `6a86f2e`, Web `f3d10cb`, déployées par digest GHCR le 9 novembre 2026). Elles sont distinctes du candidat Enterprise 2.1 / Signature à qualifier.
- **Candidat Enterprise 2.1 / Signature (en qualification)** : les profils locaux Compose et les composants isolés du staging MongoDB ont été testés, mais la publication des images applicatives 2.1 reste bloquée au scan OpenSSL et le staging intégré avec images signées reste non exécuté sur RemoteLabz.
- **Démonstration publique Vercel (en préparation)** : démonstration publique séparée, hors des manifests Compose/Swarm de ce dépôt. Elle ne partage ni secret, ni volume, ni donnée avec le laboratoire RemoteLabz et n’est pas présentée ici comme qualifiée ou déployée.

## Topologie et séparation des flux

Dans tous les profils Compose et Swarm, la séparation trois tiers est conservée : le navigateur dialogue avec la présentation Flask/Jinja (`cinevault-web` ou `web`, port interne `5000`), qui appelle l’API REST Flask/Gunicorn (`cinevault-api` ou `api`, port interne `8000`) en HTTP/JSON. La présentation ne monte jamais le stockage métier et ne dispose d’aucun chemin réseau vers MongoDB.

```mermaid
flowchart LR
    Client["Navigateur ou tunnel SSH opérateur"]
    Proxy["Caddy TLS 1.3 (surcouche staging HTTPS)"]
    Web["Présentation Flask/Jinja (:5000)"]
    Api["API REST Flask/Gunicorn (:8000)"]
    Json["Stockage JSON local (/data)"]
    Mongo["MongoDB 8.0.38 replica set TLS (:27017)"]
    Manager["Manager Swarm (Drain, orchestration seule)"]

    Client -->|"HTTP local ou tunnel SSH"| Web
    Client -->|"HTTPS TLS 1.3 privé (edge)"| Proxy
    Proxy -->|"HTTP interne (edge)"| Web
    Web -->|"HTTP/JSON (interne ou front)"| Api
    Api -->|"Mode JSON exclusif"| Json
    Api -->|"Mode MongoDB exclusif, TLS + SCRAM (data)"| Mongo
    Manager -.->|"Orchestration sans tâche applicative"| Web
    Manager -.->|"Orchestration sans tâche applicative"| Api
```

## Matrice des profils

| Profil | Manifest(s) | Persistance active | Services et réplicas | Exposition réseau | Statut de preuve |
| --- | --- | --- | --- | --- | --- |
| Local pédagogique Compose | [compose.yaml](../compose.yaml) | JSON legacy (`/data/films.json`) | `cinevault-api` (1), `cinevault-web` (1) | Web `127.0.0.1:8080 -> 5000` ; API non publiée | Constaté localement (Docker Desktop le 26 nov. ; Compose isolé sur VM1 le 9 nov.) |
| Local Enterprise Compose | [compose.yaml](../compose.yaml) + [compose.enterprise.yaml](../compose.enterprise.yaml) | JSON v2 (`STORAGE_BACKEND=json`, `/data/enterprise.json`) | `cinevault-api` (1), `cinevault-web` (1) | Web `127.0.0.1:8080 -> 5000` ; API non publiée | Constaté localement (Docker Desktop le 26 nov.) |
| Swarm pédagogique historique | [stack.yaml](../stack.yaml) | JSON legacy (`/data/films.json`) | `cinevault-api` (1), `cinevault-web` (1) | Web `8080 -> 5000` mode `host` ; API non publiée | Statique (procédure pédagogique initiale, distincte de la stack Enterprise exécutée) |
| Swarm Enterprise v1 (JSON v2) | [stack.enterprise.yaml](../stack.enterprise.yaml) | JSON v2 (`/data/enterprise.json`, volume externe) | `cinevault-api` (1), `cinevault-web` (1) | Web `8080 -> 5000` mode `host` + tunnel SSH opérateur ; API non publiée | Constaté sur RemoteLabz v1.0.0 (9 nov., 25 contrôles) ; stack observée active à 1/1 |
| Swarm staging MongoDB (HTTP interne) | [stack.mongodb-staging.yaml](../stack.mongodb-staging.yaml) | MongoDB (`STORAGE_BACKEND=mongodb`, base `cinevault_stage`, `cv-stage-rs`) | `mongo` (1), `api` (`CINEVAULT_STAGE_APP_REPLICAS`, défaut `0`), `web` (défaut `0`) | 0 port publié ; accès opérateur par SSH | Statique + rendus `stack config` et essais de composants VM1/VM2 ; déploiement intégré signé non démontré |
| Swarm staging MongoDB + HTTPS privé | [stack.mongodb-staging.yaml](../stack.mongodb-staging.yaml) + [stack.mongodb-staging.https.yaml](../stack.mongodb-staging.https.yaml) | MongoDB (`cinevault_stage`) + proxy Caddy TLS 1.3 | `mongo` (1), `api` (défaut `0`), `web` (défaut `0`), `https` (défaut `0`) | 0 port Swarm publié ; `cinevault-stage.test:8443` interne sur `edge` | Statique + rendus `stack config`, essais locaux et proxy/MongoDB isolés sur VM ; staging intégré signé non démontré |
| Démonstration publique Vercel | Hors manifests Compose/Swarm | Séparée du laboratoire | Hors cluster RemoteLabz | Démonstration publique séparée | Non démontré (en préparation) |

## Contrats Web, REST JSON et sélection MongoDB

La frontière applicative repose sur deux invariants décrits dans l’[ADR 0001](adr/0001-json-mongodb.md) et le [guide d’architecture](architecture.md) :

- **Protocole interne uniforme** : le Web appelle l’API uniquement en HTTP/JSON (`API_URL=http://cinevault-api:8000` en Compose, `stack.yaml` et `stack.enterprise.yaml` ; `API_URL=http://api:8000` en staging). Les contrôleurs REST ne contiennent pas de requêtes PyMongo.
- **Sélection exclusive du moteur au démarrage** :
  - **JSON pédagogique** (`compose.yaml`, `stack.yaml`) : `DATA_FILE=/data/films.json`, `ENTERPRISE_ENABLED` inactif. Conserve le format `{films: [...]}` inspectable pour les exercices RT0705 A, B et C.
  - **JSON Enterprise v2** (`compose.enterprise.yaml`, `stack.enterprise.yaml`) : `ENTERPRISE_ENABLED="true"`, `ENTERPRISE_DATA_FILE=/data/enterprise.json` (`STORAGE_BACKEND=json` explicite dans l’overlay Compose). Un verrou fichier interprocessus protège chaque transaction lecture-modification-écriture suivie d’un remplacement atomique.
  - **MongoDB Enterprise** (`stack.mongodb-staging.yaml`) : `ENTERPRISE_ENABLED="true"`, `STORAGE_BACKEND=mongodb`, `MONGODB_DATABASE=cinevault_stage`, `MONGODB_URI_FILE=/run/secrets/mongo_app_uri`. Le modèle documentaire couvre 12 collections et 40 index (28 index déclarés plus les index `_id`) dans un replica set mono-membre (`cv-stage-rs`) requis pour les transactions multidocuments.
- **Absence de double écriture et de repli silencieux** : aucune mutation n’est écrite simultanément dans JSON et MongoDB. Une indisponibilité de MongoDB entraîne un refus contrôlé (`HTTP 503`) côté API et côté Web, jamais un basculement silencieux vers un fichier local.
- **Métadonnées externes opt-in** : `METADATA_ENABLED` vaut `false` par défaut dans `compose.enterprise.yaml` et `stack.enterprise.yaml` (avec `WIKIMEDIA_USER_AGENT` vide par défaut), et est fixé à `"false"` dans le staging isolé `stack.mongodb-staging.yaml`. L’activation réelle avec recherche et aperçu Wikidata/Wikimedia a été constatée sur le déploiement v1.0.0 du 9 novembre ([synthèse v1](validation-current.md)).

## Stockage, volumes et confinement des données

| Profil | Service | Volumes et montages déclarés | Fichiers et rôle | Exécution et confinement |
| --- | --- | --- | --- | --- |
| `compose.yaml` | `cinevault-api` | `../cinevault-api/app:/srv/cinevault/app:ro` ; volume `cinevault-data:/data` | `/data/films.json` | Code hôte en lecture seule ; données inscriptibles (UID/GID `10001` vérifié en essai local) |
| `compose.yaml` | `cinevault-web` | `../cinevault-web/app:/srv/cinevault/app:ro` | Aucun stockage métier | Code hôte en lecture seule ; `depends_on: cinevault-api (service_healthy)` |
| `compose.yaml` + `compose.enterprise.yaml` | `cinevault-api` | Mêmes montages que `compose.yaml` (employer `-p` distinct pour un volume séparé) | `/data/enterprise.json`, `/data/metadata-cache.json` | Initialisation explicite `V2Store('/data/enterprise.json').initialize()` et bootstrap admin requis sur volume neuf |
| `stack.yaml` | `cinevault-api` | Volume local `cinevault-data:/data` | `/data/films.json` | Image embarquant son code ; aucun montage hôte |
| `stack.enterprise.yaml` | `cinevault-api` | Volume externe `cinevault-enterprise-data:/data` ; `tmpfs` `/tmp` (64 Mio) | `/data/films.json`, `/data/enterprise.json`, `/data/metadata-cache.json` | `user: "10001:10001"`, `read_only: true`, `cap_drop: [ALL]` |
| `stack.enterprise.yaml` | `cinevault-web` | `tmpfs` `/tmp` (64 Mio) | Aucun volume persistant | `user: "10001:10001"`, `read_only: true`, `cap_drop: [ALL]` |
| `stack.mongodb-staging.yaml` | `mongo` | Volume externe `cvstage_mongo_data_v1:/data/db` ; `tmpfs` `/tmp` (64 Mio) et `/data/configdb` (16 Mio) | Base `cinevault_stage`, replica set `cv-stage-rs` (`--wiredTigerCacheSizeGB 0.256`, `--oplogSize 128`) | `user: "999:999"`, `read_only: true`, `cap_drop: [ALL]`, `MONGOSH_DISABLE_TELEMETRY="1"` |
| `stack.mongodb-staging.yaml` | `api` | Volume externe `cvstage_api_sidecars_v1:/data` ; `tmpfs` `/tmp` (64 Mio) | `/data/registration-admission.json`, `/data/metadata-cache.json` uniquement | `user: "10001:10001"`, `read_only: true`, `cap_drop: [ALL]` |
| `stack.mongodb-staging.yaml` | `web` | `tmpfs` `/tmp` (64 Mio) | Aucun volume persistant | `user: "10001:10001"`, `read_only: true`, `cap_drop: [ALL]` |
| `stack.mongodb-staging.https.yaml` | `https` | `tmpfs` `/tmp` (16 Mio) ; config Swarm `https_config` → `/etc/caddy/Caddyfile` (`0444`) | Configuration statique [Caddyfile](../docker/caddy-staging/Caddyfile) | `user: "10001:10001"`, `read_only: true`, `cap_drop: [ALL]` |

Points d’attention issus des manifests et des essais :

- **Syntaxe `tmpfs` sous Swarm** : les manifests Swarm Enterprise et staging utilisent la forme longue `volumes: type: tmpfs` (`67108864` octets pour 64 Mio, `16777216` octets pour 16 Mio). La forme courte `tmpfs:` avait été ignorée dans le laboratoire Swarm, bloquant Gunicorn faute de `/tmp` inscriptible ([déploiement Swarm Enterprise](deploiement-swarm-enterprise.md)).
- **Ancrage local des volumes** : tous les volumes Swarm (`cinevault-data`, `cinevault-enterprise-data`, `cvstage_mongo_data_v1`, `cvstage_api_sidecars_v1`) sont des volumes `local` propres au worker API. Changer de label ou ajouter une seconde réplique API ne réplique ni ne déplace ces données.
- **Séparation des magasins** : un volume neuf destiné au mode Enterprise JSON ou au staging MongoDB doit être préparé explicitement sans écraser un volume existant. En staging MongoDB, les volumes `cvstage_mongo_data_v1` (UID `999`, mode `0700`) et `cvstage_api_sidecars_v1` (UID `10001`, mode `0700`) sont créés et contrôlés vides avant le premier démarrage ([staging MongoDB](staging-mongodb.md)).

## Réseaux, placement et ressources

| Profil | Réseaux déclarés | Ports publiés | Placement Swarm | Limites / réservations | Redémarrage et mise à jour |
| --- | --- | --- | --- | --- | --- |
| `compose.yaml` (+ `compose.enterprise.yaml`) | Bridge local `interne` | Web `127.0.0.1:8080:5000` ; API aucun | Non applicable (mono-hôte) | Non bornées dans le YAML | `restart: unless-stopped` |
| `stack.yaml` | Overlay `interne` (non chiffré) | Web `8080:5000` (`mode: host`) ; API aucun | API `cinevault == api` ; Web `cinevault == web` | Non bornées dans le YAML | `on-failure` (5 s) ; `parallelism: 1`, `order: stop-first` |
| `stack.enterprise.yaml` | Overlay `interne` (`encrypted: ""`) | Web `8080:5000` (`mode: host`) ; API aucun | API `cinevault == api` ; Web `cinevault == web` ; Manager `Drain` | API `1.0 CPU / 512M` (rés. `128M`) ; Web `1.0 CPU / 256M` (rés. `64M`) | `stop_grace_period: 20s` ; `on-failure` (5 s, 5 essais / 120 s) ; `stop-first`, `monitor: 30s`, `failure_action: rollback` |
| `stack.mongodb-staging.yaml` | Overlay `front` (`internal: true`, `encrypted: ""`) ; `data` (`internal: true`, `encrypted: ""`, `attachable: true`) | 0 port publié | `mongo` et `api` sur `cinevault == api` ; `web` sur `cinevault == web` ; Manager `Drain` | `mongo` `0.75 CPU / 768M` (rés. `384M`) ; `api` `0.75 CPU / 384M` (rés. `128M`) ; `web` `0.5 CPU / 256M` (rés. `64M`) | `stop_grace_period`: `30s` (`mongo`), `20s` (`api`/`web`) ; `on-failure` (5 s, 3 essais / 120 s) ; `stop-first`, `monitor: 45s`, `failure_action: pause` |
| `stack.mongodb-staging.https.yaml` | Ajoute overlay `edge` (`internal: true`, `encrypted: ""`, non `attachable`) ; `web` rejoint `[front, edge]`, `https` rejoint `[edge]` | 0 port publié | `https` sur `cinevault == web` | `https` `0.25 CPU / 128M` (rés. `32M`) | `on-failure` (5 s, 3 essais / 120 s) ; `stop-first`, `monitor: 45s`, `failure_action: pause` |

Précisions réseau et capacité :

- **Isolation par segments en staging** : `https` ne voit que `web` (`edge`), `web` ne voit que `api` (`front`), `api` joint `mongo` (`data`) via l’alias DNS `mongo.cv-stage.internal` (`endpoint_mode: dnsrr`). Le réseau `data` est `attachable: true` afin de lancer les conteneurs opérateurs de provisionnement et de migration sans publier le port `27017`.
- **Exposition en `mode: host`** : dans `stack.yaml` et `stack.enterprise.yaml`, le port `8080` est publié sur les interfaces du worker Web selon son filtrage hôte ; il n’est pas restreint automatiquement à `127.0.0.1`. L’accès opérateur depuis le poste passe par un tunnel SSH lié à `127.0.0.1:8080`.
- **Flux Swarm à vérifier avant installation** : TCP `2377` (contrôle), TCP/UDP `7946` (découverte), UDP `4789` (VXLAN Overlay) et trafic IPsec (ESP) pour l’option `encrypted`. Des sondes UDP seules ne prouvent pas le transport Overlay effectif.
- **Budget de capacité sur RemoteLabz** : les relevés en lecture seule des 26 et 27 novembre sur les trois VM ([reçu du 26 nov.](../evidence/public/swarm-predeployment-readiness-20261126.json), [reçu du 27 nov.](../evidence/public/signature-staging-readiness-20261127.json)) confirment 2 CPU logiques par nœud, environ 1 485 à 1 507 Mio de RAM disponible et environ 5,52 Gio libres sur le disque Docker du worker API. Les limites cumulées de `mongo` et `api` en staging représentent `1 152 Mio` sur VM2 ; le budget disque résiduel réel après chargement des images signées reste à fixer avant déploiement (`deployment_disk_budget_established: false`).

## Secrets et variables sensibles (sans valeurs)

Aucune clé, aucun mot de passe, aucun certificat privé ni aucune URI authentifiée ne figure dans les manifests ou dans ce dépôt. Les valeurs sont fournies hors Git via fichiers privés ou entrée standard lors de la création des secrets Docker.

| Profil | Identifiant déclaré | Source externe ou variable d’entrée | Service(s) destinataire(s) | Cible montée ou variable lue | Droits déclarés |
| --- | --- | --- | --- | --- | --- |
| `compose.yaml`, `stack.yaml` | `SECRET_KEY` | Variable d’environnement du processus (≥ 32 octets aléatoires stables) | `cinevault-web` | Variable `SECRET_KEY` | Non chiffré comme Docker secret ; visible aux administrateurs Docker |
| `compose.enterprise.yaml` | `auth_throttle` | Fichier local via `CINEVAULT_AUTH_KEY_FILE` | `cinevault-api` | `/run/secrets/auth_throttle` (`AUTH_THROTTLE_KEY_FILE`) | Fichier privé lisible par UID `10001` |
| `compose.enterprise.yaml` | `web_session` | Fichier local via `CINEVAULT_WEB_KEY_FILE` (`SECRET_KEY: ""`) | `cinevault-web` | `/run/secrets/web_session` (`SECRET_KEY_FILE`) | Fichier privé lisible par UID `10001` |
| `compose.enterprise.yaml` | `client_context` | Fichier local via `CINEVAULT_CLIENT_CONTEXT_KEY_FILE` | `cinevault-api`, `cinevault-web` | `/run/secrets/client_context` (`CLIENT_CONTEXT_KEY_FILE`) | Fichier privé partagé API/Web, lisible par UID `10001` |
| `stack.enterprise.yaml` | `auth_throttle`, `web_session`, `client_context` | Secrets Swarm externes `cinevault_auth_throttle_v1`, `cinevault_web_session_v1`, `cinevault_client_context_v1` | API (`auth_throttle`, `client_context`), Web (`web_session`, `client_context`) | `/run/secrets/<cible>` | `uid: 10001`, `gid: 10001`, `mode: 0400` |
| `stack.mongodb-staging.yaml` | `mongo_server_tls`, `mongo_replica_key`, `mongo_ca` | Secrets Swarm externes `cvstage_mongo_server_tls_v1`, `cvstage_mongo_replica_key_v1`, `cvstage_mongo_ca_v1` | `mongo` | `/run/secrets/server_tls`, `/run/secrets/replica_key`, `/run/secrets/mongo_ca` | `uid: 999`, `gid: 999`, `mode: 0400` |
| `stack.mongodb-staging.yaml` | `mongo_app_uri`, `mongo_ca`, `auth_throttle`, `client_context` | Secrets Swarm externes `cvstage_mongo_app_uri_v1`, `cvstage_mongo_ca_v1`, `cvstage_auth_throttle_v1`, `cvstage_client_context_v1` | `api` | `/run/secrets/mongo_app_uri`, `/run/secrets/mongo_ca`, `/run/secrets/auth_throttle`, `/run/secrets/client_context` | `uid: 10001`, `gid: 10001`, `mode: 0400` |
| `stack.mongodb-staging.yaml` | `web_session`, `client_context` | Secrets Swarm externes `cvstage_web_session_v1`, `cvstage_client_context_v1` | `web` | `/run/secrets/web_session`, `/run/secrets/client_context` | `uid: 10001`, `gid: 10001`, `mode: 0400` |
| `stack.mongodb-staging.https.yaml` | `https_cert`, `https_key` | Secrets Swarm externes `cvstage_https_cert_v1`, `cvstage_https_key_v1` | `https` uniquement | `/run/secrets/https_cert`, `/run/secrets/https_key` | `uid: 10001`, `gid: 10001`, `mode: 0400` |

Règles complémentaires :

- Les clés privées des autorités de certification (CA MongoDB et CA HTTPS de staging) restent **hors Swarm**.
- En mode Enterprise, `CLIENT_CONTEXT_REQUIRED="true"` impose la signature du contexte visiteur avec une clé dédiée distincte de `auth_throttle` et `web_session`.
- En staging MongoDB, les identités SCRAM sont séparées (`cvstage_bootstrap`, `cvstage_provisioner`, `cvstage_import`, `cvstage_reader`, `cvstage_application`) ; le secret `cvstage_mongo_app_uri_v1` porte uniquement le compte CRUD limité à `cinevault_stage` ([staging MongoDB](staging-mongodb.md)).

## TLS, chiffrement de transport et cookies

- **Local Compose, `stack.yaml` et `stack.enterprise.yaml`** : `COOKIE_SECURE` vaut `false` par défaut. En local, le trafic reste en HTTP sur `127.0.0.1:8080`. Sur RemoteLabz v1, l’opérateur accède au worker Web via un tunnel SSH loopback (transport distant chiffré par SSH, mais aucune terminaison HTTPS publique n’est fournie ni annoncée).
- **Overlay chiffré inter-nœuds** : `stack.enterprise.yaml` (`interne`), `stack.mongodb-staging.yaml` (`front`, `data`) et `stack.mongodb-staging.https.yaml` (`edge`) activent `driver_opts: {encrypted: ""}` sur leurs réseaux Overlay.
- **TLS MongoDB (`stack.mongodb-staging.yaml`)** : `mongod` impose `--tlsMode requireTLS` avec `/run/secrets/server_tls` (SAN `mongo.cv-stage.internal` et `localhost`) et `/run/secrets/mongo_ca`, plus `--tlsAllowConnectionsWithoutCertificates` afin que l’authentification cliente repose sur `SCRAM-SHA-256` (`authSource=admin`, `replicaSet=cv-stage-rs`, `tls=true`, `tlsCAFile=/run/secrets/mongo_ca`).
- **Variante HTTPS privée (`stack.mongodb-staging.https.yaml` + [Caddyfile](../docker/caddy-staging/Caddyfile))** :
  - Caddy désactive son API d’administration, la persistance de configuration, l’installation de CA système et le HTTPS automatique (`admin off`, `persist_config off`, `skip_install_trust`, `auto_https off`).
  - Il impose `strict_sni_host on`, `protocols h1 h2` et TLS 1.3 uniquement (`protocols tls1.3 tls1.3`) sur `https://cinevault-stage.test:8443`, émet `Strict-Transport-Security: max-age=300` et relaie uniquement vers `web:5000`.
  - La surcouche positionne `COOKIE_SECURE="true"` sur `web`.
- **Rotations documentées** : le renouvellement du certificat Caddy (`v1` → `v2` avec `rollback`), le rollover de la CA MongoDB en quatre phases (`A` → `A+B` → `B`) et la rotation de l’identité SCRAM applicative sont décrits et éprouvés en bancs isolés dans [docs/staging-mongodb.md](staging-mongodb.md).

## Journaux, sondes et observabilité

- **Rotation Docker** : `stack.enterprise.yaml`, `stack.mongodb-staging.yaml` et `stack.mongodb-staging.https.yaml` configurent tous leurs services avec `logging: driver: json-file`, `max-size: "10m"`, `max-file: "3"`.
- **Journaux structurés assainis** ([observabilité](observability.md)) : l’API et le Web émettent un événement JSON par réponse Flask contenant durée en millisecondes, modèle de route (`route` ou `unmatched`), code HTTP et UUIDv4 retourné dans `X-Request-ID`. Le Web y ajoute `api_request_ids` (au plus huit identifiants API corrélés). Les journaux d’accès Gunicorn bruts sont désactivés ; aucun corps, cookie, jeton, paramètre de recherche ni chemin concret n’est enregistré.
- **Portée distincte des healthchecks** :
  - Web `GET /health` (`:5000`) vérifie uniquement le processus Web, pas la disponibilité de l’API.
  - API `GET /health` (`:8000`) vérifie le stockage sélectionné et retourne `503` lorsque MongoDB est indisponible.
  - MongoDB (`stack.mongodb-staging.yaml`) exécute `mongosh --norc --quiet --host localhost --tls --tlsCAFile /run/secrets/mongo_ca --eval "quit(db.adminCommand({ping:1}).ok ? 0 : 1)"` (toutes les `30s`, timeout `10s`, `start_period: 45s`, 3 échecs). Cette sonde teste le processus et TLS, pas l’état primaire ni les privilèges applicatifs.
- **Exploitation et supervision** : `scripts/summarize_http_logs.py` agrège comptes HTTP, taux `5xx`, percentiles `p50`/`p95`/`p99` et corrélations `--request-id`. La [sonde d’exploitation](quality/OPERATING_PROBE.md) (`scripts/check_operational_health.py` et `scripts/show_operational_status.py`) combine `/health`, résumé HTTP, fraîcheur des sauvegardes/restaurations, capacité Swarm et échéances TLS (`--tls-policy`), avec un superviseur hors VM vérifié sur banc local mais encore à qualifier sur le staging intégré.

## Reconstruction des images et livraison

- **Images applicatives** :
  - Développement local (`compose.yaml`) : construction depuis les clones voisins `../cinevault-api` et `../cinevault-web`.
  - Déploiement Swarm : références immuables par digest GHCR (`ghcr.io/hymathew/cinevault-api@sha256:...` et `ghcr.io/hymathew/cinevault-web@sha256:...`) passées via `CINEVAULT_API_IMAGE`/`CINEVAULT_WEB_IMAGE` (v1) ou `CINEVAULT_STAGE_API_IMAGE`/`CINEVAULT_STAGE_WEB_IMAGE` (staging).
  - Chaîne de qualification 2.1 : les commits candidats sont fixés dans [.github/qualification-sources.json](../.github/qualification-sources.json). La reproduction locale utilise BuildKit `0.34.2` épinglé par digest, Buildx `0.38.1` et `scripts/check_image.py`. Avant déploiement staging, `scripts/check_staging_image_pair.py`, `scripts/check_staging_image_release.py` et `scripts/verify_registry_image.py` rapprochent les archives `image-audit` et `image-verified-provenance`, les rapports Syft/Grype, les digests GHCR et les attestations Sigstore de la tentative exacte ([staging MongoDB](staging-mongodb.md)).
  - **Blocage actuel** : les audits des images applicatives 2.1 restent bloqués par cinq CVE OpenSSL classées High par Grype ; les images 2.1 ne sont donc ni publiées ni attestées ([qualification 2.1](quality/ENTERPRISE_21_QUALIFICATION.md)).
- **Images de support du staging** :
  - **MongoDB** ([Dockerfile MongoDB](../docker/mongodb-staging/Dockerfile)) : part de `mongo@sha256:d819ca7f8e564eb253ae6dc9cac330386c56e6919f3570a74c04f04679433117` (8.0.38), remplace `js-yaml` par la version `3.15.2` contrôlée par SHA-256 (`7f005cf0...`), et se construit hors réseau (`--network none`, `SOURCE_DATE_EPOCH=1795219200`).
  - **Caddy** ([Dockerfile Caddy](../docker/caddy-staging/Dockerfile)) : part de `golang:1.26.11-bookworm@sha256:66c04b38...` et du commit Caddy `679806f92d49e5b494200f2e90a93f228203a418`, vérifie les sommes de modules puis compile sans réseau (`CGO_ENABLED=0`) un binaire statique dans une image `scratch` exécutée en `10001:10001`.
  - Les deux images support ont passé un nouveau scan Grype le 27 novembre sans constat High ni Critical (reçu consigné dans [docs/staging-mongodb.md](staging-mongodb.md)).
- **Rapports scientifiques** : les éditions PDF conservent leurs procédures de reconstruction dédiées ([rapport original v1](../report/README.md), [rapport Signature](../report/signature/README.md)) et ne sont pas reconstruites lors de cette mise à jour documentaire.

## Tests et contrôles par niveau

| Niveau | Commandes ou outils de référence | Ce qui est vérifié | Ce qui n’est pas démontré par ce seul niveau |
| --- | --- | --- | --- |
| Syntaxe et agencement des manifests | `docker compose -f compose.yaml config --quiet`, `docker stack config -c ...`, [test_compose_layout.py](../tests/test_compose_layout.py), [test_staging_https_layout.py](../tests/test_staging_https_layout.py), [check_docs.py](../scripts/check_docs.py) | Interpolation, secrets requis, zéro port publié en staging, réseaux internes chiffrés, intégrité des liens Markdown | Exécution réelle des services, résolution réseau ou santé runtime |
| Socle pédagogique et Compose local | [deploiement.md](deploiement.md), [pedagogical-validation.md](pedagogical-validation.md), [reçu du 26 nov.](../evidence/public/compose-clean-clone-20261126.json) | Exercices A/B/C, montages `app:ro`, volume persistant après `down`/`up`, mode Enterprise JSON sur clones propres | Comportement multi-nœuds Swarm ou backend MongoDB |
| Paire HTTP/navigateur et soutenance | `scripts/check_browser_pair.py` ([gate navigateur](quality/BROWSER_PAIR_GATE.md)), `scripts/check_signature_rehearsal.py` ([soutenance](soutenance-signature.md)) | Parcours authentifiés, droits, concurrence, reprise de créations incertaines, captures et corrélation journaux | Déploiement Swarm, TLS public ou bascule complète MongoDB |
| Précontrôle et composants Swarm | `scripts/check_swarm_readiness.py`, `scripts/check_staging_https.py`, [grille défensive](quality/SIGNATURE_DEFENSIVE_QUALIFICATION.md) | État lecture seule des 3 VM, budget disque avant déploiement, TLS 1.3 / HSTS / refus CA ou SNI en composants isolés | Staging intégré avec le couple d’images applicatives 2.1 signées |
| Sauvegarde et restauration MongoDB | `tools/mongodb_backup`, `unittest test_mongodb_backup.py`, [qualification native](quality/MONGODB_PORTABLE_BACKUP.md) | Gel transactionnel, chiffrement `age`, intégrité BSON/index sur base neuve, refus de cible non vide ou altérée | Reprise après perte physique de disque sur le cluster ou SLA/RTO garanti |

Les workflows GitHub Actions déclarés (dont [.github/workflows/docs.yml](../.github/workflows/docs.yml)) ne sont pas exécutés lors de cette révision documentaire ; seuls les runs explicitement datés et liés dans les synthèses de qualification attestent d’une exécution CI passée.

## Sauvegarde, restauration et retour arrière

### Profils JSON (pédagogique et Enterprise v2)

- **Sauvegarde** : identifier le volume local sur le worker API, suspendre de façon contrôlée les écritures API, copier le volume vers un stockage protégé hors VM, puis redémarrer et contrôler l’état ([vérification et reprise](validation-reprise.md)). Ne jamais réinitialiser un fichier vide par-dessus un fichier existant ou corrompu.
- **Restauration Enterprise avec quarantaine** : ne pas remettre en ligne une copie brute contenant d’anciennes sessions ou mots de passe. Utiliser `app/recovery.py` vers une cible absente sur un volume de reprise distinct : la commande invalide les anciens mots de passe, désactive les comptes, purge les sessions, conserve les prêts, annule ou expire les attentes et crée un nouvel administrateur (ou conserve l’UUID d’un administrateur vérifié par canal indépendant via `--retain-verified-admin`, éprouvé localement sur 10 000 comptes à la révision API `f4457ac`). Mettre ensuite à jour `ENTERPRISE_DATA_FILE` et renouveler les clés des services.

### Profils MongoDB (staging et reprise portable)

- **Sauvegarde chiffrée hors VM** ([guide opérateur](operations/MONGODB_BACKUP.md)) : l’outil public `tools/mongodb_backup` utilise `mongodump` (Database Tools `100.20.0`), `age` (`1.3.2`) et des comptes source distincts (`backupReader` en lecture, `backupFreeze` limité au coordinateur `coordination / business`). Un gel transactionnel (30 s par défaut, max 45 s) vérifie l’absence d’écritures concurrentes pendant le dump chiffré en flux ; aucun dump clair n’est écrit sur disque. La clé privée hybride `age -pq` reste hors du serveur source et hors des sauvegardes.
- **Vérification et rétention** : sur l’hôte hors VM, `verify --expected-sha256 <SHA_DU_RECU> --maximum-age-hours 24` contrôle le condensat de confiance, l’authentification complète et l’âge de capture. `retention-plan --keep-days 30 --keep-minimum 7 --maximum-age-hours 24` produit un plan de rétention sans rien supprimer. `rotate` rechiffre une archive vers de nouveaux destinataires sans réécrire l’original.
- **Restauration isolée** : `restore` n’accepte qu’une base neuve sur un processus MongoDB isolé distinct (jamais `--drop`), réserve `_cinevault_restore_claim`, vérifie l’intégralité BSON/options/index puis finalise la quarantaine. Compatibilité serveur vérifiée : une archive `8.0.34` se restaure sur `8.0.34` ou `8.0.38` ; une archive `8.0.38` exige une cible `8.0.38`. En cas de résultat `finalization_unknown` ou d’échec, maintenir la cible isolée sans trafic.
- **Retour arrière Swarm et retour vers JSON** : `docker service rollback` restaure uniquement la spécification Swarm (`PreviousSpec`), pas les données. Pour revenir à JSON après de nouvelles écritures MongoDB, mettre à zéro `cvstage_https`, `cvstage_web` puis `cvstage_api` tout en gardant `cvstage_mongo` accessible à l’identité de migration, inspecter l’instantané, exécuter l’export inverse vers un nouveau fichier JSON, puis valider ce fichier dans une instance isolée avant toute réouverture ([staging MongoDB](staging-mongodb.md)).

## Synthèse des états de preuve

| Catégorie | Éléments couverts | Référence |
| --- | --- | --- |
| **Statique** | Déclarations des six manifests Compose/Swarm, Dockerfiles MongoDB et Caddy, Caddyfile, contraintes de placement, limites CPU/RAM, rotation `json-file 10m x 3`, noms de secrets externes, procédure `stack.yaml`, workflows CI déclarés | Manifests racine, [docker/caddy-staging/Caddyfile](../docker/caddy-staging/Caddyfile), [docs.yml](../.github/workflows/docs.yml) |
| **Constaté** | Déploiement v1.0.0 sur trois VM RemoteLabz (9 nov., API `6a86f2e`, Web `f3d10cb`, 25 contrôles, métadonnées réelles actives) ; observation actuelle RemoteLabz (trois nœuds `Ready`, manager `Drain`, deux services à `1/1`) et relevés lecture seule des 26–27 nov. ; deux profils Compose sur clones propres sous Docker Desktop (26 nov.) ; quatre rendus `stack config` base/HTTPS (26 nov.) ; essais de composants MongoDB TLS, proxy Caddy, HSTS, rotation certificat et `service rollback` sur RemoteLabz (25–26 nov.) ; sauvegardes/restaurations natives `age` + MongoDB (393 documents / 40 index / 31 appels partagés le 14 nov., parcours HTTP après restauration le 26 nov.) ; portail documentaire publié et vérifié | [validation-current.md](validation-current.md), [staging-mongodb.md](staging-mongodb.md), [MONGODB_PORTABLE_BACKUP.md](quality/MONGODB_PORTABLE_BACKUP.md), [ENTERPRISE_21_QUALIFICATION.md](quality/ENTERPRISE_21_QUALIFICATION.md), [compose-clean-clone-20261126.json](../evidence/public/compose-clean-clone-20261126.json), [stack-config-exact-20261126.json](../evidence/public/stack-config-exact-20261126.json) |
| **Non démontré / ouvert** | Réussite de l’audit/scan OpenSSL, publication GHCR et attestation Sigstore des images applicatives 2.1 ; déploiement intégré complet du staging MongoDB + HTTPS sur RemoteLabz avec les images applicatives signées ; budget disque définitif après chargement des images signées ; supervision périodique et remise d’alertes sur ce staging intégré ; redémarrage autonome depuis le disque des VM2/3 ; terminaison HTTPS publique sur les VM RemoteLabz ; haute disponibilité, réplication multi-hôte de volume ou de replica set sur plusieurs machines ; restauration après panne physique de disque ; démonstration publique Vercel (en préparation) ; exécution CI pour la présente révision documentaire | [ENTERPRISE_21_QUALIFICATION.md](quality/ENTERPRISE_21_QUALIFICATION.md), [SIGNATURE_DEFENSIVE_QUALIFICATION.md](quality/SIGNATURE_DEFENSIVE_QUALIFICATION.md), [signature-staging-readiness-20261127.json](../evidence/public/signature-staging-readiness-20261127.json), [README.md](../README.md) |
