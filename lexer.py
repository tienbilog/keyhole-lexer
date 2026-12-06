# How it works: at the current position it lets EVERY machine
# read as far as it can, and the machine that reads
# the most characters decides what the next lexeme is.

import bisect
from machines import MACHINES, GROUPS, WORD_TOKENS, COMMENT_TOKENS

REPEAT_LIMIT = {"+": 1, "-": 1, "*": 1, "/": 1, "=": 2, "!": 1, "<": 1, ">": 1,
                ",": 1, ":": 1}
OPERATOR_CHARS = set("+-*/=!<>")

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
        # a minus sign directly before a digit is a negative number (x=-5, a==-1), not an operator
        is_sign = (text[end] == "-" and end + 1 < len(text)
                   and "0" <= text[end + 1] <= "9")
        if not is_sign:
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
    newlines = [i for i, c in enumerate(text) if c == "\n"]
    line_of = lambda p: bisect.bisect_left(newlines, p) + 1      # line number (from 1) of a position
    last_line = 1                         # line of the last token kept
    last_token = None                     # the last token that was kept (comments and blanks are not)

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
            errors.append((text[pos:bad_end], reason, line_of(pos)))
            pos = bad_end
            continue

        # STEP 3: keep the lexeme. Blanks and comments are dropped, and blank lines make no NEWLINE token.
        lexeme = text[pos:best_end]
        if best_token in COMMENT_TOKENS:
            # a block comment that spans lines leaves one newline behind
            if (best_token == "BLOCK_COMMENT" and "\n" in lexeme
                    and last_token not in (None, "DELIM_NEWLINE")):
                tokens.append(("DELIM_NEWLINE", "\n", line_of(pos)))
                last_token = "DELIM_NEWLINE"
                last_line = line_of(pos)
        elif best_token != "BLANK" and not (best_token == "DELIM_NEWLINE"
                                            and last_token in (None, "DELIM_NEWLINE")):
            tokens.append((best_token, lexeme, line_of(pos)))
            last_token = best_token
            last_line = line_of(pos)
        pos = best_end

    # the last statement does not need its own newline, so add it here
    if last_token not in (None, "DELIM_NEWLINE"):
        tokens.append(("DELIM_NEWLINE", "\n", last_line))
    tokens.append(("END_OF_INPUT", "", last_line))
    return tokens, errors