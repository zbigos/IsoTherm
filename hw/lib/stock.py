"""Read symbols from KiCad's stock libraries (KICAD10_SYMBOL_DIR) as nested lists, and write them back."""
import os
import re
from typing import Any

LIB = os.environ.get("KICAD10_SYMBOL_DIR", "/usr/share/kicad/symbols") + "/"
Tree = list[Any]


def parse(text: str) -> Tree:
    """Parse an s-expression into nested lists, keeping quotes."""
    stack: list[Tree] = [[]]
    for tok in re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+', text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(tok)
    return stack[0][0]


def dump(node: Any) -> str:
    """Serialise a parsed tree."""
    return "(" + " ".join(dump(c) for c in node) + ")" if isinstance(node, list) else node


def load(lib: str, name: str) -> Tree:
    """Load one symbol, flattening `extends`."""
    path = f"{LIB}{lib}.kicad_symdir/{name}.kicad_sym"
    if not os.path.exists(path):
        path = f"{LIB}{lib}.kicad_sym"
    with open(path) as fh:
        syms = {n[1].strip('"'): n for n in parse(fh.read()) if isinstance(n, list) and n[0] == "symbol"}
    node = syms[name]
    ext = [c[1].strip('"') for c in node if isinstance(c, list) and c[0] == "extends"]
    if not ext:
        return node
    parent = load(lib, ext[0])
    props = [c for c in node if isinstance(c, list) and c[0] == "property"]
    body = [c for c in parent[2:] if c[0] not in ("property", "symbol")]
    units = [["symbol", c[1].replace(ext[0], name), *c[2:]] for c in parent[2:] if c[0] == "symbol"]
    return ["symbol", f'"{name}"', *body, *props, *units]
