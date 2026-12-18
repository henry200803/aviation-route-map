"""Extract unambiguous ICAO regional planning requirements (not operational status)."""
import collections, datetime, json, re, sys
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
URL = 'https://www.icao.int/sites/default/files/EURNAT/Documents/EUR%20and%20Nat%20Docs/EUR%20Documents/_eANP%20EUR%20Doc7754/Doc-7754-EUR-eANP-Vol-II_October-2026.pdf'
TITLE = 'ICAO EUR eANP Volume II, October 2026, Table AOP II-1'
pdf = pymupdf.open(sys.argv[1])
if len(pdf) != 154 or 'October 2026' not in pdf[0].get_text():
    raise ValueError('Expected the 154-page October 2026 EUR eANP Volume II')
airports = json.loads((ROOT / 'public/data/airports.json').read_text(encoding='utf-8'))
by_icao = collections.defaultdict(list)
for airport in airports:
    if airport.get('icao') and airport.get('iata'):
        by_icao[airport['icao']].append(airport['iata'])
rows = collections.defaultdict(set)
approaches = collections.defaultdict(list)
invalid_approaches = set()
boundary_airports = set()
current = None
for page in pdf[18:56]:
    current = None
    tables = page.find_tables().tables
    if len(tables) != 1 or tables[0].col_count not in (6, 7, 8):
        raise ValueError(f'Unexpected table on page {page.number + 1}')
    for row in tables[0].extract():
        name = row[0] or ''
        match = re.search(r'\b([A-Z]{4})\s+(?:RS|RNS|AS|ANS)\b', name)
        if match:
            current = match.group(1)
        elif name.strip():
            current = None
        rc = (row[-4] or '').strip()
        if current and rc:
            rows[current].update(rc.split())
        if current:
            ends = (row[-3] or '').split()
            kinds = [kind.replace('-', '') for kind in (row[-2] or '').split()]
            if ends or kinds:
                if (len(ends) != len(kinds) or not all(re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?', end) for end in ends) or not all(kind in ('PA1', 'PA2', 'PA3', 'NPA', 'NINST') for kind in kinds)):
                    invalid_approaches.add(current)
                else:
                    approaches[current].extend(zip(ends, kinds))
    if current:
        boundary_airports.add(current)
result = {}
for icao, codes in rows.items():
    if icao in boundary_airports or len(codes) != 1 or len(by_icao[icao]) != 1:
        continue
    code = next(iter(codes))
    if not re.fullmatch(r'[1-4][A-F]', code):
        continue
    iata = by_icao[icao][0]
    result[iata] = {'plannedGrade': code, 'system': 'ICAO EUR eANP planning requirement', 'sources': [{'title': TITLE, 'url': URL}], 'verified': '2026-12-18'}
    pairs = approaches[icao]
    if pairs and icao not in invalid_approaches and len({end for end, _ in pairs}) == len(pairs):
        result[iata]['plannedApproaches'] = [{'end': end, 'category': kind} for end, kind in pairs]
output = ROOT / 'public/data/grades-europe.json'
output.write_text(json.dumps(dict(sorted(result.items())), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'{len(result)} unambiguous mapped aerodromes; {len(rows)} ICAO entries with RC cells')
