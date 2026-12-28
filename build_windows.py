"""Run with Python 3 and Zig 0.13.0 on PATH to create the portable Windows ZIP."""
from pathlib import Path
import hashlib, io, subprocess, tempfile, urllib.request, zipfile

root=Path(__file__).resolve().parent
url="https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"
digest="4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"
files="server.py panel.html overlay.html studio.js studio.css flags.json flags.png FLAGS-LICENSE.txt README.md OKU-BENI.txt fonts.css BASLAT.bat launcher.c build_windows.py test_server.py".split()

def package(runtime,launcher,dest):
    if hashlib.sha256(runtime).hexdigest()!=digest:raise ValueError("Python arşivi doğrulanamadı")
    with zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED) as out:
        for f in files:out.write(root/f,f)
        for f in sorted((root/"fonts").glob("*")):
            if f.suffix in (".ttf",".txt"):out.write(f,"fonts/"+f.name)
        out.write(launcher,"SkorPaneli.exe")
        with zipfile.ZipFile(io.BytesIO(runtime)) as py:
            for name in py.namelist():out.writestr("runtime/"+name,py.read(name))
    with zipfile.ZipFile(dest) as archive:
        if archive.testzip():raise ValueError("Paket doğrulanamadı")

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        launcher=Path(tmp)/"SkorPaneli.exe"
        subprocess.run(["zig","cc","-target","x86_64-windows-gnu","-Os","-municode","launcher.c","-o",str(launcher)],cwd=root,check=True)
        with urllib.request.urlopen(url,timeout=90) as res:runtime=res.read()
        package(runtime,launcher,root/"SkorPaneli-v10-Windows-x64.zip")
