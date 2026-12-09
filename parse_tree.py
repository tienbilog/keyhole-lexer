import sys
from keyhole_parser import CALL_AHEAD

sys.setrecursionlimit(10000)


class Node:
    def __init__(self, symbol):
        self.symbol = symbol       # "<stmt_list>" or "IDENTIFIER"
        self.children = []
        self.lexeme = ""           
        self.expanded = False      # non-terminal: did the parser expand it?
        self.matched = False       # token: did the parser match it?

    def is_token(self):
        return not self.symbol.startswith("<")

def build_tree(derivation):
    """Replay the parser's events. `waiting` works like the parser's stack: the next
    event always belongs to the node on top."""
    root = Node("<program>")
    waiting = [root]
    for event in derivation:
        node = waiting.pop()
        if event[0] == "E":                                   # expand: give the node its children
            node.expanded = True
            node.children = [Node(s) for s in event[2] if s != CALL_AHEAD]
            waiting.extend(reversed(node.children))           # leftmost child is handled first
        else:                                                 # match: the node is a real token
            node.lexeme = event[2]
            node.matched = True
    return root

def prune(node):
    """Keep only what the parser really used. Returns the node, or None to drop it."""
    if node.is_token():
        return node if node.matched else None
    if not node.expanded:
        return None
    node.children = [k for k in map(prune, node.children) if k is not None]
    return node if node.children else None                   # empty (eps) nodes disappear

# Tokens that are not shown at all.
HIDDEN = {"DELIM_NEWLINE", "END_OF_INPUT", "TO", "FROM", "OF"}

# Helper nodes that only exist to make the grammar LL(1) (lists, tails, optionals).
INLINE = {
    "<task_list>", "<needs_list>", "<stmt_list>", "<plan_list>", "<max_list>",
    "<apply_opt>", "<return_opt>", "<else_opt>", "<where_opt>", "<under_opt>", "<under_clause>",
    "<param_opt>", "<param_list>", "<param_more>", "<right_list>", "<right_more>",
    "<arg_opt>", "<arg_list>", "<arg_more>", "<call_keys>", "<key_more>", "<only_opt>",
    "<ident_tail>", "<to_opt>", "<from_opt>", "<of_opt>",
    "<or_tail>", "<and_tail>", "<rel_tail>", "<arith_tail>", "<term_tail>",
}

# Nodes that are replaced by their child when they have only one.
COLLAPSE = {
    "<statement>", "<value>", "<observe_expr>", "<show_arg>", "<for_source>", "<name_ref>",
    "<key_type>", "<right>", "<change_right>", "<rel_op>",
    "<or_expr>", "<and_expr>", "<not_expr>", "<rel_expr>", "<arith_expr>", "<term>", "<factor>", "<primary>",
}


def fold(node):
    """Returns a LIST of nodes that should take this node's place:
       [] = show nothing, [kids...] = replace by its children, [node] = keep it."""
    if node.is_token():
        return [] if node.symbol in HIDDEN else [node]

    kids = []
    for child in node.children:
        kids += fold(child)

    if node.symbol in INLINE:
        return kids
    if not kids:
        return []

    node.children = kids
    if node.symbol == "<statement>" and len(kids) >= 2:       # statements that start with a name
        node.symbol = "<assign_stmt>" if kids[1].symbol == "ASSIGN_OP" else "<call_stmt>"
    if node.symbol in COLLAPSE and len(kids) == 1:
        return kids
    return [node]

def label(node):
    return node.symbol + " '" + node.lexeme + "'" if node.is_token() else node.symbol


def render(root):
    lines = [label(root)]

    def walk(node, prefix):
        for i, child in enumerate(node.children):
            is_last = i == len(node.children) - 1
            lines.append(prefix + ("└── " if is_last else "├── ") + label(child))
            walk(child, prefix + ("    " if is_last else "│   "))

    walk(root, "")
    return lines

def make_parse_tree(derivation, complete=True, stopped_line=None):
    full = build_tree(derivation) if derivation else None
    used = prune(full) if full else None
    shown = fold(used) if used else []
    lines = render(shown[0]) if shown else ["(nothing was parsed)"]
    if not complete:
        lines.append("...  parsing stopped at line " + str(stopped_line) + " (syntax error). The rest was not parsed.")
    return lines