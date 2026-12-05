# Livraison universitaire — références et état

La direction artistique Auteur est approuvée au commit Web `b9f5fe37dff1f11b0e5f7523a26e8b692a6d74c7`. La révision technique livrée `af94160b8faa03cbdecd89212e0570609e1d9253` diffère uniquement dans deux fichiers de tests. Le [workflow GitHub Actions de livraison](https://github.com/HyMathew/cinevault-web/actions/runs/47453410838) compile, teste, contrôle et atteste l'image exacte.

**v2.1.0 est la livraison universitaire définitive.** Ses trois tags désignent les commits de RC4. Les digests en service proviennent du déploiement RC4 du 5 décembre 2026. Les attestations restent celles des images construites et vérifiées en CI à leurs commits de build respectifs. [Manifeste public v2.1.0](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0/delivery-manifest.json).

| Référence | Web | API | Infrastructure |
| --- | --- | --- | --- |
| v2.1.0 universitaire | [`af94160`](https://github.com/HyMathew/cinevault-web/releases/tag/v2.1.0) | [`5208001`](https://github.com/HyMathew/cinevault-api/releases/tag/v2.1.0) | [`30f4244`](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0) |
| RC4 qualifiée et déployée | [`af94160`](https://github.com/HyMathew/cinevault-web/releases/tag/v2.1.0-rt0705.rc4) | [`5208001`](https://github.com/HyMathew/cinevault-api/releases/tag/v2.1.0-rt0705.rc4) | [`30f4244`](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc4) |
| RC3 historique et cible de retour | [`bdb6709`](https://github.com/HyMathew/cinevault-web/releases/tag/v2.1.0-rt0705.rc3) | [`5208001`](https://github.com/HyMathew/cinevault-api/releases/tag/v2.1.0-rt0705.rc3) | [`30f4244`](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc3) |

Les branches par défaut servent de vitrines documentaires et conservent le socle historique. Pour reproduire la livraison, utiliser le tag `v2.1.0` dans les trois dépôts. Le reçu de construction identifie la révision du portail et le manifeste identifie les sources du runtime, les images attestées, le déploiement et ses limites. [Instructions pour reproduire v2.1.0](evaluation-rt0705.md#démonstration-locale-reproductible) · [Reçu du portail](https://hymathew.github.io/cinevault-infra-report/build-receipt.json) · [Manifeste historique RC4](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0-rt0705.rc4/delivery-manifest.json).

## Qualification du 5 décembre

| Contrôle | Résultat |
| --- | --- |
| Tests Web Windows et Ubuntu | 643 tests et 9 sous-tests réussis sur chaque système |
| Scan de l’image Web | 0 High/Critical, 9 Medium, 2 Low, 1 Negligible |
| Provenance | Attestation vérifiée sur le digest exact publié |
| Rejeu académique | A/B/C et persistance après recréation ; les deux profils de Compose sur sources exactes |
| MongoDB et TLS | Rejeu avec 12 collections, 41 index et TLS 1.3 |
| Déploiement et santé | 3 nœuds prêts, 6 services sains, autres services et v1 préservés |
| Retour arrière | Spécification précédente RC3 conservée |

Image Web en service :

```text
ghcr.io/hymathew/cinevault-web@sha256:b2dcff6a16fc3b5c3bb00aa671d144583c8e2f45a35e1f12793621c80f77e268
```

L'image API reste celle attestée pour `e2c22dd24148ac38a3646e64b9fc35ee8b958ad2`. L'écart à `5208001` porte uniquement sur les deux documents vérifiés `README.md` et `docs/architecture.md`. Le manifeste fixe les identités exactes, résultat de scan et limitations. [CI Web RC4](https://github.com/HyMathew/cinevault-web/actions/runs/47453410838).

## Périmètres de preuve

- Le [guide RT0705](evaluation-rt0705.md), les [28 exigences du socle](requirements/TRACEABILITY.md) et les [extensions](requirements/EXTENSIONS.md) distinguent le sujet pédagogique et les apports professionnels.
- Le [guide RemoteLabz](demonstration-remotelabz.md) documente le laboratoire. L’accès propre à l’évaluateur n’est pas établi par les sondes du poste opérateur.
- Le [pare-feu des trois VM](firewall-remotelabz.md) est actif à la dernière observation du 5 décembre. Les cinq overlays applicatifs sont chiffrés, l'API et MongoDB ne sont pas publiés, v1 et cvdemo répondent. Les preuves négatives et l’idempotence du 3 décembre restent d’application. Le prochain redémarrage de maintenance n’a pas encore été observé.
- La [sauvegarde et la restauration](operations/MONGODB_BACKUP.md) sont vérifiées dans leur scénario d’exécution. Trois VM et un manager Swarm ne constituent pas une configuration haute disponibilité.

Les tags v1.0.0, RC1 à RC4, les éditions graphiques et les preuves historiques sont conservés. La reprise de Magnum Opus est prévue après la remise du 10 décembre.
