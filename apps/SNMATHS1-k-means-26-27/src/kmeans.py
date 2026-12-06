from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt


def kmeans(X, k, max_iter=100, seed=None):
    """X : tableau (N, n) de N vecteurs. Renvoie labels (N,), centres (k, n), historique du coût."""
    rng = np.random.default_rng(seed)
    # Initialisation : k points du jeu de données pris au hasard comme représentants
    Z = X[rng.choice(len(X), k, replace=False)].copy()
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


def deux_groupes(N=200, ecart=4.0, bruit=1.0, seed=0):
    """Protocole de test : deux nuages gaussiens dans le plan, centrés en (0,0) et (ecart, ecart)."""
    rng = np.random.default_rng(seed)
    g1 = rng.normal([0, 0], bruit, size=(N // 2, 2))
    g2 = rng.normal([ecart, ecart], bruit, size=(N // 2, 2))
    return np.vstack([g1, g2])


if __name__ == "__main__":
    X = deux_groupes()
    labels, Z, couts = kmeans(X, k=2, seed=1)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    ax1.scatter(X[:, 0], X[:, 1], c=labels, cmap="coolwarm", s=15)
    ax1.scatter(Z[:, 0], Z[:, 1], c="black", marker="x", s=150, label="représentants")
    ax1.set_title("Résultat du k-means (k = 2)")
    ax1.legend()
    ax2.plot(couts, marker="o")
    ax2.set_title("Fonction coût à chaque itération")
    ax2.set_xlabel("itération")
    plt.tight_layout()
    sortie = Path(__file__).resolve().parent.parent / "output"
    sortie.mkdir(exist_ok=True)
    plt.savefig(sortie / "kmeans_resultat.png", dpi=120)
    print(f"Convergé en {len(couts)} itérations, coût final = {couts[-1]:.3f}")
