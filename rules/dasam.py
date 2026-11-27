"""Dasam Granth rules — STUB, not yet settled.

The extension point for a second granth. Do NOT guess the grammar:
the SGGS rules (rules/sggs.py) were settled case-by-case with the
owner's ear, the Vishraam Pothi, and audio checks, and the same
method applies here — build an edge-case registry for Dasam titles
first, settle every construction, then fill this module in.

Known starting points (owner, 2026-11-27):
  * Where SGGS says ਮਹਲਾ for the Gurus (only ਪਹਿਲਾ ਦੂਜਾ ਤੀਜਾ ਚਉਥਾ
    ਪੰਜਵਾ ਨਾਵਾਂ occur), Dasam Granth uses ਪਾਤਸ਼ਾਹੀ — e.g. ਪਾਤਸ਼ਾਹੀ
    ਦਸਵੀਂ, the Tenth (feminine ordinal, as ਪਾਤਸ਼ਾਹੀ is feminine).
  * The matcher/alignment side must never depend on vishraam marks:
    Dasam source texts may not carry them.

Until the cases are settled, spoken_form raises so a Dasam run can
never silently reuse SGGS rules.
"""

STRIP = set()


def spoken_form(bare, prev=None, prev2=None, nxt=None):
    raise NotImplementedError(
        "Dasam Granth digit grammar is not settled yet — "
        "see the module docstring for the method.")
