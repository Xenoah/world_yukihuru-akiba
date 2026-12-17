"""Deterministic Unity r8 overlay, including the exact r7 dependency in an optional folder."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import argparse

ROOT=Path(__file__).resolve().parents[1]


def build(destination):
    if destination.suffix.lower()!='.zip' or ROOT/'Unity' in destination.resolve().parents:
        raise ValueError('Choose a new ZIP outside the project')
    files={}
    for version in (7,8):
        prefix='' if version==8 else 'OptionalR7/'
        listed={}
        for row in (ROOT/f'R{version}.sha256').read_text().splitlines():
            h,k=row.split('  ',1)
            if k.startswith('Unity/Assets/'):listed[k]=h
        folder=ROOT/f'Unity/Assets/Winter{version}'
        source=[folder.with_suffix('.meta'),*(f for f in folder.rglob('*') if f.is_file())]
        assert set(listed)=={f.relative_to(ROOT).as_posix() for f in source}
        for f in source:
            k=f.relative_to(ROOT).as_posix()
            assert '.unity' not in k and not f.is_symlink()
            buf=f.read_bytes()
            assert sha256(buf).hexdigest()==listed[k],k
            files[prefix+k]=buf
    for folder in ('geo/osm','geo/plateau'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix in ('.py','.json','.geojson','.csv','.md','.txt'):
                files[p.relative_to(ROOT).as_posix()]=p.read_bytes()
    for k in ['docs/R8.md','docs/R7.md','docs/WORLD.md','docs/SOURCES.md','docs/OBSERVATIONS.md',
              'docs/PRINT.md','docs/PRINT-FONT.txt','docs/GATE8.md','docs/SURVEY8.md','docs/MIX8.md',
              'docs/STREET8.md','docs/GEOMETRY8.md','tools/gate8.json','tools/survey8.json',
              'preview/vendor/LICENSE','ATTRIBUTION.md','LICENSE.md','tools/verify_release.py']:
        files[k]=(ROOT/k).read_bytes()
    files['START.md']='''# 雪降る秋葉原　r8　Windows PC 用追加データ

AIとつくった冬の電気街。元になる r6.1 の街と r7 の装飾を使います。
Unity 2022.3.22f1、Built-in、Worlds 3.10.7 用です。

1. プロジェクトの外で展開。必要ならこのフォルダーで `python tools/verify_release.py` を実行してください。
2. Unity を閉じてプロジェクトを複製します。既に r7 が入っていれば **OptionalR7 を使わず** 手順3へ進みます。
   r6.1 から始める場合だけ `OptionalR7/Unity/Assets/` 内の Winter7 フォルダーと Winter7.meta を複製先の Assets に追加します。
3. `Unity/Assets/` 内の Winter8 フォルダーと Winter8.meta を複製先の Assets に追加します。過去の同名フォルダーの上書きは避けてください。
4. 複製した街を開き、**Winter → R7** で導入・検査を済ませます。次に **Winter → R8** の Check、Install、Validate の順に進めます。
   手動保存前に、元のID、スポーン、駅、17店、ジャンプ、列車と音、群衆、貼り替えた壁を確認してください。
5. 撤去は **Winter → R8 → Remove from active city** を先に実行。追加フォルダーは撤去後に保存したうえで外します。

[詳しい手順と未検証項目](docs/R8.md)　[観測と実装](docs/MIX8.md)　[出典](ATTRIBUTION.md)　[利用条件](LICENSE.md)

[編集元](https://github.com/Xenoah/world_yukihuru-akiba/tree/vrchat-world-r8/vrchat/snow-r6)
'''.encode()
    files['SHA256SUMS']=''.join(sha256(v).hexdigest()+'  '+k+'\n' for k,v in sorted(files.items())).encode()
    with ZipFile(destination,'x') as z:
        for name,data in sorted(files.items()):
            info=ZipInfo(name,(2026,12,17,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    print(len(files),destination.name,sha256(destination.read_bytes()).hexdigest())


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('destination',type=Path)
    build(cli.parse_args().destination)
