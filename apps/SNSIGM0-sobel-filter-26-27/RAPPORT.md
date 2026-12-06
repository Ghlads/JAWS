# Détection de contours et robustesse au bruit
### Fiche de révision et base pour la présentation (SNSIGM0)

> **Comment lire ce document.** Chaque partie se termine par un encadré **« À retenir »**, qui peut servir de contenu de diapo. Les emplacements notés **🖼️** indiquent où placer nos images.

---

## 0. Résumé en une page

**Ce qu'on fait** : image couleur → niveaux de gris → 3 filtres de contours (Sobel, Prewitt, EM). On ajoute ensuite un bruit (gaussien ou poivre et sel), puis on applique de nouveau les 3 filtres sur l'image bruitée pour comparer.

```
image couleur
   │
   ▼
① niveaux de gris ─────────────────────────────► baw
   │
   ├──► ② Sobel / Prewitt / EM ────────────────► sobel, prewit, em
   │
   ├──► ③a bruit gaussien (μ = 0, σ = 30) ─────► baw_gauss
   │         └──► Sobel / Prewitt / EM ────────► sobel_gauss, prewit_gauss, em_gauss
   │
   └──► ③b poivre et sel (p = 0,2) ────────────► baw_sap
             └──► Sobel / Prewitt / EM ────────► sobel_sap, prewit_sap, em_sap
```

**Toutes les valeurs choisies :**

| Paramètre | Valeur |
|---|---|
| Niveaux de gris | $Y = 0{,}299\,R + 0{,}587\,G + 0{,}114\,B$ (arrondi à l'entier) |
| Sobel : lissage (flou) / dérivée | $[1,\ 2,\ 1]$ / $[-1,\ 0,\ 1]$ |
| Prewitt : lissage (flou) / dérivée | $[1,\ 1,\ 1]$ / $[-1,\ 0,\ 1]$ |
| EM : lissage (flou) / dérivée | $[1,\ 2,\ 3,\ 2,\ 1]$ / $[1,\ -2,\ 0,\ 2,\ -1]$ |
| Coefficient de normalisation | Sobel $\tfrac{1}{4}$, Prewitt $\tfrac{1}{3}$, EM $\tfrac{1}{18}$ |
| Seuil (identique pour les 3 filtres) | $T = 30$ : magnitude $\ge 30$ → blanc (contour), sinon noir |
| Bruit gaussien | moyenne $\mu = 0$, écart-type $\sigma = 30$ |
| Bruit poivre et sel | $p = 0{,}2$ : 10 % de pixels noirs, 10 % de pixels blancs |
| Bords de l'image | on répète le pixel du bord le plus proche |

**Les 3 conclusions principales :**
1. Un contour est un endroit où la **dérivée** de l'intensité est grande. Chaque filtre combine une dérivée dans une direction et un flou dans l'autre.
2. Le bruit gaussien produit beaucoup de faux contours avec un seuil de 30 : environ **la moitié** des pixels d'une zone uniforme deviennent blancs.
3. Le bruit poivre et sel est le plus destructeur : environ **80 %** des pixels d'une zone uniforme deviennent blancs. Un flou linéaire ne peut pas l'éliminer.

---

## 1. Passage en niveaux de gris

$$
Y = 0{,}299\,R + 0{,}587\,G + 0{,}114\,B
$$

- Chaque pixel couleur $(R, G, B)$, avec des valeurs de 0 à 255, devient une seule intensité $Y$ entre 0 et 255.
- **Pourquoi pas la moyenne $(R+G+B)/3$ ?** L'œil n'est pas aussi sensible à toutes les couleurs : il l'est beaucoup au vert, moyennement au rouge et peu au bleu. Ces coefficients viennent de la norme vidéo **ITU-R BT.601** et conservent la **luminosité perçue**.
- La somme des coefficients vaut 1 : un blanc reste blanc (255), et le résultat reste entre 0 et 255.
- Exemples :

| Couleur | Moyenne simple | Formule utilisée |
|---|---:|---:|
| Bleu pur $(0,0,255)$ | 85 | **29** (presque noir) |
| Vert pur $(0,255,0)$ | 85 | **150** (gris moyen) |
| Rouge pur $(255,0,0)$ | 85 | **76** |

  La moyenne simple donne le même gris pour les trois couleurs, alors que l'œil voit le bleu bien plus sombre que le vert.
- Le canal de transparence (alpha), s'il existe, est ignoré.

> 🖼️ **Image :** l'image couleur d'origine à côté de sa version en niveaux de gris (`baw`).

> **À retenir.** Somme pondérée de R, G et B selon la sensibilité de l'œil. Le vert pèse le plus (59 %), le bleu le moins (11 %).

---

## 2. Qu'est-ce qu'un contour ? (les maths communes aux 3 filtres)

### 2.1 Le gradient

On voit l'image comme une fonction $I(x, y)$ qui donne l'intensité de chaque pixel. Un **contour** est une **variation brusque** de $I$. On le mesure avec les dérivées partielles, rassemblées dans le **gradient** :

$$
\nabla I = \begin{pmatrix} G_x \\ G_y \end{pmatrix} = \begin{pmatrix} \partial I / \partial x \\ \partial I / \partial y \end{pmatrix}
\qquad\qquad
\|\nabla I\| = \sqrt{G_x^2 + G_y^2}
$$

- $G_x$ mesure la variation de gauche à droite. Elle détecte les contours **verticaux**.
- $G_y$ mesure la variation de haut en bas. Elle détecte les contours **horizontaux**.
- La **magnitude** $\|\nabla I\|$ mesure la force du contour, quelle que soit sa direction. Comme $G_x$ et $G_y$ sont élevés au carré, leur signe n'a pas d'importance : un passage clair → sombre est détecté comme un passage sombre → clair.

### 2.2 La dérivée discrète

Une image n'existe qu'aux pixels. On remplace donc la dérivée par une **différence finie centrée** (d'après le développement de Taylor) :

$$
I'(x) \approx \frac{I(x+1) - I(x-1)}{2}
$$

Cela revient à appliquer le noyau $[-1,\ 0,\ 1]$ : on soustrait le voisin de gauche au voisin de droite.

### 2.3 Pourquoi ajouter un flou ?

Une dérivée **amplifie les hautes fréquences**, c'est-à-dire les variations rapides d'un pixel à l'autre. Or le bruit est justement fait de hautes fréquences. Dans le domaine fréquentiel :

- la dérivée $[-1, 0, 1]$ a pour réponse $H(\omega) = 2i\sin\omega$ : nulle sur les zones uniformes, forte sur les variations rapides ;
- le flou $[1, 2, 1]$ a pour réponse $H(\omega) = 4\cos^2(\omega/2)$. C'est un **passe-bas** : il s'annule pour la fréquence la plus haute ($\omega = \pi$), celle d'un motif qui alterne d'un pixel à l'autre.

Chaque filtre fait donc **une dérivée dans une direction et un flou dans la direction perpendiculaire**, c'est-à-dire le long du contour. Le flou moyenne le bruit sans effacer le contour.

### 2.4 Convolution et séparabilité

Appliquer un noyau, c'est remplacer chaque pixel par une **somme pondérée de ses voisins** :

$$
I'(x) = \sum_{i=-k}^{k} K[i]\, I(x+i)
$$

Les trois filtres sont **séparables** : leur noyau 2D est le produit d'un noyau vertical (une colonne) et d'un noyau horizontal (une ligne) :

$$
\underbrace{\begin{pmatrix}1\\2\\1\end{pmatrix}}_{\text{flou vertical}}
\underbrace{\begin{pmatrix}-1&0&1\end{pmatrix}}_{\text{dérivée horizontale}}
=
\begin{pmatrix}-1&0&1\\-2&0&2\\-1&0&1\end{pmatrix}
$$

On peut donc remplacer un passage en 2D par **deux passages en 1D**. Le résultat est identique et le calcul plus rapide : 6 multiplications par pixel au lieu de 9 pour un noyau 3×3, 10 au lieu de 25 pour un 5×5.

- $G_x$ = flou **vertical** puis dérivée **horizontale**.
- $G_y$ = flou **horizontal** puis dérivée **verticale**.
- Les valeurs intermédiaires sont gardées telles quelles, y compris les valeurs négatives ou supérieures à 255. On ne revient à l'intervalle 0–255 qu'à la toute fin.

### 2.5 Normalisation puis seuil

Pour chaque pixel, on calcule :

$$
M = c \cdot \sqrt{G_x^2 + G_y^2}
\qquad\qquad
\text{sortie} =
\begin{cases}
255 \ (\text{blanc, contour}) & \text{si } M \ge 30 \\
0 \ (\text{noir}) & \text{sinon}
\end{cases}
$$

- $c$ est le **coefficient de normalisation** propre à chaque filtre. Il ramène la réponse à une échelle comparable d'un filtre à l'autre (voir §3).
- Le **seuil** $T = 30$ transforme la magnitude en une image **binaire** : chaque pixel est soit un contour, soit pas un contour.
- On utilise le même seuil pour les trois filtres, ce qui permet de les comparer. C'est environ 12 % de l'échelle 0–255.

> 🖼️ **Image (diapo « méthode ») :** le schéma flou + dérivée → $G_x$, $G_y$ → magnitude → seuil.

> **À retenir.** Contour = dérivée forte. Dérivée = différence entre voisins $[-1,0,1]$. On ajoute un flou perpendiculaire pour réduire le bruit. Magnitude $\sqrt{G_x^2+G_y^2}$, puis seuil à 30.

---

## 3. Les trois filtres

### 3.1 Sobel ($c = 1/4$)

| Flou | Dérivée |
|---|---|
| $[1,\ 2,\ 1]$ | $[-1,\ 0,\ 1]$ |

$$
G_x = \begin{pmatrix}-1&0&1\\-2&0&2\\-1&0&1\end{pmatrix}
\qquad
G_y = \begin{pmatrix}-1&-2&-1\\0&0&0\\1&2&1\end{pmatrix}
$$

- Le flou $[1, 2, 1]$ est un **noyau binomial**. C'est la ligne 2 du triangle de Pascal, égale à $[1,1] * [1,1]$, et il **approxime une gaussienne** : le pixel central compte double.
- Ce choix est un compromis : le flou réduit le bruit, mais le contour reste bien localisé.
- $c = 1/4$ car la somme des poids du flou vaut $1 + 2 + 1 = 4$. Le flou devient alors une vraie moyenne pondérée.

### 3.2 Prewitt ($c = 1/3$)

| Flou | Dérivée |
|---|---|
| $[1,\ 1,\ 1]$ | $[-1,\ 0,\ 1]$ |

$$
G_x = \begin{pmatrix}-1&0&1\\-1&0&1\\-1&0&1\end{pmatrix}
\qquad
G_y = \begin{pmatrix}-1&-1&-1\\0&0&0\\1&1&1\end{pmatrix}
$$

- Le flou est une **moyenne simple** (filtre « boîte ») : les trois voisins ont le même poids.
- Prewitt est un peu moins isotrope que Sobel : il réagit un peu différemment selon l'orientation du contour, notamment pour les contours en diagonale.
- $c = 1/3$ car la somme des poids du flou vaut 3.

### 3.3 Filtre EM, 5×5 ($c = 1/18$)

| Flou | Dérivée |
|---|---|
| $[1,\ 2,\ 3,\ 2,\ 1]$ | $[1,\ -2,\ 0,\ 2,\ -1]$ |

Ces noyaux regardent **deux pixels de chaque côté**. On peut les décomposer en noyaux connus :

- **Flou** : $[1,2,3,2,1] = [1,1,1] * [1,1,1]$. C'est une moyenne appliquée deux fois, ce qui donne un noyau **triangulaire**. Il est plus large que celui de Sobel et floute davantage.
- **Dérivée** :

$$
[1,\ -2,\ 0,\ 2,\ -1] \;=\; [-1,\ 0,\ 1] \;*\; [-1,\ 2,\ -1]
$$

  C'est la dérivée première ($[-1,0,1]$) appliquée à l'opposé de la dérivée seconde ($[1,-2,1]$, le laplacien 1D). Le noyau approxime donc une **dérivée troisième**.

- **Conséquence 1 : il ignore les dégradés.** Sur une rampe régulière $I(x) = x$, on obtient $1\cdot(-2) - 2\cdot(-1) + 0 + 2\cdot 1 - 1\cdot 2 = 0$. Un dégradé doux, comme un fond flou ou un ciel, ne produit **aucun** contour, contrairement à Sobel et Prewitt.
- **Conséquence 2 : le contour est plus épais et plus faible.** Sur une marche nette, la réponse est la séquence $-1, +1, +1, -1$. Comme la magnitude ignore le signe, cela donne un trait de **4 pixels** de large au lieu de 2.
- $c = 1/18 = \frac{1}{9} \times \frac{1}{2}$, où 9 est la somme des poids du flou.

$$
G_x =
\begin{pmatrix}1\\2\\3\\2\\1\end{pmatrix}\begin{pmatrix}1&-2&0&2&-1\end{pmatrix}
=
\begin{pmatrix}
1&-2&0&2&-1\\
2&-4&0&4&-2\\
3&-6&0&6&-3\\
2&-4&0&4&-2\\
1&-2&0&2&-1
\end{pmatrix}
$$

### 3.4 Comparaison sur des cas simples (vérifiée par calcul)

| Entrée | Sobel | Prewitt | EM |
|---|---|---|---|
| Marche nette de hauteur $h$ (par ex. de 0 à 100) | $h$ sur 2 pixels | $h$ sur 2 pixels | $h/2$ sur 4 pixels |
| Dégradé de pente 1 niveau/pixel | 2 | 2 | **0** |
| **Plus petite marche détectée** (seuil 30) | **30 niveaux** | **30 niveaux** | **60 niveaux** |

> 🖼️ **Images :** `sobel`, `prewit` et `em` côte à côte, sur l'image non bruitée.
> Ce qu'on doit y voir : Sobel et Prewitt donnent des résultats proches, avec des traits fins. EM donne des traits plus épais, ignore les dégradés doux et ne garde que les contours francs (une marche d'au moins 60 niveaux).

> **À retenir.** Sobel = flou gaussien $[1,2,1]$. Prewitt = moyenne $[1,1,1]$. EM = filtre 5×5 avec une dérivée d'ordre 3 : il ignore les dégradés, mais un contour doit être deux fois plus fort pour passer le seuil.

---

## 4. Les deux bruits

### 4.1 Bruit gaussien ($\mu = 0$, $\sigma = 30$)

On ajoute à **chaque pixel** une valeur aléatoire tirée selon une loi normale. Les tirages sont indépendants d'un pixel à l'autre :

$$
I_{\text{bruit}} = \mathrm{clip}_{[0,255]}\big(I + n\big), \qquad n \sim \mathcal{N}(0,\ 30^2),
\qquad p(n) = \frac{1}{\sigma\sqrt{2\pi}}\,e^{-\frac{(n-\mu)^2}{2\sigma^2}}
$$

- $\mu = 0$ : le bruit est centré. L'image ne devient ni plus claire ni plus sombre en moyenne.
- $\sigma = 30$ : 68 % des pixels varient de moins de ±30 niveaux, 95 % de moins de ±60 et 99,7 % de moins de ±90. C'est un bruit **fort**.
- On ramène le résultat dans $[0, 255]$ (« clip »). Dans les zones très claires ou très sombres, une partie du bruit est donc coupée.
- Ce bruit modélise le **bruit électronique d'un capteur**.

### 4.2 Bruit poivre et sel ($p = 0{,}2$)

Pour chaque pixel, on tire $u$ uniformément dans $[0, 1]$ :

$$
I_{\text{bruit}} =
\begin{cases}
0 \ (\text{« poivre »}) & \text{si } u < 0{,}1 \\
255 \ (\text{« sel »}) & \text{si } 0{,}1 \le u < 0{,}2 \\
I \ (\text{inchangé}) & \text{sinon : 80 \% des pixels}
\end{cases}
$$

- Ce bruit ne touche **qu'une partie des pixels**, mais ceux qu'il touche sont **entièrement détruits** : ils passent au noir ou au blanc.
- Il modélise des **pixels défectueux** ou des **erreurs de transmission**.

> 🖼️ **Images :** `baw`, `baw_gauss` et `baw_sap` côte à côte.

> **À retenir.** Le bruit gaussien abîme un peu tous les pixels. Le poivre et sel détruit complètement 20 % des pixels.

---

## 5. Effet du bruit sur les filtres

### 5.1 Avec le bruit gaussien : environ la moitié de faux contours

**Calcul.** Si on applique un noyau de poids $w_i$ à un bruit indépendant d'écart-type $\sigma$, le résultat a pour écart-type $\sigma\sqrt{\sum w_i^2}$. Pour un noyau séparable, $\sum w_i^2 = \sum(\text{flou})^2 \times \sum(\text{dérivée})^2$. Après multiplication par $c$, on obtient l'écart-type de chaque composante :

| | $\sum w_i^2$ | Écart-type de $G_x$ (ou $G_y$) après $c$ |
|---|---|---:|
| Sobel | $6 \times 2 = 12$ | $\frac{1}{4}\cdot 30\sqrt{12} \approx 26{,}0$ |
| Prewitt | $3 \times 2 = 6$ | $\frac{1}{3}\cdot 30\sqrt{6} \approx 24{,}5$ |
| EM | $19 \times 10 = 190$ | $\frac{1}{18}\cdot 30\sqrt{190} \approx 23{,}0$ |

Dans une zone uniforme, $G_x$ et $G_y$ sont deux variables gaussiennes indépendantes. La magnitude $\sqrt{G_x^2 + G_y^2}$ suit alors une **loi de Rayleigh**, d'où la probabilité qu'un pixel de zone uniforme passe le seuil :

$$
P(M \ge T) = e^{-T^2 / (2 s^2)}
\qquad (s = \text{écart-type d'une composante})
$$

| | Prévu par la formule | Simulé (zone grise uniforme + bruit) |
|---|---:|---:|
| Sobel | 51 % | 50 % |
| Prewitt | 47 % | 46 % |
| EM | 43 % | 41 % |

**Interprétation :**
- Avec $T = 30$, **presque un pixel sur deux** d'une zone sans contour devient blanc. L'écart-type du bruit filtré (23 à 26) est du même ordre que le seuil.
- **Prewitt** réduit un peu mieux le bruit que Sobel, car la moyenne simple est le flou qui réduit le plus la variance.
- **EM** donne le moins de faux contours, mais ses vrais contours sont deux fois plus faibles ($h/2$). Si on rapporte la réponse au contour à l'écart-type du bruit, EM a le moins bon rapport signal/bruit :

| | Réponse à une marche $h$ / écart-type du bruit |
|---|---:|
| Prewitt | $h / 24{,}5$ (meilleur) |
| Sobel | $h / 26$ |
| EM | $h / 46$ (moins bon) |

> 🖼️ **Images :** `sobel_gauss`, `prewit_gauss` et `em_gauss`.

### 5.2 Avec le poivre et sel : environ 80 % de faux contours

- Chaque pixel noir ou blanc est un **pic** dont l'écart avec ses voisins peut atteindre 255. Un filtre linéaire transforme chaque pic en une petite copie de son propre noyau : c'est la **réponse impulsionnelle**. Chaque pic produit donc une **tache de faux contours**.
- Pour Sobel et Prewitt, un pic sur un fond gris moyen (128) dépasse déjà le seuil, même s'il ne touche qu'un voisin de poids 1 : $127 \times \tfrac{1}{4} \approx 32 \ge 30$. Pour qu'un pixel reste noir, il faut donc que ses **8 voisins** soient tous intacts, ce qui arrive avec une probabilité de $0{,}8^8 \approx 17\,\%$. Environ **83 %** des pixels deviennent blancs. La simulation donne 80 %, car certains pics se compensent.
- EM a des petits poids ($1/18$) en bord de fenêtre et donne un peu moins de faux contours (76 % en simulation). Mais sa fenêtre 5×5 contient presque toujours un pic : la probabilité de n'en avoir aucun parmi ses 24 voisins est $0{,}8^{24} \approx 0{,}5\,\%$.
- **Le flou ne sert à rien ici** : une moyenne ne supprime pas un pic, elle l'étale sur les voisins.

| | Pixels blancs en zone uniforme (simulation) |
|---|---:|
| Sobel | 80 % |
| Prewitt | 80 % |
| EM | 76 % |

> 🖼️ **Images :** `sobel_sap`, `prewit_sap` et `em_sap`.

> **À retenir.** Bruit gaussien : environ 50 % de faux contours. Le flou limite un peu les dégâts, et Prewitt fait légèrement mieux que Sobel. Poivre et sel : environ 80 % de faux contours, et aucun flou linéaire ne peut les supprimer.

---

## 6. Conclusion

1. Les trois filtres reposent sur la même idée : **dérivée + flou perpendiculaire**, puis magnitude du gradient, puis seuil.
2. Sans bruit, Sobel et Prewitt donnent des contours fins et presque identiques. EM ignore les dégradés et ne garde que les contours francs, mais avec des traits plus épais.
3. Le bruit est le problème principal de la détection de contours, parce qu'une **dérivée amplifie le bruit**.
4. Le seuil de 30 est **bien adapté à une image propre** : il détecte toute marche de plus de 30 niveaux (60 pour EM). Il est **trop bas pour une image bruitée**, car il laisse passer environ la moitié du bruit gaussien.
5. **Pistes d'amélioration** :
   - **Monter le seuil** sur une image bruitée. Par exemple, avec $T = 60$, la proportion de faux contours de Sobel sous bruit gaussien tombe à $e^{-60^2/(2\cdot 26^2)} \approx 7\,\%$, mais on perd les contours faibles.
   - Appliquer un **filtre médian** avant la détection pour le poivre et sel. C'est un filtre non linéaire : il remplace chaque pixel par la médiane de ses voisins, ce qui **élimine** les pics au lieu de les étaler.
   - Utiliser un **flou gaussien plus large** avant la détection pour le bruit gaussien (c'est le principe du détecteur de Canny).

---

## 7. Proposition de plan pour la présentation

| # | Diapo | Contenu (sections) | Images |
|---|---|---|---|
| 1 | Titre et objectif | §0 | image d'origine |
| 2 | Niveaux de gris | §1, formule et tableau d'exemples | couleur → `baw` |
| 3 | Contour = dérivée | §2.1–2.2, gradient et $[-1,0,1]$ | schéma d'une marche et de sa dérivée |
| 4 | Pourquoi un flou | §2.3–2.4, matrice 3×3 = colonne × ligne | — |
| 5 | Magnitude et seuil | §2.5, $c\sqrt{G_x^2+G_y^2} \ge 30$ | — |
| 6 | Sobel vs Prewitt | §3.1–3.2, les deux matrices | `sobel`, `prewit` |
| 7 | Filtre EM | §3.3–3.4, dérivée troisième, pas de réponse aux dégradés | `em` |
| 8 | Les bruits | §4, formules et valeurs | `baw_gauss`, `baw_sap` |
| 9 | Résultats avec bruit gaussien | §5.1, tableau 51 / 47 / 43 % | `*_gauss` |
| 10 | Résultats avec poivre et sel | §5.2, environ 80 %, le flou ne suffit pas | `*_sap` |
| 11 | Conclusion et pistes | §6 | grille 3×4 de toutes les images |

---

## 8. Questions possibles (révision)

**Pourquoi passer en niveaux de gris avant de détecter les contours ?**
Un contour est une variation d'intensité. Avec une seule valeur par pixel, on n'a qu'une fonction $I(x,y)$ à dériver au lieu de trois.

**Pourquoi 0,587 pour le vert ?**
L'œil est le plus sensible au vert. Les coefficients de la norme BT.601 suivent cette sensibilité.

**Quelle est la différence entre Sobel et Prewitt ?**
Seulement le flou : $[1,2,1]$, qui approxime une gaussienne, pour Sobel ; $[1,1,1]$, une moyenne simple, pour Prewitt.

**Pourquoi le filtre EM ne voit-il pas les dégradés ?**
Sa dérivée est d'ordre 3. Sur une rampe linéaire, la dérivée seconde est nulle, donc la dérivée troisième aussi.

**À quoi sert le coefficient $c$ ?**
Il divise par la somme des poids du flou (4, 3 et 9). Le flou devient une moyenne, et une marche de hauteur $h$ donne une réponse de $h$ (de $h/2$ pour EM). Le seuil a ainsi le même sens pour tous les filtres.

**Pourquoi la magnitude détecte-t-elle aussi bien les passages clair → sombre que sombre → clair ?**
$G_x$ et $G_y$ sont élevés au carré, donc leur signe disparaît.

**Pourquoi le poivre et sel est-il pire que le gaussien ?**
Ses pics ont une très grande amplitude, jusqu'à 255. Un seul pic dans la fenêtre suffit à dépasser le seuil, et un flou linéaire étale le pic au lieu de le supprimer.

**Comment améliorer les résultats ?**
Monter le seuil, appliquer un filtre médian (contre le poivre et sel) ou un flou gaussien plus fort (contre le bruit gaussien) avant la détection.

---

*Les pourcentages « simulés » viennent des filtres du projet appliqués à une image grise uniforme (128) bruitée. Ils servent à vérifier les formules et ne sont pas mesurés sur nos images. Sur une vraie photo, les zones très claires ou très sombres réduisent un peu l'effet du bruit, à cause de l'écrêtage à 0 et à 255.*
