import re

# Affiche la version minimale d'OpenFisca-Core déclarée dans pyproject.toml, pour tester le
# paquet avec elle en intégration continue. Bibliothèque standard seulement : le script tourne
# avant l'installation des dépendances.
with open("./pyproject.toml", "r", encoding="utf-8") as file:
    content = file.read()

match = re.search(r"openfisca-core(\[[^\]]+\])?\s*>=\s*([\d\.]+)", content, re.IGNORECASE)
if not match:
    raise SystemExit("Could not find openfisca-core dependency in pyproject.toml")

extra, min_ver = match[1] or "", match[2]
if min_ver.count(".") == 0:
    min_ver += ".0.0"
print(f"openfisca-core{extra}=={min_ver}")  # noqa: T201
