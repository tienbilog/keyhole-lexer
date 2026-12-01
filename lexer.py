# How it works: at the current position it lets EVERY machine
# read as far as it can, and the machine that reads
# the most characters decides what the next lexeme is.

from machines import MACHINES, GROUPS, WORD_TOKENS, COMMENT_TOKENS

REPEAT_LIMIT = {"+": 1, "-": 1, "*": 1, "/": 1, "%": 1, "^": 1, "=": 2, "!": 1, "<": 1, ">": 1,
                ".": 1, ",": 1, ":": 1, "(": 1, ")": 1, "#": 2, '"': 1, "'": 1, " ": 1}
OPERATOR_CHARS = set("+-*/^=!.<>")

def is_word_char(c):
    return c.isascii() and (c.isalnum() or c == "_")

# san natatapos
def end_of_word(text, pos):
    while pos < len(text) and is_word_char(text[pos]):
        pos += 1
    return pos

# saang state bibista next based on the table
def next_state(table, state, ch):
    for label, target in table[state].items():
        if label in GROUPS:               
            if GROUPS[label](ch):
                return target
        elif label == ch:                 
            return target
    return None                           


def longest_match(accept, table, text, pos):
    state = "Q1"                        
    longest = -1
    i = pos
    while i < len(text):
        state = next_state(table, state, text[i])
        if state is None:             
            break
        i += 1
        if state in accept:            
            longest = i
    return longest

# for lexical errors - may reasons 'to, pwede tanggalin
def find_problem(text, pos, token, end):
    """Check the best match for a lexical error. Returns (reason, where the bad text
    ends), or None if everything is fine."""
    ch = text[pos]

    if token is None:                    
        if ch == '"':
            line_end = text.find("\n", pos)
            return "Unterminated string (no closing quote on this line)", \
                   len(text) if line_end == -1 else line_end
        if ch == "!":
            return "Invalid character '!' (only '!=' is allowed)", pos + 1
        if is_word_char(ch):
            return "Invalid identifier (cannot start with '_')", end_of_word(text, pos)
        return "Invalid character (not in the Keyhole character set)", pos + 1
        
    if ch in REPEAT_LIMIT:
        run_end = pos
        while run_end < len(text) and text[run_end] == ch:
            run_end += 1
        if run_end - pos > REPEAT_LIMIT[ch]:
            return "Invalid operator (repeats of '" + ch + "')", run_end

    if ch in OPERATOR_CHARS and end < len(text) and text[end] in OPERATOR_CHARS:
        # a minus sign right before a digit is a negative number: x=-5, a>=-1
        starts_negative = (text[end] == "-" and end + 1 < len(text)
                           and GROUPS["DIGITS"](text[end + 1]))
        if not starts_negative:
            run_end = end
            while run_end < len(text) and text[run_end] in OPERATOR_CHARS:
                run_end += 1
            return ("Invalid operator. This operator is not in the Keyhole language", run_end)

    if text.startswith("#*", pos) and not text[pos:end].endswith("*#"):
        return "Unclosed block comment (no closing '*#')", len(text)

    if token in WORD_TOKENS and end < len(text) and is_word_char(text[end]):
        return "Invalid word or number (check '_' use, and put a blank between words)", \
               end_of_word(text, pos)

    return None


def tokenize(text):
    text = text.replace("\r\n", "\n")     # a carriage return before a newline belongs to the newline
    tokens = []
    errors = []
    pos = 0
    last_token = None                     # the last token that was not a comment

    while pos < len(text):
        # STEP 1: ask every machine; the longest match wins
        best_token, best_end = None, pos
        for token, accept, table in MACHINES:
            end = longest_match(accept, table, text, pos)
            if end > best_end:
                best_token, best_end = token, end

        # STEP 2: is the match a lexical error? If so, record it and skip the bad text.
        problem = find_problem(text, pos, best_token, best_end)
        if problem:
            reason, bad_end = problem
            errors.append((text[pos:bad_end], reason))
            pos = bad_end
            continue

        # STEP 3: keep the lexeme. Blanks are dropped, and blank lines make no NEWLINE token.
        lexeme = text[pos:best_end]
        skip = best_token == "BLANK" or (best_token == "DELIM_NEWLINE" and last_token in (None, "DELIM_NEWLINE"))
        if not skip:
            tokens.append((best_token, lexeme))
            if best_token not in COMMENT_TOKENS:
                last_token = best_token
        pos = best_end

    return tokens, errors
