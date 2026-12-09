NOISE_OPTIONAL = False

EPS = "eps"               # empty production (0 symbols)
CALL_AHEAD = "CALL_AHEAD" # lookahead marker: assignment RHS starts with `name(` (task call)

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

NOISE_TEXT = (
    "<to_opt> ::= TO | eps\n<from_opt> ::= FROM | eps\n<of_opt> ::= OF | eps\n"
    if NOISE_OPTIONAL
    else "<to_opt> ::= TO\n<from_opt> ::= FROM\n<of_opt> ::= OF\n"
)

NOISE_TOKENS = ("TO", "FROM", "OF")
COMMENT_TOKENS = ("SINGLE_COMMENT", "BLOCK_COMMENT")


class GrammarError(Exception):
    pass


def is_nonterminal(symbol):
    return symbol.startswith("<")


def load_grammar(text):
    """Turn EBNF lines into { nonterminal: [production, ...] } and return (rules, start)."""
    rules = {}
    start = None

    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        lhs, rhs = line.split("::=", 1)
        lhs = lhs.strip()
        start = start or lhs
        rules[lhs] = [
            [] if alt.split() == [EPS] else alt.split()
            for alt in rhs.split("|")
        ]

    for lhs, productions in rules.items():
        for symbols in productions:
            for sym in symbols:
                if is_nonterminal(sym) and sym not in rules:
                    raise GrammarError(f"undefined non-terminal {sym} used in {lhs}")

    return rules, start


def first_of_sequence(symbols, first_sets):
    """Tokens that can start `symbols` (plus EPS if every symbol can be empty)."""
    starts = set()
    for sym in symbols:
        if not is_nonterminal(sym):
            return starts | {sym}
        starts |= first_sets[sym] - {EPS}
        if EPS not in first_sets[sym]:
            return starts
    return starts | {EPS}


def compute_first(rules):
    first_sets = {nt: set() for nt in rules}
    changed = True
    while changed:
        changed = False
        for nt, productions in rules.items():
            for symbols in productions:
                added = first_of_sequence(symbols, first_sets) - first_sets[nt]
                if added:
                    first_sets[nt] |= added
                    changed = True
    return first_sets


def compute_follow(rules, first_sets):
    follow_sets = {nt: set() for nt in rules}
    changed = True
    while changed:
        changed = False
        for lhs, productions in rules.items():
            for symbols in productions:
                for i, sym in enumerate(symbols):
                    if not is_nonterminal(sym):
                        continue
                    after = first_of_sequence(symbols[i + 1:], first_sets)
                    candidates = (after - {EPS}) | (follow_sets[lhs] if EPS in after else set())
                    added = candidates - follow_sets[sym]
                    if added:
                        follow_sets[sym] |= added
                        changed = True
    return follow_sets


def build_table(rules, first_sets, follow_sets):
    """Build LL(1) parse table: TABLE[nonterminal][lookahead_token] = production."""
    table = {nt: {} for nt in rules}
    for nt, productions in rules.items():
        for production in productions:
            starts = first_of_sequence(production, first_sets)
            triggers = [tok for tok in starts if tok != EPS]
            if EPS in starts:
                triggers.extend(follow_sets[nt])

            for tok in triggers:
                if tok in table[nt] and table[nt][tok] != production:
                    raise GrammarError(f"not LL(1): {nt} on {tok} has two productions")
                table[nt][tok] = production
    return table


RULES, START = load_grammar(GRAMMAR_TEXT + NOISE_TEXT)
FIRST = compute_first(RULES)
FOLLOW = compute_follow(RULES, FIRST)
TABLE = build_table(RULES, FIRST, FOLLOW)


def expected_from_stack(stack):
    """Next tokens expected by looking down the stack from top to bottom."""
    expected = []
    for sym in reversed(stack):
        if sym == CALL_AHEAD:
            continue
        if not is_nonterminal(sym):
            expected.append(sym)
            break
        expected.extend(FIRST[sym] - {EPS})
        if EPS not in FIRST[sym]:
            break
    return expected


def prepare(tokens):
    """Drop comments, normalize (tok, lexeme, line, col), and ensure NL + END_OF_INPUT."""
    prepared = []
    line = 1
    for t in tokens:
        if t[0] in COMMENT_TOKENS:
            continue
        if len(t) >= 3:
            prepared.append((t[0], t[1], t[2], t[3] if len(t) >= 4 else None))
        else:
            prepared.append((t[0], t[1], line, None))
            if t[0] == "DELIM_NEWLINE":
                line += 1

    if not prepared or prepared[-1][0] != "END_OF_INPUT":
        _, _, last_line, last_col = prepared[-1] if prepared else (None, None, 1, 1)
        prepared.append(("END_OF_INPUT", "", last_line, last_col))

    if len(prepared) >= 2 and prepared[-2][0] != "DELIM_NEWLINE":
        end_tok = prepared[-1]
        prepared.insert(len(prepared) - 1, ("DELIM_NEWLINE", "", end_tok[2], end_tok[3]))

    return prepared


def lookahead_key(top, toks, i):
    token = toks[i][0]
    if top == "<value>" and token == "IDENTIFIER" and i + 1 < len(toks) and toks[i + 1][0] == "DELIM_LPAREN":
        return CALL_AHEAD
    return token


def pick_production(top, toks, i, stack):
    """Choose the production for `top`. Returns (rule, None) or (None, expected_tokens)."""
    next_token = toks[i][0]
    rule = TABLE[top].get(lookahead_key(top, toks, i))

    if rule is None:
        return None, expected_from_stack(stack + [top])

    if rule == []:
        # Verify the empty (`eps`) choice fits what can actually follow on the stack.
        after = expected_from_stack(stack)
        if next_token not in after:
            return None, list(FIRST[top] - {EPS}) + after

    return rule, None


class ParseResult:
    def __init__(self, ok, error, steps, token_count, derivation=None):
        self.ok = ok
        self.error = error
        self.steps = steps
        self.token_count = token_count
        self.derivation = derivation or []


from parser_diagnostics import Context, explain_error, format_trace, grammar_summary


def parse(tokens, trace=False):
    """Table-driven LL(1) PDA parser. The top of `stack` is the end of the list."""
    toks = prepare(tokens)
    stack = [START]
    i = 0
    ctx = Context()
    steps = []
    derivation = []

    def log(action):
        if trace:
            steps.append((len(steps) + 1, before, tok, lexeme, action))

    def fail(expected):
        error = explain_error(toks, i, tok, lexeme, line, col, expected,
                              ctx.open_blocks, ctx.previous, ctx.line_first, ctx.top_closed)
        return ParseResult(False, error, steps, len(toks), derivation)

    while stack:
        tok, lexeme, line, col = toks[i]
        before = stack[::-1] if trace else None
        top = stack.pop()

        if top == CALL_AHEAD:
            log("call ahead: NAME '(' means a task call")
        elif is_nonterminal(top):
            rule, expected = pick_production(top, toks, i, stack)
            if rule is None:
                return fail(expected)
            stack.extend(reversed(rule))
            derivation.append(("E", top, rule))
            log(f"{top} -> {' '.join(rule) or '(empty)'}")
        else:
            if top != tok:
                return fail([top])
            derivation.append(("M", tok, lexeme, line))
            log("match " + tok + ("  (noise word, dropped)" if tok in NOISE_TOKENS else ""))
            ctx.see(tok, lexeme, line)
            i += 1

    return ParseResult(True, None, steps, len(toks), derivation)


if __name__ == "__main__":
    print("Keyhole grammar loaded: " + grammar_summary())