# CineVault — infrastructure et documentation

Ce dépôt regroupe l’architecture, les manifests Compose et Docker Swarm, les procédures d’exploitation et la documentation de **CineVault** (remise GitHub du **10 décembre 2026**). Les deux dépôts applicatifs sont publics : [API Flask/JSON](https://github.com/HyMathew/cinevault-api) et [présentation Flask/Jinja](https://github.com/HyMathew/cinevault-web).

Le [guide d’évaluation RT0705](docs/evaluation-rt0705.md) donne accès aux exercices A, B et C, au démarrage local et aux preuves d’exécution sur RemoteLabz. Le [guide Magnum Opus](docs/magnum-opus.md) oriente par rôle vers les parcours Web du candidat, le chemin court RT0705 et les limites techniques ouvertes.

Le [portail documentaire](https://hymathew.github.io/cinevault-infra-report/) est publié sur GitHub Pages depuis un artefact qualifié. Le [reçu de construction servi](https://hymathew.github.io/cinevault-infra-report/build-receipt.json) identifie la révision effectivement hébergée. Chaque publication vérifie l’artefact avant transfert. La [première preuve HTTPS et navigateur](evidence/public/portal-hosted-20261114/README.md) reste disponible. Tout déploiement Vercel est retiré du périmètre de livraison. La vidéo finale de présentation reste un livrable distinct. Aucun rapport PDF indépendant n’est produit pour cette convergence documentaire (les éditions PDF déjà versionnées dans `report/` conservent leurs dates et procédures dédiées).

[![CineVault — accueil réellement servi sur RemoteLabz](evidence/public/cvdemo-render-20261203/home-1440.png)](evidence/public/cvdemo-render-20261203/README.md)

*Capture de la démonstration HTTPS : visuel de Charge, Blender Studio, CC BY 4.0 ; [crédits et autres captures](evidence/public/cvdemo-render-20261203/README.md).*

**Final Craft RC2 · validée et déployée.** Le Web `dfa7eb5` est attesté et sert la démonstration RemoteLabz. Le scanner annonce le film et la disponibilité après identification. Le pare-feu hôte est actif sur les trois VM. [Release RC2](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc2) · [Manifeste](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc2/delivery-manifest.json) · [Reçu du scanner](evidence/public/final-craft-rc2-scanner-review-20261204.json) · [Guide du pare-feu](docs/firewall-remotelabz.md).

## Chemins de lecture et preuves exactes

- **Profil académique JSON (RT0705)** : démarrer le socle pédagogique local ([compose.yaml](compose.yaml), [guide d’évaluation RT0705](docs/evaluation-rt0705.md), [démarrage local](docs/deploiement.md)) et recouper les preuves dans [traçabilité RT0705](docs/requirements/TRACEABILITY.md), [preuves pédagogiques](docs/pedagogical-validation.md) et le rejeu local A/B/C du 2 décembre ([screening-convergence-local-20261202.json](evidence/public/screening-convergence-local-20261202.json)).
- **Démonstration RemoteLabz (RC2, sous réserve d’accès évaluateur)** : [cvdemo](docs/demonstration-remotelabz.md) sert la RC2 en HTTPS sur 8443 via OpenVPN. Sur les trois VM, six services sont disponibles, les accès par rôle et TLS 1.3 sont vérifiés, et les [pare-feu hôtes](docs/firewall-remotelabz.md) sont actifs. La stack Enterprise v1 HTTP 8080 reste une référence historique préservée ([sonde v1 du 1er décembre](evidence/public/remotelabz-openvpn-web-20261201.json)). Le banc Compose local est le repli reproductible.
- **Jalon historique — qualification technique du 2 décembre 2026** : Web `049fae6`, API `e2c22dd`, infra opérationnelle `8803d57`. Le [.github/qualification-sources.json](.github/qualification-sources.json) identifie les deux images applicatives de cette campagne, antérieure à RC2. CI GitHub réussie, signatures Sigstore vérifiées, Grype sans High/Critical et RT0705 A/B/C sur les images signées. Les trois bundles Git restaurés, le backup chiffré Ubuntu et le staging natif MongoDB + HTTPS ont passé leurs contrôles. [Preuves exactes et limites](evidence/public/university-delivery-qualification-20261202.json). La [démonstration durable cvdemo](docs/demonstration-remotelabz.md) fonctionne depuis le 3 décembre : 62 films, 70 exemplaires, 4 comptes synthétiques et les médias attribués ; [preuve d'accès OpenVPN, de sauvegarde et de restauration](evidence/public/university-persistent-demo-20261203.json).
- **Release universitaire RC2 et accès évaluateur** : Le tuple de sources RC2 est Web `dfa7eb5`, API `5208001` (image signée issue de `e2c22dd`, écart documentaire seulement), infrastructure `30f4244`. Le [manifeste de livraison](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc2/delivery-manifest.json) fixe les commits complets, les digests, la provenance et les contrôles du périmètre universitaire. La revue artistique personnelle du 4 décembre a approuvé Web `dfa7eb5` ; le retour à RC1 a été répété. Versions publiées : [Web](https://github.com/HyMathew/cinevault-web/releases/tag/v2.1.0-rt0705.rc2) · [API](https://github.com/HyMathew/cinevault-api/releases/tag/v2.1.0-rt0705.rc2) · [Infrastructure](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc2). La sonde périodique du poste opérateur ([guide](docs/quality/OPERATING_PROBE.md)) a réussi sa première exécution planifiée. L'accès depuis le poste évaluateur reste conditionné par ses droits, son routage et la confiance de la CA du laboratoire. La qualification universitaire RC2 ne clôt pas Magnum Opus.

Le jalon local précédent associe le Web `a49913f` et l’API `735e440`. Les images reproduites passent le seuil Grype High/Critical, les exercices A/B/C et le parcours MongoDB sous TLS 1.3. [Reçu du couple exact](evidence/public/screening-edition-approval-local-20261202.json)

Le jalon local `ff67e06` et `76045b4` réunit le dossier public atomique, le repli caméra et le mouvement d’édition. Il dispose de deux constructions OCI indépendantes, du scan Grype High/Critical, du rejeu RT0705 A/B/C et d’un parcours MongoDB sous TLS 1.3. [Preuves du couple](evidence/public/delivery-convergence-local-20261202.json)

## État des environnements et périmètres séparés

- **Référence v1.0.0 préservée et observation historique RemoteLabz** : le 9 novembre 2026 à 16 h 04, heure de Paris, les images issues des CI GitHub réussies ont été déployées par digest sur trois VM : API `6a86f2e`, web `f3d10cb`. Les images ont été téléchargées sans identifiant sur les trois VM ; la stack utilise leurs références immuables. Vingt-cinq contrôles de mise à jour ont réussi, avec préservation des données, comptes, secrets et sessions ([synthèse datée des validations et de leurs limites](docs/validation-current.md)). Le relevé SSH du 30 novembre 2026 à 22 h 04, heure de Paris, confirme trois nœuds prêts (`Ready`), le manager en disponibilité `Drain` et la stack stable Enterprise v1 avec deux services à `1/1` ; la sonde HTTP anonyme via OpenVPN du 1er décembre confirme HTTP 200 sur `/health`, `/` et `/films` sur VM1 et `ConnectionError` sur VM2 ([remotelabz-openvpn-web-20261201.json](evidence/public/remotelabz-openvpn-web-20261201.json)). **Ces images historiques sont distinctes de la release universitaire RC2** ; leur déploiement et leur audit historique constituent la référence **v1.0.0 préservée** et ne valent pas qualification de RC2.
- **Historique Enterprise 2.1 / Signature (jalon local du 2 décembre 2026)** : cette campagne préparait **CineVault Enterprise 2.1** (en poursuivant le travail 2.0 déjà engagé) et Signature. Fin novembre (25–28 novembre 2026), les audits Grype des révisions candidates antérieures étaient bloqués par cinq avis OpenSSL classés High. Le 2 décembre 2026, une preuve locale rattachée au couple corrigé Web `eff8ed1` / API `95b49de` (verrous Alpine actualisés avec `libcrypto3-3.5.10-r0`, `libssl3-3.5.10-r0`, `libffi-3.8.2-r0` et BusyBox `1.37.0-r32`, base documentaire `0fd03ca`) établit la reproduction OCI, un scan Grype sans résultat High ni Critical (9 Medium, 2 Low, 1 Negligible par image ; base `2026-12-02T06:27:14Z`), les exercices RT0705 A/B/C avec persistance JSON après recréation de l’API, le screening Chromium/Firefox (8 contrôles JSON), la règle de stock sur JSON et MongoDB, ainsi que la reprise MongoDB sous TLS 1.3 sans port hôte publié ([screening-convergence-local-20261202.json](evidence/public/screening-convergence-local-20261202.json), [feu amont OpenSSL](docs/quality/OPENSSL_ADVISORY_GATE.md), [qualification du candidat Enterprise 2.1](docs/quality/ENTERPRISE_21_QUALIFICATION.md)). Ce couple reste un jalon de qualification locale daté (`release_gate_cleared: false`) : à cette révision ancienne, les contrôles CI/GHCR et staging restaient ouverts. Pour le tuple ultérieur qualifié, consulter [le reçu du staging signé du 2 décembre](evidence/public/university-delivery-qualification-20261202.json). Pour la livraison publiée RC2 : [manifeste RC2](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc2/delivery-manifest.json).
- **Démonstration académique et livrables distincts** : l’évaluation dispose du profil académique JSON en Compose local ([compose.yaml](compose.yaml), [guide RT0705](docs/evaluation-rt0705.md)) et de la démonstration RemoteLabz (stack cvdemo RC2 via HTTPS/OpenVPN, sous réserve des droits OpenVPN et du routage du poste évaluateur). La vidéo finale reste un livrable distinct. Tout hébergement Vercel est retiré. Aucun rapport PDF indépendant n’est produit pour cette convergence.

## Profils de déploiement et manifests

La référence détaillée de la topologie, du stockage, des réseaux, des secrets (sans valeurs), de TLS, des journaux, de la reconstruction, des tests et de la restauration est regroupée dans [docs/deployment-profiles.md](docs/deployment-profiles.md).

| Profil | Manifest(s) | Persistance | Exposition | Statut de preuve |
| --- | --- | --- | --- | --- |
| Local pédagogique Compose | [compose.yaml](compose.yaml) | JSON legacy (`/data/films.json`) | `127.0.0.1:8080 -> 5000` (API non publiée) | Constaté localement (Docker Desktop, Compose isolé VM1 et rejeu RT0705 A/B/C du 2 déc. sur `eff8ed1` / `95b49de`) |
| Local Enterprise Compose | [compose.yaml](compose.yaml) + [compose.enterprise.yaml](compose.enterprise.yaml) | JSON v2 (`STORAGE_BACKEND=json`, `/data/enterprise.json`) | `127.0.0.1:8080 -> 5000` (API non publiée) | Constaté localement (Docker Desktop) |
| Swarm pédagogique historique | [stack.yaml](stack.yaml) | JSON legacy (`/data/films.json`) | `8080 -> 5000` mode `host` (API non publiée) | Statique (socle pédagogique conservé) |
| Swarm Enterprise v1 (JSON v2) | [stack.enterprise.yaml](stack.enterprise.yaml) | JSON v2 (`/data/enterprise.json`, volume externe) | `8080 -> 5000` mode `host` + tunnel SSH opérateur | Constaté sur RemoteLabz v1.0.0 (9 nov.) ; observé à `1/1` (30 nov.) et sondé via OpenVPN (1er déc.) |
| Swarm staging MongoDB privé | [stack.mongodb-staging.yaml](stack.mongodb-staging.yaml) | MongoDB (`STORAGE_BACKEND=mongodb`, `cinevault_stage`, TLS + SCRAM) | 0 port publié | Qualifié en staging isolé sur RemoteLabz avec HTTPS (Web `049fae6` / API `e2c22dd`) ; nettoyage confirmé. [Reçu](evidence/public/university-delivery-qualification-20261202.json) |
| Swarm staging MongoDB + HTTPS privé | [stack.mongodb-staging.yaml](stack.mongodb-staging.yaml) + [stack.mongodb-staging.https.yaml](stack.mongodb-staging.https.yaml) | MongoDB + proxy Caddy TLS 1.3 (`cinevault-stage.test:8443`) | 0 port Swarm publié | Qualifié nativement le 2 déc. (TLS 1.3, cookies sécurisés, migration et retour JSON) ; aucun service candidat durable. [Reçu](evidence/public/university-delivery-qualification-20261202.json) |
| Swarm démonstration cvdemo | [stack.mongodb-demo.yaml](stack.mongodb-demo.yaml) + [overlay OpenVPN](stack.mongodb-demo.openvpn.yaml) | MongoDB dédié, médias ro, TLS + SCRAM | HTTPS 8443, proxy seul, source VPN constatée | Mise en service le 3 déc., backup et restauration séparée ; RC2 déployée le 4 déc. avec contrôle des rôles, TLS 1.3 et retour RC1. Accès évaluateur conditionnel. [Preuve](evidence/public/university-persistent-demo-20261203.json) |

`compose.yaml` et `stack.yaml` conservent le socle pédagogique ; `compose.enterprise.yaml` complète le développement local, `stack.enterprise.yaml` décrit le déploiement collaboratif v1 et `stack.mongodb-staging.yaml` (avec sa surcouche `stack.mongodb-staging.https.yaml`) décrit le staging MongoDB isolé. Ces manifests ne contiennent aucun secret ni adresse physique supposée.

## Socle académique RT0705 et démarrage local

Les obligations du sujet RT0705 restent suivies séparément des extensions Enterprise ([traçabilité RT0705](docs/requirements/TRACEABILITY.md), [preuves VS Code, volume partagé et exercices A/B/C](docs/pedagogical-validation.md)). Le rapport scientifique original de 19 pages est compilé et inspecté ; son PDF est identique sur Windows et Ubuntu. L’audit indépendant final est effectué, avec réserves explicites ([audit indépendant des 24 critères et réserves](docs/audit-final.md)).

Pour le démarrage local pédagogique en Compose, placer `cinevault-api` et `cinevault-web` à côté de ce dépôt et définir `SECRET_KEY` (valeur aléatoire d’au moins 32 octets, hors dépôt) dans l’environnement du processus ; voir la procédure complète et le profil Enterprise JSON v2 dans [docs/deploiement.md](docs/deploiement.md) :

```sh
docker compose -f compose.yaml config --quiet
docker compose -f compose.yaml up --build --wait --wait-timeout 90
docker compose -f compose.yaml ps
docker compose -f compose.yaml logs --tail 100
```

Les CI des deux dépôts applicatifs exécutent les tests sur Windows et Ubuntu, les contrôles qualité, la construction et le scan des images avant publication dans GHCR (pour la référence v1.0.0 et les branches qualifiées). La présence de commandes ou de workflows dans ce dépôt ne vaut pas exécution CI de la présente révision documentaire.

## Évolution MongoDB, sécurité et qualification

L’évolution MongoDB est décrite dans l’[ADR](docs/adr/0001-json-mongodb.md), l’[étude moteur exécutée](docs/quality/MONGODB_ENGINE_STUDY.md) et le [plan d’intégration](docs/quality/MONGODB_IMPLEMENTATION_PLAN.md). Les [services communs exécutés sur MongoDB](docs/quality/MONGODB_SERVICE_CONTRACTS.md) et le [gate navigateur avec les deux services réels](docs/quality/BROWSER_PAIR_GATE.md) possèdent des reçus liés à leurs commits. Les parcours HTTP/navigateur qualifiés utilisent JSON ; ils ne prouvent pas l’activation de tous les endpoints Mongo, une migration ou une restauration finale. La [matrice ASVS 5](docs/security/ASVS_MATRIX.md) et ses [écarts vérifiés](docs/security/ASVS_FINDINGS.md) séparent qualification source, preuves d’exécution et travail restant, sans conformité globale annoncée.

La [reprise web des créations incertaines](docs/quality/LENDING_RECOVERY_CHECKS.md) et l’[étude de sauvegarde restaurée](docs/quality/MONGODB_BACKUP_STUDY.md) distinguent les parcours simulés, les essais natifs et leurs limites. Les études de [staging et exploitation](docs/quality/STAGING_AND_OPERATIONS_STUDY.md) et du [portail documentaire](docs/quality/DOCUMENTATION_PORTAL_STUDY.md) précisent les choix candidats ; elles ne sont pas présentées comme des services déjà déployés.

La [sauvegarde portable chiffrée](docs/operations/MONGODB_BACKUP.md) possède une [qualification native distincte](docs/quality/MONGODB_PORTABLE_BACKUP.md) (exécutée avec la version historique `100.20.0`) : archive hors VM, source supprimée, restauration neuve de 393 documents et 40 index, redémarrage et 31 appels de services partagés vérifiés. L'outillage intègre désormais la construction locale reproductible de la variante opérateur `100.20.1-cinevault.1` (compilée depuis les sources officielles `mongodb/mongo-tools` `100.20.1` avec patch de dépendances Go, refusant les binaires historiques `100.20.0` tout en conservant la lecture des manifestes `100.20.0`) : les binaires Linux et Windows et quatre essais natifs de restauration Windows (`8.0.34 -> 8.0.34`, `8.0.34 -> 8.0.38`, `8.0.38 -> 8.0.38` à 393 documents / 12 collections / 40 index, et refus `8.0.38 -> 8.0.34`) ont été consignés le 2 décembre ([converged-images-local-20261202.json](evidence/public/converged-images-local-20261202.json)) ; le runner natif Ubuntu a depuis passé les contrôles de la [qualification du 2 décembre](evidence/public/university-delivery-qualification-20261202.json) ; la compatibilité d’archives historiques exige une preuve séparée. Ces preuves ne constituent pas l’activation HTTP Mongo ni la qualification du schéma final s’il évolue.

La [qualification du candidat Enterprise 2.1](docs/quality/ENTERPRISE_21_QUALIFICATION.md) regroupe les nouveaux contrôles HTTP et Chromium, la preuve de quarantaine, les archives vérifiées du portail et les conditions de livraison encore ouvertes. Le critère de livraison reste la reprise du projet par un développeur extérieur, sans Codex ni information privée du poste d’origine.

## Distinction des états de preuve et limites ouvertes

- **Statique** : déclarations des huit manifests Compose/Swarm, recettes Docker MongoDB/Caddy, modèles d’architecture, schémas, procédures documentées et workflows déclarés.
- **Constaté (daté et borné)** : référence v1.0.0 sur trois VM RemoteLabz (9 novembre, 25 contrôles) ; observation RemoteLabz (30 novembre : trois nœuds `Ready`, manager `Drain`, deux services à `1/1` ; 1er décembre : sonde HTTP OpenVPN sur VM1, [remotelabz-openvpn-web-20261201.json](evidence/public/remotelabz-openvpn-web-20261201.json)) ; profils Compose local pédagogique et Enterprise JSON sur clones propres ; jalon de convergence locale du 2 décembre sur Web `eff8ed1` / API `95b49de` (reproduction OCI, scan Grype sans résultat High/Critical, RT0705 A/B/C avec persistance JSON après recréation de l’API, screening navigateur/stock et reprise MongoDB sous TLS 1.3 sans port hôte, [screening-convergence-local-20261202.json](evidence/public/screening-convergence-local-20261202.json)) et preuves associées du 2 décembre ([application-images-grype-local-20261202.json](evidence/public/application-images-grype-local-20261202.json), [converged-images-local-20261202.json](evidence/public/converged-images-local-20261202.json), [mongodb-staging-runtime-local-20261202.json](evidence/public/mongodb-staging-runtime-local-20261202.json)) ; essais de composants MongoDB TLS, proxy Caddy, HSTS et `service rollback` ; sauvegardes/restaurations natives `age` + MongoDB ; portail documentaire publié sur GitHub Pages et vérifié ; corpus JSON, gates navigateur/HTTP et rapports historiques compilés aux dates de leurs reçus.
- **Non démontré / ouvert** : la qualification universitaire RC2 ne clôt pas le registre Magnum Opus (`release_gate_cleared: false`). La joignabilité évaluateur, la supervision continue indépendante du poste opérateur, l’analyse séparée des couches OCI sous-jacentes MongoDB, la persistance du pare-feu au prochain redémarrage de maintenance, le démarrage autonome depuis le disque des VM2/3, la haute disponibilité, la réplication multi-hôte et la reprise après panne physique de disque restent des limites. La revue artistique RC2 est acquise pour Web `dfa7eb5` uniquement ; le statut de tout candidat ultérieur doit rester distinct. Les [preuves d’activation des pare-feu](evidence/public/final-craft-network-activation-20261203.json) établissent la réexécution idempotente de la persistance, et non un redémarrage après activation.

## Index de la documentation

### Profils, déploiement et exploitation

- [Profils de déploiement Compose, Swarm et staging](docs/deployment-profiles.md)
- [Développement local et déploiement](docs/deploiement.md)
- [Swarm Enterprise réellement exécuté et limites](docs/deploiement-swarm-enterprise.md)
- [Staging MongoDB et variante HTTPS privée](docs/staging-mongodb.md)
- [Vérification et reprise](docs/validation-reprise.md)
- [Journaux corrélés et exploitation](docs/observability.md)
- [Mesures API sur JSON et MongoDB](docs/performance.md)
- [Preuves défensives avant mise en service Signature](docs/quality/SIGNATURE_DEFENSIVE_QUALIFICATION.md)
- [Feu amont OpenSSL et verrous Alpine](docs/quality/OPENSSL_ADVISORY_GATE.md)
- [Précontrôle hors ligne des reçus de sources (Magnum Opus)](docs/quality/MAGNUM_OPUS_PREFLIGHT.md)

### Architecture, contrats et socle RT0705

- [Traçabilité du socle académique RT0705](docs/requirements/TRACEABILITY.md)
- [Preuves VS Code, volume partagé et exercices A/B/C](docs/pedagogical-validation.md)
- [Architecture, flux et modèle de données](docs/architecture.md)
- [Dictionnaire des données, messages JSON et limites de validation](docs/data-dictionary.md)
- [Inventaire des pages, traitements et scripts frontend](docs/frontend-inventory.md)
- [Contrat HTTP et opérations effectives](docs/api.md)

### Qualification Signature, rapports et preuves

- [Guide de soutenance RT0705 Signature](docs/soutenance-signature.md)
- [Recherche UX et références de design Signature](docs/design/REFERENCE_RESEARCH.md)
- [Qualification de la disponibilité au catalogue](docs/quality/SIGNATURE_CATALOGUE_AVAILABILITY.md)
- [Qualification de la bibliothèque et de l’historique personnels](docs/quality/SIGNATURE_PERSONAL_LIBRARY.md)
- [Qualification de la fiche film et de ses suggestions](docs/quality/SIGNATURE_FILM_DETAIL.md)
- [Qualification de l’administration des comptes](docs/quality/SIGNATURE_ACCOUNT_DIRECTORY.md)
- [Rapport scientifique Signature et sources Typst](report/signature/README.md)
- [Rapport scientifique PDF](report/RT0705_CineVault_Mathieu_Kuhnapfel.pdf) et [sources éditables et reconstruction](report/README.md)
- [Index des preuves publiques et privées](evidence/README.md)
- [Audit indépendant des 24 critères et réserves](docs/audit-final.md)

### Défense réseau du laboratoire

La [politique de pare-feu hôte RemoteLabz](docs/firewall-remotelabz.md) décrit les flux par rôle, les profils d’exemple, les contrôles de déploiement et le retour arrière. Le statut de qualification figure dans le guide.
