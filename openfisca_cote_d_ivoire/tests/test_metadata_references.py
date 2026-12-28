"""Les références et notes des paramètres sont des chaînes (ou des objets title/href/note).

Une entrée YAML non citée qui contient « : » (deux-points puis espace) est lue comme un dictionnaire
{début: suite} : le modèle charge, mais la référence est coupée en deux et json-model (explorateur de
paramètres) la refuse.
"""

from pathlib import Path

import pytest
import yaml

PARAMETERS = Path(__file__).resolve().parents[1] / "parameters"
ALLOWED_KEYS = {"title", "href", "note"}


def _bad_entries(value, dated=True):
    if isinstance(value, dict):
        if dated:  # {date: [entrées]} ou {date: entrée}
            for item in value.values():
                yield from _bad_entries(item, dated=False)
        elif not set(value) <= ALLOWED_KEYS:
            yield value
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, dict) and not set(item) <= ALLOWED_KEYS:
                yield item
            elif not isinstance(item, (str, dict)):
                yield item


def _walk(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("reference", "notes"):
                yield from _bad_entries(value)
            else:
                yield from _walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item)


FILES = sorted(PARAMETERS.rglob("*.yaml"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(PARAMETERS)))
def test_references_are_strings(path):
    bad = list(_walk(yaml.safe_load(path.read_text(encoding="utf-8"))))
    assert not bad, f"{path.name} : entrée lue comme objet (« : » non cité ?) : {bad[0]!r:.200}"
