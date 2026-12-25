#!/usr/bin/env python3
"""Copy build.py + defaults.json into app/py/ so the browser page (app/make.html) runs the same code.
Run after editing either file; app/test/test_make.py fails if the copies differ."""
import shutil, pathlib
h = pathlib.Path(__file__).resolve().parent
for f in ("build.py", "defaults.json"):
    shutil.copy(h / f, h.parent / "app" / "py" / f)
print("copied build.py, defaults.json → app/py/")
