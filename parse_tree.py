import sys
from keyhole_parser import CALL_AHEAD

sys.setrecursionlimit(10000)       

class Node:
    def __init__(self, symbol):
        self.symbol = symbol      
        self.children = []
        self.lexeme = ""           
        self.line = None
        self.expanded = False      
        self.matched = False       

    def is_terminal(self):
        return not self.symbol.startswith("<")

def build_tree(derivation):
    root = Node("<program>")
    stack = [root]
    for event in derivation:
        node = stack.pop()
        if event[0] == "E":
            node.expanded = True
            node.children = [Node(symbol) for symbol in event[2] if symbol != CALL_AHEAD]
            stack.extend(reversed(node.children))
        else:
            node.lexeme, node.line, node.matched = event[2], event[3], True
    return root

def prune(node):
    if node.is_terminal():
        return node if node.matched else None
    if not node.expanded:
        return None
    node.children = [kid for kid in (prune(child) for child in node.children) if kid is not None]
    return node if node.children else None

HIDDEN = {"DELIM_NEWLINE", "END_OF_INPUT", "TO", "FROM", "OF"}

INLINE = {
    "<task_list>", "<needs_list>", "<stmt_list>", "<plan_list>", "<max_list>",
    "<apply_opt>", "<return_opt>", "<else_opt>", "<where_opt>", "<under_opt>", "<under_clause>",
    "<param_opt>", "<param_list>", "<param_more>", "<right_list>", "<right_more>",
    "<arg_opt>", "<arg_list>", "<arg_more>", "<call_keys>", "<key_more>", "<only_opt>",
    "<ident_tail>", "<to_opt>", "<from_opt>", "<of_opt>",
    "<or_tail>", "<and_tail>", "<rel_tail>", "<arith_tail>", "<term_tail>",
}

COLLAPSE = {
    "<statement>", "<value>", "<observe_expr>", "<show_arg>", "<for_source>", "<name_ref>",
    "<key_type>", "<right>", "<change_right>", "<rel_op>",
    "<or_expr>", "<and_expr>", "<not_expr>", "<rel_expr>", "<arith_expr>", "<term>", "<factor>", "<primary>",
}


def fold(node):
    if node.is_terminal():
        return [] if node.symbol in HIDDEN else [node]
    kids = []
    for child in node.children:
        kids += fold(child)
    if node.symbol in INLINE:
        return kids
    if not kids:
        return []
    node.children = kids
    if node.symbol == "<statement>" and len(kids) >= 2:     # name the two kinds of statement that start with a name
        node.symbol = "<assign_stmt>" if kids[1].symbol == "ASSIGN_OP" else "<call_stmt>"
    if node.symbol in COLLAPSE and len(kids) == 1:
        return kids
    return [node]

def label(node):
    return node.symbol + " '" + node.lexeme + "'" if node.is_terminal() else node.symbol


def render(root):
    lines = [label(root)]

    def walk(node, prefix):
        for i, child in enumerate(node.children):
            last = i == len(node.children) - 1
            lines.append(prefix + ("└── " if last else "├── ") + label(child))
            walk(child, prefix + ("    " if last else "│   "))

    walk(root, "")
    return lines


def make_parse_tree(derivation, complete=True, stopped_line=None):
    pruned = prune(build_tree(derivation)) if derivation else None
    roots = fold(pruned) if pruned else []
    lines = render(roots[0]) if roots else ["(nothing was parsed)"]
    if not complete:
        lines.append("...  parsing stopped at line " + str(stopped_line) + " (syntax error). The rest was not parsed.")
    return lines