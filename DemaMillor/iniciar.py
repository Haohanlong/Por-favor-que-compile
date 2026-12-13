"""Lanzador local para Windows, macOS y Linux. Usa la instalación actual si es compatible."""
from pathlib import Path
import os
import socket
import http.client
import threading
import time
import webbrowser
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ.setdefault("PYTHONUTF8","1")


def compatible():
    try:
        import numpy, pandas, requests, streamlit
        from zoneinfo import ZoneInfo
        ZoneInfo("Europe/Madrid")
        return (1,68) <= tuple(map(int,streamlit.__version__.split(".")[:2])) < (2,0)
    except (ImportError,ValueError,KeyError):
        return False


def prepare():
    if compatible():
        return
    if "--ready" in sys.argv:
        raise SystemExit("No se pudieron cargar las dependencias. Consulta LEEME.md.")
    import venv
    env = ROOT/".venv"
    python = env/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    if not python.exists():
        print("Preparando un entorno de Python para la aplicacion...",flush=True)
        venv.create(env,with_pip=True)
    subprocess.run([str(python),"-m","pip","install","-r","requirements.txt"],check=True)
    raise SystemExit(subprocess.call([str(python),"iniciar.py","--ready",*sys.argv[1:]]))


def free_port():
    for port in range(8527,8577):
        with socket.socket() as test:
            try:
                test.bind(("127.0.0.1",port))
                return port
            except OSError:
                continue
    raise SystemExit("No hay un puerto local libre entre 8527 y 8576.")


def open_when_ready(port):
    """El navegador se abre una vez, después de que Streamlit responda."""
    url = f"http://127.0.0.1:{port}"
    until = time.monotonic()+25
    while time.monotonic()<until:
        conn = http.client.HTTPConnection("127.0.0.1",port,timeout=1)
        try:
            conn.request("GET","/_stcore/health")
            response = conn.getresponse()
            ready = response.status==200 and response.read(64).strip()==b"ok"
        except (OSError,http.client.HTTPException):
            ready = False
        finally:
            conn.close()
        if ready:
            print("Aplicacion lista. Si no se abre el navegador, entra en "+url,flush=True)
            try:
                webbrowser.open_new_tab(url)
            except (OSError,webbrowser.Error):
                print("Abre el enlace anterior en tu navegador.",flush=True)
            return
        time.sleep(0.35)
    print("El servidor tarda en responder. Prueba a abrir "+url,flush=True)


def main():
    if sys.version_info<(3,11):
        raise SystemExit("Se necesita Python 3.11 o posterior.")
    prepare()
    from model import load
    load()
    port = free_port()
    if "--comprobar" in sys.argv:
        # No abre el navegador y no crea cuentas persistentes.
        print("Comprobando el servidor y las pantallas con datos temporales...",flush=True)
        from streamlit.web import bootstrap
        args = {"server.port":port,"server.address":"127.0.0.1","server.headless":True}
        bootstrap.load_config_options(flag_options=args)
        bootstrap.run(str(ROOT/"app.py"),False,[],args,stop_immediately_for_testing=True)
        raise SystemExit(subprocess.call([sys.executable,"-m","unittest","-v","test_app"]))
    print(f"Demà, millor  |  http://127.0.0.1:{port}",flush=True)
    print("Manten esta ventana abierta. Para salir pulsa Ctrl+C.",flush=True)
    sys.argv = ["streamlit","run","app.py","--server.address=127.0.0.1",
                "--server.headless=true","--browser.serverAddress=127.0.0.1",
                f"--server.port={port}","--server.fileWatcherType=none"]
    from streamlit.web.cli import main as streamlit_main
    threading.Thread(target=open_when_ready,args=(port,),daemon=True).start()
    streamlit_main()


if __name__=="__main__":
    main()
