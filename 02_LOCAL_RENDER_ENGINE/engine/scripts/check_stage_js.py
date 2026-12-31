"""Extract inline stage scripts and run Node.js syntax checks without browser globals."""
from pathlib import Path
import re,shutil,subprocess,tempfile,sys
p=Path(__file__).with_name("stage_template.html")
node=shutil.which("node")
if not node: print("Node.js tidak ditemukan; pemeriksaan sintaks JS dilewati.");sys.exit(0)
html=p.read_text(encoding="utf-8")
inline=[x for x in re.findall(r"<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)</script>",html,re.I) if x.strip()]
with tempfile.TemporaryDirectory() as d:
 for i,src in enumerate(inline):
  f=Path(d)/f"stage-{i}.js";f.write_text(src,encoding="utf-8")
  subprocess.run([node,"--check",str(f)],check=True)
print(f"OK: {len(inline)} inline script(s) valid.")
