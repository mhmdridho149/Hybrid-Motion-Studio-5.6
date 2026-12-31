#!/usr/bin/env python3
"""Validasi scene_plan 5.6 (kompatibel 5.2/5.3/5.4). Pakai: python cek_plan.py scene_plan.json [folder_proyek]."""
import sys
from pathlib import Path
import rencana
if len(sys.argv) not in (2,3): raise SystemExit(__doc__)
plan_path=Path(sys.argv[1]); folder=Path(sys.argv[2]) if len(sys.argv)==3 else plan_path.parent
plan=rencana.muat_valid(plan_path,folder)
print(f"VALID: versi {plan['versi']} | {len(plan['adegan'])} adegan | {plan['durasi']:.2f} detik")
if rencana.adalah_56(plan):
    for s in plan["adegan"]:
        lap=s.get("lapisan") or {}
        fitur=[n for n,ada in (("subjek",(s.get("subjek") or {}).get("aktif")),("bingkai",rencana.bingkai_aktif(s)),
                               ("latar_gerak",lap.get("latar_gerak")),("cutout",rencana.perlu_cutout(s))) if ada]
        print(f"  adegan {s['id']}: {s['komposisi']} | zona_teks {lap.get('zona_teks') or s.get('zona_teks') or '-'} | {', '.join(fitur) or 'video asli'}")
else:
    print("Catatan: tanpa version '5.6' anti-tabrakan hanya aktif pada adegan yang memakai field tata letak 5.6.")
