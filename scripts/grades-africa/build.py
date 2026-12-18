import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
data = json.loads((root / 'scripts/grades-africa/extracted.json').read_text(encoding='utf-8-sig'))
airports = json.loads((root / 'public/data/airports.json').read_text(encoding='utf-8'))
by_icao = {}
for airport in airports:
    if airport.get('icao') and airport.get('iata'):
        by_icao.setdefault(airport['icao'], []).append(airport['iata'])
result = {}
for icao, row in data.items():
    if len(by_icao.get(icao, [])) != 1:
        continue
    item = {
        'plannedGrade': row['grade'],
        'system': 'ICAO aerodrome reference code',
        'note': 'AFI regional planning requirement; not confirmation of current certification.' + (' ' + row['note'] if row.get('note') else ''),
        'noteZh': 'AFI 区域规划要求，不代表现行认证等级。' + (' ' + row['note'] if row.get('note') else ''),
        'sources': [{'title': 'ICAO AFI eANP Volume II, October 2026, Table AOP II-1', 'url': f'https://www.icao.int/ru/filebrowser/download/166346?fid=166346#page={row["page"]}'}],
        'verified': '2026-12-18',
    }
    if row.get('approaches'):
        item['plannedApproaches'] = row['approaches']
    result[by_icao[icao][0]] = item
(root / 'public/data/grades-africa.json').write_text(json.dumps(dict(sorted(result.items())), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'{len(result)} matched; {len(data) - len(result)} unmatched or ambiguous')
