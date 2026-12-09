from keyhole_parser import CALL_AHEAD, EPS, FIRST, RULES, TABLE, is_nonterminal

EXPR_FIRST = FIRST["<expr>"] - {EPS}
STATEMENT_FIRST = FIRST["<statement>"] - {EPS}
ARITH_OPS = {"ART_OP_ADD", "ART_OP_SUB", "ART_OP_MUL", "ART_OP_DIV"}
REL_OPS = {
    "REL_OP_EQUAL_TO", "REL_OP_NOT_EQUAL_TO",
    "REL_OP_LESS_THAN", "REL_OP_GREATER_THAN",
    "REL_OP_LESS_EQUAL", "REL_OP_GREATER_EQUAL",
}

TOKEN_ORDER = {}
for _productions in RULES.values():
    for _production in _productions:
        for _symbol in _production:
            if not is_nonterminal(_symbol):
                TOKEN_ORDER.setdefault(_symbol, len(TOKEN_ORDER))
if "AND" in TOKEN_ORDER and "OR" in TOKEN_ORDER:
    TOKEN_ORDER["AND"], TOKEN_ORDER["OR"] = TOKEN_ORDER["OR"], TOKEN_ORDER["AND"]

CLOSERS = ("END", "DELIM_NEWLINE", "END_OF_INPUT")
STATEMENT_START = ("IDENTIFIER", "PLAN", "SHOW", "IF", "FOR", "GROUP")

FRIENDLY = {
    "DELIM_COLON": "':'", "DELIM_COMMA": "','", "DELIM_LPAREN": "'('", "DELIM_RPAREN": "')'",
    "DELIM_NEWLINE": "end of line", "END_OF_INPUT": "end of program",
    "IDENTIFIER": "a name", "INTEGER_LITERAL": "a number", "STRING_LITERAL": "a string in quotes",
    "ASSIGN_OP": "'='", "ART_OP_ADD": "'+'", "ART_OP_SUB": "'-'", "ART_OP_MUL": "'*'", "ART_OP_DIV": "'/'",
    "REL_OP_EQUAL_TO": "'=='", "REL_OP_NOT_EQUAL_TO": "'!='", "REL_OP_LESS_THAN": "'<'",
    "REL_OP_GREATER_THAN": "'>'", "REL_OP_LESS_EQUAL": "'<='", "REL_OP_GREATER_EQUAL": "'>='",
}


class Context:
    """Bookkeeping used only to build clearer syntax error messages."""

    def __init__(self):
        self.open_blocks = []
        self.top_closed = None
        self.previous = None
        self.line_first = None

    def see(self, tok, lexeme, line):
        if tok in ("SCRIPT", "TASK", "IF", "FOR", "GROUP"):
            self.open_blocks.append((lexeme, line))
        elif tok == "END" and self.open_blocks:
            closed = self.open_blocks.pop()
            if closed[0] in ("script", "task"):
                self.top_closed = (closed[0], line)
        if self.previous is None or self.previous == "DELIM_NEWLINE":
            self.line_first = tok
        self.previous = tok

    @property
    def after_apply_or_return(self):
        return self.previous == "DELIM_NEWLINE" and self.line_first in ("APPLY", "RETURN")


def friendly(token):
    return FRIENDLY.get(token, "'" + token.lower() + "'")


def describe_found(token, lexeme):
    if token == "DELIM_NEWLINE":
        return "end of line"
    if token == "END_OF_INPUT":
        return "end of program"
    return "'" + lexeme + "'"


def join_or(items):
    items = list(items)
    if len(items) > 8:
        return ", ".join(items[:8] + ["..."])
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " or " + items[-1]


def expected_names(keys):
    keys = {k for k in keys if k != CALL_AHEAD}
    names = []
    if EXPR_FIRST <= keys:
        keys -= EXPR_FIRST
        names.append("an expression")
    if STATEMENT_FIRST <= keys:
        keys -= STATEMENT_FIRST
        names.append("a statement")
    if ARITH_OPS <= keys:
        keys -= ARITH_OPS
        names.append("an arithmetic operator")
    if REL_OPS <= keys:
        keys -= REL_OPS
        names.append("a comparison operator")
    for k in sorted(keys, key=lambda t: (t in CLOSERS, TOKEN_ORDER.get(t, 999))):
        name = friendly(k)
        if name not in names:
            names.append(name)
    return names


def hint_for(found, expected_keys, after_end_of_block_line=False):
    expected = set(expected_keys)
    if found in expected:
        return ""
    at_statement = "PLAN" in expected or "END" in expected
    if found == "NEEDS" and at_statement:
        return "needs lines must come first in a script or task, before any statement."
    if found == "APPLY":
        return "'apply' must be the last statement of the script, outside any if, for or group."
    if found == "RETURN":
        return "'return' is only allowed in a task, as its last line."
    if found == "ELSE":
        return "'else' needs a matching 'if'."
    if after_end_of_block_line and found in STATEMENT_START:
        return "no statement may follow 'apply' or 'return'."
    if expected == {"PLAN", "END"}:
        return "a group can only contain 'plan' lines."
    if found in REL_OPS and not (expected & REL_OPS):
        return "a comparison cannot be chained; join two comparisons with 'and' or 'or'."
    return ""


def ends_after_line(toks, i):
    j = i
    while j < len(toks) and toks[j][0] not in ("DELIM_NEWLINE", "END_OF_INPUT"):
        j += 1
    j += 1
    count = 0
    while j + 1 < len(toks) and toks[j][0] == "END" and toks[j + 1][0] == "DELIM_NEWLINE":
        count += 1
        j += 2
    return count


def _error(message, tok, lexeme, line, col, stopped_line=None, related=()):
    return {
        "message": message,
        "line": line,
        "col": col,
        "lexeme": lexeme,
        "token": tok,
        "stopped_line": line if stopped_line is None else stopped_line,
        "related": [n for n in related if n != line],
    }


def explain_error(toks, pos, tok, lexeme, line, col, expected, open_blocks, previous, line_first, top_closed):
    ends_after = ends_after_line(toks, pos)
    missing_end = bool(open_blocks) and (
        tok in ("END_OF_INPUT", "TASK")
        or (tok == "APPLY" and open_blocks[-1][0] not in ("script", "task") and ends_after < len(open_blocks))
    )
    if missing_end:
        kind, opened = open_blocks[-1]
        found = "unexpected end of program" if tok == "END_OF_INPUT" else f"unexpected '{lexeme}'"
        msg = f"{found}: the '{kind}' block opened on line {opened} is never closed (missing 'end')"
        if kind in ("script", "task"):
            msg += ". Check that every if, for and group inside it has its own 'end'"
        return _error(msg, tok, lexeme, opened, col, stopped_line=line)

    msg = f"unexpected {describe_found(tok, lexeme)}, expected {join_or(expected_names(expected))}"
    hint = hint_for(tok, expected, previous == "DELIM_NEWLINE" and line_first in ("APPLY", "RETURN"))
    related = []
    if not open_blocks and top_closed and "END_OF_INPUT" in expected:
        kind, closed = top_closed
        extra = (
            f"The {kind} already ended on line {closed}, so this line is outside it. "
            "An 'end' above may be missing or extra."
        )
        hint = f"{hint} {extra}".strip()
        related.append(closed)
    if hint:
        msg += ". Hint: " + hint
    return _error(msg, tok, lexeme, line, col, related=related)


def format_trace(steps, stack_symbols=4):
    lines = [
        "STEP".ljust(6) + "STACK (top first)".ljust(46) + "NEXT TOKEN".ljust(20) + "ACTION",
        "-" * 110,
    ]
    for n, snapshot, tok, lexeme, action in steps:
        shown = snapshot[:stack_symbols]
        text = " ".join(shown) + (" ..." if len(snapshot) > stack_symbols else "")
        if len(text) > 44:
            text = text[:41] + "..."
        lines.append(str(n).ljust(6) + text.ljust(46) + tok.ljust(20) + action)
    return "\n".join(lines)


def grammar_summary():
    productions = sum(len(p) for p in RULES.values())
    cells = sum(len(row) for row in TABLE.values())
    return (
        f"{len(RULES)} non-terminals, {productions} productions, "
        f"{cells} parse-table entries, no conflicts (LL(1))"
    )