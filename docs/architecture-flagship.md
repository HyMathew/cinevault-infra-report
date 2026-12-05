# Atlas technique — de l'écran au stockage

Les schémas suivants expliquent les responsabilités, les frontières de confiance et les procédures effectives de CineVault. Ils synthétisent les manifests et les documents de référence de la livraison universitaire. Ils ne constituent pas des captures de trafic ni des mesures de sécurité. Les preuves d’exécution figurent dans le [manifeste de livraison](livraison.md) et les reçus datés.

## Architecture logique et physique

[![Trois tiers et moteurs de stockage exclusifs](flagship/diagrams/overview.svg)](flagship/diagrams/overview.svg)

Le socle RT0705 reste exécutable en JSON. La présentation Flask/Jinja utilise un client HTTP, l’API Flask est seule propriétaire du magasin métier, et le profil Enterprise peut choisir MongoDB. Le [modèle logique historique](architecture-diagrams/logical.svg) et le [chapitre d’architecture](architecture.md) détaillent les responsabilités.

[![Placement physique et réseau Swarm](flagship/diagrams/swarm.svg)](flagship/diagrams/swarm.svg)

Le schéma représente cvdemo et v1 sur les mêmes trois machines. VM1 porte la présentation et le proxy HTTPS, VM2 la persistance et les API, VM3 le manager unique. Quatre overlays chiffrés sont propres à cvdemo et l’overlay v1 reste distinct. Les trois réseaux internes de cvdemo sont `edge`, `front` et `data`. Le réseau `entry` est réservé au proxy Caddy qui porte la publication hôte. [Topologie historique v1](architecture-diagrams/physical.svg) · [Composition cvdemo](../stack.mongodb-demo.yaml) · [Publication OpenVPN](../stack.mongodb-demo.openvpn.yaml).

## Flux et défense en profondeur

[![Matrice synthétique des flux hôtes](flagship/diagrams/flows.svg)](flagship/diagrams/flows.svg)

La [matrice réseau complète du pare-feu](firewall-remotelabz.md) précise les restrictions d’origine, le filtrage après DNAT, IPv4 et IPv6, la procédure et les limites. Les trois VM possèdent une politique versionnée. Les ports API et MongoDB restent privés. Les détails confidentiels d’accès ne figurent pas dans ce dépôt.

[![Prévention, détection, récupération](flagship/diagrams/security.svg)](flagship/diagrams/security.svg)

La [matrice ASVS](security/ASVS_MATRIX.md) et ses [écarts](security/ASVS_FINDINGS.md) documentent les contrôles applicatifs et leur périmètre. Les [journaux corrélés](observability.md) et la [sonde opérateur](quality/OPERATING_PROBE.md) servent au diagnostic.

## Modèle de données et messages

[![Modèle logique des œuvres, des membres et de la circulation](flagship/diagrams/data-model.svg)](flagship/diagrams/data-model.svg)

Le [dictionnaire](data-dictionary.md) détaille les sessions, versions, reçus idempotents et événements d’audit, ainsi que les invariants référentiels et la chronologie. Les [messages REST](rest-operations.md) et les [exemples JSON vérifiés](examples/README.md) décrivent les échanges réels.

Les dix séquences D2 et les cas d’utilisation PlantUML complètent ce modèle. Elles conservent leurs sources et leur [procédure de rendu](diagrams/README.md) :

| Échange | Diagramme |
| --- | --- |
| Consultation publique | [Catalogue](diagrams/01-catalogue.svg) · [affiche](diagrams/09-public-poster.svg) |
| Identité | [Inscription](diagrams/02-registration.svg) · [connexion](diagrams/03-login.svg) · [lecture privée](diagrams/10-private-read.svg) |
| Mutations | [Versionnement](diagrams/04-versioned-mutation.svg) · [import atomique](diagrams/07-atomic-import.svg) |
| Circulation | [Attribution d’un prêt](diagrams/05-loan-approval.svg) · [réservation et retour](diagrams/06-reservation-return.svg) |
| Enrichissement | [Fournisseur externe](diagrams/08-metadata-provider.svg) |
| Acteurs et capacités | [Cas d’utilisation](diagrams/use-cases.svg) |

## Chaîne de livraison et reprise

[![Chaîne de livraison, de Git au digest déployé, et retour arrière](flagship/diagrams/supply.svg)](flagship/diagrams/supply.svg)

Les workflows de référence, résultats et digests se trouvent dans le [guide de livraison](livraison.md). Les [procédures de reprise](validation-reprise.md) distinguent recréation d'un conteneur, rollback d'un service et restauration de son état métier.

[![Sauvegarde logique chiffrée et restauration indépendante](flagship/diagrams/restore.svg)](flagship/diagrams/restore.svg)

Le [guide de sauvegarde MongoDB](operations/MONGODB_BACKUP.md) détaille les outils verrouillés, les prérequis, les vérifications d’intégrité et les instructions de restauration. Le [reçu initial cvdemo](../evidence/public/university-persistent-demo-20261203.json) documente la restauration sur une instance indépendante. La reprise après panne de disque ou perte du manager ne bénéficie d’aucune garantie de haute disponibilité.

## Reproduction de ces planches

Depuis la racine, avec Python 3.13 et sans dépendance externe :

```sh
python scripts/render_flagship_diagrams.py
python scripts/render_flagship_diagrams.py --check
```

Le [source Python](../scripts/render_flagship_diagrams.py) contient les libellés, les coordonnées et la palette. La vérification compare les octets du SVG au rendu de sa source. Les planches de séquence historiques conservent leur outil et leurs empreintes propres.
