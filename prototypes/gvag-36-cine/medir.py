"""python3 -I medir.py NOMBRE -- orden...  : tiempo total, pico de memoria (RSS y GPU del arbol) y carga."""
import os
import re
import subprocess
import sys
import time

name, cmd = sys.argv[1], sys.argv[3:]
base = os.environ["GVAG_OUT"]
log = open(f"{base}/{name}.log", "w")
load0 = os.getloadavg()[0]
t0 = time.time()
p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)


def tree(root):
    kids = {}
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                s = open(f"/proc/{d}/stat").read()
                kids.setdefault(int(s.rsplit(")", 1)[1].split()[1]), []).append(int(d))
            except OSError:
                pass
    out, todo = [], [root]
    while todo:
        x = todo.pop()
        out.append(x)
        todo += kids.get(x, [])
    return out


peak_rss = peak_gpu = peak_one = 0
while p.poll() is None:
    rss = 0
    clients = {}
    for pid in tree(p.pid):
        try:
            st = open(f"/proc/{pid}/status").read()
            m = re.search(r"VmRSS:\s+(\d+)", st)
            rss += int(m[1]) if m else 0
            h = re.search(r"VmHWM:\s+(\d+)", st)
            peak_one = max(peak_one, int(h[1]) if h else 0)
            for fd in os.listdir(f"/proc/{pid}/fdinfo"):
                info = open(f"/proc/{pid}/fdinfo/{fd}").read()
                c = re.search(r"drm-client-id:\s+(\d+)", info)
                if c:
                    clients[c[1]] = sum(int(v) for v in re.findall(r"drm-memory-(?:gtt|vram):\s+(\d+) KiB", info))
        except OSError:
            pass
    peak_rss = max(peak_rss, rss)
    peak_gpu = max(peak_gpu, sum(clients.values()))
    time.sleep(0.25)
line = (f"MEDIDA {name} rc={p.returncode} total={time.time() - t0:.2f}s rss_max_proceso={peak_one / 1024:.0f}MiB "
        f"rss_arbol={peak_rss / 1024:.0f}MiB gpu={peak_gpu / 1024:.0f}MiB carga={load0:.1f}->{os.getloadavg()[0]:.1f}")
log.write(line + "\n")
log.close()
print(line)
for ln in open(f"{base}/{name}.log"):
    if ln.startswith(("GPU", "MONTAJE", "FOTOGRAMA", "QUEDAN")) or re.search(r"Error|Traceback|rror:", ln):
        print("  " + ln.rstrip()[:200])
sys.exit(p.returncode)
