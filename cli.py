# cli.py
import sys
from engine import execute_query, EngineError
from parser import SQLParseError

PROMPT = "mini-sql> "

def print_table(cols, rows):
    # simple column widths
    widths = {c: max(len(str(c)), max((len(str(r.get(c))) if r.get(c) is not None else 4) for r in rows) if rows else 0) for c in cols}
    # header
    header = " | ".join(c.ljust(widths[c]) for c in cols)
    sep = "-+-".join('-' * widths[c] for c in cols)
    print(header)
    print(sep)
    for r in rows:
        line = " | ".join((str(r.get(c)) if r.get(c) is not None else 'NULL').ljust(widths[c]) for c in cols)
        print(line)

def repl(csv_dir='.'):
    print("Mini SQL Engine CLI. Commands:")
    print("  .load <csvfile>   - load a csv (optional; engine searches current dir for table)")
    print("  .exit / .quit     - exit")
    print("Enter SQL queries, e.g.: SELECT * FROM people;")
    while True:
        try:
            s = input(PROMPT)
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break
        s = s.strip()
        if not s:
            continue
        if s.lower() in ('.exit', '.quit', 'exit', 'quit'):
            print("Goodbye.")
            break
        if s.startswith('.load'):
            # No persistent load here; just inform user
            parts = s.split()
            if len(parts) >= 2:
                print(f"Will look up table file: {parts[1]}")
            else:
                print("Usage: .load filename.csv")
            continue
        try:
            res = execute_query(s, csv_dir=csv_dir)
            if res.get('__aggregate__'):
                print(f"{res['agg']} = {res['value']}")
            else:
                cols = res['cols']
                rows = res['rows']
                if not rows:
                    print("No rows matched.")
                else:
                    print_table(cols, rows)
        except SQLParseError as e:
            print(f"Parse error: {e}")
        except EngineError as e:
            print(f"Engine error: {e}")
        except Exception as e:
            print(f"Unexpected error: {e}")

if __name__ == '__main__':
    csv_dir = '.'
    if len(sys.argv) > 1:
        csv_dir = sys.argv[1]
    repl(csv_dir)
