"""Lo que una persona o una IA revisó de un repositorio contra las convenciones de canone.

Es para lo que ninguna herramienta comprueba (README.md, «Revisión de un repositorio»). Vive en el
repositorio, en .canone/revisiones.json, y se escribe con scripts/revisar.py. verificar.py lo suma a
--json, aparte de lo que comprueba, y nunca hace fallar el CI.

Una convención no tiene id. Se guarda la huella de su texto, con una cita para leerla: si la huella ya
no está y la cita sí, la convención cambió. De cada archivo que se miró se guarda también su huella.
"""
from __future__ import annotations

import functools
import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

ARCHIVO = Path(".canone/revisiones.json")

SIGUE, FALTA, NO_APLICA, INDETERMINADA = "sigue", "falta", "no_aplica", "indeterminada"
ESTADOS = (SIGUE, FALTA, NO_APLICA, INDETERMINADA)

NOTA = re.compile(r"(Estándar|Estándares|Contrato|Plantilla|Página)\b[^:.]{0,3}:")


@dataclass(frozen=True)
class Convencion:
    """Una convención de una página: una viñeta, un ítem, una tabla, una estructura o un párrafo."""

    pagina: str  # desde la raíz de canone: plataformas/qt.md
    seccion: str
    texto: str

    @property
    def huella(self) -> str:
        return hashlib.sha256(self.texto.encode()).hexdigest()[:16]


def clase(linea: str) -> str:
    if linea.startswith("```"):
        return "estructura"
    if re.match(r"#{1,6} ", linea):
        return "titulo"
    if linea.startswith("- "):
        return "viñeta"
    if linea.startswith("|"):
        return "tabla"
    return "item" if re.match(r"\d+\. ", linea) else "parrafo"


def bloques(lineas: list[str]) -> list[tuple[str, str]]:
    """Devuelve la clase y el texto de cada bloque de Markdown."""
    salida = []
    i = 0
    while i < len(lineas):
        if not lineas[i].strip():
            i += 1
            continue
        inicio, tipo = i, clase(lineas[i])
        i += 1
        if tipo == "estructura":
            while i < len(lineas) and not lineas[i].startswith("```"):
                i += 1
            i += 1
        elif tipo in ("viñeta", "item"):
            # Sigue mientras las líneas tengan sangría, también después de una en blanco.
            fin = i
            while i < len(lineas) and (not lineas[i].strip() or lineas[i][0] == " "):
                i += 1
                if lineas[i - 1].strip():
                    fin = i
            i = fin
        elif tipo != "titulo":
            while i < len(lineas) and lineas[i].strip() and clase(lineas[i]) == tipo:
                i += 1
        salida.append((tipo, "\n".join(lineas[inicio:i])))
    return salida


def convenciones(pagina: str, texto: str) -> list[Convencion]:
    """Devuelve las convenciones de una página, sin «Cumplimiento» ni los párrafos que son notas.

    El párrafo que presenta una tabla o una estructura es parte de ella.
    """
    salida: list[Convencion] = []
    seccion = ""
    pendiente = ""

    def agregar(bloque: str) -> None:
        if seccion not in ("", "Cumplimiento"):
            salida.append(Convencion(pagina, seccion, bloque))

    for tipo, bloque in bloques(texto.splitlines()):
        if pendiente and tipo in ("tabla", "estructura"):
            agregar(f"{pendiente}\n\n{bloque}")
            pendiente = ""
            continue
        if pendiente:
            agregar(pendiente)
            pendiente = ""
        if tipo == "titulo":
            if bloque.startswith("## "):
                seccion = bloque[3:].strip()
        elif tipo == "parrafo" and NOTA.match(bloque):
            continue
        elif tipo == "parrafo" and bloque.endswith(":"):
            pendiente = bloque
        else:
            agregar(bloque)
    if pendiente:
        agregar(pendiente)
    return salida


def citar(convencion: Convencion, todas: list[Convencion]) -> str:
    """Devuelve las primeras palabras de una convención que ninguna otra de su sección tiene."""
    otras = [c.texto for c in todas if c.seccion == convencion.seccion and c != convencion]
    for linea in convencion.texto.split("\n"):
        palabras = re.sub(r"^\s*(- |\d+\. |```\w*)", "", linea).split(" ")
        for cuantas in range(min(3, len(palabras)), len(palabras) + 1):
            cita = " ".join(palabras[:cuantas]).strip()
            if len(cita) > 3 and cita in convencion.texto and not any(cita in otra for otra in otras):
                return cita
    raise ValueError(f"{convencion.pagina}, «{convencion.seccion}»: ninguna cita distingue «{convencion.texto[:80]}»")


# --- los archivos del repositorio ---


@functools.cache
def archivos(repo: Path) -> frozenset[str]:
    """Devuelve lo que git sigue o seguiría: lo ignorado, como un .env, no se cita."""
    salida = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    return frozenset(nombre for nombre in salida.split("\0") if nombre)


@functools.cache
def contenido(ruta: Path) -> bytes:
    """Devuelve un archivo con LF, para que valga igual en cada sistema."""
    return ruta.read_bytes().replace(b"\r\n", b"\n")


def huella_archivo(ruta: Path) -> str:
    return hashlib.sha256(contenido(ruta)).hexdigest()[:16] if ruta.is_file() else ""


# --- lo registrado ---


def cargar(repo: Path) -> list[dict]:
    """Devuelve lo registrado. Un archivo que no se puede leer detiene: seguir lo perdería."""
    ruta = repo / ARCHIVO
    if not ruta.is_file():
        return []
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        assert isinstance(datos, list)
        for revision in datos:
            assert revision["estado"] in ESTADOS, revision["estado"]
            assert all(isinstance(revision[c], str) for c in ("pagina", "seccion", "cita", "huella", "autor", "fecha"))
            assert isinstance(revision["archivos"], dict)
    except (ValueError, KeyError, TypeError, AssertionError) as error:
        raise SystemExit(f"{ruta} no se puede leer: {type(error).__name__} {error}") from error
    return datos


def guardar(repo: Path, revisiones: list[dict]) -> None:
    """Escribe lo registrado, ordenado para que un diff muestre solo lo que cambió."""
    ruta = repo / ARCHIVO
    ruta.parent.mkdir(exist_ok=True)
    ordenadas = sorted(revisiones, key=lambda r: (r["pagina"], r["seccion"], r["cita"], r["huella"]))
    al_lado = ruta.with_suffix(".tmp")
    al_lado.write_text(json.dumps(ordenadas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(al_lado, ruta)


def ubicar(revision: dict, todas: list[Convencion]) -> tuple[Convencion | None, bool]:
    """Devuelve la convención de una revisión, y si es el mismo texto que se revisó."""
    iguales = [c for c in todas if c.huella == revision["huella"]]
    en_su_lugar = [c for c in iguales if (c.pagina, c.seccion) == (revision["pagina"], revision["seccion"])]
    for candidatas in (en_su_lugar, iguales):
        if len(candidatas) == 1:
            return candidatas[0], True
    citadas = [
        c
        for c in todas
        if (c.pagina, c.seccion) == (revision["pagina"], revision["seccion"]) and revision["cita"] in c.texto
    ]
    return (citadas[0], False) if len(citadas) == 1 else (None, False)


def vencida(repo: Path, revision: dict, misma: bool) -> str:
    """Devuelve por qué hay que volver a revisar, o nada si sigue vigente."""
    if not misma:
        return "cambió la convención"
    cambiados = [nombre for nombre, huella in revision["archivos"].items() if huella_archivo(repo / nombre) != huella]
    return f"cambió {', '.join(sorted(cambiados))}" if cambiados else ""
