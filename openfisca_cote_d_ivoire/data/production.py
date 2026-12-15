"""Production des fichiers de données de l'ENV 2015 au format attendu par openfisca-ceq-afrique-ouest.

Usage : ``python -m openfisca_cote_d_ivoire.data produire --wb <dossier WB> --afd <dossier AFD> --sortie <dossier>``

Écrit ``TaxeIneq_prdt_CIV.dta`` (consommation par produit) et ``TaxeIneq_inc_harm_CIV.dta`` (revenus harmonisés) et
une fiche ``fiche.json`` (empreintes des entrées et des sorties, version du paquet, effectifs) et le lignage des
colonnes ``lignage.json`` (voir :mod:`.lignage_env_2015`). Le dossier de sortie
ne doit pas exister : une production ne réécrit jamais une autre. La commande s'arrête si un fichier manque, y compris
celui de l'alimentation (``aliment_apureT.dta``).

Lecture du code : ``lignage [--format md|json]`` (lignage des colonnes produites), ``graphe [--etape 1a|1b|1c|1d]
[cibles…] [--sans X] [--contracter] [--complet]`` (graphe Mermaid d'une étape, réduit transitivement) et ``fiche
VARIABLE [--etape …]`` (étape, dépendances, entrées brutes d'une variable).
"""

import argparse
import datetime
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

from openfisca_cote_d_ivoire.data import ceq, consommation, env_2015, menages, revenus
from openfisca_cote_d_ivoire.data.lignage_env_2015 import LIGNAGE, MODULES

FICHIER_CONSOMMATION = "TaxeIneq_prdt_CIV.dta"
FICHIER_REVENUS = "TaxeIneq_inc_harm_CIV.dta"


SORTIES = {  # colonnes produites par étape (gardées visibles quand le graphe est contracté)
    "1a": menages.COLONNES_MENAGES + menages.COLONNES_EMPLOI + menages.COLONNES_INDIVIDUS
    + menages.COLONNES_EDUCATION + ["clid"],
    "1b": revenus.cibles(True),
    "1c": ["consommation"],
    "1d": ceq.COLONNES_REVENUS,
}


def empreinte(chemin):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def etapes(wb, afd, alimentation=True):
    """Tables des quatre étapes (1a à 1d) : ménages, individus, revenus, consommation large."""
    env_2015.verifier(wb, afd, alimentation)
    hh, individus = menages.construire(wb, afd)
    indinc = revenus.construire(afd, hh, alimentation)
    conso = consommation.construire(wb, afd, hh, individus, alimentation)
    return hh, individus, indinc, conso


def construire(wb, afd, alimentation=True):
    """Rend ``(revenus harmonisés, consommation par produit)``. Sans ``alimentation`` : réservé aux tests."""
    _, individus, indinc, conso = etapes(wb, afd, alimentation)
    return ceq.construire(indinc, individus, conso)


def ecrire(inc_harm, prdt, sortie):
    """Écrit les deux .dta ; montants en ``float`` comme dans les fichiers livrés."""
    sortie = Path(sortie)
    sortie.mkdir(parents=True, exist_ok=False)
    prdt = prdt.astype({"prod_id": "int16", "depense": "float32", "bien_durable": "float32"})
    prdt.to_stata(sortie / FICHIER_CONSOMMATION, write_index=False, version=118)
    inc_harm = inc_harm.copy()
    simple = [c for c in inc_harm.columns if c.startswith("rev_i_")]
    simple += ["cov_m_conso_incl_equipement", "cov_m_conso", "cov_i_conso"]
    inc_harm[simple] = inc_harm[simple].astype("float32")
    inc_harm.to_stata(sortie / FICHIER_REVENUS, write_index=False, version=118)


def produire(wb, afd, sortie):
    wb, afd, sortie = Path(wb), Path(afd), Path(sortie)
    inc_harm, prdt = construire(wb, afd)
    orphelines = LIGNAGE.orphelines(FICHIER_CONSOMMATION, prdt.columns) + LIGNAGE.orphelines(
        FICHIER_REVENUS, inc_harm.columns
    )
    if orphelines:
        raise ValueError("lignage incomplet : " + " ; ".join(orphelines))
    ecrire(inc_harm, prdt, sortie)
    (sortie / "lignage.json").write_text(LIGNAGE.json())
    entrees = {f"WB/{f}": empreinte(wb / f) for f in env_2015.FICHIERS_WB}
    entrees.update({f"AFD/{f}": empreinte(afd / f) for f in env_2015.FICHIERS_AFD})
    section_m = env_2015.fichier_alimentation(wb, afd)
    entrees[f"{section_m.parent.name}/{section_m.name}"] = empreinte(section_m)
    fiche = {
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "openfisca_cote_d_ivoire": version("OpenFisca-COTE-D-IVOIRE"),
        "entrees": entrees,
        "sorties": {f: empreinte(sortie / f) for f in (FICHIER_CONSOMMATION, FICHIER_REVENUS, "lignage.json")},
        "effectifs": {
            "consommation_lignes": len(prdt),
            "menages": int(inc_harm.hh_id.nunique()),
            "individus": len(inc_harm),
        },
    }
    (sortie / "fiche.json").write_text(json.dumps(fiche, indent=2, ensure_ascii=False))
    return fiche


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m openfisca_cote_d_ivoire.data")
    sous = parser.add_subparsers(dest="commande", required=True)
    p = sous.add_parser("produire", help="Produit la consommation et les revenus harmonisés de l'ENV 2015")
    p.add_argument("--wb", required=True, type=Path, help="Dossier des sections de l'ENV 2015 (Section 0.dta, ...)")
    p.add_argument("--afd", required=True, type=Path, help="Dossier des fichiers apurés (baseindividu.vf.dta, ...)")
    p.add_argument("--sortie", required=True, type=Path, help="Dossier à créer")
    p = sous.add_parser("lignage", help="Affiche le lignage des colonnes produites")
    p.add_argument("--format", choices=["md", "json"], default="md")
    p = sous.add_parser("graphe", help="Graphe des variables d'une étape (Mermaid), réduit transitivement")
    p.add_argument("cibles", nargs="*", help="Tranche de ces variables (toutes par défaut)")
    p.add_argument("--etape", choices=sorted(MODULES), default="1d", help="Étape du do-file (défaut : 1d, fichiers CEQ)")
    p.add_argument("--complet", action="store_true", help="Sans réduction transitive")
    p.add_argument("--contracter", action="store_true", help="Chaînes linéaires repliées dans le libellé des arêtes")
    p.add_argument("--sans", action="append", default=[], help="Variable écartée de la vue")
    p = sous.add_parser("fiche", help="Fiche d'une variable (étape, dépendances, entrées brutes)")
    p.add_argument("variable")
    p.add_argument("--etape", choices=sorted(MODULES), default="1d")
    p.add_argument("--sans", action="append", default=[], help="Variable écartée de la vue")
    args = parser.parse_args(argv)
    if args.commande == "lignage":
        titre = "Lignage des fichiers TaxIneq de l'ENV 2015"
        print(LIGNAGE.markdown(titre) if args.format == "md" else LIGNAGE.json(), end="")
        return
    if args.commande == "graphe":
        graphe = MODULES[args.etape].GRAPHE
        print(graphe.mermaid(args.cibles or None, compact=not args.complet, sans=args.sans,
                             contracter=args.contracter, garder=SORTIES[args.etape]), end="")
        return
    if args.commande == "fiche":
        print(MODULES[args.etape].GRAPHE.fiche(args.variable, args.sans))
        return
    try:
        fiche = produire(args.wb, args.afd, args.sortie)
    except env_2015.FichiersAbsents as erreur:
        parser.exit(1, f"{erreur}\n")
    print(json.dumps(fiche["effectifs"], ensure_ascii=False))


if __name__ == "__main__":
    main()
