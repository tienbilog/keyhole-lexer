# etong file holds the transition tables of the Keyhole lexer
# lahat ng machine is written as a table
# lexer.py reads these tables to para idecide kung aling characters belong together.

GROUPS = {
    "ALPHABET":         lambda c: ("a" <= c <= "z") or ("A" <= c <= "Z"),
    "DIGITS":           lambda c: "0" <= c <= "9",
    "NOT_NEWLINE":      lambda c: c != "\n",
    "NOT_STAR":         lambda c: c != "*",
    "NOT_STAR_NEWLINE": lambda c: c != "*" and c != "\n",
    "NOT_STAR_HASH":    lambda c: c != "*" and c != "#",
    "NOT_QUOTE_NEWLINE": lambda c: c != '"' and c != "\n",
}
# list of keywords, noise, reserved, and boolean lits
KEYWORDS  = ["script", "task", "needs", "end", "return", "plan", "apply", "show",
             "group", "for", "in", "if", "else", "where", "max", "only", "under"]
NOISE     = ["to", "from", "of"]
RESERVED  = ["folder", "bucket", "env", "web", "list", "read", "get", "upload",
             "remove", "post", "summary", "count", "lines"]
BOOLEANS  = ["true", "false"]
LOGICALS  = ["and", "or", "not"]

# builds the table for a list of words
def word_table(words):
    table = {"Q1": {}}                         # all inputs start at Q1
    accept = []
    state_after = {"": "Q1"}                   # saang state mapupunta after Q1
    for word in words:
        so_far = ""
        for ch in word:
            longer = so_far + ch
            if longer not in state_after:
                new_state = "Q" + str(len(state_after) + 1)
                state_after[longer] = new_state
                table[new_state] = {}
                table[state_after[so_far]][ch] = new_state
            so_far = longer
        accept.append(state_after[so_far])
    return table, accept

# builds the table for symbols 
def symbol_table(symbol):
    table = {}
    for i, ch in enumerate(symbol):
        table["Q" + str(i + 1)] = {ch: "Q" + str(i + 2)}
    last = "Q" + str(len(symbol) + 1)
    table[last] = {}
    return table, [last]


# one machine per word, the token is the word in capitals (script -> SCRIPT)
def word_machines(words):
    machines = []
    for word in words:
        table, accept = word_table([word])
        machines.append((word.upper(), accept, table))
    return machines

KEYWORD_MACHINES  = word_machines(KEYWORDS)
NOISE_MACHINES    = word_machines(NOISE)
RESERVED_MACHINES = word_machines(RESERVED)
BOOLEAN_MACHINES  = word_machines(BOOLEANS)

# one machine per logical operator
LOGICAL_MACHINES  = word_machines(LOGICALS)

# also sets the rules for an identifier -> bawal magstart w a digit or underscore
IDENTIFIER_TABLE = {
    "Q1": {"ALPHABET": "Q3", "DIGITS": "Q5", "_": "Q5"},   # bawal digit
    "Q3": {"ALPHABET": "Q3", "DIGITS": "Q3", "_": "Q4"},
    "Q4": {"ALPHABET": "Q3", "DIGITS": "Q3", "_": "Q5"},   # bawal underscore
    "Q5": {},
}
IDENTIFIER_ACCEPT = ["Q3"]

# for integer literals
INTEGER_TABLE = {
    "Q1": {"DIGITS": "Q2"},
    "Q2": {"DIGITS": "Q2"},
}
INTEGER_ACCEPT = ["Q2"]

# assignment operator
ASSIGN_TABLE, ASSIGN_ACCEPT = symbol_table("=")

# all operators
ADD_TABLE, ADD_ACCEPT = symbol_table("+")
SUB_TABLE, SUB_ACCEPT = symbol_table("-")
MUL_TABLE, MUL_ACCEPT = symbol_table("*")
DIV_TABLE, DIV_ACCEPT = symbol_table("/")

EQ_TABLE,  EQ_ACCEPT  = symbol_table("==")
NEQ_TABLE, NEQ_ACCEPT = symbol_table("!=")
LT_TABLE,  LT_ACCEPT  = symbol_table("<")
GT_TABLE,  GT_ACCEPT  = symbol_table(">")
LTE_TABLE, LTE_ACCEPT = symbol_table("<=")
GTE_TABLE, GTE_ACCEPT = symbol_table(">=")

# string literals
STRING_TABLE = {
    "Q1":   {'"': "Q142"},
    "Q142": {"NOT_QUOTE_NEWLINE": "Q142", '"': "Q143"},
    "Q143": {},
}
STRING_ACCEPT = ["Q143"]

# for comments
SINGLE_COMMENT_TABLE = {
    "Q1":   {"#": "Q135"},
    "Q135": {"NOT_STAR_NEWLINE": "Q136"},    # "#" then text: a single-line comment
    "Q136": {"NOT_NEWLINE": "Q136"},         # ...runs to the end of the line
}
SINGLE_COMMENT_ACCEPT = ["Q135", "Q136"]

BLOCK_COMMENT_TABLE = {
    "Q1":   {"#": "Q135"},
    "Q135": {"*": "Q137"},                   # "#*": a block comment begins
    "Q137": {"NOT_STAR": "Q137",             # anything inside the block...
             "*": "Q138"},                   # ...until a "*"
    "Q138": {"*": "Q138",
             "NOT_STAR_HASH": "Q137",        
             "#": "Q139"},                   # "*#" closes the block comment
    "Q139": {},
}
BLOCK_COMMENT_ACCEPT = ["Q139"]

# delims and spec chars ay magkasama
COMMA_TABLE,  COMMA_ACCEPT  = symbol_table(",")
COLON_TABLE,  COLON_ACCEPT  = symbol_table(":")
LPAREN_TABLE, LPAREN_ACCEPT = symbol_table("(")
RPAREN_TABLE, RPAREN_ACCEPT = symbol_table(")")
PERIOD_TABLE, PERIOD_ACCEPT = symbol_table(".")

# para sa new lines and blanks
NEWLINE_TABLE = {
    "Q1":   {"\n": "Q144"},
    "Q144": {},
}
NEWLINE_ACCEPT = ["Q144"]

BLANK_TABLE = {
    "Q1":   {" ": "Q154", "\t": "Q154"},
    "Q154": {" ": "Q154", "\t": "Q154"},
}
BLANK_ACCEPT = ["Q154"]

# lahat ng machines
MACHINES = [
    # words
    *KEYWORD_MACHINES,
    *NOISE_MACHINES,
    *RESERVED_MACHINES,
    # logical operators
    *LOGICAL_MACHINES,
    # literals
    *BOOLEAN_MACHINES,
    ("INTEGER_LITERAL",   INTEGER_ACCEPT,        INTEGER_TABLE),
    ("STRING_LITERAL",    STRING_ACCEPT,         STRING_TABLE),
    # identifier
    ("IDENTIFIER",        IDENTIFIER_ACCEPT,     IDENTIFIER_TABLE),
    # assignment operator
    ("ASSIGN_OP",         ASSIGN_ACCEPT,         ASSIGN_TABLE),
    # arithmetic operators
    ("ART_OP_ADD",            ADD_ACCEPT,            ADD_TABLE),
    ("ART_OP_SUB",            SUB_ACCEPT,            SUB_TABLE),
    ("ART_OP_MUL",            MUL_ACCEPT,            MUL_TABLE),
    ("ART_OP_DIV",            DIV_ACCEPT,            DIV_TABLE),
    # relational operators
    ("REL_OP_EQUAL_TO",             EQ_ACCEPT,             EQ_TABLE),
    ("REL_OP_NOT_EQUAL_TO",            NEQ_ACCEPT,            NEQ_TABLE),
    ("REL_OP_LESS_THAN",             LT_ACCEPT,             LT_TABLE),
    ("REL_OP_GREATER_THAN",             GT_ACCEPT,             GT_TABLE),
    ("REL_OP_LESS_EQUAL",            LTE_ACCEPT,            LTE_TABLE),
    ("REL_OP_GREATER_EQUAL",            GTE_ACCEPT,            GTE_TABLE),
    # special characters
    ("DELIM_COMMA",       COMMA_ACCEPT,          COMMA_TABLE),
    ("DELIM_COLON",       COLON_ACCEPT,          COLON_TABLE),
    ("DELIM_LPAREN",      LPAREN_ACCEPT,         LPAREN_TABLE),
    ("DELIM_RPAREN",      RPAREN_ACCEPT,         RPAREN_TABLE),
    ("PERIOD",            PERIOD_ACCEPT,         PERIOD_TABLE),
    # comments, newline, blanks
    ("SINGLE_COMMENT",    SINGLE_COMMENT_ACCEPT, SINGLE_COMMENT_TABLE),
    ("BLOCK_COMMENT",     BLOCK_COMMENT_ACCEPT,  BLOCK_COMMENT_TABLE),
    ("DELIM_NEWLINE",    NEWLINE_ACCEPT,        NEWLINE_TABLE),
    ("BLANK",             BLANK_ACCEPT,          BLANK_TABLE),
]

WORD_TOKENS = [token for token, accept, table in KEYWORD_MACHINES + NOISE_MACHINES + RESERVED_MACHINES
               + LOGICAL_MACHINES + BOOLEAN_MACHINES] + ["INTEGER_LITERAL", "IDENTIFIER"]

COMMENT_TOKENS = ["SINGLE_COMMENT", "BLOCK_COMMENT"]