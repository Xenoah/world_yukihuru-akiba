"""Write a deterministic r7 Unity overlay outside the Unity project, preserving prior ZIPs."""
from hashlib import sha256
from pathlib import Path
import argparse
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination',type=Path)
    args=p.parse_args()
    out=args.destination.resolve()
    if ROOT/'Unity' in out.parents or out.suffix.lower()!='.zip':
        p.error('Choose a new .zip outside Unity')
    files={}
    for folder in ('geo/osm','geo/plateau','Unity/Assets/Winter7'):
        for f in (ROOT/folder).rglob('*'):
            if f.is_file() and f.suffix in ('.txt','.md','.py','.csv','.json','.meta','.asset','.mat','.cs','.shader','.geojson'):
                files[f.relative_to(ROOT).as_posix()]=f.read_bytes()
    for k in ('Unity/Assets/Winter7.meta','docs/R7.md','docs/PRINT.md','docs/OBSERVATIONS.md','docs/PRINT-FONT.txt',
              'ATTRIBUTION.md','LICENSE.md','docs/SOURCES.md','tools/verify_release.py','preview/vendor/LICENSE'):
        files[k]=(ROOT/k).read_bytes()
    manifest=(ROOT/'R7.sha256').read_text().splitlines()
    approved={f:h for h,f in (r.split('  ',1) for r in manifest) if f.startswith('Unity/Assets/')}
    assert set(approved)=={k for k in files if k.startswith('Unity/Assets/')}
    assert all(sha256(files[k]).hexdigest()==h for k,h in approved.items())
    files['START.md']=('''# 雪降る秋葉原　r7　PC 用の街路追加データ

これは r6.1 が入ったプロジェクト用の追加データです。先に別のフォルダーへ展開してください。
導入・検査・撤去の手順は [docs/R7.md](docs/R7.md) にあります。
既存のプロジェクトを複製して、Unity を閉じてから、複製先の Assets に
この中の Unity/Assets/Winter7 フォルダーと隣の Winter7.meta だけをコピーします。
Unity/Assets/City と既存シーンは同梱していません。自動インストールや公開は行いません。

展開したこのフォルダーで `python tools/verify_release.py` を実行すると収録ファイルを照合します。
[出典](ATTRIBUTION.md) ／ [利用条件](LICENSE.md) ／ [編集元](https://github.com/Xenoah/world_yukihuru-akiba/tree/vrchat-world-r7/vrchat/snow-r6)
''').encode('utf-8')
    files['SHA256SUMS']=''.join(sha256(files[k]).hexdigest()+'  '+k+'\n' for k in sorted(files)).encode()
    with ZipFile(out,'x') as z:
        for fname in sorted(files):
            info=ZipInfo(fname,(2026,12,17,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,files[fname],compress_type=ZIP_DEFLATED,compresslevel=9)
    print(len(files),out.name,sha256(out.read_bytes()).hexdigest())


if __name__=='__main__':main()
