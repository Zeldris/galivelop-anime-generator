"""La Serie en disco: los fotogramas de un Plano, un Nivel y una huella."""
import contextlib
import datetime
import fcntl
import json
import os
import shutil

from . import plano as p
from .config import Fallo, comprobar_montaje
from .dentro import asegurar, png_completo


def mismo_archivo(fd, ruta):
    try:
        return os.path.samestat(os.fstat(fd), os.lstat(ruta))
    except FileNotFoundError:
        return False


class Serie:
    def __init__(self, cfg, plano, nivel):
        self.cfg, self.plano, self.nivel = cfg, plano, nivel
        self.valores = p.niveles()[nivel]
        self.huella = p.huella_actual(plano, nivel)
        self.ruta = cfg["salida"] / "planos" / plano.escena / plano.nombre / f"{nivel}-{self.huella}"
        self.video = self.ruta / "video.mp4"

    def fotograma(self, n):
        return self.ruta / f"{n:04d}.png"

    def hechos(self):
        return {n for n in range(self.plano.frames) if png_completo(self.fotograma(n))}

    def segundos(self):
        """Media de segundos por fotograma, o None sin datos."""
        por_n = {}
        with contextlib.suppress(OSError):
            for linea in (self.ruta / "tandas.jsonl").read_text().splitlines():
                with contextlib.suppress(ValueError, KeyError, TypeError):
                    dato = json.loads(linea)
                    por_n[dato["n"]] = float(dato["s"])
        return sum(por_n.values()) / len(por_n) if por_n else None

    def tamano(self):
        return [v * self.valores["porcentaje"] // 100 for v in self.plano.entrada["size"]]

    def comprobar_sitio(self, pendientes):
        hechos = self.hechos()
        if hechos:
            media = sum(self.fotograma(n).stat().st_size for n in hechos) / len(hechos)
        else:
            ancho, alto = self.tamano()
            media = 3_000_000 * ancho * alto / 2_073_600
        self.hay_sitio(int(media * pendientes) + 500_000_000)

    def hay_sitio(self, falta):
        """Falla si en la salida no caben `falta` bytes."""
        donde = self.cfg["salida"]
        while not donde.exists():
            donde = donde.parent
        libre = shutil.disk_usage(donde).free
        if falta > libre:
            raise Fallo(f"no cabe: hacen falta {falta / 1e9:.1f} GB y quedan {libre / 1e9:.1f} GB en {donde}")

    @contextlib.contextmanager
    def en_uso(self):
        """Cerrojo de la Serie. Se hereda a los hijos: mientras viva Blender, sigue en uso."""
        comprobar_montaje(self.cfg)
        self.ruta.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.ruta / "cerrojo", os.O_RDWR | os.O_CREAT, 0o644)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Fallo(f"la Serie {self.ruta} está en uso por otra orden")
            # `limpiar` pudo borrarla entre el `open` y el `flock`: ese cerrojo ya no protege nada.
            if not mismo_archivo(fd, self.ruta / "cerrojo"):
                raise Fallo(f"`limpiar` acaba de borrar {self.ruta}: repite la orden")
            yield fd
        finally:
            os.close(fd)

    def marcar_si(self, que):
        """El sí también en la Serie: `aprobado.json` es de una rama, y la salida, de todas. Se llama con el cerrojo."""
        parcial = self.ruta / "si.parcial.json"
        parcial.write_text(json.dumps({"que": que, "fecha": datetime.date.today().isoformat()}) + "\n", encoding="utf-8")
        asegurar(parcial)
        os.replace(parcial, self.ruta / "si.json")
        asegurar(self.ruta)

    def _ficha(self):
        return {"escena": self.plano.escena, "plano": self.plano.nombre, "nivel": self.nivel, "huella": self.huella,
                "entrada": self.plano.entrada, "valores": self.valores, "motor": p.motor()}

    def _huella_de_la_copia(self):
        return p.huella(self.ruta / "escena", self.ruta / "dentro.py", self.plano.entrada, self.valores, p.motor())

    def _fallo_de_la_copia(self):
        """Por qué no vale lo guardado en la Serie, o None si vale."""
        ruta = self.ruta / "serie.json"
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            return f"no se puede leer {ruta} ({e})"
        if not isinstance(datos, dict) or {**datos, **self._ficha()} != datos:
            return f"{ruta} no es de esta versión"
        try:
            igual = self._huella_de_la_copia() == self.huella
        except OSError as e:
            return f"no se puede leer la copia de la Escena ({e})"
        return None if igual else f"la copia de la Escena en {self.ruta} ha cambiado"

    def comprobar_copia(self):
        """Falla si lo guardado en la Serie ya no vale; no escribe nada."""
        fallo = self._fallo_de_la_copia()
        if fallo:
            raise Fallo(f"{fallo}: no se usa")

    def preparar(self):
        """Copia la Escena y el guion en la Serie; `serie.json`, lo último, dice que la copia está entera."""
        for resto in self.ruta.glob("*.parcial.*"):
            resto.unlink()
        if (self.ruta / "serie.json").exists():
            fallo = self._fallo_de_la_copia()
            if fallo is None:
                return
            if self.hechos():
                raise Fallo(f"{fallo}, y ya hay fotogramas: no se sigue, para no mezclar versiones. Mueve o borra "
                            f"{self.ruta} y repite la orden")
        copia, guion = self.ruta / "escena", self.ruta / "dentro.py"
        shutil.rmtree(copia, ignore_errors=True)
        for rel in p.archivos_de_escena(self.plano.carpeta):
            (copia / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.plano.carpeta / rel, copia / rel)
            asegurar(copia / rel)
        shutil.copyfile(p.PAQUETE / "dentro.py", guion)
        asegurar(guion)
        for raiz, _, _ in os.walk(copia):
            asegurar(raiz)
        asegurar(self.ruta)
        if self._huella_de_la_copia() != self.huella:
            raise Fallo("la Escena cambió mientras se copiaba: repite la orden")
        datos = {**self._ficha(), "creada": datetime.datetime.now().isoformat(timespec="seconds")}
        parcial = self.ruta / "serie.parcial.json"
        parcial.write_text(json.dumps(datos, indent=2) + "\n", encoding="utf-8")
        asegurar(parcial)
        os.replace(parcial, self.ruta / "serie.json")
        asegurar(self.ruta)
