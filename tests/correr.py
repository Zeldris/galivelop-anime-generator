#!/usr/bin/env python3
"""Corre a la vez cada tests/test_*.py, en su proceso; falla si falla alguno."""
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
modulos = sorted(f.stem for f in AQUI.glob("test_*.py"))
if not modulos:
    sys.exit("no hay tests")
procesos = [(m, subprocess.Popen([sys.executable, "-m", "unittest", m], cwd=AQUI, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for m in modulos]
rojos = []
for modulo, proceso in procesos:
    texto = proceso.communicate()[0]
    print(f"== {modulo}\n{texto}", flush=True)
    if proceso.returncode or "Ran 0 tests" in texto:
        rojos.append(modulo)
sys.exit(f"en rojo: {', '.join(rojos)}" if rojos else 0)
