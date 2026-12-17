"""Compare the r8 facade manifest with the two anonymous samples. Python 3.10+, offline."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'docs/MIX8.md'
STREETS = {'west': '中央通り西', 'east': '中央通り東', 'gate': '電気街口', 'junk': 'ジャンク入口'}
USES = {'hobby': 'ホビー', 'game': '遊技', 'electronics': '電気', 'food': '飲食',
        'maid': 'メイド', 'discount': 'ディスカウント', 'other': 'その他',
        'vacant': '空き明記', 'unknown': '業種不明'}
COUNTED = {'display', 'preserved'}
SKIP = {'return': '角の折り返し', 'service': '共用面・壁・設備', 'stairs': '階段のみ', 'shutter': 'シャッター'}


def load(relative):
    return json.loads((ROOT / relative).read_bytes())


def sample(path):
    data = load(path)
    rows = data['rows']
    rejected = {row['id'] for row in data.get('excluded_candidates', [])}
    if len({row['id'] for row in rows} - rejected) != len(rows):
        raise ValueError(f'{path}: duplicate survey ID')
    for row in rows:
        if (row['district'] not in STREETS or row['use'] not in USES or
                row['level'] not in ('ground', 'upper', 'unknown') or
                row['source'] not in data['sources'] or
                any(key not in data['sources'] for key in row.get('corroboration', []))):
            raise ValueError(f"{path}: invalid entry {row['id']}")
    uses = Counter(row['use'] for row in rows)
    if data['totals'] != {'total': len(rows), **{u: uses[u] for u in USES}}:
        raise ValueError(f'{path}: inconsistent sample total')
    return rows


def inventory():
    front = load('art/front8.json')
    if front['sha'] != hashlib.sha256((ROOT / 'art/front8.bin').read_bytes()).hexdigest():
        raise ValueError('Mismatched front8.bin and front8.json')
    venues = {r['id']: r['genre'] for r in load('art/city.json')['venues']}
    seen, doors, counts, outlets = set(), set(), Counter(), []
    locations = set()
    for edge in front['streets']:
        key = edge['building'], edge['edge']
        if key in seen or edge['district'] not in (*STREETS, 'hall'):
            raise ValueError(f'Invalid or duplicated facade {key}')
        seen.add(key)
        for row in edge['rows']:
            kind = row['status']
            counts[kind] += 1
            if kind in SKIP:
                continue
            if kind not in COUNTED or row['use'] not in USES:
                raise ValueError(f'Unclassified row {key}: {row}')
            if row['floor'] < 1 or row['level'] != ('ground' if row['floor'] == 1 else 'upper'):
                raise ValueError(f'Invalid floor {key}: {row}')
            location = key, row['floor'], row['x']
            if location in locations:
                raise ValueError(f'Duplicated outlet at {location}')
            locations.add(location)
            if kind == 'preserved':
                building = edge['building']
                genre = venues[building]
                use = 'electronics' if genre in {'pc', 'parts'} else genre
                if building in doors or not edge['portal'] or use != row['use']:
                    raise ValueError(f'Duplicate or changed retained venue {key}')
                doors.add(building)
            outlets.append(dict(row, district=edge['district'], building=edge['building']))
    if front['stats']['faces'] != len(seen):
        raise ValueError('Unexpected facade count')
    return outlets, counts, len(seen), len(venues)


def select(rows, district=None, level=None):
    return [r for r in rows if (district is None or district == r['district'])
            and (level is None or level == r['level'])]


def share(n, total):
    if not total:
        return '—'
    return f'{n} ({n / total:.1%})' if n else '0'


def table(groups):
    """Use only nonempty categories in the table, keeping their order stable."""
    cols = [u for u in USES if any(r['use'] == u for _, rows in groups for r in rows)]
    lines = ['| 区間・対象 | 計 | ' + ' | '.join(USES[u] for u in cols) + ' |',
             '|---|' + '---:|' * (1 + len(cols))]
    for name, rows in groups:
        counts = Counter(r['use'] for r in rows)
        cells = [share(counts[u], len(rows)) for u in cols]
        lines.append(f'| {name} | {len(rows)} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(lines)


def render():
    observed = sample('tools/survey8.json')
    tenants = sample('tools/gate8.json')
    all_rows, status, edges, venues = inventory()
    model = [r for r in all_rows if r['district'] in STREETS]
    hall = select(all_rows, 'hall')
    known = [r for r in observed if r['level'] != 'unknown']
    above = [r for r in tenants if r['level'] != 'unknown']
    unknown = select(observed, level='unknown')
    cellar = sum((r['floor'] or '').startswith('B') for r in unknown)
    models = len(set(r['building'] for r in all_rows))
    retained = status['preserved']
    shallow = sum(r.get('depth') == 0 for r in all_rows)
    stairs = sum(bool(r.get('stair')) for r in all_rows)
    omitted = '、'.join(label + str(status[k]) for k, label in SKIP.items())
    n_excluded = len(load('tools/survey8.json').get('excluded_candidates', []))
    def floors(group):
        ground = len(select(group, level='ground'))
        return f"1階{share(ground, len(group))}、上階{share(len(group) - ground, len(group))}"

    intro = f"""# 観察した店と街に描いた店　r8

今回の改装面には、**街路4区間で{len(model)}店分、[駅前の大型館](GATE8.md)で{len(hall)}店分**を描いた。店ごとの窓や陳列も含めた数で、プレイヤーが中を歩ける既存店は別に管理している。

資料は2026年12月17日に閲覧。業種の表記は街路の調査表に合わせた。数字は件数、括弧内は各行の合計に対する割合。0は採用した例が0件、—は分母が0件。両方で0件の業種の列は省いた。地上階が不明な資料を1階に割り振っていない。

## 分母の決め方

1. [街路の調査](SURVEY8.md)では候補{len(observed)+n_excluded}件から、取引先限定の事業者と南端の外の喫茶を外し、{len(observed)}店を採用。代わりの店は補充していない。
2. 地上階同士を比べるため、さらに地下のみ{cellar}店、階不明{len(unknown)-cellar}店を取り除いた。資料は**{len(known)}店**で、{floors(known)}。実装は**{len(model)}店分**で、{floors(model)}。
3. 資料には脇道の店も含む。実装では改装した建物の表面に描いた分だけを数えた。区間の端、通りの裏まで含めた範囲、標本の大きさが違うため、現地の空室率や店の総数は推定できない。

## 街路の4区間"""

    def by_area(level=None):
        return table([(label + '・' + tag, select(group, district, level))
                      for district, label in [*STREETS.items(), (None, '4区間計')]
                      for tag, group in [('資料', known), ('実装', model)]])

    sections = [intro, by_area(), '### 1階にも売場がある店', by_area('ground'),
                '### 上階から売場が始まる店', by_area('upper')]
    sections.extend(['## 駅前の大型館だけを分けて比べる',
                     f'資料{len(tenants)}店のうち地下だけの{len(tenants)-len(above)}店を外し、地上{len(above)}店を比較に使った。館内で一つの売場が大きく占める階と、小さな売場が並ぶ階を描き分けた。窓の数や幅は創作。上の街路計には足していない。',
                     table([(label + '・' + tag, select(group, level=level))
                            for level, label in [('ground', '1階'), ('upper', '上階'), (None, '地上計')]
                            for tag, group in [('資料', above), ('実装', hall)]])])
    sections.append(f"""## 創作で補ったところ

- **中央通り西**　大きな遊技場が複数階に続く景色に、小さい物販の間口と上階の飲食店を挟んだ。遊技場は1店で縦に大きく見えるため、店数の比率からは看板の面積を読み取れない。高架西側は部品館の観察を参考に、既存の喫茶の両脇に電気関係の窓を配置した。
- **中央通り東**　路面の端末や電気機器の棚と、大交差点側のまとまった家電売場を描き分けた。二つの接客喫茶が同じ建物の2階、3階に入る例を階別の案内に使った。
- **電気街口**　高架側に細かい部品や趣味の品が並ぶ店先を足し、向かいの大型館とは分けた。既存のディスカウント店も残した。10階の喫茶は、南の範囲外にあるG03から着想した架空の補完。資料では集計対象を外れ、実装では1件に数える。
- **ジャンク入口**　路面では食事の窓口、部品・機器の小売、収集品の陳列が近い。西へ入る脇道のJ05は階不明のため比較表から外れた。上階からの資料は1店だけで、入口での特徴から延長路全体の傾向は判断できない。

## 集計単位と限界

- [生成時の台帳](../art/front8.json)の `streets` は{edges}面。そのうち店舗表示のある{models}棟で、`display` {status['display']}件、`preserved` {retained}件の合計{len(all_rows)}件を数えた。後者は[既存の店](../art/city.json)全{venues}件のうち、対象面にある入口を同じ用途で残した件数。残りは今回の集計の外にある。
- [配置の定義](../tools/frontage8.py)では `*` が同じ売場の続きで、追加の行を作らない。棟164の角を回る展示はまとめて電気の1件、棟418の共用面は0件。集計から外した行は、{omitted}。別支店として描いた上階は業種が同じでも別に数えた。
- 路面展示のうち階段の表現を伴うものは{stairs}件、奥行き0の表示は{shallow}件。階段、階別案内、窓やシャッターの見た目だけで、階の通行可否や空室は判定していない。
- 資料は会員店、催事参加店、Webで売場を特定できた店に偏る。区画ごとの夜間営業、未掲載店、空室率は不明。[追加調査](SURVEY8.md#入口と上階を見分けるための追加調査)の北の例や館内12区画は別の単位なので使っていない。
- [集計コード](../tools/mix8.py)は[街路](../tools/survey8.json)・[大型館](../tools/gate8.json)の資料を別々に読み、生成台帳と描画バイナリのSHA-256の一致、店の位置の重複、既存の入口の重複と業種を検査する。プロジェクト直下で `python tools/mix8.py` を実行すると本表を更新し、`python tools/mix8.py --check` で差分を検出する。""")
    return '\n\n'.join(sections) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='check without rewriting the report')
    args = parser.parse_args()
    report = render()
    if args.check:
        if REPORT.read_text(encoding='utf-8') != report:
            raise SystemExit('Outdated docs/MIX8.md. Run python tools/mix8.py.')
    else:
        REPORT.write_text(report, encoding='utf-8', newline='\n')
    print('docs/MIX8.md OK')
