# Démonstration durable RemoteLabz (CineVault universitaire)

## Démonstration v2.1.0 sur les images qualifiées avec RC4

Le service Web `cvdemo_web` utilise le digest attesté au commit `af94160` et déployé le 5 décembre 2026 avec RC4. La publication v2.1.0 reprend le même digest. Après la bascule RC4 du seul service Web, les trois nœuds étaient prêts et les six services disponibles. TLS 1.3 et les accès par rôle ont été vérifiés depuis OpenVPN. La spécification Swarm précédente permet de revenir à RC3. L’accès depuis le poste de l’évaluateur reste à confirmer. [Manifeste v2.1.0](https://github.com/HyMathew/cinevault-infra-report/releases/download/v2.1.0/delivery-manifest.json) · [CI de l’image Web](https://github.com/HyMathew/cinevault-web/actions/runs/47453410838) · [Retour RC3](https://github.com/HyMathew/cinevault-infra-report/releases/tag/v2.1.0-rt0705.rc3).

Les trois pare-feu hôtes IPv4/IPv6 sont actifs et leurs unités sont activées au démarrage. La vérification post-déploiement du 5 décembre a observé cinq overlays applicatifs chiffrés, l’absence de publication directe de l’API et de MongoDB et la santé de la stack v1. Le redémarrage de maintenance après activation des règles reste à vérifier. Le repli local Compose a été testé avec les trois révisions RC4, dont les arbres ont été comparés à des sources publiques récupérées sans identifiant. [Guide des pare-feu](firewall-remotelabz.md) · [Démarrage et exercices RT0705](evaluation-rt0705.md).

## Mise en service observée le 3 décembre 2026

La stack de démonstration **cvdemo** fonctionne en parallèle de la référence v1, sans changement des tâches, versions ni données de v1. Elle contient 62 œuvres, 70 exemplaires physiques, 4 comptes de démonstration, 60 affiches et 10 visuels d'ambiance (250 fichiers WebP vérifiés). Les œuvres et les médias sont séparés des exemplaires, prêts et comptes synthétiques ; aucun emballage commercial n'est inventé. Les écrans montrent explicitement le périmètre de démonstration.

- [Reçu de qualification signé, CI et staging isolé](../evidence/public/university-delivery-qualification-20261202.json).
- [Reçu du démonstrateur persistant, sauvegarde et restauration distincte](../evidence/public/university-persistent-demo-20261203.json).
- [Captures réelles attribuées](../evidence/public/cvdemo-render-20261203/README.md).
- [Exigences académiques RT0705](evaluation-rt0705.md).

Les images de la mise en service initiale sont les publications OCI immuables associées au Web [049fae6](https://github.com/HyMathew/cinevault-web/commit/049fae6e4e6abd28ee31356c4466ba50216c3a49) et à l'API [e2c22dd](https://github.com/HyMathew/cinevault-api/commit/e2c22dd24148ac38a3646e64b9fc35ee8b958ad2). Les révisions ultérieures des deux README sont documentaires : tous les autres fichiers suivis, y compris les workflows et les fichiers de build, sont identiques. Reproduire le digest d'origine depuis les commits de runtime indiqués dans [.github/qualification-sources.json](../.github/qualification-sources.json).

## Accès et périmètre de confiance

L'accès a été constaté depuis le poste opérateur connecté par OpenVPN sur le port **8443**, avec TLS 1.3, certificat de laboratoire vérifié, cookies Secure/HttpOnly/SameSite et tests des trois rôles. L'adresse privée et la CA du laboratoire sont remises par l'opérateur dans un canal privé. Un évaluateur doit avoir le routage et les droits OpenVPN correspondants, puis utiliser explicitement cette CA dans un contexte de confiance dédié. Son poste et sa plage VPN propres n'ont pas été observés ; aucune promesse d'accès universel. Ne pas désactiver la validation de certificat. Pour la mesure de disponibilité :

```sh
curl --cacert "$DEMO_CA_PEM" "$DEMO_URL/health"
```

Le manifeste public n'incorpore ni adresse réelle, ni certificat privé, ni identifiant, ni mot de passe. Les comptes sont synthétiques ; aucun compte d'une autre stack n'est réutilisé. Les images distribuées sont les digests signés exacts, les médias sont dans un volume en lecture seule. Le contrôle de rôle demeure effectué par l'application, pas par une hypothèse réseau.

```mermaid
flowchart LR
    PC["Poste autorisé OpenVPN"] -->|"HTTPS TLS 1.3 · 8443"| Proxy["Caddy · worker Web"]
    Proxy -->|"edge interne chiffré"| Web["Flask / Jinja"]
    Web -->|"front interne chiffré · HTTP / JSON"| API["API Flask · worker données"]
    API -->|"data interne chiffré · TLS + SCRAM"| Mongo["MongoDB · volume local"]
    Media["Médias autorisés · ro"] --> Web
    Mgr["Manager dédié Drain"] -. "orchestration" .-> Proxy
    Mgr -. "orchestration" .-> Mongo
    Stable["Stack historique v1 · indépendante"] --- Mgr
```

## Reproduction contrôlée

Deux fichiers versionnés reproduisent la structure inspectée sur le cluster :

- [stack.mongodb-demo.yaml](../stack.mongodb-demo.yaml) — MongoDB déployable, les trois réplicas applicatifs à zéro par défaut, aucun port publié.
- [stack.mongodb-demo.openvpn.yaml](../stack.mongodb-demo.openvpn.yaml) — ajoute uniquement le port TCP 8443 en mode host au proxy, à activer après qualification privée.
- [Générateur de configuration proxy](../scripts/render_demo_proxy.py) et [template](../docker/caddy-demo/Caddyfile.template) — un seul hôte et une plage IPv4 RFC1918 de /24 ou plus étroite ; la source opérateur doit en faire partie. Aucun en-tête de transfert n'est considéré comme preuve de source.

Le profil d'origine à réseaux uniquement internes ne pouvait pas écouter sur le port hôte. Le diagnostic reproduit ce refus, puis l'overlay chiffré `entry`, connecté **seulement à Caddy**, établit l'écoute et la connexion OpenVPN. Les réseaux `edge`, `front` et `data` restent internes. Aucun port API ou MongoDB n'est exposé. Aucun changement du pare-feu ou de v1 n'a été effectué.

Le proxy de staging conserve son contrôle SNI strict. Pour la seule instance de démonstration à adresse IP littérale, un client peut ne pas transmettre de SNI ; établir un certificat avec SAN de type IP, un hôte unique, aucun autre certificat ou virtual host, SNI par défaut et garde Host explicite. Le test local puis le test réel vérifient la connexion TLS, le rejet du Host étranger (421) et la source hors périmètre (403), même avec un en-tête X-Forwarded-For usurpé. Le principe est documenté par [Caddy, option default_sni](https://caddyserver.com/docs/caddyfile/options#default-sni). Le profil ne configure ni mTLS ni proxy multi-hôtes ; ne pas transposer ce choix à de tels environnements.

### Préconditions et déroulement

1. Vérifier la taille du cluster, les labels des deux workers, le manager Drain, les ressources et les tâches stables avec le [précontrôle Swarm](../scripts/check_swarm_readiness.py). Charger et comparer les digests du [couple signé](../scripts/check_staging_image_pair.py), ainsi que les images support MongoDB et Caddy indiquées dans les reçus. Budget mesuré avant et après chargement : au moins 4096 Mio libres sur le système de fichiers Docker de chaque VM.
2. Créer un identifiant de tentative unique. Vérifier l'absence de toute ressource `cvdemo_*` non attribuée à cette tentative. Préparer les volumes externes `cvdemo_mongo_data_v1` (UID 999, mode 0700), `cvdemo_api_sidecars_v1` (UID 10001, mode 0700), `cvdemo_media_v1` (worker Web, UID 10001, lecture seule dans le service). Les données du compte et l'espace de retour JSON restent strictement privés. Ne pas réutiliser le volume v1.
3. Générer les secrets déclarés par le manifeste via stdin, des comptes Mongo distincts et des certificats adaptés aux noms `mongo.cv-demo.internal`, `localhost` et à l'adresse HTTPS IPv4 constatée. Monter les secrets en 0400. Les certificats de démonstration ont été émis pour couvrir la période de remise ; renouveler avant expiration. Reprendre les étapes de provisionnement, de migration idempotente et de séparation des rôles de [la procédure MongoDB](staging-mongodb.md), avec les noms **cvdemo**, **cinevault_demo**, **cv-demo-rs**. Ne pas employer les comptes fictifs d'une documentation comme secrets de déploiement.
4. Préparer un snapshot JSON synthétique validé par l'API, avec comptes et identifiants neufs. Le volume média optionnel contient un manifeste `demo-media.json` au format de l'application, `asset_root: /demo/media`, les identifiants des films du snapshot, les SHA-256 de chaque image et les crédits/licences. Le corpus de démonstration utilisé sur le laboratoire est fourni séparément par l'opérateur ; le dépôt ne redistribue pas les binaires des médias ni les secrets. Vérifier les droits avant de réutiliser un autre corpus.
5. Rendre la configuration privée du proxy avec le script (valeurs constatées, pas celles d'un exemple copié), puis créer la config externe `cvdemo_https_config_v1` avec les mêmes labels d'appartenance. Vérifier le port hôte libre.

```sh
export CINEVAULT_DEMO_RUN="$(openssl rand -hex 12)"
export CINEVAULT_DEMO_APP_REPLICAS=0
python3 scripts/render_demo_proxy.py --address "$DEMO_PRIVATE_IP" --vpn-cidr "$OBSERVED_VPN_CIDR" --operator-source "$OBSERVED_OPERATOR_IP" > "$PRIVATE_CADDYFILE"
docker stack config -c stack.mongodb-demo.yaml
docker stack deploy --resolve-image never -c stack.mongodb-demo.yaml cvdemo
# Après amorçage TLS/SCRAM, migration, préparation du média et contrôle Mongo :
export CINEVAULT_DEMO_APP_REPLICAS=1
docker stack deploy --resolve-image never -c stack.mongodb-demo.yaml cvdemo
# Après contrôles privés, et seulement avec accès OpenVPN autorisé :
docker stack config -c stack.mongodb-demo.yaml -c stack.mongodb-demo.openvpn.yaml
docker stack deploy --resolve-image never -c stack.mongodb-demo.yaml -c stack.mongodb-demo.openvpn.yaml cvdemo
```

6. Contrôler les identités de tous les conteneurs, les tâches et les volumes, l'absence de sortie API/Mongo, la santé, les accès anonymes et authentifiés, les cookies, la source autorisée et le refus hors périmètre. Quand une publication échoue, retirer le port en redéployant uniquement le manifeste privé, arrêter les writers si nécessaire et préserver les données. Toute suppression de ressources exige le contrôle du label propriétaire et de l'identifiant de tentative ; ne jamais supprimer les volumes v1 ni nettoyer globalement Docker.

## Persistance, sauvegarde et limites

La migration a conservé le snapshot source ; après recréation du processus MongoDB, les comptes, œuvres, exemplaires et 41 index matérialisés étaient toujours présents. Une sauvegarde chiffrée réelle de cvdemo a été produite via un opérateur natif Linux à privilèges réduits, avec identités distinctes de lecture et de gel. La clé de déchiffrement n'a jamais été transmise à la VM. Le poste opérateur a vérifié le fichier chiffré et restauré la copie dans une autre instance locale MongoDB initialement vide, avec rejeu des trois rôles, de l'étagère privée et de la liaison édition/exemplaire. [Preuve](../evidence/public/university-persistent-demo-20261203.json) · [Procédure portable](operations/MONGODB_BACKUP.md).

Le redémarrage testé est celui du service et du processus MongoDB, pas un redémarrage autonome des VM. Le cluster ne revendique pas la HA, la réplication multi-hôte ni une reprise de panne disque. La supervision opérateur est planifiée toutes les 30 minutes sur le PC connecté, jusqu'au lendemain de la remise, sans réveil automatique ni notification externe. Sa première exécution planifiée a réussi les sondes Web, API interne et l'âge/intégrité des reçus de sauvegarde/restauration. La création quotidienne de sauvegardes n'est pas automatisée : la sonde signale une copie trop ancienne après 24 heures. L'accès de l'évaluateur reste distinct. Les conditions d'acceptation artistique Magnum Opus demeurent ouvertes.
