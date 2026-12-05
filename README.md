# CineVault — infrastructure et documentation

[![CineVault, l'architecture derrière l'écran : trois VM sur RemoteLabz](docs/flagship/cover.svg)](docs/architecture-flagship.md)

**Une vidéothèque collaborative, du navigateur au stockage.** CineVault réunit un frontend Flask/Jinja, une API REST indépendante et des profils de déploiement Docker. Le socle pédagogique RT0705 reste reproductible en JSON ; la démonstration Enterprise ajoute MongoDB, HTTPS privé, segmentation Swarm et contrôles de sécurité.

**Livraison universitaire v2.1.0 · Auteur Edition.** Le tag stable désigne les mêmes révisions et images que RC4, en service depuis le 5 décembre 2026. [Références et manifeste](docs/livraison.md) · [Évaluation RT0705](docs/evaluation-rt0705.md) · [Portail documentaire](https://hymathew.github.io/cinevault-infra-report/)

## Le projet en pratique

![Interface Auteur, fiche de film Charge](docs/flagship/film-desktop.webp)

Le frontend Auteur a été accepté au commit `b9f5fe3`. Cette capture a été réalisée sur une instance de revue isolée. [Galerie et crédits des images](docs/flagship/README.md).

## Trois dépôts, des responsabilités séparées

| Dépôt | Ce qu'il contient |
| --- | --- |
| [Web](https://github.com/HyMathew/cinevault-web) | Flask/Jinja, client HTTP, composants et parcours utilisateur |
| [API](https://github.com/HyMathew/cinevault-api) | REST Flask, validations, règles métier, JSON et MongoDB |
| Infrastructure | Compose, Swarm, recettes de support, exploitation, sécurité et preuves |

[![Architecture logique des trois tiers](docs/flagship/diagrams/overview.svg)](docs/architecture-flagship.md)

## Évaluation et reproduction

Pour l’évaluateur, le chemin le plus court relie les exigences, le modèle d’exécution et le repli local. L’entrée privée du laboratoire est transmise séparément.

- [Guide RT0705 — exercices A/B/C et procédure](docs/evaluation-rt0705.md)
- [Matrice des 28 exigences et preuves datées](docs/requirements/TRACEABILITY.md) · [extensions Enterprise](docs/requirements/EXTENSIONS.md)
- [Démarrage local, préparation des secrets et arrêt](docs/deploiement.md) · [profils de déploiement](docs/deployment-profiles.md)
- [Contrat API, messages et exemples JSON](docs/api.md) · [dictionnaire des données](docs/data-dictionary.md)
- [Reçu de construction du portail effectivement publié](https://hymathew.github.io/cinevault-infra-report/build-receipt.json)

Les deux applications se placent à côté du dépôt infrastructure avec les trois références compatibles de la [livraison](docs/livraison.md). Le profil `compose.yaml` crée les deux services et le volume de données ; il publie uniquement la présentation sur la boucle locale. La procédure précise les clés requises et les commandes de vérification avant lancement. `docker compose down` sans suppression de volume préserve les données.

## Exploiter et sécuriser le laboratoire

[![Placement des services sur les trois VM](docs/flagship/diagrams/swarm.svg)](docs/architecture-flagship.md)

- [RemoteLabz — accès contrôlé, CA privée, exploitation](docs/demonstration-remotelabz.md)
- [Pare-feu hôte, zones de confiance, matrice IPv4/IPv6](docs/firewall-remotelabz.md) · [matrice ASVS](docs/security/ASVS_MATRIX.md)
- [Sauvegarde chiffrée, restauration indépendante](docs/operations/MONGODB_BACKUP.md) · [validation et reprise](docs/validation-reprise.md)
- [Atlas technique — diagrammes et séquences](docs/architecture-flagship.md)
- [Index des preuves publiques](evidence/README.md) · [qualification technique](docs/quality/ENTERPRISE_21_QUALIFICATION.md)

Trois VM et des overlays chiffrés réduisent l'exposition des services. Le manager unique, les volumes locaux et le routage OpenVPN restent des contraintes d'exploitation. La joignabilité depuis le poste du professeur, le redémarrage de maintenance des pare-feu et la reprise après perte physique du disque sont documentés comme limites.

## Historique et licences

Les versions précédentes et leurs preuves restent accessibles dans les [releases de ce dépôt](https://github.com/HyMathew/cinevault-infra-report/releases). Le [guide Magnum Opus](docs/magnum-opus.md) constitue une référence séparée de la livraison universitaire. L'ancienne [documentation RC3](https://github.com/HyMathew/cinevault-infra-report/blob/61607341248dbba0f7440257a516e625ce0ea708/README.md) conserve son historique.

[Licence](LICENSE) · [Crédits des médias](docs/flagship/README.md) · [Construction du portail](portal/README.md) · [Source des diagrammes](scripts/render_flagship_diagrams.py)
