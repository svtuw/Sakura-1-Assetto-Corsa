"""Zip of everything a player needs, with the same folders as the game. Run after install.py.
usage: make_package.py <AC root> <output folder>"""
import sys,os,zipfile
AC,OUT=sys.argv[1:3]; V="1.0"; Z=f"{OUT}/sakura-assetto-corsa-v{V}.zip"; os.makedirs(OUT,exist_ok=True)
WHAT=["content/cars/uw_sakura_2026","content/cars/uw_sakura_2026_ai","content/driver/uw_sakura_driver.kn5","apps/lua/SakuraEnergy"]
SKIP={".built_by_make_scripts"}; n=t=0
with zipfile.ZipFile(Z,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for w in WHAT:
        p=f"{AC}/{w}"; assert os.path.exists(p),p
        for f in sorted([p] if os.path.isfile(p) else [os.path.join(r,x) for r,_,fs in os.walk(p) for x in fs]):
            if os.path.basename(f) in SKIP: continue
            z.write(f,os.path.relpath(f,AC).replace("\\","/")); n+=1; t+=os.path.getsize(f)
    z.write(os.path.dirname(os.path.abspath(__file__))+"/INSTALL.txt","INSTALL.txt")
assert zipfile.ZipFile(Z).testzip() is None; print(Z,n,"files",round(t/1e6),"MB ->",round(os.path.getsize(Z)/1e6),"MB")
# everything that belongs in the repository, without the private and temporary folders
import shutil
R=os.path.abspath(os.path.dirname(os.path.abspath(__file__))+"/.."); D=OUT+"/github-repo"
if os.path.isdir(D): shutil.rmtree(D)
os.makedirs(D)
for f in("README.md",".gitignore"): shutil.copy(f"{R}/{f}",D)
shutil.copytree(R+"/build",D+"/build",ignore=shutil.ignore_patterns("cache","__pycache__","*.pyc")); shutil.copytree(R+"/media",D+"/media",ignore=shutil.ignore_patterns("raw","__pycache__","*.pyc"))
fs=[os.path.join(r,x) for r,_,y in os.walk(D) for x in y]; big=max(fs,key=os.path.getsize); print(D,len(fs),"files",round(sum(map(os.path.getsize,fs))/1e6),"MB, largest",os.path.basename(big),round(os.path.getsize(big)/1e6),"MB")
