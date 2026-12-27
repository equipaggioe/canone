"""Registra lo que una persona o una IA revisó de un repositorio contra las convenciones de canone.

    python scripts/revisar.py ../<repo>                                  # cuántas faltan, por página
    python scripts/revisar.py ../<repo> --pagina fastapi.md              # cuáles, con su texto, en JSON
    python scripts/revisar.py ../<repo> --registrar hallazgos.json       # una persona
    python scripts/revisar.py ../<repo> --registrar - --ia "<modelo>"    # una IA, por stdin

No revisa nada: dice qué falta, y valida y guarda lo que recibe. Faltan las convenciones que le
aplican al repositorio, que verificar.py no comprueba y que no tienen una revisión vigente. Las que
cumplen los programas de canone, como install.py, no: canone los prueba, y no son del repositorio.

--registrar recibe una lista. Si algo de ella no vale, no guarda nada y dice todo lo que está mal:

    [{"pagina": "plataformas/fastapi.md", "seccion": "Salud", "cita": "La ruta exige el token",
      "estado": "sigue",
      "evidencia": [{"archivo": "server/src/app/routers/health.py", "texto": "compare_digest("}],
      "archivos": ["server/src/app/config.py"], "nota": "", "comprobable": ""}]

- cita: un fragmento que solo tiene esa convención en su sección, como el que da --pagina.
- estado: sigue, falta, no_aplica, indeterminada, o quitar, que borra la revisión que había.
- evidencia: dónde se ve. El texto está tal cual en el archivo; una persona puede dejarlo vacío.
- archivos: los demás que se miraron. Si uno cambia, hay que volver a revisar.
- nota: por qué. comprobable: con qué herramienta se podría comprobar, si se puede.

Una convención «sigue» con al menos una evidencia. Las demás llevan una nota, y las de una IA, los
archivos que miró.
"""
from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import revisiones
from verificar import CANONE, DE_CANONE, GENERALES, NO_APLICA, PAGINAS, SIN_COMPROBAR, examinar, convenciones_de

CAMPOS = {"pagina", "seccion", "cita", "estado", "evidencia", "archivos", "nota", "comprobable"}
QUITAR = "quitar"


def pendientes(repo: Path) -> tuple[list[dict], Counter[str]]:
    """Devuelve las convenciones por revisar, y cuántas le aplican al repositorio por página."""
    salida = []
    aplican: Counter[str] = Counter()
    for seccion in examinar(repo)["secciones"]:
        if seccion["estado"] == NO_APLICA:
            continue
        todas = convenciones_de(Path(seccion["pagina"]).name)
        entera = any(not d["citas"] and d.get("adr") for d in seccion["detalles"])
        for convencion in (c for c in todas if c.seccion == seccion["seccion"]):
            propios = [d for d in seccion["detalles"] if any(cita in convencion.texto for cita in d["citas"])]
            if propios and all(d["estado"] == NO_APLICA for d in propios):
                continue
            if any(d.get("motivo") == DE_CANONE for d in propios):
                continue
            aplican[convencion.pagina] += 1
            anterior = next((d["revision"] for d in propios if d.get("revision", {}).get("vencida")), None)
            resuelta = any(d["estado"] != SIN_COMPROBAR or "revision" in d for d in propios)
            if anterior is None and (entera or resuelta):
                continue
            pendiente = {
                "pagina": convencion.pagina,
                "seccion": convencion.seccion,
                "cita": revisiones.citar(convencion, todas),
                "convencion": convencion.texto,
            }
            if anterior is not None:
                pendiente["anterior"] = anterior
            salida.append(pendiente)
    return salida, aplican


def revisada(repo: Path, entrada: object, autor: str, ia: bool) -> tuple[dict | None, list[str]]:
    """Devuelve la revisión que se guarda, o todo lo que la entrada tiene mal."""
    if not isinstance(entrada, dict):
        return None, ["no es un objeto"]
    mal = [f"no se conoce el campo {campo}" for campo in sorted(set(entrada) - CAMPOS)]
    textos = {campo: entrada.get(campo, "") for campo in ("pagina", "seccion", "cita", "estado", "nota", "comprobable")}
    mal += [f"{campo} no es un texto" for campo, valor in textos.items() if not isinstance(valor, str)]
    evidencia, otros = entrada.get("evidencia", []), entrada.get("archivos", [])
    if not isinstance(evidencia, list) or not all(
        isinstance(e, dict) and set(e) <= {"archivo", "texto"} and isinstance(e.get("archivo"), str)
        and isinstance(e.get("texto", ""), str)
        for e in evidencia
    ):
        mal.append("evidencia es una lista de {archivo, texto}")
        evidencia = []
    if not isinstance(otros, list) or not all(isinstance(nombre, str) for nombre in otros):
        mal.append("archivos es una lista de rutas")
        otros = []
    if mal:
        return None, mal

    nombre, estado, cita = Path(textos["pagina"]).name, textos["estado"], textos["cita"].strip()
    todas = convenciones_de(nombre) if nombre in PAGINAS or nombre in GENERALES else []
    halladas = [c for c in todas if c.seccion == textos["seccion"] and cita and cita in c.texto]
    if len(halladas) != 1:
        mal.append(f"la cita está en {len(halladas)} convenciones de la sección, y no en una")
    if estado not in (*revisiones.ESTADOS, QUITAR):
        mal.append(f"el estado «{estado}» no es {', '.join(revisiones.ESTADOS)} ni {QUITAR}")

    limpia = []
    for parte in evidencia:
        archivo, texto = parte["archivo"].replace("\\", "/"), parte.get("texto", "").replace("\r\n", "\n").strip("\n")
        limpia.append({"archivo": archivo, "texto": texto})
        if archivo not in revisiones.archivos(repo):
            mal.append(f"{archivo} no está en el repositorio, o git lo ignora")
        elif not (repo / archivo).is_file():
            mal.append(f"{archivo} no existe")
        elif not texto.strip() and ia:
            mal.append(f"la evidencia de {archivo} no cita su texto")
        elif texto.encode() not in revisiones.contenido(repo / archivo):
            mal.append(f"{archivo} no contiene «{texto[:80]}»")
    mirados = [archivo.replace("\\", "/") for archivo in otros]
    mal += [f"{archivo} no está en el repositorio, o git lo ignora" for archivo in mirados
            if archivo not in revisiones.archivos(repo) or not (repo / archivo).is_file()]
    if estado == revisiones.SIGUE and not limpia:
        mal.append("sin evidencia no se puede decir que la sigue")
    if estado in (revisiones.FALTA, revisiones.NO_APLICA, revisiones.INDETERMINADA):
        if not textos["nota"].strip():
            mal.append("la nota dice por qué, y está vacía")
        if ia and not limpia and not mirados:
            mal.append("archivos nombra lo que se miró, y está vacío")
    if mal:
        return None, mal
    return {
        "pagina": halladas[0].pagina,
        "seccion": halladas[0].seccion,
        "cita": revisiones.citar(halladas[0], todas),
        "huella": halladas[0].huella,
        "estado": estado,
        "evidencia": limpia,
        "archivos": {
            archivo: revisiones.huella_archivo(repo / archivo)
            for archivo in sorted({*mirados, *(parte["archivo"] for parte in limpia)})
        },
        "nota": textos["nota"].strip(),
        "comprobable": textos["comprobable"].strip(),
        "autor": autor,
        "ia": ia,
        "fecha": datetime.date.today().isoformat(),
    }, []


def registrar(repo: Path, texto: str, autor: str, ia: bool) -> int:
    try:
        entradas = json.loads(texto)
    except ValueError as error:
        raise SystemExit(f"No se guarda nada: no es JSON: {error}") from error
    if not isinstance(entradas, list) or not entradas:
        raise SystemExit("No se guarda nada: hace falta una lista con al menos una revisión.")
    nuevas, errores = [], []
    for numero, entrada in enumerate(entradas, 1):
        revision, mal = revisada(repo, entrada, autor, ia)
        cita = entrada.get("cita", "") if isinstance(entrada, dict) else ""
        errores += [f"  - {numero}, «{cita}»: {motivo}" for motivo in mal]
        if revision is not None:
            nuevas.append(revision)
    repetidas = [r["cita"] for r in nuevas if [n["huella"] for n in nuevas].count(r["huella"]) > 1]
    errores += [f"  - «{cita}» está más de una vez" for cita in dict.fromkeys(repetidas)]
    if errores:
        raise SystemExit("\n".join(["No se guarda nada:", *errores]))

    # Lo que la lista vuelve a revisar se reemplaza, y se va lo de una convención que ya no existe.
    todas = [c for nombre in (*GENERALES, *sorted(PAGINAS - {"README.md"})) for c in convenciones_de(nombre)]
    huellas = {revision["huella"] for revision in nuevas}
    quedan, idas = [], 0
    for vieja in revisiones.cargar(repo):
        convencion, _ = revisiones.ubicar(vieja, todas)
        if convencion is None:
            idas += 1
        elif convencion.huella not in huellas:
            quedan.append(vieja)
    guardadas = [revision for revision in nuevas if revision["estado"] != QUITAR]
    revisiones.guardar(repo, quedan + guardadas)
    print(f"{repo.name}: {len(guardadas)} guardadas, {len(nuevas) - len(guardadas)} quitadas")
    if idas:
        print(f"  Se fueron {idas} de convenciones que ya no existen.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Registra lo que se revisó de un repositorio contra canone.")
    parser.add_argument("repo", type=Path)
    parser.add_argument("--pagina", help="las que faltan de una página, con su texto, en JSON")
    parser.add_argument("--registrar", metavar="ARCHIVO", help="guarda la lista de un archivo JSON, o de stdin con -")
    parser.add_argument("--ia", metavar="MODELO", help="con --registrar: la revisó una IA, y cuál")
    args = parser.parse_args()

    # La consola de Windows no es UTF-8 y los nombres de archivo llevan acentos.
    for canal in (sys.stdin, sys.stdout, sys.stderr):
        canal.reconfigure(encoding="utf-8")

    repo: Path = args.repo.resolve()
    if not (repo / ".git").exists():
        raise SystemExit(f"{repo} no es la raíz de un repositorio de git.")
    if repo == CANONE:
        raise SystemExit("Las convenciones de canone no se aplican a canone.")
    if args.registrar:
        texto = sys.stdin.read() if args.registrar == "-" else Path(args.registrar).read_text(encoding="utf-8-sig")
        autor = args.ia or subprocess.run(
            ["git", "-C", str(repo), "config", "user.name"], capture_output=True, text=True, encoding="utf-8"
        ).stdout.strip()
        if not autor:
            raise SystemExit("git no tiene user.name: no se sabe quién la revisó.")
        return registrar(repo, texto, autor, bool(args.ia))

    faltan, aplican = pendientes(repo)
    if args.pagina:
        nombre = Path(args.pagina).name
        if nombre not in PAGINAS and nombre not in GENERALES:
            raise SystemExit(f"{args.pagina} no es una página de canone.")
        print(json.dumps([f for f in faltan if Path(f["pagina"]).name == nombre], ensure_ascii=False, indent=1))
        return 0
    por_pagina = Counter(f["pagina"] for f in faltan)
    print(f"{repo.name}: {len(faltan)} por revisar de {sum(aplican.values())}")
    for pagina, cuantas in aplican.items():
        print(f"  - {pagina}: {por_pagina[pagina]} de {cuantas}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
