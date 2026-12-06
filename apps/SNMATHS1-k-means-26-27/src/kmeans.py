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
    fig.tight_layout()
    SORTIE.mkdir(exist_ok=True)
    fig.savefig(SORTIE / "kmeans_resultat.png", dpi=120)
    plt.close(fig)
    print(f"Résultat simple : convergé en {len(couts)} itérations, coût final = {couts[-1]:.3f}")


if __name__ == "__main__":
    resultat_simple()
