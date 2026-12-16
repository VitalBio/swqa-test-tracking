"""
Charts made from SQL queries (see sqldata.py), and the Simple form that writes the SQL.

A query chart is a block {"type": "sql", "sql": "...", "show": "pie|bars|days|table|auto",
"simple": {...form…} or None, "color_by": column, "unit": "runs"}. How its result is drawn:

    label, n              → pie or bars          (n = the last number column)
    label, series, n      → stacked bars
    day, [series,] n      → per day              (day = YYYY-MM-DD)
    anything else         → a table

Columns starting with "_" are hidden. A "_rows" column ("tab:row,tab:row…", e.g.
GROUP_CONCAT(_tab || ':' || _row)) makes slices and bars clickable; tables are clickable
when they have _tab and _row. "<column> link" / "<x>_link" columns turn the matching
column into links.
"""

import re

from data import sqldata

SHOW = [("pie", "Pie"), ("bars", "Bars"), ("table", "Table"), ("days", "Per day")]
STAT_SHOW = [("stat_pct", "Percent of all"), ("stat", "Number"), ("stat_split", "Breakdown")]
# Only where: a column, one of these, and what to compare with (a list for any/none)
OPS = [("any", "is any of"), ("none", "is none of"), ("contains", "contains"),
       ("not contains", "doesn't contain"), ("is empty", "is empty"), ("is not empty", "is not empty"),
       (">", "is more than / after"), ("<", "is less than / before"), ("last", "is in the last … days")]
NO_VALUE = ("is empty", "is not empty")
LIST_OPS = ("any", "none")

def as_list(val):
    """A filter's values: older charts saved one value as text."""
    if isinstance(val, (list, tuple)):
        return [str(v) for v in val]
    return [] if val in (None, "") else [str(val)]

def filter_sql(col, op, val):
    """One "Only where" condition as SQL, or None if it isn't filled in yet."""
    c = sqldata.ident(col)
    if op in ("is", "is not"):                      # saved before 3.3.0
        op, val = ("any" if op == "is" else "none"), as_list(val)
    if op in LIST_OPS:
        vals = as_list(val)
        if not vals:
            return None
        has = f"HAS_ANY({c}, {', '.join(lit(v) for v in vals)})"
        return has if op == "any" else f"NOT {has}"
    if op in ("contains", "not contains"):
        if not str(val or "").strip():
            return None
        like = f"{c} LIKE {lit('%' + str(val).strip() + '%')}"
        return like if op == "contains" else f"({c} IS NULL OR NOT {like})"
    if op == "is empty":
        return f"({c} IS NULL OR TRIM({c}) = '')"
    if op == "is not empty":
        return f"({c} IS NOT NULL AND TRIM({c}) != '')"
    text = str(val or "").strip()
    if not text:
        return None
    if op == "last":
        days = int(float(text)) if is_number(text) else None
        return None if days is None else f"{c} >= date('now', 'localtime', '-{days} days')"
    if op in (">", "<"):
        if is_number(text):
            return f"(TRIM({c}) != '' AND CAST({c} AS REAL) {op} {text})"
        return f"(TRIM({c}) != '' AND {c} {op} {lit(text)})"
    return None

# what the Simple form can count: key → (label, table for "follow dates", table for all dates,
#                                         date column, kind)
SOURCES = {
    "runs":        ("Runs", "runs", "runs", "run_date", "runs"),
    "issues":      ("Issues (a repeated issue counts once)", "issues", "all_issues", None, "runs"),
    "resolutions": ("Failed issues, resolved or not", "resolutions", "resolutions", None, "runs"),
    "bugs":        ("Bugs", "bugs", "bugs", "created", "bugs"),
}
HIDDEN_COLUMNS = {"_tab", "_row", "tracker", "status_class", "failed", "repeats"}


def sources(db):
    """[(key, label)] for the Simple form's "Count" menu: the views, then each tab."""
    out = [(k, v[0]) for k, v in SOURCES.items() if db.conn.execute(
        f"SELECT COUNT(*) FROM {sqldata.ident(v[1])}").fetchone()[0]]
    return out + [("tab:" + t, f"Rows of {t}") for t in db.tables]

def table_for(spec):
    src = spec.get("source", "runs")
    if src.startswith("tab:"):
        return src[4:]
    s = SOURCES[src]
    return s[1] if spec.get("dates", "follow") != "ignore" else s[2]

def friendly(col):
    """Column names as people say them: run_date → Run date."""
    if col.startswith("_"):
        return col
    if re.fullmatch(r"[a-z_]+", col):
        return col.replace("_", " ").capitalize()
    return col

def columns_for(db, spec):
    cols = db.columns_of(table_for(spec))
    return [c for c in cols if not c.startswith("_") and not c.endswith(" link") and not c.endswith("_link")
            and c not in HIDDEN_COLUMNS]

def date_columns(db, spec):
    src = spec.get("source", "runs")
    if src == "runs":
        return ["run_date"]
    if src == "bugs":
        return ["created", "done"]
    if src == "resolutions":
        return ["first_date", "resolved_date"]
    if src == "issues":
        return ["run_date"]
    from data import store
    tab = next((t for t in db.data["tabs"] if t["title"] == src[4:]), None)
    return [c["name"].strip() for c in tab["columns"] if c["kind"] == "date"] if tab else []

def lit(v):
    return "'" + str(v).replace("'", "''") + "'"


def to_sql(spec, db):
    """SQL for a Simple form spec."""
    q = sqldata.ident
    table = table_for(spec)
    src = spec.get("source", "runs")
    where, cond = [], []          # cond: what a "percent of all" stat counts (where: the "all")
    if src in ("runs", "issues", "resolutions"):
        trackers = spec.get("trackers") or []
        if trackers:
            where.append(f"tracker IN ({', '.join(lit(t) for t in trackers)})")
    if src in ("runs", "issues") and spec.get("only_failed"):
        cond.append("failed = 1")
    if src == "bugs" and spec.get("product") in ("VitalOne", "Viking"):
        where.append(f"product = {lit(spec['product'])}")
    # dates: issues and resolutions follow the dashboard's dates by their table; runs by
    # run date; bugs by created date (or done date); other tabs by their first date column
    dates, dcol = spec.get("dates", "follow"), None
    if dates == "follow" and src not in ("issues", "resolutions"):
        dcol = (date_columns(db, spec) or [None])[0]
    elif dates not in ("follow", "ignore"):
        dcol = dates
    if dcol:
        where.append(f"{q(dcol)} BETWEEN :start AND :end")
    own = [filter_sql(*(list(f) + [None, None])[:3]) for f in spec.get("filters") or [] if f and f[0]]
    own = [x for x in own if x]
    if len(own) > 1 and spec.get("match") == "any":     # Match: any of these
        own = ["(" + "\n       OR ".join(own) + ")"]
    cond += own
    show = spec.get("show", "pie")
    if show == "stat_pct":          # a tile: how many match, out of all
        match = " AND ".join(cond) or "1"
        sql = (f"SELECT SUM(CASE WHEN {match} THEN 1 ELSE 0 END) AS n,\n       COUNT(*) AS total\n"
               f"FROM {q(table)}")
        return sql + ("\nWHERE " + "\n  AND ".join(where) if where else "")
    where += cond
    if show == "stat":              # a tile: one number
        sql = f"SELECT COUNT(*) AS n\nFROM {q(table)}"
        return sql + ("\nWHERE " + "\n  AND ".join(where) if where else "")
    rows_ref = "GROUP_CONCAT(_tab || ':' || _row) AS _rows"

    if show == "table":
        cols = spec.get("columns") or columns_for(db, spec)[:6]
        links = [c for c in db.columns_of(table) if c.endswith(" link") or c.endswith("_link")]
        sel = ", ".join(q(c) for c in cols + [l for l in links if any(l.startswith(c) or
                        l == re.sub(r"_(name|number)$", "", c) + "_link" for c in cols)])
        order = (date_columns(db, spec) or [None])[0]
        sql = f"SELECT {sel}, _tab, _row\nFROM {q(table)}"
        if where:
            sql += "\nWHERE " + "\n  AND ".join(where)
        if order:
            sql += f"\nORDER BY {q(order)} DESC"
        return sql

    # blanks: hidden (left out), or counted under a name ("Unassigned", "(blank)"…)
    show_blanks, blank = blanks_of(spec)

    def value(col, name=blank):
        return f"COALESCE(NULLIF({q(col)}, ''), {lit(name)})" if show_blanks else q(col)

    def not_blank(col):
        return f"{q(col)} IS NOT NULL AND {q(col)} != ''"

    if show == "days":
        group = spec.get("date_column") or (date_columns(db, spec) or ["run_date"])[0]
        where.append(f"{q(group)} IS NOT NULL")
        series = spec.get("series")
        if series and not show_blanks:
            where.append(not_blank(series))
        sel = f"{q(group)} AS day" + (f", {value(series)} AS series" if series else "")
        grp = "day" + (", series" if series else "")
        sql = f"SELECT {sel},\n       COUNT(*) AS n,\n       {rows_ref}\nFROM {q(table)}"
        sql += "\nWHERE " + "\n  AND ".join(where)
        return sql + f"\nGROUP BY {grp}\nORDER BY day"

    group = spec.get("group") or (columns_for(db, spec) or ["status"])[0]
    series = spec.get("series") if show == "bars" else None
    if not show_blanks:
        where += [not_blank(c) for c in (group, series) if c]
    # the split column's blanks get their own name: they're a different column's blanks
    sel = f"{value(group)} AS label" + (f", {value(series, series_blank_of(spec))} AS series" if series else "")
    grp = "label" + (", series" if series else "")
    sql = f"SELECT {sel},\n       COUNT(*) AS n,\n       {rows_ref}\nFROM {q(table)}"
    if where:
        sql += "\nWHERE " + "\n  AND ".join(where)
    return sql + f"\nGROUP BY {grp}\nORDER BY n DESC"


def suggested_blank_name(col):
    """What to call blank cells: "Unassigned" for people columns, "No status" for statuses…"""
    low = (col or "").lower()
    if "status" in low:                    # before "qa ": "QA Testing Status" is a status
        return "No status"
    if any(w in low for w in ("assign", "owner", "tester", "qa ")):
        return "Unassigned"
    return "(blank)"

def blanks_of(spec):
    """(show blanks?, their name). Pies used to hide blanks and bars to show them,
    so charts saved before this setting existed keep doing that."""
    show = spec.get("show_blanks")
    if show is None:
        show = spec.get("show", "pie") != "pie"
    name = (spec.get("blank_label") or "").strip() or suggested_blank_name(
        spec.get("series") if spec.get("show") == "days" else spec.get("group"))
    return bool(show), name


def series_blank_of(spec):
    """What blank cells of the Split by column are called (bars), e.g. "No status": not
    the same blanks as the Group by column's, so not the same name unless you say so."""
    return (spec.get("series_blank_label") or "").strip() or suggested_blank_name(spec.get("series"))


def unit_for(spec):
    src = spec.get("source", "runs")
    return {"runs": "runs", "issues": "issues", "resolutions": "issues", "bugs": "bugs"}.get(src, "rows")

def default_title(spec, db=None):
    src = spec.get("source", "runs")
    what = {"runs": "Runs", "issues": "Issues", "resolutions": "Failed issues", "bugs": "Bugs"}.get(
        src, src[4:] if src.startswith("tab:") else "Rows")
    show = spec.get("show", "pie")
    if show == "table":
        return what
    if show == "days":
        return f"{what} per day"
    by = friendly(spec.get("group") or "")
    return f"{what} by {by.lower() if by.islower() or '_' in (spec.get('group') or '') else by}" if by else what


# ── results → shape ───────────────────────────────────────────────────────────

_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)

def tidy_blanks(b, rows, idxs):
    """Blank cells in a query written by hand: renamed (Blanks box), or left out when
    "Show blanks" is unticked. Charts saved before the box applied to them are untouched."""
    if b.get("simple") is not None or ("show_blanks" not in b and not b.get("blank_label")):
        return rows
    show, name = b.get("show_blanks", True), (b.get("blank_label") or "").strip() or "(blank)"
    out = []
    for r in rows:
        r = list(r)
        blank = [i for i in idxs if i is not None and r[i] in (None, "")]
        if blank and not show:
            continue
        for i in blank:
            r[i] = name
        out.append(r)
    return out


def shape(cols, rows, show="auto"):
    """How to draw a result: ("pie"|"bars"|"days"|"table", label i, series i or None, value i)."""
    vis = [i for i, c in enumerate(cols) if not c.startswith("_")]
    num = [i for i in vis if rows and all(is_number(r[i]) or r[i] is None for r in rows)]
    value = num[-1] if num else None
    others = [i for i in vis if i != value]
    can_count = value is not None and 1 <= len(others) <= 2
    if show == "table" or not can_count:
        return "table", None, None, None
    label, series = others[0], (others[1] if len(others) == 2 else None)
    is_day = rows and all(r[label] is None or (isinstance(r[label], str) and _DAY.match(r[label])) for r in rows)
    if show == "days" or (show == "auto" and is_day):
        return ("days", label, series, value) if is_day else ("table", None, None, None)
    if show == "pie" and series is None:
        return "pie", label, None, value
    if show == "auto":
        return ("pie" if series is None and len(rows) <= 8 else "bars"), label, series, value
    return "bars", label, series, value


# ── dashboard tiles ───────────────────────────────────────────────────────────

def _num(v):
    return f"{v:.1f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)

def tile_stat(cols, rows, label=""):
    """(big text, small text, slices) for a tile from a query's result:
    label, n (one row per value, like a pie) → total / "24 N/A · 8 PASS" / [(value, n)…], drawn as the bar;
    n, total → "15%" / "14 of 91 <label>";  n → "14" / label;  anything else as written."""
    vis = [i for i, c in enumerate(cols) if not c.startswith("_")]
    if not rows:
        return "0", label, None
    first = [rows[0][i] for i in vis]
    if len(first) >= 2 and not is_number(first[0]) and is_number(first[-1]) and (
            len(rows) > 1 or "label" in [cols[i].lower() for i in vis]):
        slices = [(str(r[vis[0]]) if r[vis[0]] not in (None, "") else "(blank)", r[vis[-1]] or 0) for r in rows]
        slices = [x for x in slices if x[1]]
        total = sum(n for _, n in slices)
        parts = " · ".join(f"{_num(n)} {v}" for v, n in slices[:4]) + (" · …" if len(slices) > 4 else "")
        return _num(total), (f"{label} · " if label else "") + parts, slices
    if len(first) >= 2 and is_number(first[0]) and is_number(first[1]):
        n, total = first[0] or 0, first[1] or 0
        pct = round(100 * n / total) if total else 0
        return f"{pct}%", f"{_num(n)} of {_num(total)}" + (f" {label}" if label else ""), None
    if not first:
        return "—", label, None
    big = "—" if first[0] is None else _num(first[0])
    small = label if len(first) < 2 or first[1] is None else str(first[1])
    return big, small, None


def color_column(sql, simple=None):
    """Which column a tile's breakdown is by (for its colors): the Simple form's group, or
    the column a hand-written query names as `label`."""
    if simple and simple.get("group"):
        return simple["group"]
    m = re.search(r'\bSELECT\s+(.*?)\bAS\s+label\b', sql or "", re.I | re.S)
    q = re.search(r'"([^"]+)"', m.group(1)) if m else None
    if q:
        return q.group(1)
    bare = re.fullmatch(r'\s*([A-Za-z_]\w*)\s*', m.group(1)) if m else None
    return bare.group(1) if bare else "label"
