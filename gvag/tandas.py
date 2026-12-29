"""Tandas de Blender con turno de gvrun, y el vídeo con ffmpeg."""
import contextlib
import json
import os
import signal
import subprocess

from .config import Fallo, comprobar_montaje


SENALES = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
GRIS = 128  # detrás de lo transparente, en el vídeo, la hoja y la medida


def color_detras():
    return "0x" + f"{GRIS:02x}" * 3


# Delante de cada `-i` de un PNG que se mide o se enseña: uno dañado por dentro falla en vez de rellenarse con otro.
ESTRICTO = ["-err_detect", "crccheck+explode"]


class Cortado(BaseException):
    def __init__(self, sig):
        super().__init__(sig)
        self.sig = sig


def _cortar(sig, _marco):
    for s in SENALES:
        signal.signal(s, signal.SIG_IGN)
    raise Cortado(sig)


def atender_senales():
    for s in SENALES:
        if s != signal.SIGHUP or signal.getsignal(s) != signal.SIG_IGN:  # respeta `nohup`
            signal.signal(s, _cortar)


def _al_grupo(hijo, sig):
    with contextlib.suppress(ProcessLookupError):  # ya había acabado
        os.killpg(hijo.pid, sig)


def lanzar(orden, registro, cerrojo, env=None):
    """Lanza en su propio grupo, con la salida al registro; al cortar, para el grupo entero."""
    with open(registro, "ab") as salida:
        hijo = None
        # Una señal mientras arranca el hijo espera a que `hijo` exista: si no, nadie lo pararía.
        previa = signal.pthread_sigmask(signal.SIG_BLOCK, SENALES)
        try:
            try:
                # La máscara se hereda y dejaría sordo al hijo. `preexec_fn` solo es peligroso con hilos: aquí no hay.
                hijo = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=salida, stderr=subprocess.STDOUT,
                                        env=env, start_new_session=True, pass_fds=(cerrojo,),
                                        preexec_fn=lambda: signal.pthread_sigmask(signal.SIG_SETMASK, previa))
            except FileNotFoundError:
                raise Fallo(f"no se encuentra «{orden[0]}»", 127)
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK, previa)
            return hijo.wait()
        except Cortado:
            if hijo is not None:
                # gvrun reenvía la señal a `timeout`, y este a su hijo.
                _al_grupo(hijo, signal.SIGTERM)
                try:
                    hijo.wait(30)
                except subprocess.TimeoutExpired:
                    _al_grupo(hijo, signal.SIGKILL)
                    hijo.wait()
            raise


def ultimas_lineas(registro, desde, cuantas=8):
    with open(registro, "rb") as f:
        f.seek(desde)
        texto = f.read().decode("utf-8", "replace")
    lineas = [ln for ln in texto.splitlines() if ln.strip() and ln.strip() != "Blender quit"]
    return "\n".join("  " + ln[:300] for ln in lineas[-cuantas:])


def _comprobar(rc, registro, desde):
    if rc == 0:
        return
    if rc == 75:
        raise Fallo("no hubo turno de gvrun a tiempo", 75)
    if rc == 125:
        motivo = "gvrun falló"
    elif rc == 124:
        motivo = "la tanda pasó su tope de tiempo"
    else:
        motivo = f"la orden falló con código {rc}"
    raise Fallo(f"{motivo}; últimas líneas de {registro}:\n{ultimas_lineas(registro, desde)}",
                125 if rc == 125 else 1)


def en_tandas(cfg, pendientes, hechos, tanda, cerrojo, trabajo, guion, pedido, recurso="gpu", rotulo=""):
    """Corre `guion` en Blender, en tandas con turno de `recurso`, hasta que `hechos()` tenga los `pendientes`.

    En `trabajo` quedan el pedido y el registro. Con «gpu», `pedido` trae el motor, que da el controlador.
    """
    if not pendientes:
        return
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    env["BLENDER_USER_RESOURCES"] = str(cfg["usuario_blender"])
    registro, ruta_pedido = trabajo / "tanda.log", trabajo / "pedido.json"
    total, vuelta = len(pendientes), 0
    while pendientes:
        comprobar_montaje(cfg)
        vuelta += 1
        ruta_pedido.write_text(json.dumps({**pedido, "fotogramas": pendientes, "tanda": tanda}), encoding="utf-8")
        opciones = ["--gpu-backend", pedido["motor"]["controlador"]] if recurso == "gpu" else []
        orden = ["gvrun", "hold", recurso, "--app", "gvanime", "--", "timeout", "-k", "10", str(int(2 * tanda) + 600),
                 str(cfg["blender"]), "--background", "--factory-startup", *opciones,
                 "--python-exit-code", "3", "--python", str(guion), "--", str(ruta_pedido)]
        desde = registro.stat().st_size if registro.exists() else 0
        rc = lanzar(orden, registro, cerrojo, env)
        acabados = hechos()
        quedan = [n for n in pendientes if n not in acabados]
        nuevos = len(pendientes) - len(quedan)
        pendientes = quedan
        print(f"tanda {vuelta}{rotulo}: {total - len(quedan)}/{total} fotogramas", flush=True)
        _comprobar(rc, registro, desde)
        if not nuevos:
            raise Fallo(f"la tanda acabó sin ningún fotograma nuevo; últimas líneas de {registro}:\n"
                        f"{ultimas_lineas(registro, desde)}")


def renderizar(serie, numeros, tanda, cerrojo):
    """Saca de `numeros` los que falten, en tandas de `tanda` segundos."""
    pendientes = sorted(set(numeros) - serie.hechos())
    if not pendientes:
        return
    datos = json.loads((serie.ruta / "serie.json").read_text(encoding="utf-8"))
    pedido = {"serie": str(serie.ruta), "nivel": serie.nivel,
              "plano": dict(datos["entrada"], escena=datos["escena"], nombre=datos["plano"]),
              "valores": datos["valores"], "motor": datos["motor"]}
    en_tandas(serie.cfg, pendientes, serie.hechos, tanda, cerrojo, serie.ruta, serie.ruta / "dentro.py", pedido)


def con_ffmpeg(serie, cerrojo, argumentos, registro, salidas):
    """Un ffmpeg con turno de CPU, que escribe en `salidas`; quien llama las quita si no llegan a su sitio."""
    orden = ["gvrun", "hold", "cpu", "--app", "gvanime", "--", "ffmpeg", "-nostdin", "-y", "-loglevel", "error",
             "-xerror", *argumentos]
    comprobar_montaje(serie.cfg)
    desde = registro.stat().st_size if registro.exists() else 0
    _comprobar(lanzar(orden, registro, cerrojo), registro, desde)
    if not all(s.is_file() and s.stat().st_size for s in salidas):
        raise Fallo(f"ffmpeg no dejó su salida; mira {registro}")


def hacer_video(serie, cerrojo):
    fps = serie.plano.entrada["fps"]
    parcial, registro = serie.ruta / "video.parcial.mp4", serie.ruta / "video.log"
    fotogramas = ["-framerate", str(fps), "-start_number", "0", "-i", str(serie.ruta / "%04d.png")]
    # H.264 4:2:0 pide lados pares.
    final = "pad=ceil(iw/2)*2:ceil(ih/2)*2,scale=out_color_matrix=bt709,format=yuv420p"
    if serie.plano.entrada["background"] == "transparent":
        ancho, alto = serie.tamano()
        entradas = ["-f", "lavfi", "-i", f"color=c={color_detras()}:s={ancho}x{alto}:r={fps}", *fotogramas]
        filtro = ["-filter_complex", f"[0][1]overlay=shortest=1,{final}"]
    else:
        entradas, filtro = fotogramas, ["-vf", final]
    orden = ["gvrun", "hold", "cpu", "--app", "gvanime", "--", "ffmpeg", "-nostdin", "-y", "-loglevel", "error",
             *entradas, *filtro, "-frames:v", str(serie.plano.frames), "-c:v", "libx264",
             "-crf", "28" if serie.nivel == "previo" else "18", "-colorspace", "bt709", str(parcial)]
    comprobar_montaje(serie.cfg)
    serie.video.unlink(missing_ok=True)
    desde = registro.stat().st_size if registro.exists() else 0
    try:
        _comprobar(lanzar(orden, registro, cerrojo), registro, desde)
        if not parcial.is_file() or not parcial.stat().st_size:
            raise Fallo("ffmpeg no dejó el vídeo")
    except Fallo as e:
        parcial.unlink(missing_ok=True)
        raise Fallo(f"los fotogramas están en {serie.ruta}, pero el vídeo no salió: {e}", e.codigo)
    except Cortado:
        parcial.unlink(missing_ok=True)
        raise
    os.replace(parcial, serie.video)
