NOISE_OPTIONAL = False # hindi keri na optional ang nws... may mga imamali siya sa parser e too late to fix it na yata

EPS = "eps"                 # epsilon 
CALL_AHEAD = "CALL_AHEAD"   # zero-width marker: "an assignment value that is a task call"

# keyhole grammar in ebnf 
GRAMMAR_TEXT = """
# program structure
<program>       ::= <script_block> <task_list> END_OF_INPUT
<task_list>     ::= <task_block> <task_list> | eps
<script_block>  ::= SCRIPT IDENTIFIER DELIM_COLON DELIM_NEWLINE <needs_list> <stmt_list> <apply_opt> END DELIM_NEWLINE
<apply_opt>     ::= <apply_stmt> | eps
<task_block>    ::= TASK IDENTIFIER DELIM_LPAREN <param_opt> DELIM_RPAREN DELIM_COLON DELIM_NEWLINE <needs_list> <stmt_list> <return_opt> END DELIM_NEWLINE
<param_opt>     ::= <param_list> | eps
<param_list>    ::= IDENTIFIER <param_more>
<param_more>    ::= DELIM_COMMA IDENTIFIER <param_more> | eps
<return_opt>    ::= <return_stmt> | eps

# key declarations
<needs_list>    ::= <needs_stmt> <needs_list> | eps
<needs_stmt>    ::= NEEDS IDENTIFIER DELIM_COLON <key_type> DELIM_LPAREN <right_list> DELIM_RPAREN <under_opt> <max_list> DELIM_NEWLINE
<key_type>      ::= FOLDER | BUCKET | ENV | WEB
<right_list>    ::= <right> <right_more>
<right_more>    ::= DELIM_COMMA <right> <right_more> | eps
<right>         ::= LIST | READ | GET | UPLOAD | REMOVE | POST
<under_opt>     ::= <under_clause> | eps
<under_clause>  ::= UNDER STRING_LITERAL
<max_list>      ::= <max_clause> <max_list> | eps
<max_clause>    ::= MAX INTEGER_LITERAL <change_right>
<change_right>  ::= UPLOAD | REMOVE | POST

# statements
<stmt_list>     ::= <statement> <stmt_list> | eps
<statement>     ::= IDENTIFIER <ident_tail> | <plan_stmt> | <show_stmt> | <if_stmt> | <for_stmt> | <group_stmt>
<ident_tail>    ::= ASSIGN_OP <value> DELIM_NEWLINE | DELIM_LPAREN <arg_opt> DELIM_RPAREN <call_keys> DELIM_NEWLINE
<value>         ::= <observe_expr> | CALL_AHEAD <call> | <expr>
<observe_expr>  ::= <list_expr> | READ <name_ref> <from_opt> IDENTIFIER | GET <name_ref> <from_opt> IDENTIFIER
<list_expr>     ::= LIST IDENTIFIER <where_opt>
<where_opt>     ::= WHERE <expr> | eps
<name_ref>      ::= IDENTIFIER | STRING_LITERAL

<call>          ::= IDENTIFIER DELIM_LPAREN <arg_opt> DELIM_RPAREN <call_keys>
<arg_opt>       ::= <arg_list> | eps
<arg_list>      ::= <expr> <arg_more>
<arg_more>      ::= DELIM_COMMA <expr> <arg_more> | eps
<call_keys>     ::= NEEDS <key_arg> <key_more> | eps
<key_more>      ::= DELIM_COMMA <key_arg> <key_more> | eps
<key_arg>       ::= IDENTIFIER <only_opt> <under_opt>
<only_opt>      ::= ONLY DELIM_LPAREN <right_list> DELIM_RPAREN | eps

<plan_stmt>     ::= PLAN <plan_action> DELIM_NEWLINE
<plan_action>   ::= UPLOAD <name_ref> <to_opt> IDENTIFIER | REMOVE <name_ref> <from_opt> IDENTIFIER | POST <arith_expr> <to_opt> IDENTIFIER
<show_stmt>     ::= SHOW <show_arg> DELIM_NEWLINE
<show_arg>      ::= SUMMARY | <expr>
<apply_stmt>    ::= APPLY <max_list> DELIM_NEWLINE
<return_stmt>   ::= RETURN <expr> DELIM_NEWLINE

<if_stmt>       ::= IF <expr> DELIM_COLON DELIM_NEWLINE <stmt_list> <else_opt> END DELIM_NEWLINE
<else_opt>      ::= ELSE DELIM_COLON DELIM_NEWLINE <stmt_list> | eps
<for_stmt>      ::= FOR IDENTIFIER IN <for_source> DELIM_COLON DELIM_NEWLINE <stmt_list> END DELIM_NEWLINE
<for_source>    ::= <list_expr> | LINES <of_opt> IDENTIFIER | IDENTIFIER
<group_stmt>    ::= GROUP DELIM_COLON DELIM_NEWLINE <plan_list> END DELIM_NEWLINE
<plan_list>     ::= <plan_stmt> <plan_list> | eps

# expressions
<expr>          ::= <or_expr>
<or_expr>       ::= <and_expr> <or_tail>
<or_tail>       ::= OR <and_expr> <or_tail> | eps
<and_expr>      ::= <not_expr> <and_tail>
<and_tail>      ::= AND <not_expr> <and_tail> | eps
<not_expr>      ::= NOT <not_expr> | <rel_expr>
<rel_expr>      ::= <arith_expr> <rel_tail>
<rel_tail>      ::= <rel_op> <arith_expr> | eps
<rel_op>        ::= REL_OP_EQUAL_TO | REL_OP_NOT_EQUAL_TO | REL_OP_LESS_THAN | REL_OP_GREATER_THAN | REL_OP_LESS_EQUAL | REL_OP_GREATER_EQUAL
<arith_expr>    ::= <term> <arith_tail>
<arith_tail>    ::= ART_OP_ADD <term> <arith_tail> | ART_OP_SUB <term> <arith_tail> | eps
<term>          ::= <factor> <term_tail>
<term_tail>     ::= ART_OP_MUL <factor> <term_tail> | ART_OP_DIV <factor> <term_tail> | eps
<factor>        ::= COUNT <of_opt> <factor> | LINES <of_opt> <factor> | <primary>
<primary>       ::= INTEGER_LITERAL | ART_OP_SUB INTEGER_LITERAL | STRING_LITERAL | TRUE | FALSE | IDENTIFIER | DELIM_LPAREN <expr> DELIM_RPAREN
"""

# noise words
if NOISE_OPTIONAL:
    NOISE_TEXT = "<to_opt> ::= TO | eps\n<from_opt> ::= FROM | eps\n<of_opt> ::= OF | eps\n"
else:
    NOISE_TEXT = "<to_opt> ::= TO\n<from_opt> ::= FROM\n<of_opt> ::= OF\n"

NOISE_TOKENS = ("TO", "FROM", "OF")


class GrammarError(Exception):
    pass


def is_nonterminal(symbol):
    return symbol.startswith("<")

# turns the grammar into NT: productions 
def load_grammar(text):
    rules = {} 
    start = None
    # reads grammar per line
    for raw in text.splitlines():
        line = raw.strip()
    # if line is empty or a comment, iniiskip
        if not line or line.startswith("#"):
            continue
    # split the line into left-hand side and right-hand side
        lhs, rhs = line.split("::=")
        lhs = lhs.strip()
    # if the start symbol is none, set it to the LHS of the production
        if start is None:
            start = lhs
        productions = []
    # split the right-hand side into alternatives and then into symbols
        for alternative in rhs.split("|"):
            symbols = alternative.split()
            productions.append([] if symbols == [EPS] else symbols)
        rules[lhs] = productions
    # check that all non-terminals used in productions are defined
    for lhs, productions in rules.items():           # catch typos such as an undefined <name>
        for production in productions:               
            for symbol in production:
                if is_nonterminal(symbol) and symbol not in rules:
                    raise GrammarError("undefined non-terminal " + symbol + " used in " + lhs)
    return rules, start

# the first set of a sequence of symbols 
def first_of_sequence(sequence, FIRST):
    result = set()
    # for each symbol sa sequence
    for symbol in sequence:
        # if NT, add its first set - epsilon
        if is_nonterminal(symbol):
            result |= FIRST[symbol] - {EPS}
        # if epsilon is not in the first set of the symbol, return the result
            if EPS not in FIRST[symbol]:
                return result
        # if terminal, add it to the result and return
        else:
            result.add(symbol)
            return result
    result.add(EPS)
    return result

# compute the first set for all non-terminals in the grammar
def compute_first(rules):
    FIRST = {nt: set() for nt in rules}
    changed = True
    # updates the first set until no more changes occur
    while changed:
        changed = False
        for nt, productions in rules.items():
            for production in productions:
                new = first_of_sequence(production, FIRST)
                if not new <= FIRST[nt]:
                    FIRST[nt] |= new
                    changed = True
    return FIRST

# compute the follow set for all non-terminals in the grammar
def compute_follow(rules, start, FIRST):
    FOLLOW = {nt: set() for nt in rules}
    changed = True
    while changed:
        changed = False
        for nt, productions in rules.items():
            for production in productions:
                for i, symbol in enumerate(production):
                    if not is_nonterminal(symbol):
                        continue
                    rest = first_of_sequence(production[i + 1:], FIRST)
                    new = rest - {EPS}
                    if EPS in rest:
                        new = new | FOLLOW[nt]
                    if not new <= FOLLOW[symbol]:
                        FOLLOW[symbol] |= new
                        changed = True
    return FOLLOW

# build the parse table for the grammar, using the first and follow sets
def build_table(rules, FIRST, FOLLOW):
    """TABLE[non-terminal][next token] = the production to use. A cell with two productions is a conflict."""
    table = {nt: {} for nt in rules}
    for nt, productions in rules.items():
        for production in productions:
            first = first_of_sequence(production, FIRST)
            keys = [t for t in first if t != EPS]
            if EPS in first:
                keys += list(FOLLOW[nt])
            for token in keys:
                if token in table[nt] and table[nt][token] != production:
                    raise GrammarError("not LL(1): " + nt + " on " + token + " has two productions")
                table[nt][token] = production
    return table

RULES, START = load_grammar(GRAMMAR_TEXT + NOISE_TEXT) # loads grammar and sets the start symbol
FIRST = compute_first(RULES) # compute the first set for all non-terminals in the grammar
FOLLOW = compute_follow(RULES, START, FIRST) # compute the follow set for all non-terminals in the grammar
TABLE = build_table(RULES, FIRST, FOLLOW) # build the parse table for the grammar, using the first and follow sets   

EXPR_FIRST = FIRST["<expr>"] - {EPS}
STATEMENT_FIRST = FIRST["<statement>"] - {EPS}
ARITH_OPS = {"ART_OP_ADD", "ART_OP_SUB", "ART_OP_MUL", "ART_OP_DIV"}
REL_OPS = {"REL_OP_EQUAL_TO", "REL_OP_NOT_EQUAL_TO", "REL_OP_LESS_THAN", "REL_OP_GREATER_THAN",
           "REL_OP_LESS_EQUAL", "REL_OP_GREATER_EQUAL"}

# order in which tokens first appear in the grammar so expected lists always read the same way
TOKEN_ORDER = {}
for _productions in RULES.values():
    for _production in _productions:
        for _symbol in _production:
            if not is_nonterminal(_symbol):
                TOKEN_ORDER.setdefault(_symbol, len(TOKEN_ORDER))
TOKEN_ORDER["AND"], TOKEN_ORDER["OR"] = TOKEN_ORDER["OR"], TOKEN_ORDER["AND"]
CLOSERS = ("END", "DELIM_NEWLINE", "END_OF_INPUT")

# readable names for tokens, for error messages
FRIENDLY = {
    "DELIM_COLON": "':'", "DELIM_COMMA": "','", "DELIM_LPAREN": "'('", "DELIM_RPAREN": "')'",
    "DELIM_NEWLINE": "end of line", "END_OF_INPUT": "end of program",
    "IDENTIFIER": "a name", "INTEGER_LITERAL": "a number", "STRING_LITERAL": "a string in quotes",
    "ASSIGN_OP": "'='", "ART_OP_ADD": "'+'", "ART_OP_SUB": "'-'", "ART_OP_MUL": "'*'", "ART_OP_DIV": "'/'",
    "REL_OP_EQUAL_TO": "'=='", "REL_OP_NOT_EQUAL_TO": "'!='", "REL_OP_LESS_THAN": "'<'",
    "REL_OP_GREATER_THAN": "'>'", "REL_OP_LESS_EQUAL": "'<='", "REL_OP_GREATER_EQUAL": "'>='",
}
STATEMENT_START = ("IDENTIFIER", "PLAN", "SHOW", "IF", "FOR", "GROUP")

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
        items = items[:8] + ["..."]
        return ", ".join(items)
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

# pushes the stack in reverse and returns the expected tokens for the current stack, for error messages
def expected_from_stack(stack):
    result = []
    for symbol in reversed(stack):
        if is_nonterminal(symbol):
            result += FIRST[symbol] - {EPS}
            if EPS not in FIRST[symbol]:
                break
        elif symbol != CALL_AHEAD:
            result.append(symbol)
            break
    return result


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

COMMENT_TOKENS = ("SINGLE_COMMENT", "BLOCK_COMMENT")


def prepare(tokens):
    prepared = []
    line = 1
    for t in tokens:
        if t[0] in COMMENT_TOKENS:
            continue
        if len(t) >= 3:                         # the lexer says which line the token is on
            prepared.append((t[0], t[1], t[2], t[3] if len(t) >= 4 else None))
        else:                                   # no positions at all: count the NL tokens instead
            prepared.append((t[0], t[1], line, None))
            if t[0] == "DELIM_NEWLINE":
                line += 1
    if not prepared or prepared[-1][0] != "END_OF_INPUT":
        _, _, last_line, last_col = prepared[-1] if prepared else (None, None, 1, 1)
        prepared.append(("END_OF_INPUT", "", last_line, last_col))
    end = prepared[-1]
    if len(prepared) >= 2 and prepared[-2][0] != "DELIM_NEWLINE":
        prepared.insert(len(prepared) - 1, ("DELIM_NEWLINE", "", end[2], end[3]))
    return prepared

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

def lookahead_key(top, toks, i):
    token = toks[i][0]
    if top == "<value>" and token == "IDENTIFIER" and i + 1 < len(toks) and toks[i + 1][0] == "DELIM_LPAREN":
        return CALL_AHEAD
    return token

class ParseResult:
    def __init__(self, ok, error, steps, token_count, derivation=None):
        self.ok = ok                # True when the whole program matched the grammar
        self.error = error          # None, or dict(message, line, col, lexeme)
        self.steps = steps          # trace of the PDA (only filled when trace=True)
        self.token_count = token_count
        self.derivation = derivation if derivation is not None else []


def _error(message, tok, lexeme, line, col, stopped_line=None, related=()):
    return {"message": message, "line": line, "col": col, "lexeme": lexeme, "token": tok,
            "stopped_line": line if stopped_line is None else stopped_line,
            "related": [n for n in related if n != line]}


class Context:
    """Bookkeeping used ONLY to write friendlier error messages.
    It never decides whether the program is valid; the stack does that."""

    def __init__(self):
        self.open_blocks = []     # (keyword, line) of every script/task/if/for/group not closed yet
        self.top_closed = None    # (keyword, line) of the last script/task that was closed
        self.previous = None      # the token matched just before this one
        self.line_first = None    # the first token of the current line

    def see(self, tok, lexeme, line):
        """Call this after every matched token."""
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
        """True when the line we just finished began with 'apply' or 'return'."""
        return self.previous == "DELIM_NEWLINE" and self.line_first in ("APPLY", "RETURN")


def explain_error(tok, lexeme, line, col, expected, ctx, ends_after=0):
    """Turns 'the parser got stuck' into a readable message."""
    open_blocks = ctx.open_blocks
    missing_end = bool(open_blocks) and (
        tok in ("END_OF_INPUT", "TASK")
        or (tok == "APPLY" and open_blocks[-1][0] not in ("script", "task") and ends_after < len(open_blocks)))
    if missing_end:
        kind, opened = open_blocks[-1]
        found = "unexpected end of program" if tok == "END_OF_INPUT" else "unexpected '" + lexeme + "'"
        msg = found + ": the '" + kind + "' block opened on line " + str(opened) + " is never closed (missing 'end')"
        if kind in ("script", "task"):
            msg += ". Check that every if, for and group inside it has its own 'end'"
        return _error(msg, tok, lexeme, opened, col, stopped_line=line)

    msg = "unexpected " + describe_found(tok, lexeme) + ", expected " + join_or(expected_names(expected))
    hint = hint_for(tok, expected, ctx.after_apply_or_return)
    related = []
    if not open_blocks and ctx.top_closed and "END_OF_INPUT" in expected:
        kind, closed = ctx.top_closed
        hint = (hint + " " if hint else "") + ("The " + kind + " already ended on line " + str(closed)
                + ", so this line is outside it. An 'end' above may be missing or extra.")
        related.append(closed)
    if hint:
        msg += ". Hint: " + hint
    return _error(msg, tok, lexeme, line, col, related=related)

# Three things: a STACK of grammar symbols, the TOKENS, and a position i in the tokens.
# The stack starts with just the start symbol <program>. Each step pops the top symbol:
#
#   1. It is a NON-TERMINAL (like <stmt_list>)
#        -> EXPAND it: look up TABLE[symbol][next token] to get the rule to use,
#           then push that rule's symbols (reversed, so the first one ends up on top).
#   2. It is a TERMINAL (like IDENTIFIER)
#        -> MATCH it: it must equal the next token. If so, consume the token (i + 1).
#   3. It is CALL_AHEAD (a zero-width marker)
#        -> do nothing. It only exists so the table can tell "name(" from "name".

def pick_production(top, toks, i, stack):
    """Which rule should expand `top`?  Returns (rule, None), or (None, expected tokens) on a syntax error.
    `stack` is what is left AFTER `top` was popped."""
    next_token = toks[i][0]
    rule = TABLE[top].get(lookahead_key(top, toks, i))

    if rule is None:                                   # the table has no rule for this token
        return None, expected_from_stack(stack + [top])

    if rule == []:                                     # the empty rule (eps) was chosen
        # The table picks eps whenever the token is in FOLLOW(top), a list that is global.
        # Double-check against the real stack: does this token fit what actually comes next?
        # If not, fail now instead of several steps later (this gives a better message).
        after = expected_from_stack(stack)
        if next_token not in after:
            return None, list(FIRST[top] - {EPS}) + after

    return rule, None


def parse(tokens, trace=False):
    toks = prepare(tokens)
    stack = [START]                  # the PDA stack. The TOP is the END of this list.
    i = 0                            # index of the next unread token
    ctx = Context()                  # only for error messages
    steps = []                       # the stack trace shown in the UI (when trace=True)
    derivation = []                  # what parse_tree.py uses to draw the tree

    def log(action):                 # one trace row per step; reads the current step's values
        if trace:
            steps.append((len(steps) + 1, before, tok, lexeme, action))

    def fail(expected):              # stop and explain why
        error = explain_error(tok, lexeme, line, col, expected, ctx, ends_after_line(toks, i))
        return ParseResult(False, error, steps, len(toks), derivation)

    while stack:
        tok, lexeme, line, col = toks[i]
        before = stack[::-1] if trace else None      # stack as shown in the trace (top first)
        top = stack.pop()

        if top == CALL_AHEAD:                        # 3. marker: nothing to do
            log("call ahead: NAME '(' means a task call")

        elif is_nonterminal(top):                    # 1. EXPAND
            rule, expected = pick_production(top, toks, i, stack)
            if rule is None:
                return fail(expected)
            stack.extend(reversed(rule))
            derivation.append(("E", top, rule))
            log(top + " -> " + (" ".join(rule) or "(empty)"))

        else:                                        # 2. MATCH
            if top != tok:
                return fail([top])
            derivation.append(("M", tok, lexeme, line))
            log("match " + tok + ("  (noise word, dropped)" if tok in NOISE_TOKENS else ""))
            ctx.see(tok, lexeme, line)
            i += 1

    return ParseResult(True, None, steps, len(toks), derivation)


def format_trace(steps, stack_symbols=4):
    lines = []
    lines.append("STEP".ljust(6) + "STACK (top first)".ljust(46) + "NEXT TOKEN".ljust(20) + "ACTION")
    lines.append("-" * 110)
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
    return (str(len(RULES)) + " non-terminals, " + str(productions) + " productions, "
            + str(cells) + " parse-table entries, no conflicts (LL(1))")


if __name__ == "__main__":
    print("Keyhole grammar loaded: " + grammar_summary())