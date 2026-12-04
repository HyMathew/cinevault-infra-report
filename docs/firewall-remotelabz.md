# Pare-feu hôte RemoteLabz

## Déploiement et état des preuves

Politique de durcissement activée sur les trois VM le 3 décembre 2026, après validation des prérequis et retour arrière initial. État historique avant activation : Le relevé du 3 décembre a observé iptables 1.8.10 sur nf_tables, UFW inactif, INPUT permissif, un saut Docker vers DOCKER-USER dans chaque famille et les six services historiques et de démonstration actifs. Deux requêtes depuis OpenVPN ont renvoyé HTTP 200 sur VM1. Chacune a augmenté le compteur DNAT correspondant, et la requête sur 8443 a validé TLS 1.3. Les paramètres réels restent dans le dossier opérateur.

| Hôte | Rôle | Flux entrants depuis l’interface hôte |
| --- | --- | --- |
| VM1 | Worker Web, v1 et proxy cvdemo | TCP 22 depuis les postes d’administration, TCP 8080 depuis les clients v1 validés, TCP 8443 depuis les clients OpenVPN validés. |
| VM2 | Worker API et MongoDB | TCP 22 depuis les postes d’administration. Les ports 8000 et 27017 restent dans les overlays. |
| VM3 | Manager Swarm, Leader et Drain | TCP 22 depuis les postes d’administration. TCP 2377 depuis les deux workers. |
| Trois VM | Underlay IPv4 commun | TCP et UDP 7946, UDP 4789 et ESP entre les deux pairs IPv4 exacts de chaque VM. Retour de connexions et ICMP utile. |
| Trois VM | IPv6 de lien | ICMPv6 d’erreur et découverte de voisins sur le lien. Les nouvelles connexions d’administration et applicatives entrantes sont refusées en IPv6. |

Le DNS local, les sorties DNS/NTP et les réponses associées suivent le chemin déjà observé. Confirmer les dépendances entrantes de la plateforme avant l’application. La politique refuse une IPv6 hôte routable ou une route IPv6 de sortie non prévue, au lieu de deviner sa configuration.

```mermaid
flowchart LR
  OP["Poste OpenVPN"] -->|"22 et publications autorisées"| WEB["VM1 · Worker Web"]
  OP -->|"22"| DATA["VM2 · Worker API et données"]
  OP -->|"22"| MGR["VM3 · Manager"]
  WEB -->|"2377 TCP"| MGR
  DATA -->|"2377 TCP"| MGR
  WEB <-->|"Overlay interne chiffré, HTTP JSON"| DATA
  DATA -->|"TLS interne"| MONGO["MongoDB · volume privé"]
  WEB <-->|"7946 TCP UDP, 4789 UDP, ESP"| MGR
  DATA <-->|"7946 TCP UDP, 4789 UDP, ESP"| MGR
```

VM1 suit deux chemins. Les sockets hôte (dont docker-proxy) sont couvertes par CVF-INPUT. Les connexions DNAT de cette interface traversent DOCKER-USER, où CVF-PUBLISHED vérifie l’adresse et le port originaux avant de rendre la décision à Docker. Les chaînes et politiques Docker restent sous le contrôle du moteur. Le réseau ingress système existe sans publication de service en routing mesh dans l’inventaire. Les cinq overlays applicatifs annoncent le chiffrement. [Ordre des chaînes Docker](https://docs.docker.com/engine/network/firewall-iptables/#match-the-original-ip-and-ports-for-requests) · [Flux Swarm](https://docs.docker.com/engine/swarm/swarm-tutorial/).

Les workers portent des règles INPUT de Docker qui rejettent le VXLAN non protégé par IPsec pour leurs overlays chiffrés. CVF-INPUT renvoie les paquets autorisés à INPUT avec `RETURN`. Docker garde ainsi sa décision de rejet, même si le saut vers CVF-INPUT précède ses règles. Le précontrôle reconnaît la forme observée de ces règles et refuse les autres changements INPUT ou DOCKER-USER. Le retrait des chaînes CineVault préserve les règles Docker. [Protection IPsec des overlays Moby](https://github.com/moby/moby/security/advisories/GHSA-6jhp-7446-hf7f).

Le poste opérateur a changé d’adresse dans le même réseau VPN au cours de la journée. Un profil privé peut autoriser ce sous-réseau, au plus un /24, pour SSH après validation de son périmètre. Sur les trois hôtes, SSH désactive le mot de passe, le clavier interactif, GSSAPI et les méthodes hôte. Le runner vérifie ces paramètres avant l’application et la persistance et refuse les blocs Match ou les inclusions SSH non recensées. Une source extérieure au réseau autorisé reste filtrée.

## Compiler et vérifier hors VM

Les profils inclus utilisent des réseaux de documentation. Le runner refuse leur application. Le fichier privé du nœud contient les adresses constatées, des sources SSH exactes et des listes séparées pour v1 et cvdemo. La portée de l’API, de la base et des autres stacks se vérifie dans l’inventaire.

```sh
python3 -B scripts/host_firewall.py validate tools/host_firewall/web.example.json
python3 -B scripts/host_firewall.py render tools/host_firewall/web.example.json --family 4
python3 -B -m unittest discover -s tests -p test_host_firewall.py -v
```

Le test noyau a joué les trois rôles en IPv4 et IPv6 avec xtables sur nf_tables dans un espace réseau WSL jetable. Le test de syntaxe laisse la table intacte. L’application répétée garde un seul saut et reproduit la même table. Le retrait des deux chaînes restitue l’état des chaînes étrangères. Un timer systemd a exécuté le module de rollback après la fin de la session d’armement dans un espace réseau privé. Les tables extérieures et les règles étrangères sont restées identiques. Dans trois espaces réseau distincts, cinq paires de flux ont vérifié les autorisations et les compteurs DROP d’INPUT et DOCKER-USER. [Reçu du banc](../evidence/public/final-craft-host-firewall-20261203.json).

## Adoption contrôlée

1. Confirmer la console indépendante sur chaque VM, une seconde connexion SSH par clé, le profil VPN évaluateur et le périmètre historique du port 8080. Documenter les sources autorisées et toute dépendance entrante de la plateforme. Observer trois nœuds prêts et les deux démonstrations en santé.
2. Reprendre le reçu du retour automatique hors VM et confirmer son applicabilité à la version et au profil du nœud. Préparer les reçus privés et horodatés. Les champs `BEFORE_CHECKS` et `AFTER_CHECKS` du runner énumèrent les observations requises. Une case affirmative doit renvoyer à une observation réelle via `review_reference`.
3. Installer le runner et son module sous `/usr/local/libexec` en fichiers root non modifiables par les autres utilisateurs. Créer `/etc/cinevault/firewall` et `/var/lib/cinevault-firewall` en 0700. Les JSON privés sont en 0600. Préparer la politique exacte, puis exécuter `audit` sur l’hôte. Le mode audit effectue `iptables-restore --test` dans les deux familles.
4. Si tous les prérequis sont satisfaits, armer le changement sur un nœud avec `apply <profil.json> --approval <avant.json>`. Le runner sauvegarde les deux tables, journalise un identifiant propre et vérifie que le timer de retour est actif avant les écritures. L’activation de départ utilise une fenêtre de quatre minutes.
5. Depuis un accès neuf, valider SSH, nœuds Swarm, overlays, v1, cvdemo HTTPS et absence d’exposition API/Mongo. Pour le refus réseau, utiliser une source réellement distincte et attribuer son résultat à l’augmentation du compteur de la règle correspondante. Un 403 Caddy, une connexion refusée par absence d’écoute et un DROP sont trois résultats différents. Confirmer la transaction avec `confirm <identifiant> --approval <apres.json>` après ces observations.
6. Si un contrôle échoue, laisser le timer exécuter le retrait ou appeler `rollback <identifiant>` depuis la console. L’opération retire les chaînes et sauts de la seule transaction. Rejouer les tests avant tout essai suivant. Pour retirer une politique confirmée, utiliser `rollback <identifiant> --remove-confirmed` après validation opérateur.
7. Installer et activer l’unité `cinevault-host-firewall.service` après confirmation. L’unité attend Docker et reconstruit uniquement les attaches qualifiées de la politique confirmée. Un redémarrage du démonstrateur pour preuve est hors de ce parcours.

Pour un échec SSH, consulter la console, le timer et les compteurs d’INPUT. Pour une perte Web, examiner d’abord la santé du service, puis les compteurs INPUT et DOCKER-USER et le port original. Pour une rupture inter-nœuds, vérifier les deux pairs, les connexions établies, les trois ports Swarm et l’état XFRM sans lire de clé. Les snapshots complets restent privés.

## Défense en profondeur

Les preuves de [déploiement](demonstration-remotelabz.md), de [sauvegarde](operations/MONGODB_BACKUP.md) et de [contrôles ASVS](security/ASVS_MATRIX.md) couvrent TLS, identité, isolation, autorisation, CSRF, CSP et récupération dans leurs périmètres respectifs. Le filtrage hôte ajoute les restrictions par source et les refus mesurables au niveau transport. Les garanties des images attestées, SBOM, scans, contrôles applicatifs et sauvegardes restent liées à leurs reçus.

**Contrôles préalables.** Les trois VM ont accepté les six plans IPv4 et IPv6 du candidat `6af8689` en mode test, avec le réseau VPN confirmé par l’opérateur. Les tables xtables sont restées identiques. Deux connexions SSH indépendantes par VM, les cinq connexions TCP de référence depuis des pairs hors du VPN, la persistance et le rollback isolé ont été vérifiés. [Reçu de revue RC2](../evidence/public/final-craft-rc2-review-20261203.json).

**Rejeu initial et retour arrière.** La politique avait été appliquée sur le manager, le worker données puis le worker Web. Depuis les pairs hors VPN, cinq connexions IPv4 et trois connexions IPv6 ont expiré avec des incréments mesurés dans les chaînes de rejet, alors que le SSH par clé, v1, cvdemo et les six services Swarm sont restés accessibles dans leurs périmètres respectifs. Le contrôle initial de la console avait accepté son propre message journalisé par sudo depuis SSH. Il a été invalidé et les trois transactions ont été retirées. Après ce retrait, les tables ne comportaient plus de chaînes CineVault et les unités étaient désactivées. Le pilote QXL a signalé des erreurs d’allocation de mémoire vidéo sur les trois VM. Le contrôle exact du journal a confirmé l’exécution privilégiée sur les terminaux locaux de VM2 et VM3. Cette vérification partielle motivait l’attente avant réactivation. [Reçu d’exploitation](../evidence/public/final-craft-network-rollback-20261203.json).

**Activation progressive vérifiée.** Après le redémarrage des VM sur le noyau Ubuntu `6.8.0-151-generic`, les trois consoles VNC ont affiché le résultat de la commande d’administration, recoupé avec le journal du terminal local. Le filtrage a été activé sur le manager, le nœud données puis le nœud Web, avec contrôle et retour automatique armé à chaque étape. Les contrôles ont confirmé cinq refus IPv4 et trois refus IPv6 avec incrément des compteurs DROP, l’accès SSH autorisé, HTTPS sous TLS 1.3, les deux catalogues et la santé Swarm. La réexécution de la persistance a laissé les règles et les attaches identiques. La persistance au démarrage reste à observer lors d’un prochain redémarrage de maintenance. La connexion depuis le profil propre à l’évaluateur garde son contrôle distinct. [Reçu d’activation](../evidence/public/final-craft-network-activation-20261203.json).
