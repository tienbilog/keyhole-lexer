# python3 main.py lang, will automatically ask for user input
# needs "run:" para ma-tokenize
# needs "quit:" to exit 

from lexer import tokenize
from machines import MACHINES

# prints the lexemes, tokens, tally of tokens, and errors
def show(tokens, errors):
    print("LEXEME".ljust(30) + "TOKEN")
    print("-" * 50)
    for token, lexeme in tokens:
        print(lexeme.replace("\n", "\\n").ljust(30) + token)
    for lexeme, reason in errors:
        print(repr(lexeme).ljust(30) + "ERROR: " + reason)
    print("\n" + str(len(tokens)) + " tokens, " + str(len(errors)) + " errors")

# terminal user input
def read_source():
    lines = []
    while True:
        try:
            line = input("..." if lines else "keyhole>")    # for every enter (key) lalabas ..., for every run ng program may "keyhole>" na lalabas
        except EOFError:
            print()
            return ("\n".join(lines) + "\n" if lines else None)
        command = line.strip()
        if command == "run:":
            return ("\n".join(lines) + "\n" if lines else None)
        if not lines and command == "quit:":
            return None
        lines.append(line)

print("Enter sample Keyhole code (run: to run, quit: to exit program)")
try: 
    while True:
        source = read_source()
        if source is None:
            break
        if source.strip():
            show(*tokenize(source))
except KeyboardInterrupt:
    print()
    

     
