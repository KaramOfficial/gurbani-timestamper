"""Granth rules registry.

Each granth (scripture) gets ONE module here that knows how its
written text maps to what is actually sung — above all, how bare
digits in titles are pronounced. The pipeline stages are
granth-agnostic; they ask the active rules module.

    from rules import get_rules
    rules = get_rules("sggs")
    rules.spoken_form("੫", prev="ਮਾਲਾ")   # -> "ਪੰਜਵਾ"

Add a granth: write rules/<name>.py exposing the interface in
rules/base.py, then register it below.
"""

_MODULES = {}


def get_rules(granth="sggs"):
    if granth not in _MODULES:
        if granth == "sggs":
            from rules import sggs
            _MODULES[granth] = sggs
        elif granth == "dasam":
            from rules import dasam
            _MODULES[granth] = dasam
        else:
            raise ValueError(f"no rules module for granth {granth!r}")
    return _MODULES[granth]
