"""Toutes les images de la présentation. Lancer : python src/slides.py [photo pour la slide 9]"""
import sys
from itertools import permutations

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from kmeans import SORTIE, deux_groupes, kmeans, nuages, taux_reussite

COULEURS = ["#3B4CC0", "#B40426", "#E69F00"]


def dessiner(ax, X, labels, Z, titre, y=None, init=None, legende=True):
    # Une couleur par groupe trouvé par l'algorithme
    for j in range(len(Z)):
        ax.scatter(X[labels == j, 0], X[labels == j, 1], color=COULEURS[j], s=12,
                   label=f"groupe {j + 1} trouvé")
    if y is not None:
        # Entoure les points mal rangés
        p = max(permutations(range(y.max() + 1)), key=lambda p: np.mean(np.array(p)[labels] == y))
        faux = np.array(p)[labels] != y
        ax.scatter(X[faux, 0], X[faux, 1], facecolors="none", edgecolors="black", s=50, lw=1,
                   label=f"entouré : tiré au hasard autour de l'autre centre ({faux.sum()} sur {len(y)})")
    if init is not None:
        ax.scatter(init[:, 0], init[:, 1], facecolors="none", edgecolors="green",
                   marker="o", s=160, lw=2, label="représentant au départ")
    ax.scatter(Z[:, 0], Z[:, 1], c="black", marker="x", s=150, lw=3,
               label="représentant final (moyenne du groupe)")
    ax.set_title(titre)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    if legende:
        # Légende sous l'image pour ne cacher aucun point
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.03), fontsize=8, frameon=False)


def enregistrer(fig, nom, rect=(0, 0, 1, 1)):
    fig.tight_layout(rect=rect)
    fig.savefig(SORTIE / nom, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fmt(v):
    """Nombre au format français : 1.5 -> « 1,5 », 4.0 -> « 4 »."""
    return f"{v:g}".replace(".", ",")


def comparaison(centres, bruit, titre, nom, seed_donnees=0, seed_algo=1):
    """Deux images côte à côte : à gauche les groupes générés, à droite les groupes trouvés.
    Les erreurs (groupe trouvé différent du groupe généré) sont entourées sur les deux."""
    n = 100
    X, y = nuages(centres, n_par_groupe=n, bruit=bruit, seed=seed_donnees)
    labels, Z, couts = kmeans(X, k=len(centres), seed=seed_algo)

    # Les numéros des groupes trouvés sont arbitraires : on les renumérote pour que
    # la même couleur désigne le même groupe sur les deux images.
    p = np.array(max(permutations(range(len(centres))),
                     key=lambda p: np.mean(np.array(p)[labels] == y)))
    labels = p[labels]
    Z = Z[np.argsort(p)]
    faux = labels != y
    erreur = f"entouré : erreur, groupe trouvé ≠ groupe généré ({faux.sum()} sur {len(y)})"

    fig, (ax_g, ax_t) = plt.subplots(1, 2, figsize=(9, 5.4), sharex=True, sharey=True)
    for j, c in enumerate(centres):
        ax_g.scatter(X[y == j, 0], X[y == j, 1], color=COULEURS[j], s=12,
                     label=f"groupe {j + 1} généré : {n} points, loi normale (Gauss)\n"
                           f"    moyenne ({fmt(c[0])} ; {fmt(c[1])}), écart-type σ = {fmt(bruit)}")
        ax_t.scatter(X[labels == j, 0], X[labels == j, 1], color=COULEURS[j], s=12,
                     label=f"groupe {j + 1} trouvé par k-means")
    for ax in (ax_g, ax_t):
        ax.scatter(X[faux, 0], X[faux, 1], facecolors="none", edgecolors="black", s=50, lw=1,
                   label=erreur)
    ax_g.scatter(*np.array(centres, float).T, c="black", marker="+", s=200, lw=3,
                 label="centre utilisé pour générer")
    ax_t.scatter(Z[:, 0], Z[:, 1], c="black", marker="x", s=150, lw=3,
                 label="représentant final (moyenne du groupe)")
    ax_g.set_title("Groupes générés (la vérité)")
    ax_t.set_title(f"Groupes trouvés : {1 - faux.mean():.1%} bien rangés".replace(".", ","))
    for ax in (ax_g, ax_t):
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.03), fontsize=8, frameon=False)
    fig.suptitle(titre)
    enregistrer(fig, nom)
    return couts, 1 - faux.mean()


def slide8_separes():
    """Test 1 : deux groupes bien séparés -> « ça marche »."""
    couts, r = comparaison([[0, 0], [4, 4]], 1.0, "Groupes séparés : ça marche",
                           "slide8_1_groupes_separes.png")
    print(f"Test 1 (séparés, écart 4)     : {len(couts)} itérations, C = {couts[-1]:.2f}, "
          f"{r:.1%} bien rangés")


def slide8_chevauchement():
    """Test 2 : deux groupes qui se chevauchent -> « erreurs à la frontière »."""
    couts, r = comparaison([[0, 0], [1.5, 1.5]], 1.0, "Chevauchement : erreurs à la frontière",
                           "slide8_2_groupes_chevauchement.png")
    print(f"Test 2 (chevauchement, écart 1.5) : {len(couts)} itérations, C = {couts[-1]:.2f}, "
          f"{r:.1%} bien rangés")


def slide8_departs():
    """Test 3 : le même nuage, deux départs différents -> « résultats différents »."""
    X, y = nuages([[0, 0], [8, 0], [4, 7]], n_par_groupe=100, bruit=1.0, seed=0)
    departs = {
        "Départ A": np.array([[1, 1], [7, 1], [4, 6]], float),  # un représentant par groupe
        "Départ B": np.array([[-0.5, 0], [0.5, 0], [6, 3.5]], float),  # deux dans le même groupe
    }
    fig, axes = plt.subplots(1, 2, figsize=(9, 5))
    for ax, (nom, Z0) in zip(axes, departs.items()):
        labels, Z, couts = kmeans(X, k=3, init=Z0)
        r = taux_reussite(labels, y)
        dessiner(ax, X, labels, Z, f"{nom} : C = {couts[-1]:.2f}", init=Z0, legende=False)
        print(f"Test 3 ({nom}, k = 3)      : {len(couts)} itérations, C = {couts[-1]:.2f}, "
              f"{r:.1%} bien rangés")
    # Une seule légende, commune aux deux images
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3,
               fontsize=9, frameon=False)
    fig.suptitle("Même nuage, deux départs : résultats différents")
    enregistrer(fig, "slide8_3_departs_differents.png", rect=(0, 0.08, 1, 1))




def sans_axes(ax):
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])


def cout(X, labels, Z):
    """C = moyenne des distances au carré entre chaque point et le représentant de son groupe."""
    return np.mean(np.sum((X - Z[labels]) ** 2, axis=1))


# ---------------------------------------------------------------- slide 2
def slide2_nuage():
    """Un nuage de points tous de la même couleur : pas encore regroupés."""
    X, _ = deux_groupes(N=200, ecart=4.0, bruit=1.0, seed=0)
    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    ax.scatter(X[:, 0], X[:, 1], color="#555555", s=14)
    sans_axes(ax)
    enregistrer(fig, "slide2_nuage_non_colorie.png")


# ---------------------------------------------------------------- slide 4
def slide4_bon_mauvais():
    """Un bon et un mauvais regroupement du même nuage. Les traits montrent la distance de
    chaque point à son représentant : C est la moyenne de ces distances au carré."""
    X, _ = deux_groupes(N=200, ecart=4.0, bruit=1.0, seed=0)
    bon, Z_bon, _ = kmeans(X, k=2, seed=1)
    # Mauvais regroupement : on coupe le nuage par la diagonale (chaque groupe mélange les deux nuages)
    mauvais = (X[:, 0] - X[:, 1] > 0).astype(int)
    Z_mauvais = np.array([X[mauvais == j].mean(axis=0) for j in range(2)])

    fig, axes = plt.subplots(1, 2, figsize=(9, 4.8), sharex=True, sharey=True)
    for ax, labels, Z, nom in [(axes[0], bon, Z_bon, "Bon regroupement"),
                               (axes[1], mauvais, Z_mauvais, "Mauvais regroupement")]:
        for i in range(len(X)):
            ax.plot(*zip(X[i], Z[labels[i]]), color=COULEURS[labels[i]], lw=0.4, alpha=0.35)
        for j in range(2):
            ax.scatter(X[labels == j, 0], X[labels == j, 1], color=COULEURS[j], s=12)
        ax.scatter(Z[:, 0], Z[:, 1], c="black", marker="x", s=150, lw=3)
        c = cout(X, labels, Z)
        ax.set_title(f"{nom}\nC = {c:.2f}".replace(".", ","))
        sans_axes(ax)
        print(f"Slide 4 : {nom.lower()} : C = {c:.2f}")
    fig.legend(handles=[
        plt.Line2D([], [], color="black", marker="x", ls="", ms=10, mew=3,
                   label="représentant du groupe"),
        plt.Line2D([], [], color="grey", lw=1, label="distance d'un point à son représentant")],
        loc="lower center", ncol=2, fontsize=9, frameon=False)
    enregistrer(fig, "slide4_bon_et_mauvais_regroupement.png", rect=(0, 0.06, 1, 1))


# ---------------------------------------------------------------- slide 6
# Petit exemple à la main : le groupe 1 contient (0, 0), (2, 0) et (1, 3), de moyenne (1, 1)
POINTS_6 = np.array([[0, 0], [2, 0], [1, 3], [5, 2], [6, 3.5], [7, 2], [6, 1]], float)
Z_DEPART_6 = np.array([[2.2, 2.2], [4.5, 3.0]])


def fleche(ax, a, b, couleur, **kw):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=14, color=couleur,
                                 shrinkA=6, shrinkB=10, lw=1.5, **kw))


def cadre_6(ax, titre):
    ax.set_title(titre, fontsize=11)
    ax.set_xlim(-1, 8)
    ax.set_ylim(-1, 4.5)
    sans_axes(ax)


def slide6_etapes():
    X, Z = POINTS_6, Z_DEPART_6
    labels = np.linalg.norm(X[:, None] - Z[None], axis=2).argmin(axis=1)

    # Étape 1 : les représentants sont fixés, chaque point va vers le plus proche
    fig, ax = plt.subplots(figsize=(5, 3.4))
    for x, l in zip(X, labels):
        fleche(ax, x, Z[l], COULEURS[l])
    ax.scatter(X[:, 0], X[:, 1], c=[COULEURS[l] for l in labels], s=60, zorder=3)
    ax.scatter(Z[:, 0], Z[:, 1], c="black", marker="x", s=200, lw=3, zorder=4)
    for j, z in enumerate(Z):
        ax.annotate(f"z{j + 1}", z, xytext=(8, 8), textcoords="offset points", fontsize=11)
    cadre_6(ax, "Étape 1 : chaque point rejoint\nle représentant le plus proche")
    enregistrer(fig, "slide6_etape1_plus_proche.png")

    # Étape 2 : les groupes sont fixés, chaque représentant devient la moyenne de son groupe
    nouveaux = np.array([X[labels == j].mean(axis=0) for j in range(2)])
    fig, ax = plt.subplots(figsize=(5, 3.4))
    ax.scatter(X[:, 0], X[:, 1], c=[COULEURS[l] for l in labels], s=60, zorder=3)
    ax.scatter(Z[:, 0], Z[:, 1], c="#BBBBBB", marker="x", s=200, lw=3, zorder=2)
    for a, b in zip(Z, nouveaux):
        fleche(ax, a, b, "black", linestyle="--")
    ax.scatter(nouveaux[:, 0], nouveaux[:, 1], c="black", marker="x", s=200, lw=3, zorder=4)
    for x in X[labels == 0]:
        ax.annotate(f"({x[0]:g}, {x[1]:g})", x, xytext=(-6, 8), textcoords="offset points",
                    fontsize=9, ha="right")
    n = nouveaux[0]
    ax.annotate(f"moyenne ({n[0]:g}, {n[1]:g})", n, xytext=(10, -14), textcoords="offset points",
                fontsize=9, fontweight="bold")
    ax.legend(handles=[
        plt.Line2D([], [], color="#BBBBBB", marker="x", ls="", ms=10, mew=3, label="ancien représentant"),
        plt.Line2D([], [], color="black", marker="x", ls="", ms=10, mew=3,
                   label="nouveau = moyenne du groupe")],
        loc="upper right", fontsize=8)
    cadre_6(ax, "Étape 2 : chaque représentant devient\nla moyenne de son groupe")
    enregistrer(fig, "slide6_etape2_moyenne.png")


# ---------------------------------------------------------------- slide 7
def boite(ax, xy, texte, largeur=3.8, couleur="#E8F0F8"):
    ax.add_patch(FancyBboxPatch((xy[0] - largeur / 2, xy[1] - 0.5), largeur, 1.0,
                                boxstyle="round,pad=0.1", fc=couleur, ec="#1F4E79", lw=1.5))
    ax.text(*xy, texte, ha="center", va="center", fontsize=10)


def slide7_boucle():
    """Schéma de l'algorithme : départ, puis on répète étape 1 et étape 2."""
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    ax.set_xlim(0, 11.5)
    ax.set_ylim(0.2, 6)
    ax.set_aspect("equal")
    ax.axis("off")
    boite(ax, (2.6, 5.2), "Départ :\nk représentants au hasard", 3.6, "#EEF6EE")
    boite(ax, (5.6, 3.4), "Étape 1 : chaque point va\nau représentant le plus proche")
    boite(ax, (5.6, 1.2), "Étape 2 : chaque représentant\ndevient la moyenne du groupe")
    boite(ax, (10, 1.2), "Fin : plus\nrien ne bouge", 2.3, "#EEF6EE")
    style = dict(arrowstyle="-|>", mutation_scale=18, color="#1F4E79", lw=2)
    ax.add_patch(FancyArrowPatch((2.6, 4.6), (3.6, 3.5), connectionstyle="arc3,rad=0.3", **style))
    ax.add_patch(FancyArrowPatch((5.6, 2.8), (5.6, 1.8), **style))
    ax.add_patch(FancyArrowPatch((3.6, 1.2), (3.6, 3.3), connectionstyle="arc3,rad=-0.7", **style))
    ax.text(2.6, 2.3, "on\nrecommence", fontsize=9, color="#1F4E79", ha="right", va="center",
            style="italic")
    ax.add_patch(FancyArrowPatch((7.6, 1.2), (8.75, 1.2), **style))
    ax.text(8.17, 1.4, "si rien n'a bougé", fontsize=8, color="#1F4E79", ha="center")
    enregistrer(fig, "slide7_boucle_algorithme.png")


def slide7_cout():
    """La courbe du coût C au fil des itérations : elle ne remonte jamais."""
    X, _ = nuages([[0, 0], [5, 0], [0, 5], [5, 5]], n_par_groupe=50, bruit=1.0, seed=0)
    labels, Z, couts = kmeans(X, k=4, seed=4)
    fig, ax = plt.subplots(figsize=(6, 3.8))
    it = np.arange(1, len(couts) + 1)
    ax.plot(it, couts, marker="o", color="#1F4E79", lw=2)
    ax.set_xlabel("itération")
    ax.set_ylabel("coût C")
    ax.set_xticks(it)
    ax.set_ylim(0, None)
    ax.grid(alpha=0.3)
    ax.set_title("Le coût C baisse à chaque itération puis se stabilise")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    enregistrer(fig, "slide7_courbe_cout.png")
    print(f"Slide 7 : 200 points, 4 groupes, k = 4 : C passe de {couts[0]:.2f} à {couts[-1]:.2f} "
          f"en {len(couts)} itérations")


# ---------------------------------------------------------------- slide 9
PHOTO = matplotlib.get_data_path() + "/sample_data/grace_hopper.jpg"


def reduire_couleurs(image, k, seed=0, echantillon=20_000):
    """Chaque pixel est un vecteur (rouge, vert, bleu). On cherche k couleurs représentatives
    avec k-means, puis on remplace chaque pixel par la couleur de son groupe."""
    pixels = image.reshape(-1, 3).astype(float)
    rng = np.random.default_rng(seed)
    # Pour aller vite, on apprend les k couleurs sur une partie des pixels pris au hasard
    sous = pixels[rng.choice(len(pixels), min(echantillon, len(pixels)), replace=False)]
    _, Z, _ = kmeans(sous, k, seed=seed)
    # Puis on range tous les pixels (étape 1, par paquets pour ne pas saturer la mémoire)
    labels = np.concatenate([
        np.linalg.norm(p[:, None] - Z[None], axis=2).argmin(axis=1)
        for p in np.array_split(pixels, 50)])
    return Z[labels].reshape(image.shape).round().astype(np.uint8)


def slide9_compression(photo=PHOTO):
    image = plt.imread(photo)[..., :3]
    if image.dtype != np.uint8:  # certains formats (png) sont lus entre 0 et 1
        image = (image * 255).round().astype(np.uint8)
    nb = len(np.unique(image.reshape(-1, 3), axis=0))
    images = [(image, f"Photo d'origine\n{nb:,} couleurs".replace(",", " "))]
    for k in (16, 8):
        bits = int(np.log2(k))
        images.append((reduire_couleurs(image, k), f"{k} couleurs (k = {k})\n"
                       f"{bits} bits par pixel au lieu de 24"))
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.6))
    for ax, (img, titre) in zip(axes, images):
        ax.imshow(img)
        ax.set_title(titre, fontsize=11)
        ax.axis("off")
    enregistrer(fig, "slide9_compression_image.png")
    print(f"Slide 9 : photo de {nb} couleurs réduite à 16 et 8 couleurs")


if __name__ == "__main__":
    SORTIE.mkdir(exist_ok=True)
    slide2_nuage()
    slide4_bon_mauvais()
    slide6_etapes()
    slide7_boucle()
    slide7_cout()
    slide8_separes()
    slide8_chevauchement()
    slide8_departs()
    slide9_compression(*sys.argv[1:2])
