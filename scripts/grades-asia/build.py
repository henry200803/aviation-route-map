"""Compile ICAO APAC regional planning facts, retaining their specific scope."""

import argparse
import csv
import json
from pathlib import Path
import re
from collections import defaultdict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLIC = ROOT / 'public' / 'data'
CSV = HERE / 'apac-2026-10.csv'
OUTPUT = PUBLIC / 'grades-asia.json'
PLAN = ('https://www.icao.int/sites/default/files/APAC/APAC-ANP/'
        'APAC-new-eANP-Vol-II_October-2026.pdf')
LOK_SABHA = ('https://eparlib.sansad.in/bitstream/123456789/2989605/1/'
             'lsd_18_IV_06-02-2025.pdf#page=454')
AAI = 'https://www.aai.aero/hi/node/'
INDIA = {
    'JGA': ('4C', 'AAI · Jamnagar Civil Enclave', AAI + '92448'),
    'JLR': ('4C', 'AAI · Jabalpur', AAI + '77724'),
    'KLH': ('3C', 'AAI · Kolhapur', AAI + '92436'),
    'JLG': ('3C', 'Lok Sabha · 6 Feb 2025 · Q. 537', LOK_SABHA),
    'NDC': ('3C', 'Lok Sabha · 6 Feb 2025 · Q. 537', LOK_SABHA),
}

# The codes were retained by replacement airports, while the ANP rows
# explicitly name the older sites (Luogang, Wujiaba and Liuting).
SUPERSEDED = {'ZSOF', 'ZPPP', 'ZSQD'}
KINDS = {'PA1', 'PA2', 'PA3', 'NPA', 'NINST'}


def read_rows():
    rows = defaultdict(list)
    with CSV.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            code = row['icao']
            if not re.fullmatch('[A-Z]{4}', code) or not 15 <= int(row['page']) <= 39:
                raise ValueError(row)
            if row['grade'] and not re.fullmatch('[1-4][A-F]', row['grade']):
                raise ValueError(row)
            if row['approach'] and row['approach'] not in KINDS:
                raise ValueError(row)
            if any(r['end'] == row['end'] for r in rows[code]):
                raise ValueError('Duplicate planning direction ' + str(row))
            rows[code].append(row)
    return rows


def build():
    data = json.loads((PUBLIC / 'airports.json').read_bytes())
    index = defaultdict(list)
    for site in data:
        index[site['icao']].append(site)
    output = {}
    for code, records in read_rows().items():
        if code in SUPERSEDED or len(index[code]) != 1:
            continue
        site = index[code][0]
        # The United States and Canada are outside this chapter's own
        # region. Their coordination rows are not authoritative local sources.
        if site['country'] in ('US', 'CA'):
            continue
        by_end = {row['end']: row for row in records}
        matched = []
        approaches = []
        for strip in site['runways']:
            ids = strip['ends'].split('/')
            explicit = {}
            for end in ids:
                row = by_end.get(end)
                if not end or not row:
                    continue
                if row['approach']:
                    approaches.append({'end': end, 'category': row['approach']})
                if row['grade']:
                    explicit[end] = row['grade']
            if not explicit:
                continue
            if len(set(explicit.values())) == 1 and all(x in by_end for x in ids):
                matched.append({'ends': strip['ends'], 'grade': next(iter(explicit.values()))})
            else:
                matched.extend({'ends': end, 'grade': grade} for end, grade in explicit.items())
        grades = {r['grade'] for r in records if r['grade']}
        if not grades:
            continue
        # Do not promote a single named, now-unmatched strip to airport level.
        # A separate regional reference is retained when the source gives no
        # runway identifier at all.
        if not matched and any(r['end'] for r in records):
            continue
        selected = max((r['grade'] for r in matched), default=max(grades))
        pages = sorted({int(r['page']) for r in records})
        display = {
            'grade': selected,
            'system': 'ICAO APAC eANP',
            'note': ('Regional plan, October 2026. Runway codes and approach types '
                     'are planning references, not current certification or operating minima.'),
            'noteZh': 'ICAO 亚太区 2026 年 10 月规划。跑道基准代码与进近类型仅为规划参考，不能用于判断当前认证或运行最低标准。',
            'sources': [
                {'title': f'ICAO APAC ANP II · October 2026 · AOP II-1 · p. {n}',
                 'url': f'{PLAN}#page={n}'} for n in pages
            ],
            'verified': '2026-12-18',
        }
        if matched:
            display['runwayReferences'] = matched
        if approaches:
            display['plannedApproaches'] = approaches
        output[site['iata']] = display
    for iata, (grade, title, url) in INDIA.items():
        if not any(a['iata'] == iata and a['country'] == 'IN' for a in data):
            raise ValueError('India airport code mismatch: ' + iata)
        output[iata] = {
            'grade': grade,
            'system': 'Airport reference code · India',
            'sources': [{'title': title, 'url': url}],
            'verified': '2026-12-18',
        }
        if url == LOK_SABHA:
            output[iata].update(
                note='Reference code reported to the Indian parliament on 6 February 2025.',
                noteZh='按印度议会 2025 年 2 月 6 日公布的机场基准代码。',
            )
        if iata == 'KLH':
            output[iata]['sources'].append(
                {'title': 'Lok Sabha · 6 Feb 2025 · Q. 537', 'url': LOK_SABHA})
    return dict(sorted(output.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    items = build()
    expected = {'SYD': '4F', 'MEL': '4F', 'SIN': '4F', 'NRT': '4F', 'HND': '4E',
                'ICN': '4F', 'HKG': '4F', 'DEL': '4F', 'AKL': '4E'}
    for key, grade in expected.items():
        if items.get(key, {}).get('grade') != grade:
            raise ValueError(f'Unexpected regional plan code for {key}')
    if {x['end'] for x in items['SYD']['plannedApproaches']} != {'16L', '16R', '34L', '34R', '07', '25'}:
        raise ValueError('Sydney planning directions drifted')
    if sorted(r['grade'] for r in items['MEL']['runwayReferences']) != ['4E', '4F']:
        raise ValueError('Melbourne planning references drifted')
    if args.check:
        if items != json.loads(OUTPUT.read_bytes()):
            raise ValueError('Stale grades-asia.json')
    else:
        OUTPUT.write_text(json.dumps(items, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(len(items), 'airports,', sum(len(x.get('runwayReferences', [])) for x in items.values()),
          'references,', sum(len(x.get('plannedApproaches', [])) for x in items.values()),
          'planned directions')


if __name__ == '__main__':
    main()
