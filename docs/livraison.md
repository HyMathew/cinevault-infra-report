# Livraison universitaire — références et état

La direction artistique Auteur est approuvée au commit Web `b9f5fe37dff1f11b0e5f7523a26e8b692a6d74c7`. Le candidat technique Web `af94160b8faa03cbdecd89212e0570609e1d9253` diffère uniquement dans deux fichiers de tests. Le [workflow GitHub Actions du candidat](https://github.com/HyMathew/cinevault-web/actions/runs/47453410838) est réussi. Les éventuels résultats de qualification, de déploiement et de release sont distincts.

**Livraison actuellement publiée et déployée : RC3, le 4 décembre 2026.** [Manifeste public RC3](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc3/delivery-manifest.json). RC4 reste en qualification finale avant publication des releases et déploiement contrôlé.

| Référence | Web | API | Infrastructure |
| --- | --- | --- | --- |
| Candidat RC4 | `af94160` | `5208001` | `30f4244` |
| RC3 livrée | [`bdb6709`](https://github.com/HyMathew/cinevault-web/releases/tag/v2.1.0-rt0705.rc3) | [`5208001`](https://github.com/HyMathew/cinevault-api/releases/tag/v2.1.0-rt0705.rc3) | [`30f4244`](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc3) |

Les branches par défaut donnent accès à la documentation de découverte. Les références de reproduction sont les trois tags compatibles de la release retenue. Le [reçu de construction du portail publié](https://hymathew.github.io/cinevault-infra-report/build-receipt.json) indique sa révision documentaire, distincte des sources du runtime. Le manifeste relie les sources exactes, images, attestations, preuves de qualification, déploiement et limites.

## Périmètres de preuve

- Le [guide RT0705](evaluation-rt0705.md), les [28 exigences du socle](requirements/TRACEABILITY.md) et les [extensions](requirements/EXTENSIONS.md) distinguent le sujet pédagogique et les apports professionnels.
- Le [guide RemoteLabz](demonstration-remotelabz.md) documente le laboratoire. L’accès propre à l’évaluateur n’est pas établi par les sondes du poste opérateur.
- Le [pare-feu des trois VM](firewall-remotelabz.md) est actif à la dernière observation documentée du 4 décembre. Son prochain redémarrage de maintenance n’a pas encore été observé.
- La [sauvegarde et la restauration](operations/MONGODB_BACKUP.md) sont vérifiées dans leur scénario d’exécution. Trois VM et un manager Swarm ne constituent pas une configuration haute disponibilité.

Les tags v1.0.0, RC1, RC2 et RC3, les éditions graphiques et les preuves historiques sont conservés. Le registre Magnum Opus reste distinct de la remise universitaire et sa convergence exhaustive est reportée après le 10 décembre.
