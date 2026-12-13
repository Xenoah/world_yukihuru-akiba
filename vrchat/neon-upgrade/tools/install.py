#!/usr/bin/env python3
"""Install this upgrade into the already-working Akihabara Unity PC project."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

kit=Path(__file__).resolve().parent.parent
if len(sys.argv)!=2:
    raise SystemExit("Usage: python install.py /path/to/existing/Akihabara-Unity")
root=Path(sys.argv[1]).resolve(strict=True)
assets=root/"Assets/Akihabara"
layout=assets/"world-layout.json"
scene=assets/"Scenes/AkihabaraSnow.unity"
version=root/"ProjectSettings/ProjectVersion.txt"
if not all(f.is_file() for f in (layout,scene,version)) or "2022.3.22f1" not in version.read_text(encoding="utf-8"):
    raise SystemExit("Choose the already-working Akihabara Windows Unity 2022.3.22f1 project.")
if (root/"Temp/UnityLockfile").exists():
    raise SystemExit("Save and close this Unity project before installing the files (no scene contents are overwritten).")
changes=[
    "Assets/Akihabara/Shaders/SourceSurface.shader",
    "Assets/Akihabara/Editor/AkihabaraNeonUpgrade.cs",
]
pairs=[(kit/rel,root/rel) for rel in changes]
for src,dest in pairs:
    if not src.is_file() or not dest.resolve().is_relative_to(root):
        raise SystemExit("Invalid upgrade source or target.")
    if src.suffix==".shader" and (not dest.is_file() or b"Original display atlas" not in dest.read_bytes()):
        raise SystemExit("The expected Akihabara source shader is missing.")
    if src.suffix==".cs" and dest.exists() and dest.read_bytes()!=src.read_bytes():
        raise SystemExit("A different editor upgrade already exists; refusing to replace it.")
generated=[
    "Textures/NeonWetStreet.png",
    "Audio/AfterTheLastTrain.ogg",
]
for rel in generated:
    prebuilt=kit/"Assets/Akihabara"/rel
    dest=assets/rel
    if prebuilt.is_file() and not dest.exists():
        if not dest.resolve().is_relative_to(root):
            raise RuntimeError("Unexpected asset path")
        with prebuilt.open("rb") as reader, dest.open("xb") as writer:
            shutil.copyfileobj(reader,writer)
if any(not (assets/rel).exists() for rel in generated):
    with tempfile.TemporaryDirectory(prefix="akiba-neon-") as tmp:
        staging=Path(tmp)/"Assets/Akihabara"
        (staging/"Textures").mkdir(parents=True)
        (staging/"Audio").mkdir()
        shutil.copyfile(layout,staging/"world-layout.json")
        subprocess.run([sys.executable,str(kit/"tools/bake_neon_and_bgm.py"),tmp],check=True)
        for rel in generated:
            src=staging/rel
            dest=assets/rel
            assert dest.resolve().is_relative_to(root)
            if not dest.exists():
                with src.open("rb") as reader, dest.open("xb") as writer:
                    shutil.copyfileobj(reader,writer)
backup=root/"Documentation/NeonUpgradeBackup"
for src,dest in pairs:
    new=src.read_bytes()
    if dest.exists():
        old=dest.read_bytes()
        if old==new:
            continue
        backup.mkdir(parents=True,exist_ok=True)
        held=backup/(dest.name+".original")
        if not held.exists():
            with held.open("xb") as f:f.write(old)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as tmp:
        tmp.write(new)
        temporary=Path(tmp.name)
    os.replace(temporary,dest)
    print("Installed",dest.relative_to(root))
print("Open the scene, then run Akihabara > 4. Apply Neon, Puddles and BGM.")
print("The installer did not touch the scene, its VRChat world ID, or the uploaded world.")
