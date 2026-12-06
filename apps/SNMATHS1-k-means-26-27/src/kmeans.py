from itertools import permutations
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

SORTIE = Path(__file__).resolve().parent.parent / "output"


def kmeans(X, k, max_iter=100, seed=None, init=None):
    """X : tableau (N, n) de N vecteurs. Renvoie labels (N,), centres (k, n), historique du coût.

    init : représentants de départ (k, n). Si None, on prend k points des données au hasard.
    """
    if init is None:
        rng = np.random.default_rng(seed)
        # Initialisation : k points du jeu de données pris au hasard comme représentants
        Z = X[rng.choice(len(X), k, replace=False)].copy()
    else:
        Z = np.asarray(init, dtype=float).copy()
    couts = []

    labels = None
    for _ in range(max_iter):
        # Étape 1 : chaque point va au groupe du représentant le plus proche
        distances = np.linalg.norm(X[:, None, :] - Z[None, :, :], axis=2)  # (N, k)
        labels = distances.argmin(axis=1)
        couts.append(np.mean(distances.min(axis=1) ** 2))  # fonction coût C

        # Étape 2 : chaque représentant devient la moyenne de son groupe
        nouveaux_Z = np.array(
            [
                X[labels == j].mean(axis=0) if np.any(labels == j) else Z[j]
                for j in range(k)
            ]
        )

        # Convergence : les représentants ne bougent plus
        if np.allclose(nouveaux_Z, Z):
            break
        Z = nouveaux_Z

    return labels, Z, couts


def nuages(centres, n_par_groupe=100, bruit=1.0, seed=0):
    """Nuages gaussiens dans le plan autour des centres donnés. Renvoie X et les vrais groupes y."""
    rng = np.random.default_rng(seed)
    X = np.vstack([rng.normal(c, bruit, size=(n_par_groupe, 2)) for c in centres])
    y = np.repeat(np.arange(len(centres)), n_par_groupe)
    return X, y


def deux_groupes(N=200, ecart=4.0, bruit=1.0, seed=0):
    """Protocole de test : deux nuages gaussiens centrés en (0,0) et (ecart, ecart)."""
    return nuages([[0, 0], [ecart, ecart]], N // 2, bruit, seed)


def taux_reussite(labels, y):
    """Part des points rangés dans leur vrai groupe (les numéros de groupes sont arbitraires,
    on garde donc la meilleure correspondance entre groupes trouvés et vrais groupes)."""
    k = y.max() + 1
    return max(np.mean(np.array(p)[labels] == y) for p in permutations(range(k)))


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


def resultat_simple():
    """Figure d'origine : un k-means sur deux groupes + la courbe du coût."""
    X, _ = deux_groupes()
    labels, Z, couts = kmeans(X, k=2, seed=1)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    ax1.scatter(X[:, 0], X[:, 1], c=labels, cmap="coolwarm", s=15)
    ax1.scatter(Z[:, 0], Z[:, 1], c="black", marker="x", s=150, label="représentants")
    ax1.set_title("Résultat du k-means (k = 2)")
    ax1.legend()
    ax2.plot(couts, marker="o")
    ax2.set_title("Fonction coût à chaque itération")
    ax2.set_xlabel("itération")
    enregistrer(fig, "kmeans_resultat.png")
    print(f"Résultat simple : convergé en {len(couts)} itérations, coût final = {couts[-1]:.3f}")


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


if __name__ == "__main__":
    SORTIE.mkdir(exist_ok=True)
    resultat_simple()
    slide8_separes()
    slide8_chevauchement()
    slide8_departs()
