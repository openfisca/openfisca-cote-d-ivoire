"""Conventions de Stata reproduites par la préparation des données de l'ENV 2015.

- ``gen`` crée une variable ``float`` (simple précision, :func:`f32`) : les do-files TaxIneq de la Côte d'Ivoire ont
  été exécutés avec le type par défaut ;
- ``egen sum()`` / ``egen total()`` additionnent en double précision et stockent le total en ``float``, manquants
  comptés 0 : :func:`total_par` ;
- ``egen rowtotal`` accumule terme à terme dans la variable créée, arrondie à chaque pas : :func:`rowtotal` ;
- ``recode`` applique la première règle qui convient et laisse la valeur sans règle : :func:`recode` ;
- ``summarize [aw=w]`` normalise les poids à l'effectif ; sa médiane (``detail``) est le premier ``x`` dont le poids
  cumulé dépasse la moitié du total, la moyenne avec le suivant à l'égalité exacte : :func:`moyenne_ecart_type_aw`,
  :func:`mediane_aw`.
"""

import warnings

import numpy as np
import pandas as pd


def f32(x):
    """Arrondi en simple précision (stockage d'un ``gen`` Stata en ``float``), rendu en float64."""
    if np.isscalar(x):
        return float(np.float32(x))
    return pd.Series(x).astype("float32").astype("float64")


def lire(chemin, colonnes=None):
    """Lit un .dta sans convertir les étiquettes (codes numériques, comme Stata)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return pd.read_stata(chemin, convert_categoricals=False, columns=colonnes)


def etiquettes(chemin, variable):
    """Étiquettes de valeur d'une variable (``decode``)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with pd.io.stata.StataReader(chemin) as lecteur:
            lecteur.read(nrows=1)
            nom = lecteur._lbllist[lecteur._varlist.index(variable)]
            return lecteur.value_labels().get(nom, {})


def recode(x, regles):
    """``recode x (a b = v) (lo/hi = v) (nonmiss = v) ..., gen()``.

    ``regles`` : liste de (condition, valeur) ; condition = liste de valeurs, tuple (lo, hi), ``"nonmiss"`` ou
    ``"else"``. La première règle qui s'applique l'emporte ; sans règle, la valeur reste.
    """
    x = pd.Series(x, dtype="float64")
    sortie = x.copy()
    fait = pd.Series(False, index=x.index)
    for condition, valeur in regles:
        if condition == "nonmiss":
            masque = x.notna()
        elif condition == "else":
            masque = pd.Series(True, index=x.index)
        elif isinstance(condition, tuple):
            masque = (x >= condition[0]) & (x <= condition[1])
        else:
            masque = x.isin(condition)
        masque &= ~fait
        sortie[masque] = valeur
        fait |= masque
    return sortie


def total_par(table, cles, colonne):
    """``bysort cles: egen x = total(colonne)`` : somme en double, manquants comptés 0, stockée en ``float``."""
    return f32(table.groupby(cles)[colonne].transform(lambda s: s.fillna(0).sum()))


def rowtotal(*colonnes, missing=False):
    """``egen x = rowtotal(...)`` (``missing`` : manquant si tous les termes manquent)."""
    total = pd.Series(0.0, index=colonnes[0].index)
    for colonne in colonnes:
        total = f32(total + colonne.fillna(0))
    if missing:
        total[pd.concat(colonnes, axis=1).isna().all(axis=1)] = np.nan
    return total


def moyenne_ecart_type_aw(x, w):
    """Moyenne et écart-type de ``summarize x [aw=w]``."""
    ok = x.notna() & w.notna()
    x, w = x[ok].to_numpy(float), w[ok].to_numpy(float)
    n = len(x)
    moyenne = np.sum(w * x) / np.sum(w)
    normalises = w * n / np.sum(w)
    return moyenne, np.sqrt(np.sum(normalises * (x - moyenne) ** 2) / (n - 1))


def mediane_aw(x, w):
    """Médiane de ``summarize x [aw=w], detail``."""
    ok = x.notna() & w.notna()
    ordre = np.argsort(x[ok].to_numpy(float), kind="stable")
    xs = x[ok].to_numpy(float)[ordre]
    cumul = np.cumsum(w[ok].to_numpy(float)[ordre])
    moitie = cumul[-1] / 2
    i = int(np.searchsorted(cumul, moitie, side="left"))
    if cumul[i] == moitie and i + 1 < len(xs):
        return (xs[i] + xs[i + 1]) / 2
    return xs[i]


def niveaux(ln, moyenne, ecart_type, defaut=np.nan):
    """Nombre k (1 à 10) d'écarts-types qui séparent ``ln`` de la moyenne (``sd_ln_*`` des do-files)."""
    niveau = pd.Series(defaut, index=ln.index)
    for k in range(1, 11):
        hors = ln.notna() & ((ln >= moyenne + k * ecart_type) | (ln <= moyenne - k * ecart_type))
        niveau[hors] = k
    return niveau


def log_positif(x):
    """``gen ln_x = ln(x)`` : manquant si x <= 0, stocké en ``float``."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return f32(np.log(x.where(x > 0)))
