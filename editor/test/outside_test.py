"""G1 test on a scratch repository: a change made outside between two editor saves is recorded as its own commit; her commit holds only her file. Run: python3 editor/test/outside_test.py"""
import json,os,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import server
W=Path(tempfile.mkdtemp(prefix="osos-g1-")); import atexit, os, shutil; atexit.register(lambda: os.environ.get("OSOS_KEEP_SCRATCH") or shutil.rmtree(W, ignore_errors=True))
def sh(*a,cwd=None): return subprocess.run(a,cwd=cwd,capture_output=True,text=True,check=True).stdout
paper=W/"paper"; (paper/"d").mkdir(parents=True); sh("git","init","-q",str(paper))
G=["git","-c","user.name=Maint","-c","user.email=m@m"]
(paper/"d/a.md").write_text("one\n\ntwo\n"); (paper/"d/b.md").write_text("bee\n"); sh(*G,"-C",str(paper),"add","-A"); sh(*G,"-C",str(paper),"commit","-qm","init")
cfg={"roots":[{"label":"P","path":str(paper/"d")}],"private_roots":["P"],"review_dir":str(W/"rev")}
st=server.Store(cfg)
# outside change in the paper repo, two files, committed
(paper/"d/b.md").write_text("bee changed\n"); (paper/"d/c.md").write_text("new\n"); sh(*G,"-C",str(paper),"add","-A"); sh(*G,"-C",str(paper),"commit","-qm","outside work")
# editor edit on a.md
(paper/"d/a.md").write_text("one\n\ntwo edited\n")
st.pending[("P/a.md","u1")]={"first":0,"last":0,"name":"Quiet Heron","comments":0,"replies":0,"suggestions":0}
print("commit",st.flush("P/a.md","u1"))
sh_dir=str(st.shadow("P"))
g=lambda *a: sh("git","--git-dir",sh_dir,*a)
print(g("log","--graph","--format=%h %an | %s"))
print("her commit files:",g("show","--name-only","--format=","HEAD").split())
print("outside commit files:",g("show","--name-only","--format=","HEAD^").split())
ok=subprocess.run(["git","--git-dir",sh_dir,"merge-base","--is-ancestor",sh("git","-C",str(paper),"rev-parse","HEAD").strip(),"HEAD"]).returncode==0
assert ok and g("show","--name-only","--format=","HEAD").split()==["d/a.md"]
print("contains paper HEAD:",subprocess.run(["git","--git-dir",sh_dir,"merge-base","--is-ancestor",sh("git","-C",str(paper),"rev-parse","HEAD").strip(),"HEAD"]).returncode==0)
