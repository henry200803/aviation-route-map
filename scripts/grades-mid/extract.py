import pymupdf, re, json
from pathlib import Path

url = 'https://www.icao.int/sites/default/files/MID/MeetingDocs/2026/MIDAMC%20Workshop%20%26%20MIDAMC%20STG%2011/%20MIDAMC%20STG%2011%20-%20Documentation/WP3.pdf'
d = pymupdf.open('.work/grades-mid/wp3.pdf')
t = '\n'.join(d[i].get_text() for i in range(17, 24))
a = json.loads(Path('public/data/airports.json').read_text(encoding='utf-8'))
by = {x['icao']: x for x in a if x.get('icao') and x.get('iata')}
matches = list(re.finditer(r'\(([A-Z]{4})\s*\)', t))
result = {}
for i, m in enumerate(matches):
    code = m.group(1)
    block = t[m.end():matches[i+1].start() if i+1 < len(matches) else len(t)]
    grades = re.findall(r'(?<!\w)([1-4][A-F])(?!\w)', block)
    if code not in by or not grades:
        continue
    s = re.search(r'\b(?:RS|RNS|AS|ANS)\b(.*)', block, re.S)
    if not s:
        continue
    cells = s.group(1)[re.search(r'(?<!\w)[1-4][A-F](?!\w)', s.group(1)).start():]
    ends = re.findall(r'(?m)^[ \t]*(0[1-9]|[12]\d|3[0-6])[ \t]*([LCR]?)[ \t]*$', cells)
    cats = re.findall(r'(?m)^[ \t]*(NINST|NPA|PA[ \t]*[123])[ \t]*$', cells)
    ends = [''.join(x) for x in ends]
    cats = [x.replace(' ', '') for x in cats]
    valid = {e for r in by[code].get('runways', []) for e in r.get('ends', '').split('/')}
    obj = {'plannedGrade': max(grades, key=lambda x: (int(x[0]), x[1])), 'system': 'ICAO MID ANP Vol II AOP II-1 (planning requirements)', 'sources': [{'title': 'ICAO MID ANP Volume II, Table AOP II-1 (August 2017), reproduced in MIDAMC STG/11-WP/3', 'url': url}], 'verified': '2026-12-18'}
    if len(ends) == len(cats) and ends and len(set(ends)) == len(ends):
        approaches = [{'end': e, 'category': c} for e, c in zip(ends, cats) if e in valid]
        if approaches:
            obj['plannedApproaches'] = approaches
    result[by[code]['iata']] = obj
Path('public/data/grades-mid.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('matched', len(result), 'approach airports', sum('plannedApproaches' in x for x in result.values()))
print([(k, v['plannedGrade'], len(v.get('plannedApproaches', []))) for k, v in result.items()])
