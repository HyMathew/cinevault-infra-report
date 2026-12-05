"""Render the public CineVault architecture plates from their checked-in source.

No external renderer, assets or network access is required for the SVG files.
Run from the repository root: python scripts/render_flagship_diagrams.py --check
"""
import argparse
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs/flagship"
NIGHT, SURFACE, TEXT, MUTED, ACCENT, LINE = (
    "#100d18", "#1e182a", "#f6f1ff", "#c7bdd6", "#cab7ff", "#625575"
)
GREEN, AMBER = "#9ce6c3", "#f5cf92"


def esc(value):
    return html.escape(value, quote=True)


class Plate:
    def __init__(self, width, height, title, desc):
        self.width, self.height = width, height
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">',
            f"<title>{esc(title)}</title><desc>{esc(desc)}</desc>",
            '<defs><marker id="arr" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto-start-reverse"><path d="M0 0L9 4.5L0 9" fill="#cab7ff"/></marker></defs>',
            f'<rect width="{width}" height="{height}" fill="{NIGHT}"/>',
        ]

    def box(self, x, y, w, h, fill=SURFACE, stroke=LINE, radius=5, dash=""):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="1.5" {f'stroke-dasharray="{dash}"' if dash else ""}/>')

    def text(self, x, y, content, size=20, color=TEXT, family="Arial, Helvetica, sans-serif", weight="400", anchor="start", italic=False):
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-family="{family}" font-weight="{weight}" {"font-style=\"italic\"" if italic else ""} text-anchor="{anchor}" fill="{color}">{esc(content)}</text>')

    def line(self, x1, y1, x2, y2, arrow=False, both=False, color=ACCENT, dashed=False):
        self.parts.append(f'<path d="M{x1} {y1}L{x2} {y2}" fill="none" stroke="{color}" stroke-width="2" {"stroke-dasharray=\"6 6\"" if dashed else ""} {"marker-end=\"url(#arr)\"" if arrow else ""} {"marker-start=\"url(#arr)\"" if both else ""}/>')

    def label(self, x, y, content, color=MUTED):
        self.text(x, y, content, 16, color, "Consolas, monospace")

    def node(self, x, y, w, h, heading, *details, stroke=LINE):
        self.box(x, y, w, h, stroke=stroke)
        self.text(x + 18, y + 34, heading, 21, weight="700")
        for i, detail in enumerate(details):
            self.text(x + 18, y + 63 + i * 23, detail, 17, MUTED)

    def heading(self, name, scope):
        self.text(48, 44, "CINEVAULT     /     ARCHITECTURE & EXPLOITATION", 15, ACCENT, "Consolas, monospace")
        self.text(48, 103, name, 42, family="Georgia, serif", italic=True)
        self.text(49, 135, scope, 17, MUTED)
        self.line(48, 158, self.width - 48, 158, color=LINE)

    def finish(self, note):
        self.line(48, self.height - 54, self.width - 48, self.height - 54, color=LINE)
        self.text(48, self.height - 25, note, 15, MUTED)
        return "\n".join(self.parts + ["</svg>", ""])


def overview():
    p = Plate(1120, 540, "Trois tiers, deux profils", "Le navigateur rejoint le serveur Web Flask Jinja puis l'API REST. L'API choisit un stockage JSON ou MongoDB. Le profil distant joint un proxy via OpenVPN.")
    p.heading("Trois tiers, deux profils", "Le socle RT0705 et ses extensions Enterprise partagent les mêmes frontières.")
    p.node(48, 208, 215, 115, "Navigateur", "HTTP / HTTPS privé", "HTML + formulaires")
    p.node(307, 208, 230, 115, "Web · Flask / Jinja", "Présentation · port 5000", "Client HTTP dédié")
    p.node(586, 208, 206, 115, "API · Flask", "REST · port 8000", "Règles + autorisations")
    p.node(842, 186, 230, 106, "JSON", "Socle legacy / v2", "Volume persistant", stroke=ACCENT)
    p.node(842, 330, 230, 106, "MongoDB", "Enterprise · TLS", "Base et volume privés", stroke=ACCENT)
    for a, b in [(263, 307), (537, 586)]:
        p.line(a + 9, 266, b - 9, 266, True)
    p.line(795, 241, 837, 241, True)
    p.line(795, 290, 837, 373, True)
    p.text(294, 364, "HTTP/JSON entre processus", 17, ACCENT)
    p.text(294, 390, "Le Web ne monte jamais le magasin métier.", 17, MUTED)
    p.text(812, 465, "Un seul moteur par exécution", 17, AMBER)
    return p.finish("Schéma logique • Les adresses du laboratoire et les secrets demeurent dans le kit privé.")


def swarm():
    p = Plate(1120, 655, "Le laboratoire distribué", "Trois VM. VM1 héberge le Web et le proxy, VM2 API et données, VM3 manager en Drain. Deux stacks distinctes et overlays chiffrés.")
    p.heading("Le laboratoire distribué", "Placement Swarm observé sur RemoteLabz · zones simplifiées, pas d’adresses publiques.")
    p.node(48, 188, 230, 102, "OpenVPN", "Client autorisé", "TCP 8443 · HTTPS")
    p.node(436, 188, 248, 102, "VM3 · manager", "Leader / Drain", "Aucune tâche applicative", stroke=ACCENT)
    p.label(737, 218, "Plan de contrôle")
    p.label(737, 246, "2377 TCP → manager")
    p.box(48, 340, 470, 235, fill=NIGHT, stroke=LINE, radius=2, dash="7 5")
    p.box(602, 340, 470, 235, fill=NIGHT, stroke=LINE, radius=2, dash="7 5")
    p.text(67, 374, "VM1 · worker Web", 22, weight="700")
    p.text(621, 374, "VM2 · worker données", 22, weight="700")
    p.node(67, 402, 205, 130, "cvdemo · Caddy", "8443 en mode host", "TLS 1.3")
    p.node(290, 402, 210, 130, "cvdemo · Web", "5000 · edge/front", "v1 · Web 8080")
    p.node(620, 402, 202, 130, "cvdemo · API", "8000 · front/data", "v1 · API + JSON")
    p.node(839, 402, 214, 130, "MongoDB", "27017 · data", "Volume local", stroke=ACCENT)
    p.line(163, 290, 163, 334, True)
    p.line(454, 331, 514, 295, True, dashed=True)
    p.line(672, 331, 609, 295, True, dashed=True)
    p.line(274, 469, 286, 469, True)
    p.line(504, 461, 616, 461, True, True)
    p.label(535, 447, "front", ACCENT)
    p.line(824, 469, 835, 469, True)
    p.text(65, 560, "edge + entry + front + data : overlay chiffré", 16, ACCENT)
    p.text(620, 560, "API / MongoDB : aucun port hôte", 16, GREEN)
    return p.finish("Deux stacks distinctes • Les pairs Swarm échangent 7946 TCP/UDP, 4789 UDP et ESP. Manager unique.")


def flows():
    p = Plate(1120, 635, "Matrice des flux", "Flux hôte autorisés par rôle, contrôles overlay, politique IPv6 link-local et refus d'accès aux ports privés.")
    p.heading("Matrice des flux", "Politique de moindre privilège · table de référence du guide pare-feu, activée le 3 décembre.")
    rows = [
        ("Poste administrateur", "VM1 / VM2 / VM3", "TCP 22", "SSH autorisé"),
        ("Client OpenVPN validé", "VM1", "TCP 8080 / 8443", "v1 HTTP / cvdemo HTTPS"),
        ("Workers", "VM3", "TCP 2377", "Contrôle Swarm"),
        ("Pairs exacts du cluster", "Trois VM", "7946 TCP/UDP, 4789 UDP, ESP", "Découverte / VXLAN / IPsec"),
        ("Interface hôte", "VM2", "TCP 8000 / 27017", "Non publiés · refus"),
        ("Client IPv6", "Ports applicatifs / SSH", "Nouvelles connexions", "Refus IPv6"),
        ("IPv6 sur lien", "Trois VM", "ICMPv6 nécessaire", "Voisinage / erreurs"),
    ]
    xs = [65, 340, 585, 866]
    for x, label in zip(xs, ("ORIGINE", "DESTINATION", "TRANSPORT", "DÉCISION"), strict=True):
        p.label(x, 196, label, ACCENT)
    for i, row in enumerate(rows):
        y = 212 + 48 * i
        p.box(48, y, 1024, 48, fill=SURFACE if i % 2 == 0 else NIGHT, stroke=LINE, radius=0)
        for j, value in enumerate(row):
            p.text(xs[j], y + 29, value, 15, (AMBER if i in (4, 5) else GREEN) if j == 3 else TEXT)
    return p.finish("Connexions établies et ICMP utile conservés • DNAT contrôlé par adresse et port originaux dans DOCKER-USER.")


def security():
    p = Plate(1120, 650, "Défense en profondeur", "Quatre frontières de prévention, deux familles de détection et récupération.")
    p.heading("Défense en profondeur", "Les protections sont complémentaires ; leurs preuves et limites sont conservées.")
    stages = [
        ("01 / ACCÈS", "OpenVPN", "TLS 1.3 · CA privée"),
        ("02 / HÔTE", "CVF-INPUT", "DOCKER-USER · IPv4/IPv6"),
        ("03 / APP", "CSP · CSRF · RBAC", "Sessions · Argon2 · If-Match"),
        ("04 / DONNÉES", "Overlay chiffré", "UID/GID · secrets · Mongo TLS"),
    ]
    for i, (lab, name, claim) in enumerate(stages):
        x = 48 + 260 * i
        p.box(x, 190, 244, 165, stroke=ACCENT if i in (0, 3) else LINE)
        p.label(x + 15, 222, lab)
        p.text(x + 15, 268, name, 22, weight="700")
        p.text(x + 15, 310, claim, 14, MUTED)
        if i < 3:
            p.line(x + 245, 273, x + 256, 273, True)
    p.node(48, 413, 497, 135, "Détecter", "Sonde HTTP · journaux corrélés · compteurs filtre", "CI, SBOM, scan et attestation d’origine")
    p.node(574, 413, 497, 135, "Récupérer", "Archive chiffrée · restauration isolée", "Spec Swarm précédente · retour arrière contrôlé")
    p.label(48, 396, "DÉTECTION ET DIAGNOSTIC")
    p.label(574, 396, "REPRISE")
    return p.finish("Les protections ne remplacent pas les limites documentées : nœuds uniques, CA privée et supervision opérateur.")


def supply():
    p = Plate(1120, 605, "De Git au conteneur", "La chaîne passe du commit par les tests Windows Ubuntu, l'image scannée, GHCR, l'attestation et le déploiement par digest.")
    p.heading("De Git au conteneur", "Lien vérifiable entre une source, une image immuable et son exécution.")
    blocks = [
        ("Commit", "Source exacte", "Refs Git"),
        ("Qualité", "Windows + Ubuntu", "Unitaires · contrats"),
        ("Image", "Build · non-root", "Scan High/Critical"),
        ("GHCR", "Image par digest", "Provenance signée"),
    ]
    for i, (head, a, b) in enumerate(blocks):
        x = 48 + i * 265
        p.node(x, 194, 229, 118, head, a, b, stroke=ACCENT if i == 3 else LINE)
        if i < 3:
            p.line(x + 232, 253, x + 259, 253, True)
    p.line(952, 315, 952, 365, True)
    p.node(578, 372, 494, 128, "Déployer l’image vérifiée", "Contrôler identité, santé, rôle et accès", "Référence exacte dans le manifeste", stroke=ACCENT)
    p.node(48, 372, 470, 128, "Conserver la spécification précédente", "Le gestionnaire Swarm pilote le retour", "Image antérieure disponible · contrôle de santé")
    p.line(574, 435, 523, 435, True)
    return p.finish("Provenance et scan ont des périmètres distincts • L’attestation relie la source à l’image, sans garantir zéro vulnérabilité.")


def restore():
    p = Plate(1120, 570, "Sauvegarder, puis restaurer", "Geler les écritures, dumper et chiffrer avec age, conserver une copie hors VM, restaurer dans une cible neuve et vérifier collections et index.")
    p.heading("Sauvegarder, puis restaurer", "MongoDB cvdemo · création et restauration logique dans une base indépendante.")
    p.node(48, 211, 222, 138, "Source", "Primaire MongoDB", "Gel des writers", "Inventaire contrôlé")
    p.node(317, 211, 222, 138, "Archive age", "Dump logique", "Chiffrement en flux", "Identité et empreinte")
    p.node(587, 211, 222, 138, "Hors VM", "Copie chiffrée", "Vérifier / conserver", "Clé séparée")
    p.node(850, 211, 222, 138, "Cible neuve", "Processus distinct", "Base vide + volumes", "Collections et index")
    for start, end in [(273, 311), (542, 581), (812, 844)]:
        p.line(start, 278, end, 278, True)
    p.text(48, 414, "Le volume local persiste lors de la recréation des conteneurs.", 22, weight="700")
    p.text(48, 447, "La copie hors VM est une sauvegarde. La restauration vérifie la capacité à la relire.", 18, MUTED)
    return p.finish("Source opérateur • Restauration isolée démontrée ; ni réplication multi-hôte ni objectif RTO/RPO garanti.")


def data_model():
    p = Plate(1120, 650, "Œuvres, exemplaires et circulation", "Relations entre objets métier, collections privées, prêts, réservations et sessions.")
    p.heading("Œuvres, exemplaires et circulation", "Modèle logique Enterprise · une référence représente un lien, pas une jointure SQL.")
    p.node(48, 195, 228, 111, "Œuvre · movies", "Titre, année, genre", "Métadonnées")
    p.node(449, 195, 222, 111, "Exemplaire · copies", "Support · état", "Référence œuvre")
    p.node(846, 195, 225, 111, "Prêt · loans", "Membre · statut", "Copie lors de l’attribution")
    p.node(48, 430, 228, 112, "Compte · users", "Rôle · statut", "Session opaque")
    p.node(449, 430, 222, 112, "Collection privée", "Propriétaire · œuvre", "Favori / possédé / vu")
    p.node(846, 430, 225, 112, "Réservation", "Membre · œuvre", "File FIFO · état")
    p.line(279, 250, 444, 250, True)
    p.label(321, 238, "1 → n")
    p.line(675, 250, 841, 250, True)
    p.label(715, 238, "historique")
    p.line(278, 485, 444, 485, True)
    p.label(324, 471, "1 → n")
    p.line(162, 310, 162, 365, color=LINE)
    p.line(162, 365, 561, 365, color=LINE)
    p.line(561, 365, 561, 425, True)
    p.line(561, 365, 950, 365, color=LINE)
    p.line(950, 365, 950, 425, True)
    p.text(278, 390, "référence œuvre", 16, MUTED)
    p.line(278, 523, 438, 570, color=LINE)
    p.line(438, 570, 959, 570, color=LINE)
    p.line(959, 570, 959, 546, True)
    p.label(490, 590, "référence membre")
    return p.finish("Schéma de synthèse • Les sessions et reçus idempotents, versions et audit sont détaillés dans le dictionnaire.")


def cover():
    p = Plate(1280, 640, "CineVault infrastructure", "Couverture graphique du projet : trois VM, frontières et flux directionnels.")
    p.box(34, 34, 1212, 572, fill=NIGHT, stroke="#3c3352", radius=0)
    p.text(68, 104, "CINEVAULT   /   INFRASTRUCTURE", 17, ACCENT, "Consolas, monospace")
    p.line(68, 128, 619, 128, color=LINE)
    p.text(68, 256, "L’architecture", 75, family="Georgia, serif", italic=True)
    p.text(68, 340, "derrière", 75, family="Georgia, serif", italic=True)
    p.text(68, 424, "l’écran.", 75, family="Georgia, serif", italic=True)
    p.text(70, 485, "Systèmes  /  Réseaux  /  Cybersécurité", 25, color=MUTED)
    p.label(70, 566, "RT0705     ·     DOCKER SWARM     ·     DEVSECOPS", ACCENT)
    # Diagram forms the focal element and labels the real node roles.
    p.box(742, 76, 445, 487, fill="#15101f", stroke=LINE, radius=10)
    p.text(766, 111, "RemoteLabz", 19, weight="700")
    p.label(766, 138, "3 VM · 2 workers · 1 manager")
    p.node(866, 175, 212, 101, "VM3", "Manager · Drain", stroke=ACCENT)
    p.line(970, 278, 970, 330, color=ACCENT)
    p.line(815, 330, 1126, 330, color=ACCENT)
    p.line(815, 379, 815, 330)
    p.line(1126, 379, 1126, 330)
    p.line(970, 330, 970, 282, True)
    p.node(760, 385, 192, 100, "VM1", "Web · HTTPS", stroke=ACCENT)
    p.node(983, 385, 188, 100, "VM2", "API · MongoDB", stroke=ACCENT)
    p.line(955, 439, 979, 439, True, True)
    p.label(782, 528, "Contrôle Swarm + overlays privés", ACCENT)
    return "\n".join(p.parts + ["</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    entries = {
        "cover.svg": cover(),
        "diagrams/overview.svg": overview(),
        "diagrams/swarm.svg": swarm(),
        "diagrams/flows.svg": flows(),
        "diagrams/security.svg": security(),
        "diagrams/supply.svg": supply(),
        "diagrams/restore.svg": restore(),
        "diagrams/data-model.svg": data_model(),
    }
    for name, render in entries.items():
        target = ROOT / name
        content = render.encode("utf-8")
        if args.check:
            if target.read_bytes() != content:
                raise SystemExit(f"Diagram differs from source: {name}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    print(f"{len(entries)} SVG plates {'verified' if args.check else 'rendered'}.")


if __name__ == "__main__":
    main()
