# CineVault · infrastructure et documentation

[![CineVault : l'architecture derrière l'écran](docs/flagship/cover.svg)](https://hymathew.github.io/cinevault-infra-report/guides/architecture-flagship/)

**Vidéothèque collaborative · RT0705 · Master Réseaux et Télécommunications**

CineVault réunit deux applications Flask indépendantes, un socle pédagogique JSON et un laboratoire Docker Swarm distribué. L'interface Auteur Edition relie les œuvres, le catalogue et la gestion de circulation. L'infrastructure relie les responsabilités de présentation, de métier et de persistance dans un environnement à accès contrôlé.

**RC3 déployée · RC4 en qualification finale.** [Manifeste RC3](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc3/delivery-manifest.json) · [Portail et références de livraison](https://hymathew.github.io/cinevault-infra-report/guides/livraison/).

[![Capture réelle de la fiche film Charge, Auteur Edition](docs/flagship/film-desktop.webp)](https://hymathew.github.io/cinevault-infra-report/guides/flagship/)

*Auteur Edition, capture Chromium au commit artistique accepté `b9f5fe3` sur un jeu de démonstration isolé. Crédits du film Charge — Blender Studio, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [visuel](https://commons.wikimedia.org/wiki/File:Charge_-_Blender_Open_Movie-YouTube_thumbnail.jpg), [affiche](https://studio.blender.org/projects/api/assets/6234/).*

## Commencer

| Besoin | Destination |
| --- | --- |
| Évaluation universitaire | [Guide RT0705 — A/B/C, 28 exigences et repli](https://hymathew.github.io/cinevault-infra-report/guides/evaluation-rt0705/) |
| Découverte du produit | [Web Flask/Jinja](https://github.com/HyMathew/cinevault-web) |
| Contrat et logique métier | [API REST Flask](https://github.com/HyMathew/cinevault-api) |
| Installation reproductible | [Démarrage local Compose](https://hymathew.github.io/cinevault-infra-report/guides/deploiement/) |
| Architecture et modèle | [Atlas technique](https://hymathew.github.io/cinevault-infra-report/guides/architecture-flagship/) |
| Version et preuves exactes | [Références de livraison](https://hymathew.github.io/cinevault-infra-report/guides/livraison/) |

## Trois tiers, trois machines

[![Architecture logique : le Web appelle l’API par HTTP et l’API choisit un moteur de stockage](docs/flagship/overview.svg)](https://hymathew.github.io/cinevault-infra-report/guides/architecture-flagship/)

Le profil RT0705 utilise JSON et le volume nommé en développement Compose. Enterprise étend le modèle avec MongoDB. Le Web ne monte jamais le magasin métier, et l'API détient les validations, la circulation et les autorisations.

[![Topologie : Web et proxy sur VM1, API et MongoDB sur VM2, manager sur VM3](docs/flagship/swarm.svg)](https://hymathew.github.io/cinevault-infra-report/guides/architecture-flagship/)

Le laboratoire conserve les stacks v1 et cvdemo distinctes. OpenVPN puis HTTPS privé permettent la démonstration depuis un poste autorisé. Les overlays Docker sont chiffrés et seules les publications Web prévues traversent les pare-feu hôtes. Les services API et MongoDB n’ont pas de port publié. Le manager unique et les volumes stockés localement sont des limites de disponibilité.

- [Procédure de démonstration et confiance TLS](https://hymathew.github.io/cinevault-infra-report/guides/demonstration-remotelabz/)
- [Matrice des flux et pare-feu des trois VM](https://hymathew.github.io/cinevault-infra-report/guides/firewall-remotelabz/)
- [Sauvegarde MongoDB chiffrée et restauration isolée](https://hymathew.github.io/cinevault-infra-report/guides/operations/mongodb_backup/)
- [Traçabilité académique](https://hymathew.github.io/cinevault-infra-report/guides/requirements/traceability/)
- [Version actuelle du portail publié](https://hymathew.github.io/cinevault-infra-report/build-receipt.json)

## Releases et reproduction

La release universitaire publiée actuellement est [RC3](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc3) ; les qualifications suivantes se poursuivent sur une référence candidate distincte. Les trois tags compatibles de la release retenue permettent de cloner le Web, l'API et l'infrastructure à leurs révisions exactes. Les fichiers de cette branche par défaut conservent le socle historique v1.

[Web RC3](https://github.com/HyMathew/cinevault-web/releases/tag/v2.1.0-rt0705.rc3) · [API RC3](https://github.com/HyMathew/cinevault-api/releases/tag/v2.1.0-rt0705.rc3) · [Infrastructure RC3](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc3)

Le repli Compose local évite de dépendre de l'accès du professeur au réseau du laboratoire. La supervision dépend du poste opérateur ; aucun redémarrage de maintenance du filtrage ou basculement multi-hôte automatique n'est revendiqué.

## Historique et licences

Les références v1.0.0, RC1, RC2 et RC3 restent consultables dans les [releases](https://github.com/HyMathew/cinevault-infra-report/releases). L'ancienne [entrée historique de la branche par défaut](https://github.com/HyMathew/cinevault-infra-report/blob/6a35231c157cc2d53c05c5f623f37da704824fb7/README.md) garde ses preuves datées et les rapports versionnés.

[Licence](LICENSE) · [Crédits visuels](https://hymathew.github.io/cinevault-infra-report/guides/flagship/) · [Source des diagrammes](https://hymathew.github.io/cinevault-infra-report/guides/architecture-flagship/#reproduction-de-ces-planches)
