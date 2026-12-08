"""Genre helpers with no Qt or calibre dependencies, so they are easy to test.

Genres are stored the way calibre stores hierarchical items: parts joined by
dots, for example "Classics.Gothic". People see and type them as
"Classics › Gothic".
"""

import re

SEP = '.'
SHOWN_SEP = ' › '
_SPLIT = re.compile(r'\s*(?:›|>|/|\.)\s*')


def parse_genre(text):
    """Turn what someone typed ("Classics > Gothic", "classics/gothic ") into "Classics.Gothic".

    Returns '' when nothing usable was typed.
    """
    parts = [p.strip() for p in _SPLIT.split(text or '') if p.strip()]
    return SEP.join(parts)


def shown(genre):
    return SHOWN_SEP.join(genre.split(SEP))


def parents(genre):
    """'A.B.C' -> ['A', 'A.B']"""
    parts = genre.split(SEP)
    return [SEP.join(parts[:i]) for i in range(1, len(parts))]


def build_tree(names):
    """Nested dict of every genre and its parents: {'Classics': {'Gothic': {}}}.

    Sorted case-insensitively so the tree is stable.
    """
    root = {}
    for name in names:
        node = root
        for part in name.split(SEP):
            if part:
                node = node.setdefault(part, {})
    return _sorted(root)


def _sorted(node):
    return {k: _sorted(node[k]) for k in sorted(node, key=str.lower)}


def toggle(selected, genre):
    """Add the genre if missing, remove it if present. Keeps order."""
    if genre in selected:
        return [g for g in selected if g != genre]
    return list(selected) + [genre]


def merge(existing, extra):
    """Existing items first, then new ones, without duplicates (case-insensitive)."""
    seen = {x.lower() for x in existing}
    out = list(existing)
    for x in extra:
        if x.lower() not in seen:
            seen.add(x.lower())
            out.append(x)
    return out
