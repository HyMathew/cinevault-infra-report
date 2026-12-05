# CineVault Magnum Opus — guide opérationnel

La livraison universitaire courante est [v2.1.0 Auteur](livraison.md). Les travaux Magnum Opus et les jalons datés restent disponibles pour la reprise après le rendu.

Ce guide permet de rejouer les parcours de la livraison universitaire RC3 et des jalons locaux de Magnum Opus et de retrouver leurs règles. [Contrat REST](api.md) · [Acteurs et droits](actors-use-cases.md) · [Profils de déploiement](deployment-profiles.md) · [Feu amont OpenSSL](quality/OPENSSL_ADVISORY_GATE.md) · [Qualification Enterprise 2.1](quality/ENTERPRISE_21_QUALIFICATION.md) RC3 était le périmètre universitaire approuvé du 4 décembre ; les jalons suivants sont historiques et ne clôturent pas automatiquement Magnum Opus. [Manifeste RC3](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc3/delivery-manifest.json).

## Références datées et provenance historique

Le Web `049fae6` rend au film son focus clavier au retour dans l’Atlas. Dans le boîtier, l’aperçu compact libère la place des commandes à 320 × 390 px, et le soulignement distingue la face active en couleurs forcées. Les images du Web et de l’API `76045b4` passent en local les exercices RT0705 A/B/C, MongoDB sous TLS 1.3, le contrôle du QR et le seuil Grype High/Critical. [Reçu du couple](../evidence/public/delivery-atlas-vault-local-20261202.json)

Le Web `1850223` rend visible le champ de recherche dès l’ouverture du dialogue et conserve son focus au redimensionnement dans Chromium, Firefox et WebKit. Les images exactes de ce Web et de l’API `76045b4` passent l’exercice RT0705 A/B/C, le parcours MongoDB sous TLS 1.3 et le contrôle de l’étiquette QR. La qualification s’exécute en local. [Reçu du couple](../evidence/public/delivery-quick-search-local-20261202.json)

Le jalon local précédent associe le Web `a49913f` et l’API `735e440`. Les images reproduites passent le seuil Grype High/Critical, les exercices A/B/C et le parcours MongoDB sous TLS 1.3. [Reçu du couple exact](../evidence/public/screening-edition-approval-local-20261202.json)

Le jalon local `ff67e06` et `76045b4` réunit le dossier public atomique, le repli caméra et le mouvement d’édition. Il dispose de deux constructions OCI indépendantes, du scan Grype High/Critical, du rejeu RT0705 A/B/C et d’un parcours MongoDB sous TLS 1.3. [Preuves du couple](../evidence/public/delivery-convergence-local-20261202.json)

Le Web `d9be1c7` embarque le générateur QR dans le verrou Docker et améliore la navigation clavier de l’annuaire. Sur les images locales exactes, l’étiquette s’imprime et la copie se retrouve par saisie manuelle. Le SVG est réservé aux rôles de gestion. Le rejeu RT0705 A/B/C et MongoDB sous TLS 1.3 passe sur le même couple. [Qualification locale du scanner et des images](../evidence/public/delivery-qr-local-20261202.json)


La finition Web `e9e1df4` maintient le rôle et le statut des comptes lisibles à 320 px. Les six parcours Studio et le rejeu des conteneurs rattachent les preuves à cette révision. [Qualification locale de l’annuaire et du scanner](../evidence/public/delivery-studio-local-20261202.json)

Le rejeu natif JSON → MongoDB → JSON vérifie les 41 index de l’API
`76045b4`. Une édition EAN et son exemplaire, un favori privé et deux
sessions survivent à la bascule inverse et à l’arrêt de MongoDB. Un essai
séparé restaure une nouvelle archive `age` vers une instance vide avec les
mêmes 41 index, sous Windows. Swarm et les archives émises par les outils
historiques gardent une qualification distincte. [Reçu du retour des données](../evidence/public/mongodb-schema41-native-cutover-20261202.json) · [Restauration chiffrée](quality/MONGODB_PORTABLE_BACKUP.md#schéma-à-41-index)

### Jalon de convergence locale du 2 décembre 2026 (`release_gate_cleared: false`)

Les preuves locales de convergence sont rattachées au couple corrigé de la première convergence et consigné dans [screening-convergence-local-20261202.json](../evidence/public/screening-convergence-local-20261202.json) :

- **Présentation Web** (`cinevault-web`, `eff8ed173a5cdec56b5d9245b27227d705e2a324`) : manifeste OCI local `sha256:fd89bd55730641f22c8fbb12a4916f3bf3c6df141b8a1d0cf5e49dce76c11b48` ; reproduction OCI sans cache, scan Grype sans résultat High ni Critical (9 Medium, 2 Low, 1 Negligible, base `2026-12-02T06:27:14Z`), screening Chromium et Firefox (8 contrôles JSON).
- **API REST** (`cinevault-api`, `95b49ded7e815fbb093fded0e5c4b8b47b9069a5`) : manifeste OCI local `sha256:bd116d101cac3f21f514bf7c622a01b8a32b555ebbff69462094f6d84fcbc0c2` ; même seuil Grype sans High/Critical, règle de stock vérifiée sur JSON et MongoDB, RT0705 A/B/C avec persistance JSON après recréation de l’API et reprise MongoDB sous TLS 1.3 sans port hôte publié.
- **Infrastructure et documentation** (`cinevault-infra-report`) : infra de départ `0fd03ca09a229f001c57f89af5654058cd53d3e9`, source TLS de la preuve locale `0956e01c6552be9f226da4f90c76da8d98492fcc` ; preuves locales associées : [application-images-grype-local-20261202.json](../evidence/public/application-images-grype-local-20261202.json), [converged-images-local-20261202.json](../evidence/public/converged-images-local-20261202.json) et [mongodb-staging-runtime-local-20261202.json](../evidence/public/mongodb-staging-runtime-local-20261202.json). État global dans l’[accueil du dépôt](../README.md).

### Point de départ historique antérieur (préservé, antérieur au 2 décembre 2026)

Les références initiales suivantes sont conservées pour la traçabilité des premiers parcours Magnum Opus (antérieures au jalon local du 2 décembre 2026, sans reçu public daté dédié dans `evidence/public/`) ; elles ne désignent plus l’image courante en convergence :

- **Présentation Web** (`cinevault-web`, `169e6999de616a53c72dff8e797784b3cab9d64d`) : base initiale des vérifications Web ci-dessous.
- **API REST** (`cinevault-api`, `f957ec67a9fa4b2afad6f708e89302afd81b9fce`) : révision initiale des règles métier et réponses HTTP.
- **Infrastructure et documentation** (`cinevault-infra-report`, `e17aa2a468ea3179a7be3a8b2ba3fe880089c840`) : révision initiale du dépôt d’infrastructure.

## Parcours par rôle et points de départ

| Rôle | Points de départ | Action concrète |
| --- | --- | --- |
| Visiteur | `/`, `/explorer`, `/films/<film_id>`, `/seance` | Choisir un film au Spotlight, filtrer l’Atlas public, comparer des éditions ou trouver un film disponible sur le support choisi. |
| Membre | `/decouvrir`, `/ma-collection`, `/mon-espace`, `/profil` | Ouvrir la découverte membre, gérer ses listes privées propres au compte et suivre son activité dans **Mon espace** et **Mon profil**. |
| Gestionnaire | `/mon-espace?scope=all`, `/inventaire/identifier` | Gérer le fonds et la circulation dans le Studio. Scanner un QR identifie un exemplaire pour la consultation. |
| Administrateur | `/administration` | Gérer les comptes et les rôles. |
| Évaluateur / repreneur | Banc local et reçus | Démarrer Compose via [déploiement local](deploiement.md) et préparer l’oral avec le [guide de soutenance](soutenance-signature.md). |

### Vérifications Web du candidat (introduites sur `169e699`, poursuivies sur `eff8ed1`)

- **Spotlight (`/`)** : choisir un film sur l’accueil ; si le photogramme de la sélection courante ne se charge pas, rétablir la connexion et vérifier la nouvelle tentative avec conservation du titre, du focus et de l’historique.
- **Atlas public (`/explorer`)** — parcourir la frise, filtrer le fonds et suivre une relation dont le critère est indiqué.
- **Fiche œuvre (`/films/<film_id>`)** : contrôler la distinction entre œuvre, édition documentée, support, exemplaire, disponibilité et informations inconnues, puis utiliser la comparaison d’édition.
- **Séance (`/seance`)** — filtrer par durée, genre et support. Le critère de disponibilité tient compte des exemplaires de ce support.
- **Scanner QR (gestionnaire)** : identifier un exemplaire par QR et vérifier que le geste n’autorise aucune opération de circulation.
- **Listes privées (`/ma-collection`)** — créer une liste, ajouter puis retirer une entrée et vérifier depuis un autre compte que la liste demeure privée.

## Chemin court RT0705 et accès évaluateur

1. Démarrer le profil académique JSON en boucle locale à partir des deux dépôts applicatifs et du manifeste Compose ([compose.yaml](../compose.yaml), [déploiement local](deploiement.md)).
2. Rejouer l’exercice A (`/page-simple`), l’exercice B (`/films/nouveau`) et l’exercice C (égalité `/data/films.json`, `/api/films` et fiche Jinja après recréation des conteneurs) via le [guide d’évaluation RT0705](evaluation-rt0705.md), et recouper le rejeu local du 2 décembre sur `eff8ed1` / `95b49de` ([screening-convergence-local-20261202.json](../evidence/public/screening-convergence-local-20261202.json)).
3. Pour la [démonstration RemoteLabz cvdemo RC3](demonstration-remotelabz.md), vérifier la joignabilité HTTPS depuis le poste évaluateur, sous réserve de ses droits OpenVPN, de son routage et de sa confiance dans la CA du laboratoire. La stack v1 historique reste distincte ([sonde du 1er décembre](../evidence/public/remotelabz-openvpn-web-20261201.json)). Utiliser le profil Compose local sur le tuple RC3 si le laboratoire n’est pas joignable.
4. Vérifier la séparation trois tiers (Flask/Jinja → API HTTP/JSON → stockage unique JSON ou MongoDB) dans les [profils de déploiement](deployment-profiles.md), pointer les 28 exigences académiques dans la [traçabilité RT0705](requirements/TRACEABILITY.md) et recouper les pièces datées dans l’[index des preuves](../evidence/README.md).

## Limites techniques et chantiers ouverts

- **RemoteLabz v1 préservé** : la stack historique (`6a86f2e` / `f3d10cb`, [synthèse v1](validation-current.md)) reste distincte de ce candidat et ne le qualifie pas.
- **Approbations concurrentes** — le correctif `735e440` passe les essais locaux JSON et MongoDB. Les anciens journaux ne suffisent pas à confirmer le diagnostic de l’incident historique.
- **Droits de diffusion** — contrôler l’attribution et la licence de chaque média présenté. [Provenance](media-provenance.md)
- **Accès évaluateur OpenVPN** : vérifier les droits et le routage OpenVPN du poste évaluateur ([remotelabz-openvpn-web-20261201.json](../evidence/public/remotelabz-openvpn-web-20261201.json)) ; en cas d’inaccessibilité, utiliser le banc Compose local.
- **Qualification CI/GHCR, images signées et staging MongoDB** : le [reçu du staging signé du 2 décembre](../evidence/public/university-delivery-qualification-20261202.json) établit la réussite CI, Grype sans High/Critical, GitHub/GHCR par digest, vérification Sigstore et précontrôle hors ligne. La qualification temporaire MongoDB + HTTPS RemoteLabz préserve la stack v1. Le [service durable cvdemo](demonstration-remotelabz.md) a été qualifié le 3 décembre, y compris le backup et la restauration réelle. La sonde périodique du poste opérateur a réussi sa première exécution planifiée ; l'accès du poste évaluateur reste à qualifier ; `release_gate_cleared` reste `false` pour Magnum Opus. Le [manifeste RC3](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc3/delivery-manifest.json) est en revanche la référence pour la livraison du 4 décembre (Web `bdb6709`, API source `5208001`, image `e2c22dd`, infra `30f4244`).
- **Acceptation artistique**. La revue personnelle du candidat universitaire RC3 a validé Web `bdb6709` le 4 décembre. Le registre de qualification Magnum Opus demeure ouvert. [Release RC3](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc3).
- **Périmètre de livraison** : la vidéo finale reste distincte, tout déploiement Vercel est retiré et aucun rapport PDF indépendant n’est produit pour cette convergence.
