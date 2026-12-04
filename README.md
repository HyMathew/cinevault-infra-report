# CineVault — infrastructure et documentation

**CineVault · livraison universitaire RT0705 — RC3 publiée, approuvée et déployée.**

Le 4 décembre 2026, la révision Web `bdb6709` a été qualifiée et déployée sur la démonstration durable cvdemo (HTTPS via OpenVPN). Le [manifeste public de livraison RC3](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc3/delivery-manifest.json) fixe les trois commits de livraison, les images signées, les tests et leurs limites. Le tag `v2.1.0-rt0705.rc3` est publié dans les trois dépôts : [Web](https://github.com/HyMathew/cinevault-web/releases/tag/v2.1.0-rt0705.rc3) · [API](https://github.com/HyMathew/cinevault-api/releases/tag/v2.1.0-rt0705.rc3) · [Infrastructure](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc3). RC2, RC1 et v1.0.0 sont préservées.

- [Portail CineVault — documentation et preuves](https://hymathew.github.io/cinevault-infra-report/)
- [Guide d’évaluation RT0705 — exercices A/B/C et repli local](https://hymathew.github.io/cinevault-infra-report/guides/evaluation-rt0705/)
- [Démonstration RemoteLabz — accès évaluateur et exploitation](https://hymathew.github.io/cinevault-infra-report/guides/demonstration-remotelabz/)
- [Pare-feu hôte des trois VM — matrice réseau et preuves](https://hymathew.github.io/cinevault-infra-report/guides/firewall-remotelabz/)
- [Reçu de construction de la version du portail effectivement publiée](https://hymathew.github.io/cinevault-infra-report/build-receipt.json)

Pour reproduire exactement la RC3, utiliser son tag dans chacun des trois clones. L’accès au laboratoire depuis le poste évaluateur et la confiance dans la CA de laboratoire restent à vérifier ; en cas d’inaccessibilité, suivre le repli Compose local. Les rapports historiques restent consultables ([édition 2.1](https://hymathew.github.io/cinevault-infra-report/sources/report/enterprise-2.1/RT0705_CineVault_Mathieu_Kuhnapfel.pdf)) ; aucun nouveau rapport PDF indépendant n’est un livrable. Magnum Opus reste un registre de qualification distinct.

## Référence historique conservée : v1.0.0

Les sources ci-dessous sur la branche par défaut décrivent v1 ; les preuves datées de v1 ne constituent pas les preuves de RC3. Pour les versions de livraison, privilégier les tags ci-dessus et le portail courant.

Ce dépôt regroupe l'architecture, les configurations et la documentation de CineVault Enterprise. Le 9 novembre 2026 à 16 h 04, heure de Paris, les images issues des CI GitHub réussies ont été déployées par digest sur trois VM : API `6a86f2e`, web `f3d10cb`. Vingt-cinq contrôles de mise à jour ont réussi, avec préservation des données, comptes, secrets et sessions. Voir la [synthèse datée des validations et de leurs limites](docs/validation-current.md). Le rapport scientifique de 19 pages est compilé et inspecté ; son PDF est identique sur Windows et Ubuntu. L’audit indépendant final est effectué, avec réserves explicites.

Les deux projets applicatifs sont publics : [API Flask/JSON](https://github.com/HyMathew/cinevault-api) et [présentation Flask/Jinja](https://github.com/HyMathew/cinevault-web). Leurs CI exécutent les tests sur Windows et Ubuntu, les contrôles qualité, la construction et le scan des images avant publication dans GHCR. Les images ont été téléchargées sans identifiant sur les trois VM ; la stack utilise leurs références immuables.

- [Preuves VS Code, volume partagé et exercices A/B/C](docs/pedagogical-validation.md)
- [Architecture, flux et modèle de données](docs/architecture.md)
- [Dictionnaire des données, messages JSON et limites de validation](docs/data-dictionary.md)
- [Inventaire des pages, traitements et scripts frontend](docs/frontend-inventory.md)
- [Contrat HTTP et opérations effectives](docs/api.md)
- [Développement local et déploiement](docs/deploiement.md)
- [Swarm Enterprise réellement exécuté et limites](docs/deploiement-swarm-enterprise.md)
- [Vérification et reprise](docs/validation-reprise.md)
- [Rapport scientifique PDF](report/RT0705_CineVault_Mathieu_Kuhnapfel.pdf) et [sources éditables et reconstruction](report/README.md)
- [Index des preuves publiques et privées](evidence/README.md)
- [Audit indépendant des 24 critères et réserves](docs/audit-final.md)

`compose.yaml` et `stack.yaml` conservent le socle pédagogique ; `compose.enterprise.yaml` complète le développement local et `stack.enterprise.yaml` décrit le déploiement collaboratif. Ils ne contiennent aucun secret ni adresse physique supposée. Le dossier des preuves privées distingue opérations réellement exécutées et procédures. Limites de l’historique v1 : le redémarrage autonome VM2/3, une terminaison HTTPS publique et la haute disponibilité ne sont pas validés. RC3 ajoute une terminaison HTTPS privée via OpenVPN ; ses limites propres sont documentées dans le portail.
