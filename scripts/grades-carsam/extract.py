"""Extract ICAO CAR/SAM RANP table AOP II-1 into IATA-keyed planning codes."""
import collections
import datetime
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
URL = 'https://www.icao.int/sites/default/files/GREPECAS/CARSAM%20RANP/aop-ii-1.txt'
PAGE = 'https://www.icao.int/grepecas/carsam-ranp/tabla-aop-ii-1'

def main():
    source = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '.work/grades-carsam/source.json'
    data = json.loads(source.read_text(encoding='utf-8-sig'))
    assert data['id'] == 'AOP II-1'
    assert next(c for c in data['columns'] if c['key'] == 'referenceCode')['format'] == 'per-runway'
    airports = json.loads((ROOT / 'public/data/airports.json').read_text(encoding='utf-8'))
    lookup = collections.defaultdict(list)
    for airport in airports:
        if airport.get('icao') and airport.get('iata'):
            lookup[airport['icao']].append(airport['iata'])
    output = {}
    skipped = []
    for row in data['rows']:
        if row['type'] != 'row':
            continue
        cells = row['cells']
        icao, codes, runways = cells[0], cells[4], cells[5]
        if len(lookup[icao]) != 1 or not codes or any(not re.fullmatch(r'[1-4][A-F]', c) for c in codes):
            skipped.append(icao)
            continue
        iata = lookup[icao][0]
        if iata in output:
            raise ValueError(f'Duplicate IATA: {iata}')
        highest = max(codes, key=lambda c: (int(c[0]), c[1]))
        runway_text = [('/'.join(r) if isinstance(r, list) else str(r)) for r in runways]
        if len(codes) == len(runway_text):
            details = '; '.join(f'{r}: {c}' for r, c in zip(runway_text, codes))
        else:
            details = f"codes {', '.join(codes)}; runways {', '.join(runway_text)} (source lists different counts)"
        approaches = []
        types = cells[6]
        aligned = (len(runways) == len(types) and all(
            isinstance(ends, list) and isinstance(kinds, list) and len(ends) == len(kinds)
            for ends, kinds in zip(runways, types)))
        if aligned:
            for ends, kinds in zip(runways, types):
                for end, kind in zip(ends, kinds):
                    if not re.fullmatch(r'\d{2}[LCR]?', end) or kind not in {'PA', 'PA1', 'PA2', 'PA3', 'NPA', 'NINST'}:
                        aligned = False
                        break
                    approaches.append({'end': end, 'category': kind})
        output[iata] = {
            'plannedGrade': highest,
            'system': 'ICAO aerodrome reference code',
            'note': f'CAR/SAM RANP requirements and capacity assessment, {icao}; per-runway reference codes: {details}. Highest listed complete code shown; not a current operating authorization.',
            'noteZh': f'ICAO CAR/SAM 地区航行计划需求及容量评估，{icao}；跑道参考代码：{details}。显示表中最高完整代码，不代表现行运行许可。',
            'sources': [{'title': 'ICAO CAR/SAM RANP Table AOP II-1', 'url': PAGE}, {'title': 'ICAO Table AOP II-1 data', 'url': URL}],
            'verified': datetime.date.today().isoformat(),
        }
        if aligned and approaches:
            output[iata]['plannedApproaches'] = approaches
    target = ROOT / 'public/data/grades-carsam.json'
    target.write_text(json.dumps(dict(sorted(output.items())), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {len(output)} airports; skipped {len(skipped)}: {", ".join(skipped)}')

if __name__ == '__main__':
    main()
