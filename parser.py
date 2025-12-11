# parser.py
import re

class SQLParseError(Exception):
    pass

def strip_semicolon(s: str) -> str:
    return s.rstrip().rstrip(';').strip()

def parse_value(token: str):
    # If quoted string
    if re.match(r"^'.*'$", token):
        return token[1:-1]
    # Try int
    try:
        return int(token)
    except ValueError:
        pass
    # Try float
    try:
        return float(token)
    except ValueError:
        pass
    # If bare identifier, return as string (we won't allow bare strings in WHERE)
    raise SQLParseError(f"Unable to parse value: {token}")

def tokenize_where(where_part: str):
    # expects something like: col >= 'USA' or age > 30
    # We'll match the first operator occurrence
    ops = ['>=', '<=', '!=', '=', '>', '<']
    for op in ops:
        parts = where_part.split(op)
        if len(parts) == 2:
            left = parts[0].strip()
            right = parts[1].strip()
            return {'col': left, 'op': op, 'val_token': right}
    raise SQLParseError("Invalid WHERE clause or unsupported operator.")

def parse(sql: str) -> dict:
    """
    Returns dict:
    {
      'select': ['*'] or ['col1','col2'] or { 'agg': 'COUNT', 'col': '*'|'colname' },
      'from': 'tablename',
      'where': None or {'col':..., 'op':..., 'val': value}
    }
    """
    original = sql
    s = strip_semicolon(sql).strip()
    # Basic case-insensitive matching using upper for keywords but keep original for tokens
    s_upper = s.upper()

    if not s_upper.startswith("SELECT "):
        raise SQLParseError("Query must start with SELECT")

    # split SELECT ... FROM ...
    try:
        select_part, rest = re.split(r'\bFROM\b', s, flags=re.IGNORECASE, maxsplit=1)
    except ValueError:
        raise SQLParseError("Missing FROM clause")

    select_part = select_part[len("SELECT "):].strip()
    rest = rest.strip()

    # FROM <table> [WHERE ...]
    where_clause = None
    if re.search(r'\bWHERE\b', rest, flags=re.IGNORECASE):
        table_part, where_part = re.split(r'\bWHERE\b', rest, flags=re.IGNORECASE, maxsplit=1)
        table_part = table_part.strip()
        where_part = where_part.strip()
    else:
        table_part = rest.strip()
        where_part = None

    # parse select
    select_part = select_part.strip()
    # Aggregation: COUNT(...)
    m = re.match(r'COUNT\s*\(\s*(\*|[A-Za-z_][A-Za-z0-9_]*)\s*\)\s*$', select_part, flags=re.IGNORECASE)
    if m:
        agg = {'agg': 'COUNT', 'col': m.group(1)}
        select = agg
    else:
        if select_part == '*':
            select = ['*']
        else:
            cols = [c.strip() for c in select_part.split(',')]
            if not cols:
                raise SQLParseError("Empty SELECT list")
            select = cols

    # parse from (table name)
    table_name = table_part.split()[0]  # ignore anything after table name
    table_name = table_name.strip()
    if table_name == '':
        raise SQLParseError("Missing table name after FROM")

    # parse where
    if where_part:
        w = tokenize_where(where_part)
        try:
            val = parse_value(w['val_token'])
        except SQLParseError:
            # if it was not a quoted string, maybe it's a bare word without quotes: treat as error
            raise SQLParseError("WHERE value must be a number or a single-quoted string")
        where_clause = {'col': w['col'], 'op': w['op'], 'val': val}

    return {'select': select, 'from': table_name, 'where': where_clause}
