"""Final-page videos from omy_final_001 test2 (oracle) outputs, via make_videos.main with swapped globals."""
from pathlib import Path
import make_videos as mv

E = Path('/home/a09/mj-projects/rafp-frame-gate/outputs/omy_final_001/eval/test2/oracle')
mv.DATA = Path('/home/a09/mj-projects/omy-tracking-dataset/outputs/request_20261208_delivery_test2')
mv.EVAL = E
JOBS = [  # (output name, clip, left panel, right panel)
    ('fo_cyl', 'omy_cylinder_full_occlusion_long_00_compact_workbench_view_overhead',
     ('FoundationPose (baseline)', 'static/foundationpose', (224, 125, 37)), ('Ours: refiner + robot filter', 'imm-bias-sf-own/E-s43', (148, 184, 0))),
    ('fo_box', 'omy_box_full_occlusion_short_00_compact_shelf_backdrop_view_overhead',
     ('FoundationPose (baseline)', 'static/foundationpose', (224, 125, 37)), ('Ours: refiner + robot filter', 'imm-bias-sf-own/E-s43', (148, 184, 0))),
    ('q3_cyl', 'franka_panda_cylinder_full_occlusion_long_00_compact_shelf_backdrop_view_overhead',
     ('Ours w/o robot points (no filter)', 'static/Ecad-s44', (60, 60, 220)), ('Ours with robot points (no filter)', 'static/E-s44', (148, 184, 0))),
]
for name, clip, l, r in JOBS:
    out = Path(__file__).resolve().parent/'final_page/raw'/name; out.mkdir(parents=True, exist_ok=True)
    mv.OUT = out; mv.PANELS = [l, r]
    mv.main([clip], zoom=2)
