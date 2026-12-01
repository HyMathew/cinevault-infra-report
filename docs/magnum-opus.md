# CineVault Magnum Opus — guide opérationnel

Ce guide permet de rejouer les parcours du candidat local et de retrouver leurs règles. [Contrat REST](api.md) · [Acteurs et droits](actors-use-cases.md) · [Profils de déploiement](deployment-profiles.md)

## Références de départ

- **Présentation Web** (`cinevault-web`, `169e6999de616a53c72dff8e797784b3cab9d64d`) : vérifier les parcours Web ci-dessous sur ce candidat.
- **API REST** (`cinevault-api`, `f957ec67a9fa4b2afad6f708e89302afd81b9fce`) : vérifier les règles métier et réponses HTTP sur cette révision.
- **Infrastructure et documentation** (`cinevault-infra-report`, `e17aa2a468ea3179a7be3a8b2ba3fe880089c840`) : retrouver l’état du dépôt et les dépôts publics dans l’[accueil du dépôt](../README.md).

## Parcours par rôle et points de départ

| Rôle | Points de départ | Action concrète |
| --- | --- | --- |
| Visiteur | `/`, `/explorer`, `/films/<film_id>`, `/seance` | Choisir un film au Spotlight, filtrer l’Atlas public, comparer des éditions ou trouver un film disponible sur le support choisi. |
| Membre | `/decouvrir`, `/ma-collection`, `/mon-espace`, `/profil` | Ouvrir la découverte membre, gérer ses listes privées propres au compte et suivre son activité dans **Mon espace** et **Mon profil**. |
| Gestionnaire | `/mon-espace?scope=all`, `/inventaire/identifier` | Gérer le fonds et la circulation dans le Studio. Scanner un QR identifie un exemplaire pour la consultation. |
| Administrateur | `/administration` | Gérer les comptes et les rôles. |
| Évaluateur / repreneur | Banc local et reçus | Démarrer Compose via [déploiement local](deploiement.md) et préparer l’oral avec le [guide de soutenance](soutenance-signature.md). |

### Vérifications Web du candidat (`169e699`)

- **Spotlight (`/`)** : choisir un film sur l’accueil ; si le photogramme de la sélection courante ne se charge pas, rétablir la connexion et vérifier la nouvelle tentative avec conservation du titre, du focus et de l’historique.
- **Atlas public (`/explorer`)** — parcourir la frise, filtrer le fonds et suivre une relation dont le critère est indiqué.
- **Fiche œuvre (`/films/<film_id>`)** : contrôler la distinction entre œuvre, édition documentée, support, exemplaire, disponibilité et informations inconnues, puis utiliser la comparaison d’édition.
- **Séance (`/seance`)** — filtrer par durée, genre et support. Le critère de disponibilité tient compte des exemplaires de ce support.
- **Scanner QR (gestionnaire)** : identifier un exemplaire par QR et vérifier que le geste n’autorise aucune opération de circulation.
- **Listes privées (`/ma-collection`)** — créer une liste, ajouter puis retirer une entrée et vérifier depuis un autre compte que la liste demeure privée.

## Chemin court RT0705

1. Démarrer le profil pédagogique en boucle locale à partir des deux dépôts applicatifs et du manifeste Compose. [Déploiement local](deploiement.md)
2. Rejouer l’exercice A (`/page-simple`), l’exercice B (`/films/nouveau`) et l’exercice C (égalité `/data/films.json`, `/api/films` et fiche Jinja après recréation des conteneurs) via le [guide d’évaluation RT0705](evaluation-rt0705.md).
3. Vérifier la séparation trois tiers (Flask/Jinja → API HTTP/JSON → stockage unique JSON ou MongoDB) dans les profils de déploiement.
4. Pointer les 28 exigences académiques dans la [traçabilité RT0705](requirements/TRACEABILITY.md) et recouper les pièces datées dans l’[index des preuves](../evidence/README.md).

## Limites techniques et chantiers ouverts

- **RemoteLabz v1 préservé** : la stack historique (`6a86f2e` / `f3d10cb`, [synthèse v1](validation-current.md)) reste distincte de ce candidat et ne le qualifie pas.
- **Approbations concurrentes** — incident historique ouvert.
- **Droits de diffusion** — contrôler l’attribution et la licence de chaque média présenté. [Provenance](media-provenance.md)
- **Accès évaluateur OpenVPN** : vérifier les droits et le routage OpenVPN du poste évaluateur ; en cas d’inaccessibilité, utiliser le banc Compose local.
- **Images candidates et staging MongoDB** : suivre la levée Grype/OpenSSL, la qualification et le déploiement des images candidates ainsi que le staging MongoDB intégré dans [qualification Enterprise 2.1](quality/ENTERPRISE_21_QUALIFICATION.md).
- **Acceptation artistique** : mener la revue visuelle et l’acceptation artistique des nouvelles vues avant clôture.
