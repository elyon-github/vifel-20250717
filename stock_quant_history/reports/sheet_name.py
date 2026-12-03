import re


def safe_sheet_name(workbook, name):
    """Excel-safe, unique sheet name for an owner.

    Excel/xlsxwriter refuse a name that is longer than 31 chars, has any of
    [ ] : * ? / \\ , or starts/ends with an apostrophe (12-03: owner
    "MAGIC 5 INDUSTRY, D'" stopped Pallet Monitoring; same as the 11-24
    Client Summary error). Names are also case-insensitive unique, so a
    cleaned/truncated name that clashes gets " (2)", " (3)"...
    """
    base = re.sub(r"[\[\]:*?/\\]", " ", name or '')
    base = base[:31].strip("' ") or 'Unknown'
    used = {ws.name.lower() for ws in workbook.worksheets()}
    candidate, n = base, 2
    while candidate.lower() in used:
        suffix = ' (%d)' % n
        candidate = base[:31 - len(suffix)].rstrip("' ") + suffix
        n += 1
    return candidate
