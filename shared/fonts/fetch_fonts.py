# -*- coding: utf-8 -*-
"""Maintainer tool: (re)download the font library from Fontsource packages on the npm registry.

Every family is SIL Open Font License 1.1 (checked from each package's package.json and LICENSE).
Only the hebrew + latin subsets are kept, as woff2 (variable where Fontsource ships one, else the
weights listed in catalog.json). The catalog is the source of truth; run this after editing it:

    python3 shared/fonts/fetch_fonts.py            # needs `npm` and access to registry.npmjs.org
"""
import glob, json, os, shutil, subprocess, sys, tarfile, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "lib")
CAT = json.load(open(os.path.join(HERE, "catalog.json"), encoding="utf-8"))


def fetch(fam):
    pkg = ("@fontsource-variable/" if fam.get("variable") else "@fontsource/") + fam["id"]
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run(["npm", "pack", pkg, "--silent"], cwd=tmp, check=True, capture_output=True)
        tgz = glob.glob(os.path.join(tmp, "*.tgz"))[0]
        with tarfile.open(tgz) as t:
            t.extractall(tmp, filter="data")
        meta = json.load(open(os.path.join(tmp, "package", "package.json")))
        assert meta.get("license") == "OFL-1.1", (pkg, meta.get("license"))
        out = os.path.join(LIB, fam["id"])
        shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
        files = []
        for sub in ("hebrew", "latin"):
            if fam.get("variable"):
                pats = [f"{fam['id']}-{sub}-wght-normal.woff2"]
            else:
                pats = [f"{fam['id']}-{sub}-{w}-normal.woff2" for w in fam["weights"]]
            for p in pats:
                src = os.path.join(tmp, "package", "files", p)
                if os.path.exists(src):
                    shutil.copy(src, out); files.append(p)
        lic = os.path.join(tmp, "package", "LICENSE")
        if os.path.exists(lic): shutil.copy(lic, os.path.join(out, "OFL.txt"))
        return files
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    only = set(sys.argv[1:])
    for fam in CAT["families"]:
        if fam["id"] == "assistant" or (only and fam["id"] not in only):
            continue
        files = fetch(fam)
        heb = any("-hebrew-" in f for f in files)
        if heb != fam["hebrew"]:
            print("!! hebrew flag mismatch for", fam["id"], heb)
        print(fam["id"], len(files), "files")
