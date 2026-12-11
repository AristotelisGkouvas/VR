"""Four versions of the Konitsa model for the performance test: 100k, 300k, 500k, 1M faces.
Source: "Κόνιτσα local", the model on the headset (309,586 faces, 8 texture pages of 4096 px, origin E 1020 N 5000).
100k/300k: texture-preserving quadric decimation. 500k/1M: 1-to-4 midpoint subdivision
(texture coordinates interpolated), then decimation to the count. Same texture, same frame."""
import shutil, sys, json
from pathlib import Path
sys.path.insert(0, r"C:/Users/arisg/OneDrive/Dev/VR/QuestMarkerApp/Server")
import pymeshlab
import model_prep

SRC = Path(r"C:/Users/arisg/OneDrive/Έγγραφα/Photogrametry/konitsa v.3 quest egsa87 4x4k local")
SRC_OBJ = SRC / "konitsa_v.3_quest_egsa87_4x4k_local.obj"
OUT = Path(r"C:/Users/arisg/OneDrive/Dev/konitsa_perf_models")  # ASCII: MeshLab cannot write to a Greek path
OUT.mkdir(exist_ok=True)
TEX = 4096

# 1:4 subdivided copy, next to copies of the textures so prepare() finds them
sub = OUT / "_subdivided"
sub.mkdir(exist_ok=True)
sub_obj = sub / "model_x4.obj"
if not sub_obj.exists():
    for j in SRC.glob("*.jpg"):
        shutil.copy2(j, sub / j.name)
    ms = pymeshlab.MeshSet()
    ms.load_new_mesh(str(SRC_OBJ))
    n0 = ms.current_mesh().face_number()
    ms.meshing_surface_subdivision_midpoint(iterations=1, threshold=pymeshlab.PercentageValue(0.0))
    m = ms.current_mesh()
    print(f"subdivided {n0:,} -> {m.face_number():,} faces, wedge tex: {m.has_wedge_tex_coord()}")
    assert m.has_wedge_tex_coord() and m.face_number() >= 4 * n0 * 0.99
    ms.save_current_mesh(str(sub_obj), save_textures=False, save_wedge_texcoord=True,
                         save_vertex_color=False, save_face_color=False, save_vertex_normal=False)

for faces, src in [(100_000, SRC_OBJ), (300_000, SRC_OBJ),
                   (500_000, sub_obj), (1_000_000, sub_obj)]:
    name = f"konitsa_{faces // 1000}k"
    work = OUT / name
    print(f"== {name}")
    info = model_prep.prepare(src, work, name=name, faces=faces, texture_size=TEX)
    print(f"   faces {info.faces_in:,} -> {info.faces_out:,}, textures {info.textures}, notes {info.notes}")
    shutil.rmtree(work / "pkg", ignore_errors=True)
print("done")
