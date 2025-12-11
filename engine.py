# engine.py
import csv
import os
from parser import parse, SQLParseError

class EngineError(Exception):
    pass

def load_csv_to_table(path):
    if not os.path.exists(path):
        raise EngineError(f"CSV file not found: {path}")
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = []
        for r in reader:
            # Normalize: convert empty strings to None
            norm = {k: (v if v != '' else None) for k, v in r.items()}
            rows.append(norm)
    return rows, reader.fieldnames

def compare(a, op, b):
    # a: value from row, b: parsed literal (str/int/float)
    # Try to compare numbers if both are numeric-like
    if a is None:
        return False
    # convert a to number if possible
    a_val = a
    if isinstance(b, (int, float)):
        try:
            a_val = float(a)
        except Exception:
            return False
    if op == '=':
        return a_val == b
    if op == '!=':
        return a_val != b
    if op == '>':
        return a_val > b
    if op == '<':
        return a_val < b
    if op == '>=':
        return a_val >= b
    if op == '<=':
        return a_val <= b
    raise EngineError(f"Unsupported operator: {op}")

def execute_query(sql, csv_dir='.'):
    """
    sql: raw SQL string.
    csv_dir: directory to look up CSV files.
    Returns: list of rows (dict) or aggregation result.
    """
    q = parse(sql)
    table_name = q['from']
    # allow user to pass either exact filename or name without .csv
    candidates = [table_name, table_name + '.csv']
    csv_path = None
    for cand in candidates:
        p = os.path.join(csv_dir, cand)
        if os.path.exists(p):
            csv_path = p
            break
    if not csv_path:
        raise EngineError(f"Table/csv not found: looked for {candidates} in {csv_dir}")

    rows, fieldnames = load_csv_to_table(csv_path)

    # validate where column if present
    where = q['where']
    if where:
        col = where['col']
        if col not in fieldnames:
            raise EngineError(f"WHERE references unknown column: {col}")
        # filter
        filtered = []
        for r in rows:
            if compare(r.get(col), where['op'], where['val']):
                filtered.append(r)
    else:
        filtered = rows

    # handle aggregation
    sel = q['select']
    if isinstance(sel, dict) and sel.get('agg') == 'COUNT':
        if sel['col'] == '*':
            result = len(filtered)
        else:
            # count non-null values in that column
            col = sel['col']
            if col not in fieldnames:
                raise EngineError(f"COUNT references unknown column: {col}")
            cnt = sum(1 for r in filtered if r.get(col) is not None)
            result = cnt
        # return as special aggregator result
        return {'__aggregate__': True, 'agg': f"COUNT({sel['col']})", 'value': result}

    # projection
    if sel == ['*']:
        # return filtered rows as-is
        return {'__aggregate__': False, 'cols': fieldnames, 'rows': filtered}

    # list of columns
    out_cols = []
    for c in sel:
        if c not in fieldnames:
            raise EngineError(f"SELECT references unknown column: {c}")
        out_cols.append(c)
    projected = []
    for r in filtered:
        projected.append({c: r.get(c) for c in out_cols})
    return {'__aggregate__': False, 'cols': out_cols, 'rows': projected}
