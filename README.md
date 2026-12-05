# CineVault · infrastructure et documentation

[![CineVault : l'architecture derrière l'écran](docs/flagship/cover.svg)](https://hymathew.github.io/cinevault-infra-report/guides/architecture-flagship/)

**Vidéothèque collaborative · RT0705 · Master Réseaux et Télécommunications**

CineVault réunit deux applications Flask indépendantes, un socle pédagogique JSON et un laboratoire Docker Swarm distribué. L'interface Auteur Edition relie les œuvres, le catalogue et la gestion de circulation. L'infrastructure relie les responsabilités de présentation, de métier et de persistance dans un environnement à accès contrôlé.

**Livraison universitaire Auteur v2.1.0**, sur les révisions qualifiées sous RC4 et déployées le 5 décembre 2026. [Guide évaluateur RT0705](https://hymathew.github.io/cinevault-infra-report/guides/evaluation-rt0705/) · [Sources Infra `30f4244`](https://github.com/HyMathew/cinevault-infra-report/tree/v2.1.0) · [Manifeste commun](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0/delivery-manifest.json)

[![Capture réelle de la fiche film Charge, Auteur Edition](docs/flagship/film-desktop.webp)](https://hymathew.github.io/cinevault-infra-report/guides/flagship/)

*Auteur Edition, capture Chromium au commit artistique accepté `b9f5fe3` sur un jeu de démonstration isolé. Crédits du film Charge — Blender Studio, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [visuel](https://commons.wikimedia.org/wiki/File:Charge_-_Blender_Open_Movie-YouTube_thumbnail.jpg), [affiche](https://studio.blender.org/projects/api/assets/6234/).*

## Commencer

| Besoin | Destination |
| --- | --- |
| Évaluation universitaire | [Guide RT0705 — A/B/C, 28 exigences et repli](https://hymathew.github.io/cinevault-infra-report/guides/evaluation-rt0705/) |
| Découverte du produit | [Web Flask/Jinja](https://github.com/HyMathew/cinevault-web) |
| Contrat et logique métier | [API REST Flask](https://github.com/HyMathew/cinevault-api) |
| Installation reproductible | [Clonage et démarrage local Compose](https://github.com/HyMathew/cinevault-web#démarrage-local) |
| Architecture et modèle | [Atlas technique](https://hymathew.github.io/cinevault-infra-report/guides/architecture-flagship/) |
| Version et preuves exactes | [Références de livraison](https://hymathew.github.io/cinevault-infra-report/guides/livraison/) |

## Trois tiers, trois machines

[![Architecture logique : le Web appelle l’API par HTTP et l’API choisit un moteur de stockage](docs/flagship/overview.svg)](https://hymathew.github.io/cinevault-infra-report/guides/architecture-flagship/)

Le profil RT0705 utilise JSON et le volume nommé en développement Compose. Enterprise étend le modèle avec MongoDB. Le Web ne monte jamais le magasin métier, et l'API détient les validations, la circulation et les autorisations.

[![Topologie : Web et proxy sur VM1, API et MongoDB sur VM2, manager sur VM3](docs/flagship/swarm.svg)](https://hymathew.github.io/cinevault-infra-report/guides/architecture-flagship/)

Le laboratoire conserve les stacks v1 et cvdemo distinctes. OpenVPN puis HTTPS privé permettent la démonstration depuis un poste autorisé. Les overlays Docker sont chiffrés. Les pare-feu distinguent les accès Web, SSH et les flux Swarm. Les services API et MongoDB n’ont pas de port publié. Le manager unique et les volumes locaux limitent la disponibilité.

- [Procédure de démonstration et confiance TLS](https://hymathew.github.io/cinevault-infra-report/guides/demonstration-remotelabz/)
- [Matrice des flux et pare-feu des trois VM](https://hymathew.github.io/cinevault-infra-report/guides/firewall-remotelabz/)
- [Sauvegarde MongoDB chiffrée et restauration isolée](https://hymathew.github.io/cinevault-infra-report/guides/operations/mongodb_backup/)
- [Traçabilité académique](https://hymathew.github.io/cinevault-infra-report/guides/requirements/traceability/)
- [Version actuelle du portail publié](https://hymathew.github.io/cinevault-infra-report/build-receipt.json)

## Releases et reproduction

La branche `main` présente la livraison et conserve les fichiers d’infrastructure du socle [v1.0.0](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v1.0.0). Pour reproduire Auteur, utiliser les trois tags `v2.1.0`. Ils pointent vers les commits de RC4. Les digests en service et la cible de retour RC3 sont consignés dans le manifeste.

[Release Web v2.1.0](https://github.com/HyMathew/cinevault-web/releases/tag/v2.1.0) · [Release API v2.1.0](https://github.com/HyMathew/cinevault-api/releases/tag/v2.1.0) · [Release Infrastructure v2.1.0](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0)

Le repli Compose local évite de dépendre de l'accès du professeur au réseau du laboratoire. La supervision dépend du poste opérateur ; aucun redémarrage de maintenance du filtrage ou basculement multi-hôte automatique n'est revendiqué.

## Historique et licences

Les releases historiques couvrent v1.0.0 et RC1 à RC4. La première publication des sources Auteur et sa qualification restent documentées avec RC4. [Historique des releases](https://github.com/HyMathew/cinevault-infra-report/releases) · [Entrée documentaire historique](https://github.com/HyMathew/cinevault-infra-report/blob/6a35231c157cc2d53c05c5f623f37da704824fb7/README.md)

[Licence](LICENSE) · [Crédits visuels](https://hymathew.github.io/cinevault-infra-report/guides/flagship/) · [Source des diagrammes](https://hymathew.github.io/cinevault-infra-report/guides/architecture-flagship/#reproduction-de-ces-planches)
