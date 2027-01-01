# -*- coding: utf-8 -*-
"""Comprueba que un repositorio cumpla las convenciones de canone.

    python scripts/verificar.py --repo ../navetta
    python scripts/verificar.py --todos ..
    python scripts/verificar.py --canone
    python scripts/verificar.py --repo ../navetta --json

Con --canone comprueba las páginas, la plantilla, los workflows y las comprobaciones de canone, y
lista aparte, sin contarlas, las filas de comprobaciones/ que están por volver a comprobarse.

Con --repo o --todos lista aparte, sin contarlas, las recomendaciones que el repositorio no sigue:
una regla que un documento escribe con «debería».

Cada incumplimiento nombra el documento que escribe su regla. Falla con código 1 y la lista de
incumplimientos. Un incumplimiento que un ADR aceptado del repositorio nombra en «Se aparta de» se
informa aparte y no cuenta (documentacion.md, «Formato»).

Con --json escribe, en lugar de la lista, el estado de cada sección de cada página en el repositorio:
si la sigue, le falta, se aparta, no le aplica o nadie la comprueba (README.md, «Verificación»).

Cada comprobación es una función que devuelve la lista de sus incumplimientos. Las de un
repositorio se llaman desde revisar(), y las de canone y las de las variables de GitHub, desde
main(). El texto de un incumplimiento es el que un ADR cita en «Se aparta de»: si cambia, el ADR
que lo citaba falla hasta que se actualice.
"""
from __future__ import annotations

import argparse
import ast
import functools
import importlib.util
import json
import re
import subprocess
import sys
import tomllib
import unicodedata
from pathlib import Path
from types import ModuleType
from typing import NamedTuple

import revisiones

CANONE = Path(__file__).resolve().parent.parent
PLANTILLA = CANONE / "plantilla"
PAGINAS = {pagina.name for pagina in (CANONE / "plataformas").glob("*.md")}

# plataformas/README.md, «En desarrollo»: de una página que empieza con la nota no se exige nada.
# Solo cuenta la nota anterior a la primera sección.
NOTA = "> **En desarrollo; no se implementa"


def ruta_pagina(nombre: str) -> Path:
    """Devuelve el archivo de una página, de plataformas/ o de la raíz, por su nombre."""
    return CANONE / "plataformas" / nombre if nombre in PAGINAS else CANONE / nombre


@functools.cache
def secciones(nombre: str) -> tuple[str, ...]:
    """Devuelve los títulos ## de una página, sin «Cumplimiento» ni los de un bloque de código."""
    texto = re.sub(r"(?ms)^```.*?^```", "", ruta_pagina(nombre).read_text(encoding="utf-8"))
    return tuple(t.strip() for t in re.findall(r"^## (.+)$", texto, re.M) if t.strip() != "Cumplimiento")


@functools.cache
def texto_seccion(nombre: str, seccion: str) -> str:
    """Devuelve lo que escribe una sección de una página, sin los párrafos que no son convenciones."""
    lineas: list[str] = []
    dentro = bloque = False
    for linea in ruta_pagina(nombre).read_text(encoding="utf-8").splitlines():
        if linea.startswith("```"):
            bloque = not bloque
        if not bloque and linea.startswith("## "):
            dentro = linea[3:].strip() == seccion
        elif dentro and not re.match(r"(Estándar|Estándares|Contrato|Plantilla|Página):", linea):
            lineas.append(linea)
    return "\n".join(lineas)


class Falla(str):
    """Un incumplimiento: su texto, con la página, la sección y la convención que lo escriben.

    La página es la que nombra el texto, salvo la que se pasa. La convención se nombra con una
    cita, como en «Cumplimiento»; sin ella, es la que comprueban las filas de la sección, si es
    una sola. Una sección o una cita que no existe es un error de este script, y no se calla.

    Lo que impide son las secciones que sin ese archivo no se miran: que ahí no haya otro
    incumplimiento no dice nada.
    """

    pagina: str
    seccion: str
    citas: tuple[str, ...]
    impide: tuple[tuple[str, str], ...]

    def __new__(
        cls, seccion: str, texto: str, pagina: str = "", cita: str = "", impide: tuple[tuple[str, str], ...] = ()
    ) -> Falla:
        falla = super().__new__(cls, texto)
        falla.pagina = pagina or texto.split(":", 1)[0].rsplit("/", 1)[-1]
        falla.seccion = seccion
        falla.citas = (cita,) if cita else ()
        falla.impide = impide
        if seccion not in secciones(falla.pagina):
            raise ValueError(f"{falla.pagina} no tiene la sección «{seccion}»: {texto}")
        if cita and texto_seccion(falla.pagina, seccion).count(cita) != 1:
            raise ValueError(f"{falla.pagina}, «{seccion}», no tiene una sola vez «{cita}»: {texto}")
        return falla


def vigentes() -> set[str]:
    """Devuelve las páginas de plataformas/ que no están en desarrollo."""
    return {
        pagina
        for pagina in PAGINAS
        if NOTA not in (CANONE / "plataformas" / pagina).read_text(encoding="utf-8").split("\n## ", 1)[0]
    }

CANONICOS = [
    Path("server/alembic.ini"),
    Path("server/alembic/README"),
    Path("server/alembic/env.py"),
    Path("server/alembic/script.py.mako"),
    Path("server/src/app/__init__.py"),
    Path("server/src/app/database.py"),
    Path("server/src/app/tracing.py"),
    Path("server/src/app/openapi.py"),
    Path("server/src/app/models/__init__.py"),
    Path("server/src/app/models/base.py"),
    Path("server/src/app/models/event/__init__.py"),
    Path("server/src/app/models/ruff.toml"),
    Path("server/src/app/mock_data/__init__.py"),
    Path("server/src/app/routers/__init__.py"),
    Path("server/src/app/routers/problems.py"),
    Path("server/src/app/schemas/__init__.py"),
    Path("server/src/app/schemas/base.py"),
    Path("server/src/app/schemas/page.py"),
    Path("server/src/app/seeders/__init__.py"),
    Path("server/src/app/services/__init__.py"),
    Path("server/src/app/services/files.py"),
    Path("server/src/app/services/rows.py"),
    Path("server/src/app/store.py"),
    Path("server/tests/__init__.py"),
    Path("server/tests/test_conventions.py"),
    Path("server/tests/test_events.py"),
    Path("server/tests/test_files.py"),
    Path("server/tests/test_tasks.py"),
]

# plataformas/fastapi.md, «Proyecto»: los de un servidor con cuentas, que es el que tiene models/account/.
CUENTAS = [
    Path("server/src/app/blocklist.txt"),
    Path("server/src/app/models/account/__init__.py"),
    Path("server/src/app/models/account/account.py"),
    Path("server/src/app/models/account/account_session.py"),
    Path("server/src/app/models/account/division.py"),
    Path("server/src/app/models/account/held_address.py"),
    Path("server/src/app/models/account/invitation.py"),
    Path("server/src/app/models/account/passkey.py"),
    Path("server/src/app/models/account/password.py"),
    Path("server/src/app/models/account/phone.py"),
    Path("server/src/app/models/account/push_fid.py"),
    Path("server/src/app/models/account/push_subscription.py"),
    Path("server/src/app/models/account/recovery.py"),
    Path("server/src/app/models/account/recovery_address.py"),
    Path("server/src/app/models/account/recovery_code.py"),
    Path("server/src/app/models/account/role_permission.py"),
    Path("server/src/app/models/account/tenant.py"),
    Path("server/src/app/models/account/throttled.py"),
    Path("server/src/app/pages.py"),
    Path("server/src/app/routers/account.py"),
    Path("server/src/app/routers/accounts.py"),
    Path("server/src/app/routers/held_addresses.py"),
    Path("server/src/app/routers/invitations.py"),
    Path("server/src/app/routers/auth.py"),
    Path("server/src/app/routers/authorization.py"),
    Path("server/src/app/routers/fcm.py"),
    Path("server/src/app/routers/messages.py"),
    Path("server/src/app/routers/passkey.py"),
    Path("server/src/app/routers/password.py"),
    Path("server/src/app/routers/recovery.py"),
    Path("server/src/app/routers/roles.py"),
    Path("server/src/app/routers/sms.py"),
    Path("server/src/app/routers/stats.py"),
    Path("server/src/app/routers/tenants.py"),
    Path("server/src/app/routers/web_push.py"),
    Path("server/src/app/routers/websocket.py"),
    Path("server/src/app/schemas/account.py"),
    Path("server/src/app/schemas/accounts.py"),
    Path("server/src/app/schemas/held_addresses.py"),
    Path("server/src/app/schemas/invitations.py"),
    Path("server/src/app/schemas/auth.py"),
    Path("server/src/app/schemas/authorization.py"),
    Path("server/src/app/schemas/fcm.py"),
    Path("server/src/app/schemas/messages.py"),
    Path("server/src/app/schemas/roles.py"),
    Path("server/src/app/schemas/tenants.py"),
    Path("server/src/app/schemas/web_push.py"),
    Path("server/src/app/schemas/websocket.py"),
    Path("server/src/app/services/account.py"),
    Path("server/src/app/services/accounts.py"),
    Path("server/src/app/services/held_addresses.py"),
    Path("server/src/app/services/invitations.py"),
    Path("server/src/app/services/attestation.py"),
    Path("server/src/app/services/authenticators.py"),
    Path("server/src/app/services/authorization.py"),
    Path("server/src/app/services/channel.py"),
    Path("server/src/app/services/clients.py"),
    Path("server/src/app/services/codes.py"),
    Path("server/src/app/services/sending.py"),
    Path("server/src/app/seeders/role_permissions.py"),
    Path("server/src/app/services/divisions.py"),
    Path("server/src/app/services/fcm.py"),
    Path("server/src/app/services/limits.py"),
    Path("server/src/app/services/messages.py"),
    Path("server/src/app/services/notices.py"),
    Path("server/src/app/services/passkeys.py"),
    Path("server/src/app/services/passwords.py"),
    Path("server/src/app/services/push.py"),
    Path("server/src/app/services/recovery.py"),
    Path("server/src/app/services/registration.py"),
    Path("server/src/app/services/roles.py"),
    Path("server/src/app/services/scope.py"),
    Path("server/src/app/services/sessions.py"),
    Path("server/src/app/services/sms.py"),
    Path("server/src/app/services/tenants.py"),
    Path("server/src/app/services/web_push.py"),
    Path("server/src/app/services/webhooks.py"),
    Path("server/src/app/services/websocket.py"),
    Path("server/src/app/translations.py"),
    Path("server/tests/authenticator.py"),
    Path("server/tests/test_account.py"),
    Path("server/tests/test_accounts.py"),
    Path("server/tests/test_divisions.py"),
    Path("server/tests/test_held_addresses.py"),
    Path("server/tests/test_invitations.py"),
    Path("server/tests/test_authorization.py"),
    Path("server/tests/test_sending.py"),
    Path("server/tests/test_messages.py"),
    Path("server/tests/test_methods.py"),
    Path("server/tests/test_passkeys.py"),
    Path("server/tests/test_passwords.py"),
    Path("server/tests/test_push.py"),
    Path("server/tests/test_recovery.py"),
    Path("server/tests/test_registration.py"),
    Path("server/tests/test_roles.py"),
    Path("server/tests/test_sessions.py"),
    Path("server/tests/test_sms.py"),
    Path("server/tests/test_tenants.py"),
    Path("server/tests/test_websocket.py"),
]

# Lo demás de plantilla/server/, que cada repositorio completa.
COMPLETABLES = [
    Path("server/alembic/versions/82f87036a005_accounts.py"),
    Path("server/alembic/versions/4f1c9d27be60_verification.py"),
    Path("server/alembic/versions/8701682cc865_contact.py"),
    Path("server/alembic/versions/c5e20a7d31b4_video_call.py"),
    Path("server/alembic/versions/d34c1b992b0b_event_log.py"),
    Path("server/openapi.json"),
    Path("server/pyproject.toml"),
    Path("server/sample.json"),
    Path("server/src/app/clients.py"),
    Path("server/src/app/colors.py"),
    Path("server/src/app/config.py"),
    Path("server/src/app/dependencies.py"),
    Path("server/src/app/enums.py"),
    Path("server/src/app/errors.py"),
    Path("server/src/app/ijson.py"),
    Path("server/src/app/locale/es/LC_MESSAGES/messages.po"),
    Path("server/src/app/main.py"),
    Path("server/src/app/methods.py"),
    Path("server/src/app/models/event/event_log.py"),
    Path("server/src/app/push.py"),
    Path("server/src/app/routers/health.py"),
    Path("server/src/app/schemas/health.py"),
    Path("server/src/app/services/calling.py"),
    Path("server/src/app/services/cleanup.py"),
    Path("server/src/app/services/events.py"),
    Path("server/src/app/services/health.py"),
    Path("server/src/app/services/received_mail.py"),
    Path("server/src/app/services/transport.py"),
    Path("server/src/app/services/verified.py"),
    Path("server/src/app/tasks.py"),
    Path("server/tests/conftest.py"),
    Path("server/tests/test_health.py"),
    Path("server/tests/test_transport.py"),
    Path("server/uv.lock"),
]

# transversal.md, «Mapas»: el estilo oscuro, en un servidor que lo entrega.
OSCURO = [Path("server/src/app/map_dark.json")]

# plataformas/fastapi.md, «Contacto»: los de un servidor que lo adopta, el que tiene routers/contact.py.
CONTACTO = [
    Path("server/src/app/models/contact/__init__.py"),
    Path("server/src/app/models/contact/contact_address.py"),
    Path("server/src/app/models/contact/contact_message.py"),
    Path("server/src/app/models/contact/contact_notice.py"),
    Path("server/src/app/models/contact/contact_request.py"),
    Path("server/src/app/routers/contact.py"),
    Path("server/src/app/schemas/contact.py"),
    Path("server/src/app/services/contact.py"),
    Path("server/tests/test_contact.py"),
]

# plataformas/fastapi.md, «Verificación»: los de un servidor que la adopta, el que tiene
# routers/verifications.py.
VERIFICACION = [
    Path("server/src/app/models/stored.py"),
    Path("server/src/app/models/verification/__init__.py"),
    Path("server/src/app/models/verification/verification.py"),
    Path("server/src/app/models/verification/verification_file.py"),
    Path("server/src/app/routers/verifications.py"),
    Path("server/src/app/schemas/verifications.py"),
    Path("server/src/app/services/uploads.py"),
    Path("server/src/app/services/verifications.py"),
    Path("server/tests/test_uploads.py"),
    Path("server/tests/test_verifications.py"),
]
VERIFICADOS = Path("server/src/app/services/verified.py")

# plataformas/fastapi.md, «Videollamada»: los de un servidor que la adopta, el que tiene
# routers/video_calls.py. Comparte con la verificación los que reciben una imagen.
VIDEOLLAMADA = [
    Path("server/src/app/models/call/__init__.py"),
    Path("server/src/app/models/call/video_call.py"),
    Path("server/src/app/routers/video_calls.py"),
    Path("server/src/app/schemas/video_calls.py"),
    Path("server/src/app/services/call_reason.py"),
    Path("server/src/app/services/video_calls.py"),
    Path("server/src/app/services/video_rooms.py"),
    Path("server/tests/test_video_calls.py"),
]
IMAGENES = [Path("server/src/app/models/stored.py"), Path("server/src/app/services/uploads.py")]
# Y los que unen las dos.
VERIFICACION_POR_VIDEO = [
    Path("server/src/app/services/verification_calls.py"),
    Path("server/tests/test_verification_calls.py"),
]
MOTIVOS = Path("server/src/app/services/calling.py")

# plataformas/sveltekit.md, «Videollamada»: lo que copian sin editar la web donde se llama y el panel
# donde se atiende, los que tienen video-call.svelte.ts.
LLAMADA_WEB = Path("src/lib/call")
LLAMADA_WEB_COPIAS = ("signals.ts", "video-call.svelte.ts", "video-call.test.ts")
# Y lo del panel, el que tiene attendance.svelte.ts.
ATENCION_WEB_COPIAS = ("attendance.svelte.ts", "attendance.test.ts")

# plataformas/flutter.md, «Videollamada»: lo que copia sin editar, en su lib/, la app o el paquete de
# packages/ donde una persona llama, el que tiene video_call_controller.dart.
LLAMADA_FLUTTER = (
    "lib/data/repositories/call_repository.dart",
    "lib/data/services/room_service.dart",
    "lib/data/services/rtc_service.dart",
    "lib/domain/models/call_standing.dart",
    "lib/domain/models/room_signal.dart",
    "lib/ui/call/video_call_controller.dart",
    "lib/ui/call/view_models/call_photo_view_model.dart",
    "lib/ui/call/view_models/call_view_model.dart",
)
# Y el que une la llamada con la verificación.
CAMARA_DE_LLAMADA = "lib/ui/call/lent_camera_service.dart"

# plataformas/sveltekit.md, «Verificación»: lo que copia sin editar la web donde la persona se
# verifica, la que tiene verified.ts, y el panel donde se decide, el que tiene decision.svelte.ts.
VERIFICADOS_WEB = Path("src/lib/verification/verified.ts")
VERIFICACION_WEB = {
    "web": (VERIFICADOS_WEB, ("camera.svelte.ts", "photo.ts", "photo.test.ts")),
    "panel": (Path("src/lib/verification/decision.svelte.ts"), ("decision.svelte.ts", "decision.test.ts")),
}

# plataformas/flutter.md, «Verificación»: lo que copia sin editar, en su lib/, la app o el paquete
# de packages/ que verifica a una persona, el que tiene verified.dart.
VERIFICADOS_FLUTTER = Path("lib/config/verified.dart")
VERIFICACION_FLUTTER = (
    "lib/data/repositories/verification_repository.dart",
    "lib/data/services/camera_service.dart",
    "lib/data/services/photo_editor.dart",
    "lib/domain/models/shot.dart",
    "lib/domain/models/verifications.dart",
    "lib/ui/verification/view_models/photo_view_model.dart",
    "lib/ui/verification/view_models/start_view_model.dart",
    "lib/ui/verification/view_models/verification_view_model.dart",
    "lib/ui/verification/viewfinder_controller.dart",
)

# plataformas/flet.md, «Código por SMS»: la extensión de Flet que lee el código del SMS.
SMS = [
    Path("packages/sms/.gitignore"),
    Path("packages/sms/pyproject.toml"),
    Path("packages/sms/src/flet_sms/__init__.py"),
    Path("packages/sms/src/flet_sms/sms.py"),
    Path("packages/sms/src/flutter/flet_sms/pubspec.yaml"),
    Path("packages/sms/src/flutter/flet_sms/lib/flet_sms.dart"),
    Path("packages/sms/src/flutter/flet_sms/lib/src/extension.dart"),
    Path("packages/sms/src/flutter/flet_sms/lib/src/sms_code.dart"),
]

# plataformas/autenticacion.md, «Passkeys»: el plugin de Flutter y la extensión de Flet que usan la
# passkey con la API del sistema, en Android, iOS, macOS y Windows.
PASSKEY = [
    Path("packages/passkey/.gitignore"),
    Path("packages/passkey/pyproject.toml"),
    Path("packages/passkey/src/flet_passkey/__init__.py"),
    Path("packages/passkey/src/flet_passkey/passkey.py"),
    Path("packages/passkey/src/flutter/flet_passkey/pubspec.yaml"),
    Path("packages/passkey/src/flutter/flet_passkey/lib/flet_passkey.dart"),
    Path("packages/passkey/src/flutter/flet_passkey/lib/src/extension.dart"),
    Path("packages/passkey/src/flutter/flet_passkey/lib/src/passkey_service.dart"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/pubspec.yaml"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/analysis_options.yaml"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/lib/passkey.dart"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/android/build.gradle.kts"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/android/settings.gradle.kts"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/android/src/main/AndroidManifest.xml"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/android/src/main/kotlin/canone/passkey/PasskeyPlugin.kt"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/darwin/passkey.podspec"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/darwin/passkey/Package.swift"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/darwin/passkey/Sources/passkey/PasskeyPlugin.swift"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/windows/CMakeLists.txt"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/windows/include/passkey/passkey_plugin_c_api.h"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/windows/passkey_plugin.cpp"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/windows/passkey_plugin.h"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/windows/passkey_plugin_c_api.cpp"),
    Path("packages/passkey/src/flutter/flet_passkey/passkey/test/windows_test.dart"),
]

# Una pieza se llama por dónde corre; el sufijo, cuando hay varias en el mismo lugar, es del
# dominio. `panel` y `landing` son las dos excepciones, con el nombre que ya usa la industria, y una
# pieza en Java, con `dependencies.txt`, lleva el nombre de su jar (java.md).
PREFIJOS = ("server", "web", "mobile", "desktop")
FIJAS = {"panel", "landing", "packages", "docs", "scripts", "brand"}


def nombre_valido(nombre: str) -> bool:
    if nombre in FIJAS:
        return True
    base, _, rol = nombre.partition("-")
    if base not in PREFIJOS:
        return False
    return rol.isidentifier() or not rol


def normalizar(texto: str) -> str:
    return texto.replace("\r\n", "\n").rstrip() + "\n"


# principios.md, «Nombres»: a lo sumo cuatro palabras. Se revisan las funciones, los métodos y las
# clases; las variables y los atributos se revisan leyendo, porque ahí caen los campos de una API
# externa. Las excepciones que se detectan solas: las pruebas, lo marcado como override, el código
# generado (lo que git ignora, o lo que lo dice en su cabecera) y el sufijo de las clases de
# schemas/.
MAXIMO_PALABRAS = 4
PRUEBAS = {"tests", "test", "androidTest", "integration_test"}
PALABRA = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z0-9]+|[A-Z]+")
DECLARACION = {
    ".dart": re.compile(
        r"^\s*(?:(?:static|external|abstract)\s+)*(?:class\s+(\w+)"
        r"|(?:void|bool|int|double|num|dynamic|[A-Z]\w*)(?:<[^()=;]*>)?\??\s+(\w+)\s*(?:<[^()]*>)?\()",
        re.M,
    ),
    ".kt": re.compile(r"^\s*(?:[a-z]+\s+)*(?:class|interface|object|fun)\s+(?:<[^>]*>\s*)?(?:\w+\.)?(\w+)", re.M),
    ".ts": re.compile(
        r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\*?\s+(\w+)|class\s+(\w+)"
        r"|(?:const|let)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*(?::[^=]*)?=>)",
        re.M,
    ),
}
DECLARACION[".svelte"] = DECLARACION[".ts"]
OVERRIDE = {".dart": re.compile(r"@override\s*$"), ".kt": re.compile(r"\boverride\b"), ".ts": re.compile(r"\boverride\b")}
OVERRIDE[".svelte"] = OVERRIDE[".ts"]


def palabras(nombre: str) -> int:
    return len(PALABRA.findall(nombre.strip("_$")))


def generado(texto: str) -> bool:
    cabecera = texto[:500].lower()
    return "generated" in cabecera or "do not edit" in cabecera


def es_prueba(archivo: Path) -> bool:
    nombre = archivo.name
    return (
        bool(PRUEBAS & set(archivo.parts))
        or nombre.startswith("test_")
        or nombre == "conftest.py"
        or re.search(r"[._-](test|spec)\.\w+$", nombre) is not None
        or nombre.endswith(("_test.dart", "Test.kt"))
    )


def nombres_python(texto: str, en_schemas: bool) -> list[tuple[int, str, int]]:
    largos = []
    for nodo in ast.walk(ast.parse(texto)):
        if not isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        decoradores = {getattr(d, "id", getattr(d, "attr", "")) for d in nodo.decorator_list}
        if "override" in decoradores or nodo.name.startswith("test"):
            continue
        cuenta = palabras(nodo.name) - (1 if en_schemas and isinstance(nodo, ast.ClassDef) else 0)
        if cuenta > MAXIMO_PALABRAS:
            largos.append((nodo.lineno, nodo.name, cuenta))
    return largos


def nombres_otros(texto: str, sufijo: str) -> list[tuple[int, str, int]]:
    largos = []
    lineas = texto.splitlines()
    for coincidencia in DECLARACION[sufijo].finditer(texto):
        grupo = next(i for i, g in enumerate(coincidencia.groups(), 1) if g)
        nombre = coincidencia.group(grupo)
        linea = texto.count("\n", 0, coincidencia.start(grupo)) + 1
        anterior = lineas[linea - 2] if linea > 1 else ""
        if OVERRIDE[sufijo].search(lineas[linea - 1]) or OVERRIDE[sufijo].search(anterior):
            continue
        if nombre.startswith("test"):
            continue
        cuenta = palabras(nombre)
        if cuenta > MAXIMO_PALABRAS:
            largos.append((linea, nombre, cuenta))
    return largos


def listar(repo: Path) -> list[str]:
    """Lo que git sigue o seguiría: lo ignorado no es del repositorio."""
    return subprocess.run(
        ["git", "-C", str(repo), "ls-files", "--cached", "--others", "--exclude-standard"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout.splitlines()


# repositorio.md, «Scripts de shell»: POSIX ignora -e en un comando que empieza con !.
NEGACION = re.compile(r"^\s*!\s")
CON_E = re.compile(r"^\s*set\s+-[a-z]*e", re.M)


def negaciones(raiz: Path, archivos: list[str]) -> list[str]:
    """Las líneas que niegan un comando con ! en un script de sh con set -e: nunca lo cortan."""
    fallas: list[str] = []
    for rel in archivos:
        if not rel.endswith(".sh") or not (raiz / rel).is_file():
            continue
        texto = (raiz / rel).read_text(encoding="utf-8", errors="replace")
        if not CON_E.search(texto):
            continue
        for numero, linea in enumerate(texto.splitlines(), start=1):
            if NEGACION.match(linea):
                fallas.append(
                    Falla("Scripts de shell", f"repositorio.md: {rel}:{numero} niega con ! bajo set -e, y la línea nunca corta el script")
                )
    return fallas


def nombres_largos(repo: Path) -> list[str]:
    fallas = []
    for ruta in sorted(listar(repo)):
        relativo = Path(ruta)
        sufijo = relativo.suffix
        archivo = repo / relativo
        if sufijo not in (".py", *DECLARACION) or es_prueba(relativo) or not archivo.is_file():
            continue
        texto = archivo.read_text(encoding="utf-8", errors="replace")
        if generado(texto):
            continue
        if sufijo == ".py":
            try:
                largos = nombres_python(texto, "schemas" in relativo.parts)
            except SyntaxError:
                fallas.append(Falla("Nombres", f"principios.md: {relativo.as_posix()} no se pudo leer como Python"))
                continue
        else:
            largos = nombres_otros(texto, sufijo)
        for linea, nombre, cuenta in largos:
            fallas.append(Falla("Nombres", f"principios.md: {relativo.as_posix()}:{linea} {nombre} tiene {cuenta} palabras"))
    return fallas


# principios.md, «Nombres»: un identificador no repite el nombre del repositorio. Se revisa la
# configuración, donde el prefijo del proyecto es costumbre: las claves de los `.env.example`, los
# `String.fromEnvironment` de Dart y el `env_prefix` de pydantic-settings.
CONFIGURACION = {
    ".dart": re.compile(r"String\.fromEnvironment\(\s*['\"](\w+)['\"]"),
    ".py": re.compile(r"env_prefix\s*=\s*['\"](\w+)['\"]"),
}
CLAVE_ENV = re.compile(r"^\s*(?:export\s+)?([A-Za-z_]\w*)\s*=", re.M)


def configuracion_con_repositorio(repo: Path) -> list[str]:
    proyecto = re.sub(r"\W", "_", repo.resolve().name).upper()
    fallas = []
    for ruta in sorted(listar(repo)):
        relativo = Path(ruta)
        archivo = repo / relativo
        if relativo.name.endswith(".env.example"):
            patron = CLAVE_ENV
        elif relativo.suffix in CONFIGURACION:
            patron = CONFIGURACION[relativo.suffix]
        else:
            continue
        if not archivo.is_file():
            continue
        texto = archivo.read_text(encoding="utf-8", errors="replace")
        for coincidencia in patron.finditer(texto):
            nombre = coincidencia.group(1)
            if proyecto in nombre.upper().strip("_").split("_"):
                linea = texto.count("\n", 0, coincidencia.start(1)) + 1
                fallas.append(
                    Falla("Nombres", f"principios.md: {relativo.as_posix()}:{linea} {nombre} repite el nombre del repositorio")
                )
    return fallas


# plataformas/transversal.md, «Tema»: los colores de cada cliente se generan desde brand/tokens/ con
# scripts/tokens.py, y lo generado está al día. Se usa la copia de canone, así una copia editada no
# se revisa a sí misma.
def generador() -> ModuleType:
    especificacion = importlib.util.spec_from_file_location("tokens", PLANTILLA / "scripts/tokens.py")
    assert especificacion and especificacion.loader
    tokens = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(tokens)
    return tokens


def colores_generados(repo: Path) -> list[str]:
    tokens = generador()
    try:
        clientes = tokens.outputs(repo)
    except tokens.TokenError as error:
        return [Falla("Tema", f"plataformas/transversal.md: {error}")]
    if not clientes:
        return []
    return [Falla("Tema", f"plataformas/transversal.md: {falla}", cita="Lo generado se commitea") for falla in tokens.stale(repo)]


def colores_plantilla() -> list[str]:
    """Comprueba que los colores de plantilla/server/ salgan de plantilla/brand/tokens/."""
    tokens = generador()
    rel = Path("server/src/app/colors.py")
    if (PLANTILLA / rel).read_text(encoding="utf-8") != tokens.generate(PLANTILLA)[PLANTILLA / rel]:
        return [f"plataformas/transversal.md: plantilla/{rel.as_posix()} no sale de plantilla/brand/tokens/"]
    return []


# Lo que cita un archivo que se copia, si ni una fila ni la estructura de su sección lo nombran solo.
CITAS_COPIAS = {
    ("transversal.md", "Tema", "tokens.py"): "`scripts/tokens.py` genera en cada",
    ("flutter.md", "Proyecto", "gradle-wrapper.properties"): "El JDK, Gradle, AGP y Kotlin",
}


def lugar(canonico: Path, nombre: str) -> tuple[str, str]:
    """Devuelve la página y la sección que piden un archivo que se copia sin editar."""
    rel = canonico.relative_to(PLANTILLA)
    if rel in CONTACTO:
        return "fastapi.md", "Contacto"
    if rel in VERIFICACION:
        return "fastapi.md", "Verificación"
    if rel in (*VIDEOLLAMADA, *VERIFICACION_POR_VIDEO):
        return "fastapi.md", "Videollamada"
    if rel in OSCURO:
        return "transversal.md", "Mapas"
    ruta = rel.as_posix()
    for inicio, pagina, seccion in (
        (".gitattributes", "repositorio.md", "Archivos del raíz"),
        ("scripts/services.py", "repositorio.md", "CI"),
        ("scripts/release.py", "despliegue.md", "Versiones"),
        ("scripts/play.py", "despliegue.md", "Versiones"),
        ("scripts/apple.py", "despliegue.md", "Versiones"),
        ("scripts/java.py", "java.md", "Proyecto"),
        ("scripts/tokens.py", "transversal.md", "Tema"),
        ("scripts/pwa.py", "flutter.md", "Web"),
        ("packages/sms/", "flet.md", "Código por SMS"),
        ("packages/passkey/", "autenticacion.md", "Passkeys"),
        ("verification/flutter/", "flutter.md", "Verificación"),
        ("verification/", "sveltekit.md", "Verificación"),
        ("call/flutter/", "flutter.md", "Videollamada"),
        ("call/", "sveltekit.md", "Videollamada"),
        ("sveltekit/src/lib/version.ts", "sveltekit.md", "Carga de datos"),
        ("sveltekit/", "sveltekit.md", "Proyecto"),
        ("flutter/web/", "flutter.md", "Web"),
        ("flutter/", "flutter.md", "Proyecto"),
        ("qt/", "qt.md", "Proyecto"),
        ("flet/", "flet.md", "Proyecto"),
        ("server/", "fastapi.md", "Proyecto"),
    ):
        if ruta.startswith(inicio):
            return pagina, seccion
    if ruta.startswith("android/"):
        # El wrapper de Gradle es también de la carpeta android/ de una app Flutter.
        return "flutter.md" if "/android/" in nombre else "android.md", "Proyecto"
    raise ValueError(f"ninguna sección pide plantilla/{ruta}")


def comparar(copia: Path, canonico: Path, nombre: str) -> list[str]:
    pagina, seccion = lugar(canonico, nombre)
    cita = CITAS_COPIAS.get((pagina, seccion, canonico.name), "")
    if not copia.exists():
        return [Falla(seccion, f"plantilla/README.md: falta {nombre}", pagina, cita)]
    if normalizar(copia.read_text(encoding="utf-8")) != normalizar(
        canonico.read_text(encoding="utf-8")
    ):
        return [Falla(seccion, f"plantilla/README.md: {nombre} no coincide con el canónico de canone", pagina, cita)]
    return []


# plataformas/fastapi.md, «Idiomas»: el catálogo de cada idioma traduce los textos de las cuentas.
LOCALE = Path("server/src/app/locale")
CATALOGO = Path("LC_MESSAGES/messages.po")
CADENA = re.compile(r'"((?:[^"\\]|\\.)*)"')


def textos(po: Path) -> dict[str, str]:
    """Devuelve cada msgid de un catálogo con su msgstr, vacío si es fuzzy: pybabel no lo compila."""
    encontrados: dict[str, str] = {}
    for entrada in re.split(r"\n\s*\n", po.read_text(encoding="utf-8")):
        partes: dict[str, str] = {}
        clave = ""
        for linea in entrada.splitlines():
            palabra, _, resto = linea.partition(" ")
            if not linea.startswith('"'):
                clave, linea = palabra, resto
            partes[clave] = partes.get(clave, "") + "".join(CADENA.findall(linea))
        if "msgid" in partes:
            fuzzy = re.search(r"^#,.*\bfuzzy\b", entrada, re.M)
            encontrados[partes["msgid"]] = "" if fuzzy else partes.get("msgstr", "")
    return encontrados


def de_seccion(po: Path, seccion: str) -> set[str]:
    """Los msgid que el catálogo marca como de una sección opcional, con un comentario «#. fastapi.md, «Contacto»»."""
    return {
        msgid.group(1)
        for entrada in re.split(r"\n\s*\n", po.read_text(encoding="utf-8"))
        if f"#. fastapi.md, «{seccion}»" in entrada and (msgid := re.search(r'^msgid "(.*)"$', entrada, re.M))
    }


def catalogos(repo: Path) -> list[str]:
    """Comprueba que el catálogo de cada idioma del repositorio tenga los textos de la plantilla.

    Los del contacto y los de la videollamada, solo en un servidor que los adopta (fastapi.md).
    """
    esperados = textos(PLANTILLA / LOCALE / "es" / CATALOGO)
    for ruta, seccion in (("contact.py", "Contacto"), ("video_calls.py", "Videollamada")):
        if not (repo / "server/src/app/routers" / ruta).exists():
            for texto in de_seccion(PLANTILLA / LOCALE / "es" / CATALOGO, seccion):
                esperados.pop(texto, None)
    idiomas = {"es"} | {p.name for p in (repo / LOCALE).glob("*") if p.is_dir()}
    fallas: list[str] = []
    for idioma in sorted(idiomas):
        po = LOCALE / idioma / CATALOGO
        if not (repo / po).is_file():
            fallas.append(Falla("Idiomas", f"plataformas/fastapi.md: falta {po.as_posix()}"))
            continue
        hallados = textos(repo / po)
        fallas.extend(
            Falla("Idiomas", f"plataformas/fastapi.md: {po.as_posix()} no traduce «{texto}»")
            for texto in esperados
            if not hallados.get(texto)
        )
    return fallas



def verificados(repo: Path) -> list[str]:
    """Comprueba que el repositorio haya declarado qué pide y cuánto guarda las fotos (fastapi.md, «Verificación»)."""
    propio = repo / VERIFICADOS
    if not propio.is_file():
        return [Falla("Verificación", f"plataformas/fastapi.md: falta {VERIFICADOS.as_posix()}")]
    if propio.read_text(encoding="utf-8") == (PLANTILLA / VERIFICADOS).read_text(encoding="utf-8"):
        return [Falla("Verificación", f"plataformas/fastapi.md: {VERIFICADOS.as_posix()} es el de la plantilla")]
    return []


def motivos(repo: Path) -> list[str]:
    """Comprueba que el repositorio haya declarado para qué se llama a un operador (fastapi.md, «Videollamada»)."""
    if (repo / MOTIVOS).is_file():
        return []
    return [Falla("Videollamada", f"plataformas/fastapi.md: falta {MOTIVOS.as_posix()}")]


def verifica_en_web(repo: Path) -> list[Path]:
    """Las webs donde una persona se verifica (sveltekit.md, «Verificación»)."""
    return [paquete.parent for paquete in sorted(repo.glob("*/package.json")) if (paquete.parent / VERIFICADOS_WEB).is_file()]


def verifica_en_flutter(repo: Path) -> list[Path]:
    """Las apps de Flutter, y los paquetes que comparten, donde una persona se verifica (flutter.md, «Verificación»)."""
    return apps_con(repo, VERIFICADOS_FLUTTER)


def llama_en_flutter(repo: Path) -> list[Path]:
    """Las apps de Flutter, y los paquetes que comparten, donde una persona llama (flutter.md, «Videollamada»)."""
    return apps_con(repo, Path("lib/ui/call/video_call_controller.dart"))


def apps_con(repo: Path, archivo: Path) -> list[Path]:
    """Las apps de Flutter, y los paquetes que comparten, que tienen un archivo."""
    pubspecs = [*sorted(repo.glob("*/pubspec.yaml")), *sorted(repo.glob("packages/*/pubspec.yaml"))]
    return [pubspec.parent for pubspec in pubspecs if (pubspec.parent / archivo).is_file()]


def verificados_flutter(repo: Path) -> list[str]:
    """Comprueba que cada app donde una persona se verifica declare su aviso (flutter.md, «Verificación»)."""
    ejemplo = normalizar((PLANTILLA / "verification/flutter" / VERIFICADOS_FLUTTER).read_text(encoding="utf-8"))
    return [
        Falla("Verificación", f"plataformas/flutter.md: {(app / VERIFICADOS_FLUTTER).relative_to(repo).as_posix()} es el de la plantilla", cita="El repositorio completa")
        for app in verifica_en_flutter(repo)
        if normalizar((app / VERIFICADOS_FLUTTER).read_text(encoding="utf-8")) == ejemplo
    ]


def permisos_de_llamada(repo: Path) -> list[str]:
    """Comprueba que una app con videollamadas permita la cámara, el micrófono y las salas de Equipaggio (sveltekit.md, «Videollamada»)."""
    webs = [pieza.parent for pieza in sorted(repo.glob("*/package.json")) if (pieza.parent / LLAMADA_WEB / "video-call.svelte.ts").is_file()]
    if not webs:
        return []
    archivo = repo / "permissions"
    lineas = archivo.read_text(encoding="utf-8").splitlines() if archivo.is_file() else []
    return [
        Falla("Videollamada", f"plataformas/sveltekit.md: permissions no permite {permiso}, y la web hace videollamadas", cita="El repositorio permite `camera` y `microphone`")
        for permiso in ("camera", "microphone")
        if permiso not in lineas
    ] + [
        Falla("Videollamada", f"plataformas/sveltekit.md: {web.name}/vite.config.ts no lleva wss://equipaggio.net en connect-src", cita="El navegador se conecta directo")
        for web in webs
        if not re.search(r"""['"]connect-src['"]:\s*\[[^\]]*['"]wss://equipaggio\.net['"]""", (web / "vite.config.ts").read_text(encoding="utf-8"))
    ]


def verificados_web(repo: Path) -> list[str]:
    """Comprueba que cada web donde una persona se verifica declare su aviso, y que la app permita la cámara."""
    webs = verifica_en_web(repo)
    ejemplo = normalizar((PLANTILLA / "verification/web" / VERIFICADOS_WEB).read_text(encoding="utf-8"))
    fallas = [
        Falla("Verificación", f"plataformas/sveltekit.md: {web.name}/{VERIFICADOS_WEB.as_posix()} es el de la plantilla", cita="El repositorio completa")
        for web in webs
        if normalizar((web / VERIFICADOS_WEB).read_text(encoding="utf-8")) == ejemplo
    ]
    archivo = repo / "permissions"
    lineas = archivo.read_text(encoding="utf-8").splitlines() if archivo.is_file() else []
    if webs and "camera" not in lineas:
        fallas.append(Falla("Verificación", "plataformas/sveltekit.md: permissions no permite camera, y la web toma fotos con ella", cita="El repositorio permite `camera`"))
    return fallas


# stack.md, «Versiones»: una tecnología lleva la misma versión en todas las piezas. Una fila que se
# repite en otro bloque lleva la misma versión, salvo la que dice «en lugar de».
def repetidas() -> list[str]:
    """Devuelve las filas de stack.md que repiten otra con otra versión."""
    vistas: dict[str, tuple[str, str]] = {}
    fallas = []
    titulo = ""
    for linea in (CANONE / "stack.md").read_text(encoding="utf-8").splitlines():
        if linea.startswith("## "):
            titulo = linea[3:].strip()
        elif linea.startswith("| ") and titulo in STACK and not linea.startswith(("| Se usa", "| :---")):
            celdas = [celda.strip() for celda in linea.strip("|").split(" | ")]
            if "en lugar de" in celdas[0]:
                continue
            clave = celdas[0].split(",")[0].replace("`", "").strip()
            version = STACK[titulo][clave]
            if clave in vistas and vistas[clave][1] != version:
                fallas.append(
                    f"stack.md: {clave} lleva {vistas[clave][1]} en «{vistas[clave][0]}» y {version} en «{titulo}»"
                )
            vistas.setdefault(clave, (titulo, version))
    return fallas

def sin_clasificar() -> list[str]:
    """Los archivos de plantilla/server/ que ninguna lista nombra: nadie compararía su copia."""
    listados = {rel.as_posix() for rel in (*CANONICOS, *CUENTAS, *COMPLETABLES, *OSCURO, *CONTACTO, *VERIFICACION, *VIDEOLLAMADA, *VERIFICACION_POR_VIDEO)}
    hallados = {rel for rel in listar(PLANTILLA) if rel.startswith("server/") and (PLANTILLA / rel).is_file()}
    return [f"plantilla/README.md: plantilla/{rel} no está en ninguna lista de verificar.py" for rel in sorted(hallados - listados)] + [
        f"plantilla/README.md: verificar.py nombra plantilla/{rel}, que no existe" for rel in sorted(listados - hallados)
    ]


# stack.md fija las versiones, y aquí no se repiten: se leen de sus tablas. La clave es la primera
# celda, sin lo que sigue a la coma, y el valor, la primera palabra de «Versión».
ARTICULOS = {"El", "La", "Los", "Las"}


def leer_stack(texto: str) -> dict[str, dict[str, str]]:
    """Devuelve la versión de cada fila, por bloque."""
    bloques: dict[str, dict[str, str]] = {}
    titulo = ""
    tabla = False
    for linea in texto.splitlines():
        if linea.startswith("## "):
            titulo, tabla = linea[3:].strip(), False
        elif linea.startswith("| Se usa |"):
            tabla = True
        elif not linea.startswith("|"):
            tabla = False
        elif tabla and not linea.startswith("| :---"):
            celdas = [celda.strip() for celda in linea.strip("|").split(" | ")]
            # stack.md: la celda empieza con el nombre, sin artículo, y lo que sigue a la coma lo precisa.
            if celdas[0].split(" ")[0] in ARTICULOS:
                raise ValueError(f"stack.md: «{celdas[0]}» empieza con un artículo")
            clave = celdas[0].split(",")[0].replace("`", "").strip()
            filas = bloques.setdefault(titulo, {})
            if clave in filas:
                raise ValueError(f"stack.md: «{titulo}» tiene dos filas de {clave}")
            filas[clave] = celdas[1].split(" ")[0].rstrip(",")
    return bloques


STACK = leer_stack((CANONE / "stack.md").read_text(encoding="utf-8"))
# Los extras de cada fila que los nombra, como «stripe, con el extra `async`».
EXTRAS = {
    fila.lower(): set(re.findall(r"`(\w+)`", extras.split(" en ")[0]))
    for fila, extras in re.findall(
        r"^\| ([\w-]+), con (?:el extra|los extras) ([^|]+) \|", (CANONE / "stack.md").read_text(encoding="utf-8"), re.M
    )
}
ANDROID = STACK["Android"]
# stack.md, «Flet»: el plugin de packages/passkey/ compila con la API que encuentra el AGP de Flet.
PASSKEY_SDK = "API de Android en compileSdk de packages/passkey/"
CI = STACK["CI"]
DESPLIEGUE = STACK["Despliegue"]
FLUTTER = STACK["Flutter"]
SVELTEKIT = STACK["SvelteKit"]


def menos(bloque: str, *fuera: str) -> dict[str, str]:
    """Devuelve un bloque sin las filas nombradas, que tienen que existir."""
    filas = dict(STACK[bloque])
    for fila in fuera:
        del filas[fila]
    return filas


# stack.md, «Android»: una sola versión de Gradle, AGP y Kotlin en Android y en
# Flutter. Gradle sale del wrapper canónico; AGP y Kotlin, de los plugins que declara el proyecto:
# el catálogo de versiones en Android y settings.gradle.kts en Flutter. Kotlin va en el plugin que
# declara cada pieza: Android usa el Kotlin integrado en AGP, que no admite kotlin.android, y la
# plantilla de Flutter lo desactiva y declara kotlin.android.
WRAPPER = Path("gradle/wrapper/gradle-wrapper.properties")
AGP = ANDROID["AGP"]
KOTLIN = ANDROID["Kotlin"]
PLUGINS_ANDROID = {
    "com.android.application": AGP,
    "com.autonomousapps.dependency-analysis": ANDROID["dependency-analysis"],
    "org.jetbrains.kotlin.plugin.compose": KOTLIN,
    "org.jetbrains.kotlin.plugin.serialization": KOTLIN,
    "org.jlleitschuh.gradle.ktlint": ANDROID["ktlint-gradle"],
}
# Los que una app declara solo si los usa.
PLUGINS_OPCIONALES = {
    "com.google.devtools.ksp": ANDROID["KSP"],
    "com.google.dagger.hilt.android": ANDROID["Hilt"],
    "com.google.gms.google-services": ANDROID["google-services"],
    "org.openapi.generator": ANDROID["openapi-generator"],
}
PLUGINS_FLUTTER = {"com.android.application": AGP, "org.jetbrains.kotlin.android": KOTLIN}
# La fila de cada biblioteca del catálogo: gana el prefijo más largo.
BIBLIOTECAS = {
    "androidx.activity:": ANDROID["activity-compose"],
    "androidx.compose:compose-bom": ANDROID["BOM de Compose"],
    "androidx.core:core": ANDROID["androidx.core:core"],
    "androidx.credentials:": ANDROID["androidx.credentials"],
    "androidx.datastore:": ANDROID["DataStore"],
    "androidx.hilt:hilt-lifecycle-viewmodel-compose": ANDROID["androidx.hilt:hilt-lifecycle-viewmodel-compose"],
    "androidx.lifecycle:": ANDROID["Lifecycle"],
    "androidx.navigation3:": ANDROID["Navigation 3"],
    "androidx.paging:": ANDROID["Paging"],
    "androidx.test.ext:junit": ANDROID["androidx.test.ext:junit"],
    "androidx.test:runner": ANDROID["androidx.test:runner"],
    "androidx.work:": ANDROID["WorkManager"],
    "com.google.android.gms:play-services-auth-api-phone": ANDROID["play-services-auth-api-phone"],
    "com.google.dagger:": ANDROID["Hilt"],
    "com.google.firebase:firebase-bom": ANDROID["BOM de Firebase"],
    "com.squareup.okhttp3:logging-interceptor": ANDROID["logging-interceptor"],
    "com.squareup.okhttp3:mockwebserver3": ANDROID["mockwebserver3"],
    "com.squareup.okhttp3:okhttp": ANDROID["OkHttp"],
    "com.squareup.retrofit2:converter-kotlinx-serialization": ANDROID["converter-kotlinx-serialization"],
    "com.squareup.retrofit2:converter-scalars": ANDROID["converter-scalars"],
    "com.squareup.retrofit2:retrofit": ANDROID["Retrofit"],
    "com.stripe:stripe-android": ANDROID["stripe-android"],
    "javax.inject:javax.inject": ANDROID["javax.inject"],
    "junit:junit": ANDROID["JUnit"],
    "org.jetbrains.kotlinx:kotlinx-coroutines-": ANDROID["kotlinx-coroutines-core"],
    "org.jetbrains.kotlinx:kotlinx-coroutines-test": ANDROID["kotlinx-coroutines-test"],
    "org.jetbrains.kotlinx:kotlinx-serialization-": ANDROID["kotlinx-serialization-json"],
    "org.maplibre.gl:android-sdk": ANDROID["MapLibre Android"],
}
# android.md, «Proyecto» y «Estilo»: lo que declara app/build.gradle.kts.
SDK = {
    "compileSdk": ANDROID["API de Android en compileSdk"],
    "ktlint": ANDROID["ktlint"],
    "minSdk": ANDROID["API de Android en minSdk"],
    "targetSdk": ANDROID["API de Android en targetSdk"],
}
PLUGIN_KTS = re.compile(r'id\("([\w.]+)"\)\s+version\s+"([^"]+)"')


def plugins_catalogo(catalogo: Path) -> dict[str, str]:
    datos = tomllib.loads(catalogo.read_text(encoding="utf-8"))
    versiones = datos.get("versions", {})
    declarados = {}
    for plugin in datos.get("plugins", {}).values():
        if isinstance(plugin, str):
            nombre, _, version = plugin.partition(":")
        else:
            nombre, version = plugin["id"], plugin.get("version", "")
            if isinstance(version, dict):
                version = versiones.get(version.get("ref"), "")
        declarados[nombre] = version
    return declarados


def versiones_bibliotecas(catalogo: Path, nombre: str) -> list[str]:
    """Compara con stack.md la versión de cada biblioteca y de cada plugin opcional del catálogo."""
    datos = tomllib.loads(catalogo.read_text(encoding="utf-8"))
    versiones = datos.get("versions", {})
    fallas = []
    for biblioteca in datos.get("libraries", {}).values():
        if isinstance(biblioteca, str):
            grupo, artefacto, *resto = biblioteca.split(":")
            modulo, version = f"{grupo}:{artefacto}", resto[0] if resto else ""
        else:
            modulo = biblioteca.get("module") or f"{biblioteca['group']}:{biblioteca['name']}"
            version = biblioteca.get("version", "")
            if isinstance(version, dict):
                version = versiones.get(version.get("ref"), "")
        prefijos = [prefijo for prefijo in BIBLIOTECAS if modulo.startswith(prefijo)]
        # Sin versión, la pone el BOM.
        if prefijos and version:
            esperada = BIBLIOTECAS[max(prefijos, key=len)]
            if version != esperada:
                fallas.append(Falla("Versiones", f"stack.md: {nombre} declara {modulo} {version}, no {esperada}"))
    for plugin, version in plugins_catalogo(catalogo).items():
        esperada = PLUGINS_OPCIONALES.get(plugin, version)
        if version != esperada:
            fallas.append(Falla("Versiones", f"stack.md: {nombre} declara {plugin} {version}, no {esperada}"))
    return fallas


def versiones_sdk(app: Path) -> list[str]:
    """Compara con stack.md las API de Android y el ktlint de app/build.gradle.kts."""
    build = app / "app/build.gradle.kts"
    texto = sin_comentarios(build.read_text(encoding="utf-8")) if build.exists() else ""
    compila = re.search(r"release\((\d+)\)\s*\{\s*minorApiLevel\s*=\s*(\d+)", texto)
    ktlint = re.search(r"ktlint\s*\{[^}]*\bversion(?:\.set\(|\s*=\s*)\"([^\"]+)\"", texto)
    declarados = {
        "compileSdk": f"{compila[1]}.{compila[2]}" if compila else None,
        "ktlint": ktlint[1] if ktlint else None,
    }
    for nivel in ("minSdk", "targetSdk"):
        coincide = re.search(rf"\b{nivel}\s*=\s*(\d+)", texto)
        declarados[nivel] = coincide[1] if coincide else None
    return [
        Falla("Versiones", f"stack.md: {app.name}/app/build.gradle.kts declara {nombre} {declarados[nombre] or 'sin versión'}, no {version}")
        for nombre, version in SDK.items()
        if declarados[nombre] != version
    ]


def versiones_gradle(
    nombre: str, declarados: dict[str, str], plugins: dict[str, str]
) -> list[str]:
    fallas: list[str] = []
    for plugin, version in plugins.items():
        if declarados.get(plugin) != version:
            fallas.append(
                Falla("Versiones", f"stack.md: {nombre} declara {plugin} {declarados.get(plugin, 'sin versión')}, no {version}")
            )
    return fallas


# plataformas/sveltekit.md, «Pruebas»: la versión de Playwright de stack.md en todo package.json
# del repositorio, porque cada versión descarga sus propios navegadores.
PLAYWRIGHT = SVELTEKIT["Playwright"]

# plataformas/sveltekit.md, «CSP»: lo que vite.config.ts fija de la CSP, con el objeto que lo
# contiene. script-src admite, además de 'self', los orígenes https de una pasarela de pago, y
# ninguna palabra clave como 'unsafe-inline' o 'strict-dynamic'.
Q = r"['\"]"
CSP = {
    "mode: 'hash'": ("csp", rf"\bmode\s*:\s*{Q}hash{Q}"),
    "script-src 'self'": (
        "directives",
        rf"{Q}script-src{Q}\s*:\s*\[\s*{Q}self{Q}(\s*,\s*{Q}https://[^'\"\s]+{Q})*\s*,?\s*\]",
    ),
    "object-src 'none'": ("directives", rf"{Q}object-src{Q}\s*:\s*\[\s*{Q}none{Q}\s*\]"),
    "base-uri 'none'": ("directives", rf"{Q}base-uri{Q}\s*:\s*\[\s*{Q}none{Q}\s*\]"),
    "form-action 'self'": ("directives", rf"{Q}form-action{Q}\s*:\s*\[\s*{Q}self{Q}\s*\]"),
    "style-src-attr 'unsafe-inline'": (
        "directives",
        rf"{Q}style-src-attr{Q}\s*:\s*\[\s*{Q}unsafe-inline{Q}\s*\]",
    ),
    "assetsInlineLimit: 0": ("build", r"\bassetsInlineLimit\s*:\s*0\b"),
}
# Lo que cita cada una en «CSP».
CITAS_CSP = {
    "mode: 'hash'": "SvelteKit genera",
    "script-src 'self'": "`script-src` es `'self'`",
    "object-src 'none'": "La CSP lleva `object-src 'none'`",
    "base-uri 'none'": "La CSP lleva `object-src 'none'`",
    "form-action 'self'": "La CSP lleva además",
    "style-src-attr 'unsafe-inline'": "`style-src-attr` lleva `'unsafe-inline'`",
    "assetsInlineLimit: 0": "`vite.config.ts` fija",
}
# plataformas/sveltekit.md, «Entrega»: paths.base es la ruta en que Caddy sirve la pieza, y la
# landing, en la raíz, no lo lleva.
BASES = {"web": "/web", "panel": "/panel", "landing": ""}


def sin_comentarios(codigo: str) -> str:
    """El código JavaScript sin sus comentarios: una opción comentada no rige."""
    salida, i, comilla = [], 0, ""
    while i < len(codigo):
        letra = codigo[i]
        if comilla:
            salida.append(codigo[i : i + 2] if letra == "\\" else letra)
            if letra == "\\":
                i += 2
                continue
            if letra == comilla:
                comilla = ""
        elif letra in "'\"`":
            comilla = letra
            salida.append(letra)
        elif codigo.startswith("//", i):
            fin = codigo.find("\n", i)
            i = len(codigo) if fin < 0 else fin
            continue
        elif codigo.startswith("/*", i):
            fin = codigo.find("*/", i + 2)
            i = len(codigo) if fin < 0 else fin + 2
            continue
        else:
            salida.append(letra)
        i += 1
    return "".join(salida)


def objeto(codigo: str, clave: str) -> str:
    """El contenido del primer objeto literal de la clave, o vacío si no está."""
    coincide = re.search(rf"(?<![\w$]){clave}\s*:\s*\{{", codigo)
    if not coincide:
        return ""
    profundidad = 1
    for posicion in range(coincide.end(), len(codigo)):
        profundidad += {"{": 1, "}": -1}.get(codigo[posicion], 0)
        if profundidad == 0:
            return codigo[coincide.end() : posicion]
    return ""


def vite_sveltekit(vite: Path) -> list[str]:
    """Lo que vite.config.ts fija del proxy, de la CSP y de paths.base, sin contar lo comentado."""
    nombre = vite.parent.name
    codigo = sin_comentarios(vite.read_text(encoding="utf-8")) if vite.exists() else ""
    fallas = []
    # «Carga de datos»: server.proxy manda /api al servidor, también el WebSocket.
    api = objeto(objeto(objeto(codigo, "server"), "proxy"), rf"{Q}/api{Q}")
    if not (
        re.search(rf"\btarget\s*:\s*{Q}http://localhost:8000{Q}", api)
        and re.search(r"\bws\s*:\s*true\b", api)
    ):
        fallas.append(Falla("Carga de datos", f"plataformas/sveltekit.md: {nombre}/vite.config.ts no manda /api al servidor", cita="El cliente no lleva `baseUrl`"))
    csp = objeto(codigo, "csp")
    bloques = {"csp": csp, "directives": objeto(csp, "directives"), "build": objeto(codigo, "build")}
    for requisito, (bloque, patron) in CSP.items():
        if not re.search(patron, bloques[bloque]):
            fallas.append(
                Falla("CSP", f"plataformas/sveltekit.md: {nombre}/vite.config.ts no fija {requisito}", cita=CITAS_CSP[requisito])
            )
    base = re.search(rf"\bbase\s*:\s*{Q}([^'\"]*){Q}", objeto(codigo, "paths"))
    esperada = BASES.get(nombre)
    if esperada is not None and (base.group(1) if base else "") != esperada:
        falta = f"no fija paths.base '{esperada}'" if esperada else "fija paths.base, y va en la raíz"
        fallas.append(Falla("Entrega", f"plataformas/sveltekit.md: {nombre}/vite.config.ts {falta}", cita="`paths.base` es la ruta"))
    return fallas


def legales(superficie: Path) -> list[str]:
    """«Proyecto»: dónde van el aviso de privacidad y la baja de la cuenta, si la pieza los tiene."""
    src = superficie / "src"
    legal = src / "lib/content/legal"
    avisos = sorted(src.rglob("Privacy.svelte"))
    privacy = src / "routes/privacy/+page.svelte"
    baja = src / "routes/delete-account/+page.svelte"

    def relativo(archivo: Path) -> str:
        return archivo.relative_to(superficie.parent).as_posix()

    fallas = []
    if superficie.name != "landing":
        return [
            Falla("Proyecto", f"plataformas/sveltekit.md: {relativo(archivo)} va en la landing", cita="delete-account/" if archivo == baja else "La landing debería")
            for archivo in [*avisos, privacy, baja]
            if archivo.exists()
        ]
    for aviso in avisos:
        if aviso.parent.parent != legal:
            fallas.append(Falla("Proyecto", f"plataformas/sveltekit.md: {relativo(aviso)} no está en src/lib/content/legal/<idioma>/", cita="La landing debería"))
    idiomas = {aviso.parent.name for aviso in avisos if aviso.parent.parent == legal}
    if idiomas or privacy.exists():
        ajustes = superficie / "project.inlang/settings.json"
        locales = set(json.loads(ajustes.read_text(encoding="utf-8")).get("locales", [])) if ajustes.exists() else set()
        for idioma in sorted(locales - idiomas):
            fallas.append(Falla("Proyecto", f"plataformas/sveltekit.md: landing/ no tiene src/lib/content/legal/{idioma}/Privacy.svelte, el aviso de privacidad en {idioma}", cita="La landing debería"))
        for idioma in sorted(idiomas - locales):
            fallas.append(Falla("Proyecto", f"plataformas/sveltekit.md: landing/src/lib/content/legal/{idioma}/ no es un idioma de project.inlang", cita="La landing debería"))
        if not privacy.exists():
            fallas.append(Falla("Proyecto", "plataformas/sveltekit.md: landing/ no sirve el aviso de privacidad en src/routes/privacy/+page.svelte", cita="La landing debería"))
    if baja.exists() and not re.search(rf"\bDELETE\s*\(\s*{Q}/api/account{Q}", sin_comentarios(baja.read_text(encoding="utf-8"))):
        fallas.append(Falla("Proyecto", "plataformas/sveltekit.md: landing/src/routes/delete-account/+page.svelte no borra la cuenta con DELETE /api/account", cita="delete-account/"))
    return fallas


def recomendaciones(repo: Path) -> list[str]:
    """Lo que un documento recomienda con «debería» y el repositorio no sigue: no cuenta."""
    faltan = []
    landing = repo / "landing"
    # sveltekit.md, «Proyecto»: la landing debería llevar un aviso de privacidad.
    if (landing / "package.json").exists() and not any((landing / "src").rglob("Privacy.svelte")):
        faltan.append(Falla("Proyecto", "plataformas/sveltekit.md: landing/ no tiene un aviso de privacidad", cita="La landing debería"))
    return faltan


def versiones_playwright(repo: Path) -> list[str]:
    fallas = []
    for ruta in sorted(listar(repo)):
        relativo = Path(ruta)
        if relativo.name != "package.json" or not (repo / relativo).is_file():
            continue
        datos = json.loads((repo / relativo).read_text(encoding="utf-8"))
        deps = {**datos.get("dependencies", {}), **datos.get("devDependencies", {})}
        for paquete in ("playwright", "@playwright/test"):
            if paquete in deps and deps[paquete] != PLAYWRIGHT:
                fallas.append(
                    Falla("Versiones", f"stack.md: {relativo.as_posix()} declara {paquete} {deps[paquete]}, no {PLAYWRIGHT}")
                )
    return fallas


# plataformas/python.md, «Proyecto», y stack.md: una sola versión exacta de uv en todo
# pyproject.toml, la misma con que el servidor crea el entorno.
UV = STACK["Python"]["uv"]


def versiones_uv(repo: Path) -> list[str]:
    fallas = []
    for ruta in sorted(listar(repo)):
        relativo = Path(ruta)
        if relativo.name != "pyproject.toml" or not (repo / relativo).is_file():
            continue
        datos = tomllib.loads((repo / relativo).read_text(encoding="utf-8"))
        declarada = datos.get("tool", {}).get("uv", {}).get("required-version")
        if declarada is None:
            fallas.append(Falla("Proyecto", f"plataformas/python.md: {relativo.as_posix()} no declara required-version", cita="uv es la misma versión"))
        elif declarada != f"=={UV}":
            fallas.append(Falla("Versiones", f"stack.md: {relativo.as_posix()} declara uv {declarada}, no =={UV}"))
    return fallas


# repositorio.md, «CI»: un job corre igual en una máquina de GitHub y en un runner propio, que no
# tiene Docker ni sudo. Un paso es la línea «- » a la sangría de los pasos y las que le siguen.
SERVICIOS = re.compile(r"^    services:", re.M)
PASO = re.compile(r"^(\s*)- ")


def pasos(texto: str) -> list[tuple[int, str]]:
    """Devuelve cada paso de los jobs, con el número de su primera línea."""
    encontrados: list[tuple[int, list[str]]] = []
    en_pasos = False
    sangria = None
    for numero, linea in enumerate(texto.splitlines(), start=1):
        # Una clave del workflow o de un job cierra los pasos; steps: los abre.
        if re.match(r"^ {0,4}\S", linea):
            en_pasos = re.match(r"^    steps:\s*$", linea) is not None
            sangria = None
            continue
        if not en_pasos:
            continue
        coincide = PASO.match(linea)
        if coincide and len(coincide[1]) == (sangria or len(coincide[1])):
            sangria = len(coincide[1])
            encontrados.append((numero, [linea]))
        elif encontrados:
            encontrados[-1][1].append(linea)
    return [(numero, "\n".join(lineas)) for numero, lineas in encontrados]


def jobs(texto: str) -> dict[str, str]:
    """Devuelve el texto de cada job del workflow, por su nombre."""
    encontrados: dict[str, list[str]] = {}
    actual = None
    en_jobs = False
    for linea in texto.splitlines():
        if re.match(r"^\S", linea):
            en_jobs = linea.startswith("jobs:")
            actual = None
        elif re.match(r"^  #", linea):
            # El comentario de un job va antes de su nombre.
            continue
        elif en_jobs and (coincide := re.match(r"^  ([\w-]+):\s*$", linea)):
            actual = coincide[1]
            encontrados[actual] = []
        elif actual:
            encontrados[actual].append(linea)
    return {nombre: "\n".join(lineas) for nombre, lineas in encontrados.items()}


def variable_runner(job: str) -> str:
    return f"RUNNER_{job.upper().replace('-', '_')}"


# repositorio.md, «CI»: la matriz de escritorio toma el runner de cada sistema de systems.
MATRIZ = "${{ matrix.os }}"


def runner_propio(repo: Path) -> list[str]:
    fallas = []
    for nombre in ("ci.yml", "release.yml"):
        ruta = repo / ".github/workflows" / nombre
        if not ruta.exists():
            continue
        texto = ruta.read_text(encoding="utf-8")
        if SERVICIOS.search(texto):
            fallas.append(Falla("CI", f"repositorio.md: {nombre} usa services:, que un runner propio no tiene", cita="Un job no usa"))
        for numero, paso in pasos(texto):
            # playwright install --with-deps instala con sudo.
            if re.search(r"\bsudo\b|--with-deps", paso) and "runner.environment == 'github-hosted'" not in paso:
                fallas.append(
                    Falla("CI", f"repositorio.md: el paso de {nombre}:{numero} usa sudo sin "
                    "if: runner.environment == 'github-hosted'", cita="Un paso que instala")
                )
            # runner.md, «Máquina»: el runner propio tiene el Python de su sistema.
            if "actions/setup-python@" in paso and "runner.environment == 'github-hosted'" not in paso:
                fallas.append(
                    Falla("CI", f"repositorio.md: el paso de {nombre}:{numero} usa setup-python sin "
                    "if: runner.environment == 'github-hosted'", cita="`actions/setup-python` corre")
                )
        for job, cuerpo in jobs(texto).items():
            if re.search(r"^    uses:", cuerpo, re.M):
                continue
            if re.search(r"^    name:", cuerpo, re.M):
                fallas.append(
                    Falla("CI", f"repositorio.md: el job {job} de {nombre} lleva name:, y su nombre es su clave",
                    cita="Un job no lleva `name:`")
                )
            runs_on = re.search(r"^    runs-on:\s*(.+?)\s*$", cuerpo, re.M)
            esperado = f"${{{{ fromJSON(vars.{variable_runner(job)}) }}}}"
            if runs_on is None or runs_on[1] not in (esperado, MATRIZ):
                fallas.append(Falla("CI", f"repositorio.md: el job {job} de {nombre} no lleva runs-on: {esperado}", cita="Cada job corre"))
            # Un contenedor corre solo en GitHub: el runner propio no tiene Docker.
            contenedor = re.search(r"^    container:\s*(.+?)\s*$", cuerpo, re.M)
            variable = variable_runner(job)
            condicional = rf"\$\{{\{{ startsWith\(vars\.{variable}, '\"'\) && '[\w./:-]+' \|\| '' \}}\}}"
            if contenedor and not re.fullmatch(condicional, contenedor[1]):
                fallas.append(
                    Falla("CI", f"repositorio.md: el contenedor del job {job} de {nombre} no corre solo en GitHub, "
                    f"con startsWith(vars.{variable}, '\"')", cita="Un contenedor")
                )
    return fallas


# plataformas/python.md, «Proyecto»: las dependencias y la configuración de pytest van en el
# pyproject.toml de la pieza. Cualquiera de los archivos de pytest le gana aunque esté vacío.
SUELTOS = ("requirements.txt", "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml")


# plataformas/fastapi.md, «Configuración»: server/sample.json lleva un valor de ejemplo de cada campo
# de Settings. Los que pone server.py de plantilla/pruebas/ no van en él.
DEL_PROGRAMA = {"database_url", "domain", "valkey_url"}


def ejemplo_de_settings(repo: Path) -> list[str]:
    """Compara los campos de server/sample.json, si está, con los de Settings."""
    ejemplo = repo / "server/sample.json"
    configuracion = repo / "server/src/app/config.py"
    if not ejemplo.is_file() or not configuracion.is_file():
        return []
    campos = {
        linea.target.id
        for clase in ast.walk(ast.parse(configuracion.read_text(encoding="utf-8")))
        if isinstance(clase, ast.ClassDef) and clase.name == "Settings"
        for linea in clase.body
        if isinstance(linea, ast.AnnAssign) and isinstance(linea.target, ast.Name)
    } - DEL_PROGRAMA
    hallados = set(json.loads(ejemplo.read_text(encoding="utf-8")))
    cita = "`server/sample.json` lleva"
    return [
        Falla("Configuración", f"plataformas/fastapi.md: server/sample.json no lleva {campo}", cita=cita)
        for campo in sorted(campos - hallados)
    ] + [
        Falla("Configuración", f"plataformas/fastapi.md: server/sample.json lleva {campo}, que no es de ejemplo", cita=cita)
        for campo in sorted(hallados - campos)
    ]


def configuracion_suelta(repo: Path) -> list[str]:
    """Devuelve los archivos que dejan fuera de pyproject.toml lo que va en él."""
    fallas = []
    for ruta in sorted(listar(repo)):
        relativo = Path(ruta)
        if relativo.name != "pyproject.toml" or not (repo / relativo).is_file():
            continue
        for nombre in SUELTOS:
            if (repo / relativo.parent / nombre).exists():
                suelto = (relativo.parent / nombre).as_posix()
                fallas.append(Falla("Proyecto", f"plataformas/python.md: {suelto}; va en pyproject.toml", cita="Las dependencias y la configuración"))
    return fallas


# stack.md: fija las versiones, y los manifiestos y los workflows de cada repositorio las siguen.
# Van por página, para saltar las de las páginas que están en desarrollo.
PYPI = {
    "OpenTelemetry": ("opentelemetry-api", "opentelemetry-sdk"),
    "valkey-py": ("valkey",),
}


def pypi(filas: dict[str, str]) -> dict[str, str]:
    """Devuelve el requisito que declara pyproject.toml de cada fila de un bloque."""
    return {
        nombre: f"=={version}"
        for fila, version in filas.items()
        for nombre in PYPI.get(fila, (fila.lower().replace("_", "-"),))
    }


PYPROJECT = {
    "autenticacion.md": pypi(STACK["Autenticación"]),
    "fastapi.md": pypi(STACK["FastAPI"]),
    "flet.md": pypi(
        menos("Flet", "Flutter", "AGP", PASSKEY_SDK, "Pydantic", "Inno Setup", "appimagetool", "smart_auth")
    ),
    "postgres.md": pypi(menos("PostgreSQL", "PostgreSQL", "PostGIS")),
    "python.md": pypi(menos("Python", "Python", "uv")),
    "qt.md": pypi(STACK["Qt"]),
}
REQUISITO = re.compile(r"^\s*([A-Za-z0-9._-]+)\s*(?:\[[^\]]*\])?\s*([^;]*)")
NPM_NOMBRES = {
    "ESLint": "eslint",
    "MapLibre GL JS": "maplibre-gl",
    "Paraglide": "@inlang/paraglide-js",
    "Prettier": "prettier",
    "Svelte": "svelte",
    "SvelteKit": "@sveltejs/kit",
    "Terra Draw": "terra-draw",
    "TypeScript": "typescript",
    "UnoCSS": "unocss",
    "Vite": "vite",
    "Vitest": "vitest",
}
# Playwright va aparte: se exige en todo package.json, no solo en el de una superficie.
NPM = {
    NPM_NOMBRES.get(fila, fila): version
    for fila, version in menos("SvelteKit", "Node", "pnpm", "Playwright").items()
}
PNPM = SVELTEKIT["pnpm"]
PUB = menos("Flutter", "Flutter", "Dart", "flutter_localizations", "flutter_test") | {"smart_auth": STACK["Flet"]["smart_auth"]}
# plataformas/flutter.md, «Proyecto»: las mutations de Riverpod son experimentales y pueden cambiar
# sin una versión mayor, así que sus paquetes van sin ^.
EXACTOS = {"flutter_riverpod", "riverpod_annotation", "riverpod_generator"}
# stack.md, «CI»: una acción se nombra `dueño/nombre`, y un contenedor, por su imagen.
ACCIONES = {fila: version for fila, version in CI.items() if "/" in fila}
CONTENEDORES = {fila: version for fila, version in CI.items() if "/" not in fila}
# La versión de cada acción la exigen las páginas que la usan.
ENTRADAS = {
    "actions/setup-java": ({"android.md", "flutter.md", "java.md"}, "java-version", ANDROID["JDK"]),
    "actions/setup-node": ({"sveltekit.md"}, "node-version", SVELTEKIT["Node"]),
    "actions/setup-python": ({"python.md"}, "python-version", STACK["Python"]["Python"]),
}
# plataformas/flet.md: el índice de Flet para Android no trae el pydantic-core de la Pydantic del
# bloque de Python de stack.md.
FLET = {"pydantic": f"=={STACK['Flet']['Pydantic']}"}
# stack.md, «Versiones»: la plantilla y los scripts de Canone no declaran una versión que stack.md no
# estipule. Cada archivo lleva la de su fila en el grupo de su expresión.
PROGRAMAS = [
    (".github/workflows/infra.yml", r"rest-server_(\d[\d.]*\d)_linux", DESPLIEGUE["rest-server"]),
    (".github/workflows/infra.yml", r"playwright==([\d.]+)", STACK["FastAPI"]["Playwright"]),
    ("plantilla/android/gradle/wrapper/gradle-wrapper.properties", r"gradle-([\d.]+)-bin", ANDROID["Gradle"]),
    ("plantilla/flet/build-appimage.sh", r"appimagetool/releases/download/([\d.]+)/", STACK["Flet"]["appimagetool"]),
    ("plantilla/flutter/analysis_options.yaml", r"riverpod_lint: (\S+)", FLUTTER["riverpod_lint"]),
    ("plantilla/infra/caddy.pref", r"Pin: version (\d+\.\d+)\.\*", DESPLIEGUE["Caddy"]),
    ("plantilla/infra/packages.py", r"postgresql-(\d+)-postgis", STACK["PostgreSQL"]["PostgreSQL"]),
    ("plantilla/infra/packages.py", r"openjdk-(\d+)-jre", STACK["Java"]["Java"]),
    ("plantilla/infra/uv.py", r'^VERSION = "([^"]+)"', UV),
    (
        "plantilla/packages/passkey/src/flutter/flet_passkey/passkey/android/build.gradle.kts",
        r"androidx\.credentials:[\w-]+:([\d.]+)",
        ANDROID["androidx.credentials"],
    ),
    (
        "plantilla/packages/passkey/src/flutter/flet_passkey/passkey/android/build.gradle.kts",
        r"compileSdk = (\d+)",
        STACK["Flet"][PASSKEY_SDK],
    ),
    ("plantilla/receiver/backup.ps1", r'\$version = "([^"]+)"', DESPLIEGUE["rest-server"]),
    ("plantilla/receiver/backup.ps1", r"restic (\d[\d.]*\d)", DESPLIEGUE["restic"]),
    ("plantilla/receiver/backup.sh", r"^version=(\S+)", DESPLIEGUE["rest-server"]),
    ("plantilla/receiver/backup.sh", r"restic (\d[\d.]*\d)", DESPLIEGUE["restic"]),
    ("plantilla/scripts/java.py", r'^RELEASE = "(\d+)"', STACK["Java"]["Java"]),
    ("plantilla/scripts/java.py", r'"google-java-format",\s+"([^"]+)"', STACK["Java"]["google-java-format"]),
    ("plantilla/scripts/play.py", r"google-auth(?:\[\w+\])?==([\d.]+)", STACK["FastAPI"]["google-auth"]),
    ("plantilla/scripts/play.py", r'required-version = "==([^"]+)"', UV),
    ("plantilla/runner/runner.py", r'^VERSION = "([^"]+)"', STACK["Runner"]["actions/runner"]),
    (
        "plantilla/runner/runner.py",
        r"commandlinetools-linux-(\d+)_latest",
        STACK["Runner"]["Herramientas de línea de comandos de Android"],
    ),
    # runner.md, «Máquina»: los paquetes que piden la Playwright y la Flet de stack.md.
    ("plantilla/runner/runner.py", r"of Playwright ([\d.]+) for", STACK["FastAPI"]["Playwright"]),
    ("plantilla/runner/runner.py", r"of Flet ([\d.]+)\.", STACK["Flet"]["Flet"]),
    ("plantilla/runner/runner.py", r"postgresql-(\d+)-postgis", STACK["PostgreSQL"]["PostgreSQL"]),
    ("plantilla/runner/runner.ps1", r'^\$version = "([^"]+)"', STACK["Runner"]["actions/runner en Windows"]),
    ("plantilla/runner/runner.ps1", r"Git-([\d.]+)-64-bit\.exe", STACK["Runner"]["Git for Windows"]),
    ("plantilla/runner/runner.ps1", r"python-([\d.]+)-amd64\.exe", STACK["Runner"]["Python"]),
    ("plantilla/scripts/services.py", r"/usr/lib/postgresql/(\d+)/bin", STACK["PostgreSQL"]["PostgreSQL"]),
    ("plantilla/.github/workflows/ci.yml", r"postgresql-(\d+)-postgis", STACK["PostgreSQL"]["PostgreSQL"]),
    (".github/workflows/infra.yml", r"postgresql-(\d+)-postgis", STACK["PostgreSQL"]["PostgreSQL"]),
    ("scripts/infra/browser.sh", r"playwright==([\d.]+)", STACK["FastAPI"]["Playwright"]),
    # pruebas.md: la máquina de pruebas lleva lo de stack.md, con los dos Flutter.
    ("plantilla/pruebas/setup.sh", r"UV_VERSION:-([^}]+)\}", UV),
    ("plantilla/pruebas/setup.sh", r'^CADDY_SERIES="([^"]+)"', DESPLIEGUE["Caddy"]),
    ("plantilla/pruebas/setup.sh", r'^FLUTTER_VERSION="([^"]+)"', STACK["Flet"]["Flutter"]),
    ("plantilla/pruebas/setup.sh", r'^FLUTTER_APP_VERSION="([^"]+)"', STACK["Flutter"]["Flutter"]),
    ("plantilla/pruebas/setup.sh", r'^TEMURIN_VERSION="([\d.]+)\+', ANDROID["JDK"]),
    ("plantilla/pruebas/setup.sh", r'^NODE_VERSION="([^"]+)"', SVELTEKIT["Node"]),
    ("plantilla/pruebas/setup.sh", r'^PNPM_VERSION="([^"]+)"', SVELTEKIT["pnpm"]),
    ("plantilla/pruebas/setup.sh", r'^PLAYWRIGHT_VERSION="([^"]+)"', STACK["FastAPI"]["Playwright"]),
    (
        "plantilla/pruebas/setup.sh",
        r'^ANDROID_TOOLS="(\d+)"',
        STACK["Runner"]["Herramientas de línea de comandos de Android"],
    ),
    ("plantilla/pruebas/setup.sh", r"platforms/android-([\d.]+)", ANDROID["API de Android en compileSdk"]),
    ("plantilla/pruebas/setup.sh", r"postgresql-(\d+)-postgis", STACK["PostgreSQL"]["PostgreSQL"]),
    # equipo.md: cada herramienta, en la versión que dice y en la que baja.
    ("plantilla/equipo/setup.ps1", r'^    git\s+= "([\d.]+)"', STACK["Runner"]["Git for Windows"]),
    ("plantilla/equipo/setup.ps1", r"Git-([\d.]+)-64-bit\.exe", STACK["Runner"]["Git for Windows"]),
    ("plantilla/equipo/setup.ps1", r'^    gh\s+= "([\d.]+)"', STACK["Equipo"]["GitHub CLI"]),
    ("plantilla/equipo/setup.ps1", r"gh_([\d.]+)_windows", STACK["Equipo"]["GitHub CLI"]),
    ("plantilla/equipo/setup.ps1", r'^    python\s+= "([\d.]+)"', STACK["Python"]["Python"]),
    ("plantilla/equipo/setup.ps1", r"python-([\d.]+)-amd64\.exe", STACK["Runner"]["Python"]),
    ("plantilla/equipo/setup.ps1", r'^    node\s+= "([\d.]+)"', SVELTEKIT["Node"]),
    ("plantilla/equipo/setup.ps1", r"node-v([\d.]+)-x64\.msi", SVELTEKIT["Node"]),
    ("plantilla/equipo/setup.ps1", r'^    java\s+= "([\d.]+)"', ANDROID["JDK"]),
    ("plantilla/equipo/setup.ps1", r"hotspot_([\d.]+)_\d+\.msi", ANDROID["JDK"]),
    ("plantilla/equipo/setup.ps1", r'^    postgres\s+= "(\d+)"', STACK["PostgreSQL"]["PostgreSQL"]),
    ("plantilla/equipo/setup.ps1", r"postgresql-([\d.]+-\d+)-windows", STACK["Equipo"]["PostgreSQL en Windows"]),
    ("plantilla/equipo/setup.ps1", r"setup-([\d.]+-\d+)\.exe", STACK["Equipo"]["PostGIS en Windows"]),
    ("plantilla/equipo/setup.ps1", r'^    uv\s+= "([\d.]+)"', UV),
    ("plantilla/equipo/setup.ps1", r"uv/releases/download/([\d.]+)/", UV),
    ("plantilla/equipo/setup.ps1", r'^    pnpm\s+= "([\d.]+)"', SVELTEKIT["pnpm"]),
    ("plantilla/equipo/setup.ps1", r"VSCodeUserSetup-x64-([\d.]+)\.exe", STACK["Equipo"]["VS Code en Windows"]),
    (
        "plantilla/equipo/setup.ps1",
        r"commandlinetools-win-(\d+)_latest",
        STACK["Runner"]["Herramientas de línea de comandos de Android"],
    ),
    ("plantilla/equipo/setup.ps1", r"platforms/android-([\d.]+)", ANDROID["API de Android en compileSdk"]),
    ("plantilla/equipo/setup.ps1", r'^    flutter\s+= "([\d.]+)"', STACK["Flutter"]["Flutter"]),
    ("plantilla/equipo/setup.ps1", r"flutter_windows_([\d.]+)-stable", STACK["Flutter"]["Flutter"]),
    ("plantilla/equipo/setup.ps1", r'^    "restic"\s+= "([\d.]+)"', DESPLIEGUE["restic"]),
    ("plantilla/equipo/setup.ps1", r"restic_([\d.]+)_windows", DESPLIEGUE["restic"]),
    ("plantilla/equipo/setup.ps1", r'^    "rest-server"\s+= "([\d.]+)"', DESPLIEGUE["rest-server"]),
    ("plantilla/equipo/setup.ps1", r"rest-server_([\d.]+)_windows", DESPLIEGUE["rest-server"]),
    ("plantilla/equipo/setup.nix", r'^    gh = "([\d.]+)"', STACK["Equipo"]["GitHub CLI"]),
    ("plantilla/equipo/setup.nix", r"gh_([\d.]+)_linux", STACK["Equipo"]["GitHub CLI"]),
    ("plantilla/equipo/setup.nix", r'^    python = "([\d.]+)"', STACK["Python"]["Python"]),
    ("plantilla/equipo/setup.nix", r'^    node = "([\d.]+)"', SVELTEKIT["Node"]),
    ("plantilla/equipo/setup.nix", r"node-v([\d.]+)-linux", SVELTEKIT["Node"]),
    ("plantilla/equipo/setup.nix", r'^    java = "([\d.]+)"', ANDROID["JDK"]),
    ("plantilla/equipo/setup.nix", r"hotspot_([\d.]+)_\d+\.tar\.gz", ANDROID["JDK"]),
    ("plantilla/equipo/setup.nix", r'^    postgres = "(\d+)"', STACK["PostgreSQL"]["PostgreSQL"]),
    ("plantilla/equipo/setup.nix", r"pkgs\.postgresql_(\d+)", STACK["PostgreSQL"]["PostgreSQL"]),
    ("plantilla/equipo/setup.nix", r'^    uv = "([\d.]+)"', UV),
    ("plantilla/equipo/setup.nix", r"uv/releases/download/([\d.]+)/", UV),
    ("plantilla/equipo/setup.nix", r'^    pnpm = "([\d.]+)"', SVELTEKIT["pnpm"]),
    ("plantilla/equipo/setup.nix", r"/pnpm-([\d.]+)\.tgz", SVELTEKIT["pnpm"]),
    ("plantilla/equipo/setup.nix", r"exe\.linux-x64-([\d.]+)\.tgz", SVELTEKIT["pnpm"]),
    (
        "plantilla/equipo/setup.nix",
        r"commandlinetools-linux-(\d+)_latest",
        STACK["Runner"]["Herramientas de línea de comandos de Android"],
    ),
    ("plantilla/equipo/setup.nix", r"platforms/android-([\d.]+)", ANDROID["API de Android en compileSdk"]),
    ("plantilla/equipo/setup.nix", r'^    flutter = "([\d.]+)"', STACK["Flutter"]["Flutter"]),
    ("plantilla/equipo/setup.nix", r"flutter_linux_([\d.]+)-stable", STACK["Flutter"]["Flutter"]),
    ("plantilla/equipo/setup.nix", r'^    restic = "([\d.]+)"', DESPLIEGUE["restic"]),
    ("plantilla/equipo/setup.nix", r"restic_([\d.]+)_linux", DESPLIEGUE["restic"]),
    ("plantilla/equipo/setup.nix", r'^    rest-server = "([\d.]+)"', DESPLIEGUE["rest-server"]),
    ("plantilla/equipo/setup.nix", r"rest-server_([\d.]+)_linux", DESPLIEGUE["rest-server"]),
    ("scripts/infra/equipo.sh", r"nixpkgs/nixos-([\d.]+)\"", STACK["Equipo"]["NixOS"]),
    ("scripts/infra/equipo.sh", r"playwright==([\d.]+)", STACK["FastAPI"]["Playwright"]),
    ("scripts/infra/equipo.sh", r"pyside6-essentials==([\d.]+)", STACK["Qt"]["PySide6"]),
]
METASPACE = "-XX:MaxMetaspaceSize=2g"


def versiones_pyproject(repo: Path, paginas: set[str]) -> list[str]:
    versiones = {
        nombre: version
        for pagina in sorted(paginas & PYPROJECT.keys())
        for nombre, version in PYPROJECT[pagina].items()
    }
    fallas = []
    for ruta in sorted(listar(repo)):
        relativo = Path(ruta)
        if relativo.name != "pyproject.toml" or not (repo / relativo).is_file():
            continue
        datos = tomllib.loads((repo / relativo).read_text(encoding="utf-8"))
        proyecto = list(datos.get("project", {}).get("dependencies", []))
        requisitos = list(proyecto)
        requisitos += datos.get("build-system", {}).get("requires", [])
        for grupo in datos.get("dependency-groups", {}).values():
            requisitos += [r for r in grupo if isinstance(r, str)]
        es_flet = "flet.md" in paginas and "flet" in datos.get("tool", {})
        declarados: dict[str, set[str]] = {}
        for requisito in requisitos:
            coincide = REQUISITO.match(requisito)
            nombre = coincide[1].lower().replace("_", "-")
            declarado = coincide[2].replace(" ", "")
            extras = re.search(r"\[([^\]]*)\]", requisito)
            declarados.setdefault(nombre, set()).update(
                extra.strip() for extra in (extras[1].split(",") if extras else [])
            )
            esperado = versiones.get(nombre)
            if esperado is None:
                continue
            # plataformas/flet.md: flet build no lee uv.lock, así que [project] va con ==.
            if es_flet and requisito in proyecto:
                esperado = FLET.get(nombre, esperado)
            if declarado != esperado:
                fallas.append(
                    Falla("Versiones", f"stack.md: {relativo.as_posix()} declara {nombre}{declarado}, no {esperado}")
                )
        # Solo la pieza: un paquete de packages/ usa lo que le da la pieza que lo instala.
        if len(relativo.parts) == 2:
            for nombre, extras in EXTRAS.items():
                if nombre in declarados and nombre in versiones and not extras <= declarados[nombre]:
                    faltan = ", ".join(sorted(extras - declarados[nombre]))
                    fallas.append(Falla("Versiones", f"stack.md: {relativo.as_posix()} declara {nombre} sin el extra {faltan}"))
    return fallas


def versiones_package(superficie: Path, datos: dict, deps: dict[str, str]) -> list[str]:
    fallas = []
    if not re.fullmatch(rf"pnpm@{re.escape(PNPM)}(\+\S+)?", datos.get("packageManager", "")):
        fallas.append(Falla("Versiones", f"stack.md: {superficie.name}/package.json no declara pnpm@{PNPM}"))
    for paquete, version in NPM.items():
        if paquete in deps and deps[paquete] != version:
            fallas.append(
                Falla("Versiones", f"stack.md: {superficie.name}/ declara {paquete} {deps[paquete]}, no {version}")
            )
    return fallas


# plataformas/sveltekit.md, «Carga de datos»: los tipos de la API se generan antes de dev y check.
API = "openapi-typescript ../server/openapi.json -o src/lib/api/schema.d.ts"


def scripts_package(superficie: Path, datos: dict) -> list[str]:
    scripts = datos.get("scripts", {})
    fallas = []
    if scripts.get("api") != API:
        fallas.append(Falla("Carga de datos", f"plataformas/sveltekit.md: {superficie.name}/package.json no tiene el script api: {API}", cita="Los tipos de la API"))
    for nombre in ("dev", "check"):
        if not scripts.get(nombre, "").startswith("pnpm api && "):
            fallas.append(Falla("Carga de datos", f"plataformas/sveltekit.md: el script {nombre} de {superficie.name}/ no empieza por pnpm api &&", cita="Los tipos de la API"))
    return fallas


# plataformas/flutter.md, «OpenAPI y clientes»: el modo por defecto de swagger_parser acepta un solo
# 2xx con cuerpo, y rechaza el 201 de un PUT que crea.
GENERACION_SWAGGER = {"serializer": "freezed", "http_client": "http", "response_mode": "all_statuses"}


def generacion_swagger(repo: Path) -> list[str]:
    fallas = []
    for ruta in sorted(listar(repo)):
        relativo = Path(ruta)
        if relativo.name != "swagger_parser.yaml" or not (repo / relativo).is_file():
            continue
        texto = (repo / relativo).read_text(encoding="utf-8")
        bloque = re.search(r"^  generation:\n((?:    .*\n?)*)", texto, re.M)
        declarados = dict(re.findall(r"^    (\w+):[ \t]*(\S+)", bloque[1], re.M)) if bloque else {}
        for clave, valor in GENERACION_SWAGGER.items():
            if declarados.get(clave) != valor:
                fallas.append(
                    Falla("OpenAPI y clientes", f"plataformas/flutter.md: {relativo.as_posix()} no lleva {clave}: {valor} en generation")
                )
    return fallas


def versiones_pubspec(repo: Path) -> list[str]:
    fallas = []
    for ruta in sorted(listar(repo)):
        relativo = Path(ruta)
        if relativo.name != "pubspec.yaml" or not (repo / relativo).is_file():
            continue
        seccion = ""
        for linea in (repo / relativo).read_text(encoding="utf-8").splitlines():
            if coincide := re.match(r"(\w+):", linea):
                seccion = coincide[1]
            coincide = re.match(r"\s+(\w+):[ \t]*[\"']?([^\"'\s#]+)", linea)
            if not coincide:
                continue
            paquete, declarada = coincide.groups()
            if seccion in {"dependencies", "dev_dependencies", "dependency_overrides"} and paquete in PUB:
                version = PUB[paquete]
                if (declarada if paquete in EXACTOS else declarada.lstrip("^")) != version:
                    fallas.append(
                        Falla("Versiones", f"stack.md: {relativo.as_posix()} declara {paquete} {declarada}, no {version}")
                    )
            # Solo la pieza: un paquete de packages/ declara el rango que admite.
            elif (seccion, paquete) == ("environment", "sdk") and len(relativo.parts) == 2:
                if declarada != f"^{FLUTTER['Dart']}":
                    fallas.append(Falla("Versiones", f"stack.md: {relativo.as_posix()} declara sdk {declarada}, no ^{FLUTTER['Dart']}"))
    return fallas


def versiones_programas() -> list[str]:
    fallas = []
    for ruta, expresion, version in PROGRAMAS:
        declaradas = set(re.findall(expresion, (CANONE / ruta).read_text(encoding="utf-8"), re.M))
        if declaradas != {version}:
            fallas.append(f"stack.md: {ruta} lleva {', '.join(sorted(declaradas)) or 'ninguna versión'}, no {version}")
    return fallas


def flutters(repo: Path) -> set[str]:
    """Devuelve el Flutter de cada tipo de pieza del repositorio: Flet construye con el que pide."""
    versiones = set()
    # Canone, por las pruebas de comprobaciones/flutter/.
    if repo in (PLANTILLA, CANONE) or any(repo.glob("*/pubspec.yaml")):
        versiones.add(FLUTTER["Flutter"])
    for pyproject in repo.glob("*/pyproject.toml"):
        if "flet" in tomllib.loads(pyproject.read_text(encoding="utf-8")).get("tool", {}):
            versiones.add(STACK["Flet"]["Flutter"])
    return versiones


def versiones_workflows(repo: Path, paginas: set[str]) -> list[str]:
    fallas = []
    esperados = flutters(repo)
    for ruta in sorted((repo / ".github/workflows").glob("*.yml")):
        relativo = ruta.relative_to(repo).as_posix()
        texto = ruta.read_text(encoding="utf-8")
        pares = re.findall(r"uses:\s*([\w./-]+)@(\S+)", texto)
        usadas = {accion for accion, _ in pares}
        for accion, declarada in pares:
            if accion in ACCIONES and declarada != ACCIONES[accion]:
                fallas.append(Falla("CI", f"stack.md: {relativo} usa {accion}@{declarada}, no @{ACCIONES[accion]}"))
        for accion, (exigen, entrada, version) in ENTRADAS.items():
            valores = re.findall(rf"{entrada}:\s*[\"']?([^\"'\s]+)", texto)
            if exigen & paginas and accion in usadas and set(valores) != {version}:
                fallas.append(Falla("Versiones", f"stack.md: {relativo} no declara {entrada} {version}"))
        valores = set(re.findall(r"flutter-version:\s*[\"']?([^\"'\s]+)", texto))
        if esperados and "subosito/flutter-action" in usadas and valores != esperados:
            fallas.append(Falla("Versiones", f"stack.md: {relativo} no declara flutter-version {' y '.join(sorted(esperados))}"))
        # También el de un contenedor condicional, «&& 'debian:trixie' ||».
        for contenedor, etiqueta in re.findall(r"(?:\b(?:image|container):\s*[\"']?|&& ')([\w./-]+):([\w.-]+)", texto):
            esperada = CONTENEDORES.get(contenedor, etiqueta)
            if etiqueta != esperada:
                fallas.append(Falla("CI", f"stack.md: {relativo} usa {contenedor}:{etiqueta}, no {esperada}"))
    return fallas


# java.md, «Entrega» and «Pruebas»: release.yml builds each piece in Java, a folder of the root
# with dependencies.txt, and ci.yml builds it and starts it for the tests.
PIEZA_JAVA = re.compile(r"scripts/java\.py ([a-z][a-z0-9-]*) ")


def piezas_java(repo: Path) -> list[str]:
    carpetas = {p.name for p in repo.iterdir() if (p / "dependencies.txt").is_file()}
    workflows = repo / ".github/workflows"
    release, ci = (
        (workflows / nombre).read_text(encoding="utf-8") if (workflows / nombre).exists() else ""
        for nombre in ("release.yml", "ci.yml")
    )
    publicadas = set(PIEZA_JAVA.findall(release))
    fallas = [Falla("Entrega", f"plataformas/java.md: release.yml no compila {p}/") for p in sorted(carpetas - publicadas)]
    fallas += [
        Falla("Entrega", f"plataformas/java.md: release.yml compila {p}, que no es una carpeta con dependencies.txt")
        for p in sorted(publicadas - carpetas)
    ]
    for pieza in sorted(carpetas):
        arranca = rf"java -jar \S*{pieza}/build/{pieza}/{pieza}\.jar"
        if f"scripts/java.py {pieza} " not in ci or not re.search(arranca, ci):
            fallas.append(Falla("Entrega", f"plataformas/java.md: ci.yml no compila y arranca {pieza}/"))
    return fallas


# qt.md y flet.md, «Proyecto»: el árbol completo es la convención. Cada pieza nombra la carpeta
# de src/ en la que va el código, las carpetas que tiene ahí y los archivos que admite cada una,
# relativos a src/. Una carpeta que el árbol no tiene se nombra una sola vez.
ARBOLES = {
    "qt.md": (
        "app/",
        {"assets", "translations", "api", "services", "windows", "dialogs", "widgets", "models"},
        [
            r"app/(__init__|main|colors|theme)\.py",
            r"app/(icon\.png|resources\.qrc)",
            r"app/assets/.+",
            r"app/translations/[^/]+\.ts",
            r"app/api/([^/]+\.py|ruff\.toml)",
            r"app/services/([^/]+\.py|ruff\.toml|[^/]+/[^/]+\.py)",
            r"app/windows/(__init__|main_window)\.py",
            r"app/(dialogs|widgets|models)/[^/]+\.py",
        ],
    ),
    "flet.md": (
        "",
        {"assets", "api", "services", "locales", "views"},
        [
            r"(main|colors|theme)\.py",
            r"assets/icon\.png",
            r"api/([^/]+\.py|ruff\.toml)",
            r"services/([^/]+\.py|[^/]+/[^/]+\.py)",
            # flet.md, «Almacenamiento»: las migraciones de la base local.
            r"services/database/alembic/(env\.py|README|script\.py\.mako|versions/[^/]+\.py)",
            r"locales/[^/]+/LC_MESSAGES/{pieza}\.po",
            r"views/[^/]+\.py",
        ],
    ),
}
# qt.md y flet.md, «Proyecto» y «Tema»: los archivos de la pieza que se copian sin editar.
COPIAS_SRC = {
    "qt.md": [
        Path("src/app/api/ruff.toml"),
        Path("src/app/services/ruff.toml"),
        Path("src/app/services/language.py"),
        Path("tests/test_theme.py"),
        Path("tests/test_accessibility.py"),
    ],
    "flet.md": [Path("src/api/ruff.toml"), Path("tests/test_theme.py")],
}
# qt.md, «Proyecto»: un módulo de estas carpetas es una sola clase pública, con su nombre.
POR_CLASE = ("dialogs", "widgets", "models")


def piezas_python(repo: Path) -> dict[str, str]:
    """Devuelve las piezas de Qt y de Flet del repositorio, con su página."""
    piezas = {}
    for pyproject in sorted(repo.glob("*/pyproject.toml")):
        if "flet" in tomllib.loads(pyproject.read_text(encoding="utf-8")).get("tool", {}):
            piezas[pyproject.parent.name] = "flet.md"
    if (repo / "desktop").is_dir() and "desktop" not in piezas:
        piezas["desktop"] = "qt.md"
    return piezas


def fuera_del_arbol(repo: Path, pieza: str, pagina: str) -> list[str]:
    """Devuelve lo que hay en src/ de la pieza y su árbol no tiene."""
    raiz, carpetas, patrones = ARBOLES[pagina]
    patrones = [patron.format(pieza=re.escape(pieza)) for patron in patrones]
    base = f"{pieza}/src/"
    sobrantes: set[str] = set()
    for ruta in listar(repo):
        if not ruta.startswith(base):
            continue
        relativa = ruta.removeprefix(base)
        if any(re.fullmatch(patron, relativa) for patron in patrones):
            continue
        partes = relativa.removeprefix(raiz).split("/")
        if not relativa.startswith(raiz):
            primera = relativa.split("/")[0]
            sobrantes.add(base + primera + ("/" if "/" in relativa else ""))
        elif len(partes) > 1 and partes[0] not in carpetas:
            sobrantes.add(base + raiz + partes[0] + "/")
        else:
            sobrantes.add(ruta)
    return [Falla("Proyecto", f"plataformas/{pagina}: {ruta} no está en el árbol de «Proyecto»") for ruta in sorted(sobrantes)]


def serpiente(nombre: str) -> str:
    """Devuelve el nombre de una clase en snake_case, como su módulo."""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", nombre).lower()


def modulos_por_clase(repo: Path, pieza: str) -> list[str]:
    """Devuelve los módulos de dialogs/, widgets/ y models/ que no son una sola clase."""
    fallas = []
    for ruta in listar(repo):
        carpeta = Path(ruta).parent
        if carpeta.parent.as_posix() != f"{pieza}/src/app" or carpeta.name not in POR_CLASE:
            continue
        if not ruta.endswith(".py") or ruta.endswith("/__init__.py"):
            continue
        arbol = ast.parse((repo / ruta).read_text(encoding="utf-8"))
        clases = [
            nodo.name
            for nodo in arbol.body
            if isinstance(nodo, ast.ClassDef) and not nodo.name.startswith("_")
        ]
        if [serpiente(clase) for clase in clases] != [Path(ruta).stem]:
            declara = ", ".join(clases) or "ninguna clase pública"
            fallas.append(Falla("Proyecto", f"plataformas/qt.md: {ruta} declara {declara}, no una sola clase con su nombre"))
    return fallas


# plataformas/android.md, «Proyecto»: con el JDK 25, Android Lint agota 512 MB de Metaspace.
def metaspace_lint(proyecto: Path, nombre: str) -> list[str]:
    propiedades = proyecto / "gradle.properties"
    if propiedades.exists() and METASPACE in propiedades.read_text(encoding="utf-8"):
        return []
    return [Falla("Proyecto", f"plataformas/android.md: {nombre}/gradle.properties no lleva {METASPACE}", cita="`gradle.properties` lleva")]


# plataformas/README.md, «Fuentes»: cada enlace a fuentes/ apunta a un archivo que existe, la
# sección que nombra un origen, como «[RFC 6749 §4.1.3](...)» o «[PEP 8, *Imports*](...)», existe en
# su archivo, y cada archivo de fuentes/ es el origen de alguna convención, salvo una lista de la
# que un programa toma valores.
FUENTE = re.compile(r"\[([^\]]*)\]\(\.\./fuentes/([^)#]+)[^)]*\)")
NUMERO = re.compile(r"§\s*([0-9A-Z](?:[0-9A-Za-z.]*[0-9A-Za-z])?)")
TITULO = re.compile(r",\s*\*([^*]+)\*")
ETIQUETA = re.compile(r"<[^>]+>")


# El número abre una línea, una etiqueta, un título de Markdown o una celda, como «| **7.2.4** |» de ASVS.
def tiene_numero(texto: str, numero: str) -> bool:
    return bool(re.search(rf"(?m)(?:^|>)[\s#|*]*{re.escape(numero)}\.?(?=[\s<*])", texto))


# En texto plano o en reStructuredText, un < de un ejemplo no abre una etiqueta: quitarla
# borraba todo hasta el siguiente >, con los títulos que caían en medio.
SIN_ETIQUETAS = {".rst", ".txt"}


# Lo que va entre acentos graves es código, no una etiqueta: el < de `Future<T>` no abre nada.
CODIGO = re.compile(r"(`[^`\n]*`)")


def tiene_titulo(texto: str, titulo: str, etiquetas: bool) -> bool:
    if etiquetas:
        partes = CODIGO.split(texto)
        texto = "".join(p if p.startswith("`") else ETIQUETA.sub(" ", p) for p in partes)
    plano = " ".join(texto.split()).casefold()
    return " ".join(titulo.split()).casefold() in plano


def origenes() -> list[str]:
    fallas: list[str] = []
    enlazados: set[str] = set()
    for pagina in sorted((CANONE / "plataformas").glob("*.md")):
        for enlace in FUENTE.finditer(pagina.read_text(encoding="utf-8")):
            nombre, fuente = enlace.groups()
            archivo = CANONE / "fuentes" / fuente
            if not archivo.is_file():
                fallas.append(f"plataformas/README.md: {pagina.name} enlaza fuentes/{fuente}, que no existe")
                continue
            enlazados.add(fuente)
            texto = archivo.read_text(encoding="utf-8", errors="replace")
            for numero in NUMERO.findall(nombre):
                if not tiene_numero(texto, numero):
                    fallas.append(f"plataformas/README.md: {pagina.name} cita §{numero}, que no está en fuentes/{fuente}")
            for titulo in TITULO.findall(nombre):
                if not tiene_titulo(texto, titulo, archivo.suffix not in SIN_ETIQUETAS):
                    fallas.append(f"plataformas/README.md: {pagina.name} cita *{titulo}*, que no está en fuentes/{fuente}")
    listas = set()
    for linea in (CANONE / "fuentes/README.md").read_text(encoding="utf-8").splitlines():
        celdas = [celda.strip() for celda in linea.split("|")]
        if len(celdas) == 5 and celdas[1].startswith("["):
            fuente = celdas[1][1 : celdas[1].index("]")]
            if "no fuente" in celdas[3]:
                listas.add(fuente)
            elif fuente not in enlazados:
                fallas.append(f"plataformas/README.md: fuentes/{fuente} no es el origen de ninguna convención")
    return fallas + estandar_de_secciones(listas) + un_origen(listas)


# plataformas/README.md, «Origen»: una convención tiene como origen una sola fuente, aunque nombre
# varias de sus secciones.
def un_origen(listas: set[str]) -> list[str]:
    fallas: list[str] = []
    for pagina in sorted((CANONE / "plataformas").glob("*.md")):
        if pagina.name == "README.md":
            continue
        lineas = pagina.read_text(encoding="utf-8").splitlines()
        for numero, linea in enumerate(lineas, start=1):
            fuentes = {
                f for n, f in FUENTE.findall(linea) if f not in listas and (NUMERO.search(n) or TITULO.search(n))
            }
            if len(fuentes) > 1:
                fallas.append(
                    f"plataformas/README.md: {pagina.name}, línea {numero}, toma su origen de"
                    f" {len(fuentes)} fuentes: {', '.join(sorted(fuentes))}"
                )
    return fallas


# plataformas/README.md, «Fuentes»: el párrafo «Estándar:» de una sección nombra los documentos que
# son origen de sus convenciones, y nada más: fuera del texto de sus enlaces no hay secciones,
# entradas ni «salvo». Una sección sin ningún origen no se compara: es de una página sin reescribir.
ENLACE = re.compile(r"\[[^\]]*\]\([^)]*\)")
MAS_QUE_DOCUMENTOS = re.compile(
    r"\bsalvo\b|\*[^*]+\*|`[^`]+`|\bsecci(?:ón|ones)\b|\bentradas?\b|\bpárrafos?\b|\benter[oa]s?\b",
    re.IGNORECASE,
)


def estandar_de_secciones(listas: set[str]) -> list[str]:
    fallas: list[str] = []
    for pagina in sorted((CANONE / "plataformas").glob("*.md")):
        if pagina.name == "README.md":
            continue
        for seccion in re.split(r"(?m)^## ", pagina.read_text(encoding="utf-8"))[1:]:
            titulo, _, cuerpo = seccion.partition("\n")
            nombrados: set[str] = set()
            origenes: set[str] = set()
            de_mas: list[str] = []
            for bloque in cuerpo.split("\n\n"):
                enlaces = [(n, f) for n, f in FUENTE.findall(bloque) if f not in listas]
                if bloque.strip().startswith("Estándar"):
                    nombrados.update(f for _, f in enlaces)
                    de_mas.extend(m.group() for m in MAS_QUE_DOCUMENTOS.finditer(ENLACE.sub("", bloque)))
                else:
                    # Un origen nombra su sección; un enlace sin sección es solo una referencia.
                    origenes.update(f for n, f in enlaces if NUMERO.search(n) or TITULO.search(n))
            if origenes and origenes != nombrados:
                faltan = ", ".join(sorted(origenes - nombrados)) or "nada"
                sobran = ", ".join(sorted(nombrados - origenes)) or "nada"
                fallas.append(
                    f"plataformas/README.md: {pagina.name} «{titulo.strip()}»: a «Estándar:» le falta {faltan}"
                    f" y le sobra {sobran}"
                )
            if origenes and de_mas:
                fallas.append(
                    f"plataformas/README.md: {pagina.name} «{titulo.strip()}»: «Estándar:» nombra más que"
                    f" documentos: {', '.join(sorted(set(de_mas)))}"
                )
    return fallas


def modulo(ruta: Path) -> ModuleType:
    especificacion = importlib.util.spec_from_file_location(ruta.stem, ruta)
    assert especificacion and especificacion.loader
    cargado = importlib.util.module_from_spec(especificacion)
    # dataclasses busca el módulo de cada clase en sys.modules.
    sys.modules[ruta.stem] = cargado
    especificacion.loader.exec_module(cargado)
    return cargado


# despliegue.md, «Versiones»: lo que declara la versión es lo que scripts/release.py lee del
# repositorio, y deploy.py lo acepta. Sin las variables de GitHub, nada se publica fuera de la web.
def declarado(repo: Path, variables: dict[str, str]) -> list[str]:
    release = repo / ".github/workflows/release.yml"
    if not (repo / "server").is_dir() or not release.exists():
        return []
    if "python3 scripts/release.py --variables" not in release.read_text(encoding="utf-8"):
        return [Falla("Versiones", "despliegue.md: release.yml no escribe release.json con scripts/release.py --variables", cita="Lo de la versión va en `release.json`")]
    lector, instalador = modulo(PLANTILLA / "scripts/release.py"), modulo(PLANTILLA / "infra/deploy.py")
    try:
        instalador.declared(lector.declare(repo, variables))
    except (lector.ReleaseError, instalador.DeployError) as error:
        return [Falla("Versiones", f"despliegue.md: {error}", cita="`release.json` lleva solo nombres")]
    return []


# autenticacion.md, «Passkeys»: con passkey y una web, permissions las permite.
PASSKEY_FUNCIONES = ("publickey-credentials-create", "publickey-credentials-get")


def passkey_en_web(repo: Path) -> bool:
    metodos = repo / "server/src/app/methods.py"
    if not metodos.is_file() or not any((repo / web).is_dir() for web in ("web", "panel")):
        return False
    declarado = re.search(r"^METHODS\b.*$", metodos.read_text(encoding="utf-8"), re.M)
    return declarado is not None and "Method.PASSKEY" in declarado.group(0)


def permisos_passkey(repo: Path) -> list[str]:
    if not passkey_en_web(repo):
        return []
    archivo = repo / "permissions"
    lineas = archivo.read_text(encoding="utf-8").splitlines() if archivo.exists() else []
    return [
        Falla("Passkeys", f"autenticacion.md: permissions no permite {funcion}, y la web usa la passkey")
        for funcion in PASSKEY_FUNCIONES
        if funcion not in lineas
    ]


# flutter.md, «Web»: lo que cada PWA copia sin editar en su web/.
PWA = ("sw.js", "flutter_bootstrap.js")


def copias(repo: Path, cuentas: bool = False) -> list[tuple[str, Path]]:
    """Devuelve cada archivo que el repositorio copia sin editar, con su canónico.

    Con `cuentas`, también los de un servidor con cuentas que todavía no las tiene.
    """
    paginas = vigentes()
    pares: list[tuple[str, Path]] = []

    # Un repositorio sin server/ no tiene por qué tener sus archivos canónicos.
    if (repo / "server").is_dir():
        pares.extend((rel.as_posix(), PLANTILLA / rel) for rel in CANONICOS)
        # repositorio.md, «CI»: el PostgreSQL y el Valkey del job server.
        pares.append(("scripts/services.py", PLANTILLA / "scripts/services.py"))
        # despliegue.md, «Versiones»: lo que declara la versión que se despliega.
        if (repo / ".github/workflows/release.yml").exists():
            pares.append(("scripts/release.py", PLANTILLA / "scripts/release.py"))
    if (repo / "server/src/app/models/account").is_dir() or cuentas:
        pares.extend((rel.as_posix(), PLANTILLA / rel) for rel in CUENTAS)

    pares.append((".gitattributes", PLANTILLA / ".gitattributes"))

    # fastapi.md, «Contacto»: en el servidor que lo adopta.
    if (repo / "server/src/app/routers/contact.py").exists():
        pares.extend((rel.as_posix(), PLANTILLA / rel) for rel in CONTACTO)

    # fastapi.md, «Verificación»: en el servidor que la adopta.
    if (repo / "server/src/app/routers/verifications.py").exists():
        pares.extend((rel.as_posix(), PLANTILLA / rel) for rel in VERIFICACION)

    # fastapi.md, «Videollamada»: en el servidor que la adopta, con la verificación o sin ella.
    if (repo / "server/src/app/routers/video_calls.py").exists():
        verifica = (repo / "server/src/app/routers/verifications.py").exists()
        juntos = VERIFICACION_POR_VIDEO if verifica else IMAGENES
        pares.extend((rel.as_posix(), PLANTILLA / rel) for rel in (*VIDEOLLAMADA, *juntos))

    # transversal.md, «Mapas»: el estilo oscuro, en el servidor que lo entrega.
    for rel in OSCURO:
        if (repo / rel).exists():
            pares.append((rel.as_posix(), PLANTILLA / rel))

    # despliegue.md, «Versiones», y java.md: el que sube cada app de mobile/ a Play, el que firma y
    # entrega las versiones de Apple, y el que compila cada pieza en Java.
    for nombre in ("scripts/play.py", "scripts/apple.py", "scripts/java.py"):
        if (repo / nombre).exists():
            pares.append((nombre, PLANTILLA / nombre))

    for carpeta, lista in (("packages/sms", SMS), ("packages/passkey", PASSKEY)):
        if (repo / carpeta).is_dir():
            pares.extend((rel.as_posix(), PLANTILLA / rel) for rel in lista)

    # SvelteKit: solo para las superficies web que existan.
    for paquete in repo.glob("*/package.json") if "sveltekit.md" in paginas else []:
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        if "@sveltejs/kit" in {**datos.get("dependencies", {}), **datos.get("devDependencies", {})}:
            pares.extend(
                (f"{paquete.parent.name}/{nombre}", PLANTILLA / "sveltekit" / nombre)
                for nombre in (".prettierrc", "knip.json", "pnpm-workspace.yaml", "static/theme.js", "src/lib/version.ts")
            )
            # sveltekit.md, «Verificación»: en la web y en el panel que la adoptan.
            for origen, (marca, nombres) in VERIFICACION_WEB.items():
                if (paquete.parent / marca).is_file():
                    pares.extend(
                        (f"{paquete.parent.name}/src/lib/verification/{nombre}", PLANTILLA / "verification" / origen / "src/lib/verification" / nombre)
                        for nombre in nombres
                    )
            # sveltekit.md, «Videollamada»: en la web y en el panel que la adoptan.
            if (paquete.parent / LLAMADA_WEB / "video-call.svelte.ts").is_file():
                pares.extend(
                    (f"{paquete.parent.name}/{LLAMADA_WEB.as_posix()}/{nombre}", PLANTILLA / "call/both" / LLAMADA_WEB / nombre)
                    for nombre in LLAMADA_WEB_COPIAS
                )
            if (paquete.parent / LLAMADA_WEB / ATENCION_WEB_COPIAS[0]).is_file():
                pares.extend(
                    (f"{paquete.parent.name}/{LLAMADA_WEB.as_posix()}/{nombre}", PLANTILLA / "call/panel" / LLAMADA_WEB / nombre)
                    for nombre in ATENCION_WEB_COPIAS
                )

    # flutter.md, «Verificación»: en la app o el paquete que la adopta.
    for app in verifica_en_flutter(repo) if "flutter.md" in paginas else []:
        pares.extend(
            ((app / nombre).relative_to(repo).as_posix(), PLANTILLA / "verification/flutter" / nombre) for nombre in VERIFICACION_FLUTTER
        )

    # flutter.md, «Videollamada»: en la app o el paquete que la adopta, con la verificación o sin ella.
    for app in llama_en_flutter(repo) if "flutter.md" in paginas else []:
        juntos = (CAMARA_DE_LLAMADA,) if (app / VERIFICADOS_FLUTTER).is_file() else ()
        pares.extend(
            ((app / nombre).relative_to(repo).as_posix(), PLANTILLA / "call/flutter" / nombre) for nombre in (*LLAMADA_FLUTTER, *juntos)
        )

    # Flutter: solo para las apps que existan.
    for pubspec in repo.glob("*/pubspec.yaml") if "flutter.md" in paginas else []:
        app = pubspec.parent
        pares.append((f"{app.name}/analysis_options.yaml", PLANTILLA / "flutter/analysis_options.yaml"))
        if (app / "android/settings.gradle.kts").exists():
            pares.append((f"{app.name}/android/{WRAPPER.as_posix()}", PLANTILLA / "android" / WRAPPER))
        # flutter.md, «Web»: el service worker y el arranque de cada PWA, y lo que release.yml
        # copia al build con scripts/pwa.py.
        if (app / "web").is_dir():
            pares.extend((f"{app.name}/web/{nombre}", PLANTILLA / "flutter/web" / nombre) for nombre in PWA)
            if ("scripts/pwa.py", PLANTILLA / "scripts/pwa.py") not in pares:
                pares.append(("scripts/pwa.py", PLANTILLA / "scripts/pwa.py"))

    # Android: solo para las apps que existan.
    for settings in repo.glob("*/settings.gradle.kts") if "android.md" in paginas else []:
        app = settings.parent
        pares.append((f"{app.name}/.editorconfig", PLANTILLA / "android/.editorconfig"))
        pares.append((f"{app.name}/{WRAPPER.as_posix()}", PLANTILLA / "android" / WRAPPER))

    # qt.md y flet.md: las pruebas canónicas van en toda pieza; un archivo de api/ o de services/,
    # solo en la pieza que tiene esa carpeta.
    for pieza, pagina in piezas_python(repo).items():
        if pagina in paginas:
            plantilla = PLANTILLA / pagina.removesuffix(".md")
            pares.extend(
                (f"{pieza}/{rel.as_posix()}", plantilla / rel)
                for rel in COPIAS_SRC[pagina]
                if rel.parts[0] == "tests" or (repo / pieza / rel).parent.is_dir()
            )

    # transversal.md, «Tema»: con un cliente. Si los colores de la marca no se pueden leer, lo dice
    # colores_generados().
    tokens = generador()
    try:
        clientes = tokens.outputs(repo)
    except tokens.TokenError:
        clientes = {}
    if clientes:
        pares.append(("scripts/tokens.py", PLANTILLA / "scripts/tokens.py"))
    return pares


# flutter.md, «Web»: la ruta de cada PWA, la de --base-href en release.yml, es la de su manifiesto,
# y su index.html lleva la CSP en una etiqueta meta, con default-src 'self' y el style-src que deja
# pasar los estilos del motor en todo navegador.
BASE_HREF = re.compile(r"flutter build web\b[^\n]*?--base-href (\S+)")
CSP_META = re.compile(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)"')


def pwas(repo: Path) -> list[str]:
    fallas: list[str] = []
    release = repo / ".github/workflows/release.yml"
    trabajos = jobs(release.read_text(encoding="utf-8")) if release.exists() else {}
    for pubspec in sorted(repo.glob("*/pubspec.yaml")):
        app = pubspec.parent
        if not (app / "web").is_dir():
            continue
        rutas = {
            ruta
            for cuerpo in trabajos.values()
            for bloque in re.split(r"\n\s+- ", cuerpo)
            if re.search(rf"^\s+working-directory: {re.escape(app.name)}\s*$", bloque, re.M)
            for ruta in BASE_HREF.findall(bloque)
        }
        if len(rutas) != 1:
            fallas.append(Falla("Web", f"flutter.md: release.yml no compila {app.name} para la web con un --base-href", cita="La app que el repositorio"))
        manifiesto = app / "web/manifest.json"
        datos = json.loads(manifiesto.read_text(encoding="utf-8")) if manifiesto.exists() else {}
        for campo in ("id", "start_url", "scope"):
            if rutas and datos.get(campo) not in rutas:
                fallas.append(
                    Falla("Web", f"flutter.md: {campo} de {app.name}/web/manifest.json no es la ruta {sorted(rutas)[0]}", cita="`web/manifest.json` lleva `id`")
                )
        indice = app / "web/index.html"
        csp = CSP_META.search(indice.read_text(encoding="utf-8")) if indice.exists() else None
        if csp is None or "default-src 'self'" not in csp[1].split(";")[0]:
            fallas.append(Falla("Web", f"flutter.md: {app.name}/web/index.html no lleva la CSP con default-src 'self'", cita="La CSP va en una etiqueta"))
        elif "style-src 'self' 'unsafe-inline'" not in [d.strip() for d in csp[1].split(";")]:
            fallas.append(
                Falla("Web", f"flutter.md: la CSP de {app.name}/web/index.html no lleva style-src 'self' 'unsafe-inline'", cita="La CSP va en una etiqueta")
            )
    return fallas


# Las secciones que no se miran sin cada archivo.
SIN_CI = (("repositorio.md", "CI"), ("stack.md", "CI"))
SIN_PYPROJECT = (("python.md", "Proyecto"), ("stack.md", "Versiones"))
SIN_CATALOGO = (("android.md", "Proyecto"), ("stack.md", "Versiones"))


def revisar(repo: Path) -> list[str]:
    fallas: list[str] = []
    paginas = vigentes()

    for nombre, canonico in copias(repo):
        fallas.extend(comparar(repo / nombre, canonico, nombre))
    if (repo / "server/src/app/models/account").is_dir():
        fallas.extend(catalogos(repo))
    if (repo / "server/src/app/routers/verifications.py").exists():
        fallas.extend(verificados(repo))
    if (repo / "server/src/app/routers/video_calls.py").exists():
        fallas.extend(motivos(repo))

    fallas.extend(piezas_java(repo))
    if "flutter.md" in paginas:
        fallas.extend(pwas(repo))

    for carpeta in sorted(p for p in repo.iterdir() if p.is_dir()):
        if carpeta.name.startswith("."):
            continue
        if not nombre_valido(carpeta.name) and not (carpeta / "dependencies.txt").is_file():
            fallas.append(Falla("Carpetas de primer nivel", f"repositorio.md: {carpeta.name}/ no es un nombre de pieza"))

    if not (repo / ".gitignore").exists():
        fallas.append(Falla("Archivos del raíz", "repositorio.md: falta .gitignore en el raíz", cita="Lo propio del repositorio"))

    readme = repo / "README.md"
    if not readme.exists():
        fallas.append(Falla("Archivos del raíz", "repositorio.md: falta README.md en el raíz", cita="`README.md`"))
    elif not re.search(
        r"^Estado: en (desarrollo|producción)$", readme.read_text(encoding="utf-8"), re.M
    ):
        fallas.append(Falla("Archivos del raíz", "repositorio.md: README.md no declara si está en desarrollo o en producción", cita="El estado va en una línea"))

    fallas.extend(permisos_passkey(repo))
    fallas.extend(negaciones(repo, listar(repo)))

    ci = repo / ".github/workflows/ci.yml"
    if not ci.exists():
        fallas.append(Falla("CI", "repositorio.md: falta .github/workflows/ci.yml", cita="Un job por pieza", impide=SIN_CI))
    else:
        texto = ci.read_text(encoding="utf-8")
        if not re.search(r"^\s+schedule:\s*\n\s+- cron:", texto, re.M):
            fallas.append(Falla("CI", "repositorio.md: .github/workflows/ci.yml no corre cada semana (falta schedule)", cita="El workflow corre"))
        # El job canone corre verificar.py con las variables del repositorio.
        if not re.search(r"^  canone:\s*$", texto, re.M) or "verificar.py --repo . --variables" not in texto:
            fallas.append(
                Falla("CI", "repositorio.md: .github/workflows/ci.yml no tiene el job canone con verificar.py --variables", cita="`ci.yml` lleva el job")
            )

    fallas.extend(runner_propio(repo))
    fallas.extend(configuracion_suelta(repo))
    fallas.extend(ejemplo_de_settings(repo))

    servidor = repo / "server"
    if servidor.is_dir():
        if not (servidor / "pyproject.toml").exists():
            fallas.append(Falla("Proyecto", "plataformas/python.md: falta server/pyproject.toml", cita="`pyproject.toml` declara con", impide=SIN_PYPROJECT))
        if (servidor / "app").is_dir():
            fallas.append(Falla("Proyecto", "plataformas/fastapi.md: el paquete va en server/src/app/, no en server/app/"))
        if not (servidor / ".gitignore").exists():
            fallas.append(Falla("Archivos del raíz", "repositorio.md: server/ no tiene su propio .gitignore", cita="Lo propio del repositorio"))

    # SvelteKit: solo para las superficies web que existan.
    for paquete in repo.glob("*/package.json"):
        if "node_modules" in str(paquete):
            continue
        superficie = paquete.parent
        # El .gitignore de la superficie es lo único que ignora node_modules/: el del raíz
        # ya no lo tapa, así que el olvido tiene que romper CI.
        ignore = superficie / ".gitignore"
        if not ignore.exists() or "node_modules" not in ignore.read_text(encoding="utf-8"):
            fallas.append(
                Falla("Archivos del raíz", f"repositorio.md: {superficie.name}/ no ignora node_modules/ en su .gitignore", cita="Lo propio del repositorio")
            )
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        deps = {**datos.get("dependencies", {}), **datos.get("devDependencies", {})}
        if "@sveltejs/kit" not in deps or "sveltekit.md" not in paginas:
            continue
        # pnpm/action-setup toma de aquí la versión de pnpm, y falla si no la encuentra.
        fallas.extend(versiones_package(superficie, datos, deps))
        fallas.extend(scripts_package(superficie, datos))
        eslint = superficie / "eslint.config.js"
        reglas = sin_comentarios(eslint.read_text(encoding="utf-8")) if eslint.exists() else ""
        # La ruta del .gitignore puede ir en una variable, como la escribe sv.
        if not (re.search(r"\bincludeIgnoreFile\s*\(", reglas) and ".gitignore" in reglas):
            fallas.append(Falla("Estilo", f"plataformas/sveltekit.md: {superficie.name}/eslint.config.js no usa includeIgnoreFile"))
        ignorados = superficie / ".prettierignore"
        if not ignorados.exists() or "pnpm-lock.yaml" not in ignorados.read_text(encoding="utf-8").split():
            fallas.append(Falla("Estilo", f"plataformas/sveltekit.md: {superficie.name}/.prettierignore no ignora pnpm-lock.yaml"))
        for svelte in sorted((superficie / "src").rglob("*.svelte")):
            if re.search(r"svelte-ignore[^>]*\ba11y_", svelte.read_text(encoding="utf-8")):
                relativo = svelte.relative_to(superficie.parent).as_posix()
                fallas.append(Falla("Accesibilidad", f"plataformas/sveltekit.md: {relativo} apaga una advertencia a11y_ con svelte-ignore"))
        fallas.extend(vite_sveltekit(superficie / "vite.config.ts"))
        fallas.extend(legales(superficie))
        if "@sveltejs/adapter-static" not in deps:
            fallas.append(Falla("Entrega", f"plataformas/sveltekit.md: {superficie.name}/ no usa adapter-static", cita="El adaptador es"))
        uno = superficie / "uno.config.ts"
        if not uno.exists():
            fallas.append(Falla("Estilos", f"plataformas/sveltekit.md: {superficie.name}/ no tiene uno.config.ts"))
        elif not re.search(
            r"\bseparators\s*:\s*\[\s*['\"]:['\"]\s*\]", sin_comentarios(uno.read_text(encoding="utf-8"))
        ):
            fallas.append(Falla("Estilos", f"plataformas/sveltekit.md: {superficie.name}/uno.config.ts no fija separators: [':']"))
        # sveltekit.md, «Carga de datos»: el layout raíz recarga la página cuando sale un build nuevo.
        layout = superficie / "src/routes/+layout.svelte"
        texto = layout.read_text(encoding="utf-8") if layout.exists() else ""
        codigo = sin_comentarios(re.sub(r"<!--.*?-->", "", texto, flags=re.S))
        if not re.search(r"\breloadOnNewVersion\s*\(\s*\)", codigo):
            fallas.append(Falla("Carga de datos", f"plataformas/sveltekit.md: {superficie.name}/src/routes/+layout.svelte no llama a reloadOnNewVersion()", cita="El `+layout.svelte` raíz"))

    # Flutter: solo para las apps que existan.
    for pubspec in repo.glob("*/pubspec.yaml") if "flutter.md" in paginas else []:
        app = pubspec.parent
        settings = app / "android/settings.gradle.kts"
        if settings.exists():
            declarados = dict(PLUGIN_KTS.findall(settings.read_text(encoding="utf-8")))
            fallas.extend(versiones_gradle(f"{app.name}/android", declarados, PLUGINS_FLUTTER))

    # Android: solo para las apps que existan.
    for settings in repo.glob("*/settings.gradle.kts") if "android.md" in paginas else []:
        app = settings.parent
        catalogo = app / "gradle/libs.versions.toml"
        if not catalogo.exists():
            fallas.append(Falla("Proyecto", f"plataformas/android.md: falta {app.name}/gradle/libs.versions.toml", cita="gradle-wrapper.properties", impide=SIN_CATALOGO))
            continue
        declarados = plugins_catalogo(catalogo)
        fallas.extend(versiones_gradle(app.name, declarados, PLUGINS_ANDROID))
        fallas.extend(versiones_bibliotecas(catalogo, app.name))
        fallas.extend(versiones_sdk(app))
        fallas.extend(metaspace_lint(app, app.name))

    # qt.md, «Widgets»: la interfaz se construye en código, también sin un .ui que compile pyside6-uic.
    if "qt.md" in paginas:
        for ui in listar(repo):
            if ui.startswith("desktop/") and ui.endswith(".ui"):
                fallas.append(Falla("Widgets", f"plataformas/qt.md: {ui} es un .ui; la interfaz se construye en código"))

    for pieza, pagina in piezas_python(repo).items():
        if pagina not in paginas:
            continue
        fallas.extend(fuera_del_arbol(repo, pieza, pagina))
        if pagina == "qt.md":
            fallas.extend(modulos_por_clase(repo, pieza))

    docs = repo / "docs"
    if docs.is_dir():
        permitidos = {"README.md", "arquitectura", "adr", "planes", "referencia"}
        sueltos = sorted(p.name for p in docs.iterdir() if p.name not in permitidos)
        if sueltos:
            fallas.append(
                Falla("Cuatro carpetas y nada más", "documentacion.md: docs/ tiene archivos fuera de la convención: "
                + ", ".join(sueltos))
            )

    fallas.extend(colores_generados(repo))
    fallas.extend(nombres_largos(repo))
    fallas.extend(configuracion_con_repositorio(repo))
    if "sveltekit.md" in paginas:
        fallas.extend(versiones_playwright(repo))
        fallas.extend(verificados_web(repo))
        fallas.extend(permisos_de_llamada(repo))
    fallas.extend(versiones_uv(repo))
    fallas.extend(versiones_pyproject(repo, paginas))
    if "flutter.md" in paginas:
        fallas.extend(versiones_pubspec(repo))
        fallas.extend(verificados_flutter(repo))
        fallas.extend(generacion_swagger(repo))
    fallas.extend(versiones_workflows(repo, paginas))

    return fallas


# despliegue.md, «Versiones»: la versión del repositorio vive en el manifiesto de cada pieza, todas
# declaran la misma, y el tag que se publica es esa versión. packages/ queda fuera: un paquete
# canónico se copia sin editar, con la versión de la plantilla.
NO_PIEZAS = {"brand", "docs", "packages", "scripts"}


def versiones_piezas(repo: Path) -> dict[str, str]:
    """Devuelve la versión que declara cada manifiesto de una pieza, vacía si no declara ninguna."""
    versiones: dict[str, str] = {}
    for ruta in sorted(listar(repo)):
        partes = Path(ruta).parts
        manifiestos = {("pyproject.toml",), ("package.json",), ("pubspec.yaml",), ("app", "build.gradle.kts")}
        if (
            partes[0].startswith(".")
            or partes[0] in NO_PIEZAS
            or partes[1:] not in manifiestos
            or not (repo / ruta).is_file()
        ):
            continue
        texto = (repo / ruta).read_text(encoding="utf-8")
        if partes[1:] == ("pyproject.toml",):
            versiones[ruta] = str(tomllib.loads(texto).get("project", {}).get("version", ""))
        elif partes[1:] == ("package.json",):
            versiones[ruta] = str(json.loads(texto).get("version", ""))
        elif partes[1:] == ("pubspec.yaml",):
            # El número de build, después del +, es de cada app (transversal.md, «Distribución»).
            coincide = re.search(r"^version:\s*([^\s+#]+)", texto, re.M)
            versiones[ruta] = coincide[1] if coincide else ""
        elif partes[1:] == ("app", "build.gradle.kts"):
            # Una app de Flutter toma versionName de su pubspec.yaml, y no lo escribe aquí.
            coincide = re.search(r'^\s*versionName\s*=\s*"([^"]+)"', texto, re.M)
            if coincide:
                versiones[ruta] = coincide[1]
    return versiones


def version_del_repositorio(repo: Path, tag: str | None) -> list[str]:
    versiones = versiones_piezas(repo)
    fallas = [
        Falla("Versiones", f"despliegue.md: {ruta} no declara su versión", cita="La versión del repositorio") for ruta, version in versiones.items() if not version
    ]
    declaradas = {version for version in versiones.values() if version}
    if len(declaradas) > 1:
        fallas.append(
            Falla("Versiones", "despliegue.md: las piezas no declaran la misma versión: "
            + ", ".join(f"{ruta} {version}" for ruta, version in versiones.items() if version), cita="La versión del repositorio")
        )
    if tag and declaradas and declaradas != {tag.removeprefix("v")}:
        fallas.append(
            Falla("Versiones", f"despliegue.md: el tag {tag} no es la versión de las piezas, "
            + ", ".join(sorted(declaradas)), cita="La versión del repositorio")
        )
    return fallas


# transversal.md, «Distribución»: cada pieza que se publica declara una variable por plataforma,
# RELEASE_<PIEZA>_<PLATAFORMA>, con true o false. Una que falta, que vale otra cosa o que no es de
# ninguna pieza falla: con un valor por defecto, una plataforma dejaría de publicarse sin aviso.
ESCRITORIO = ("LINUX", "MACOS", "WINDOWS")
MOVIL = ("ANDROID", "IOS")


def plataformas_por_pieza(repo: Path) -> dict[str, tuple[str, ...]]:
    piezas: dict[str, tuple[str, ...]] = {}
    for carpeta in sorted(p for p in repo.iterdir() if p.is_dir() and not p.name.startswith(".")):
        pyproject = carpeta / "pyproject.toml"
        flet = pyproject.exists() and "flet" in tomllib.loads(
            pyproject.read_text(encoding="utf-8")
        ).get("tool", {})
        if carpeta.name == "desktop":
            piezas[carpeta.name] = ESCRITORIO
        elif (carpeta / "pubspec.yaml").exists():
            # transversal.md, «Distribución»: una app con web/ también se publica como PWA.
            piezas[carpeta.name] = MOVIL + (("WEB",) if (carpeta / "web").is_dir() else ())
        elif flet:
            piezas[carpeta.name] = MOVIL
        elif (carpeta / "settings.gradle.kts").exists():
            piezas[carpeta.name] = ("ANDROID",)
    return piezas


# Lo que cita cada variable en «Distribución».
CITAS_VARIABLES = {"RELEASE": "Cada repositorio", "PLAY": "Hasta su primera"}


def variables_release(repo: Path, variables: dict[str, str]) -> list[str]:
    esperadas = {
        f"RELEASE_{pieza.upper().replace('-', '_')}_{plataforma}"
        for pieza, plataformas in plataformas_por_pieza(repo).items()
        for plataforma in plataformas
    }
    # transversal.md, «Distribución»: si cada app de Android ya tiene su primera versión en Play.
    esperadas |= {
        f"PLAY_{pieza.upper().replace('-', '_')}"
        for pieza, plataformas in plataformas_por_pieza(repo).items()
        if "ANDROID" in plataformas
    }
    fallas = []
    for nombre in sorted(esperadas):
        if nombre not in variables:
            fallas.append(Falla("Distribución", f"transversal.md: falta la variable {nombre}, con true o false", cita=CITAS_VARIABLES[nombre.split('_')[0]]))
        elif variables[nombre] not in ("true", "false"):
            fallas.append(Falla("Distribución", f"transversal.md: la variable {nombre} vale {variables[nombre]!r}, no true ni false", cita=CITAS_VARIABLES[nombre.split('_')[0]]))
    for nombre in sorted(set(variables) - esperadas):
        if nombre.startswith(("RELEASE_", "PLAY_")):
            fallas.append(Falla("Distribución", f"transversal.md: la variable {nombre} no es de ninguna pieza que se publica", cita=CITAS_VARIABLES[nombre.split('_')[0]]))
    return fallas


# repositorio.md, «CI»: el runs-on de cada job, en GitHub o en un runner propio de su sistema.
RUNNERS = {
    "linux": ("ubuntu-latest", ["self-hosted", "linux"]),
    "windows": ("windows-latest", ["self-hosted", "windows"]),
    "macos": ("macos-latest", ["self-hosted", "macos"]),
}
# Lo que solo construye macOS.
MACOS = re.compile(r"flutter build (?:ios|ipa)|flet build (?:ipa|macos)")


def variables_runner(repo: Path, variables: dict[str, str], publico: bool) -> list[str]:
    """Cada job tiene su RUNNER_ con un runs-on de su sistema, y nada más empieza por RUNNER_."""
    sistemas: dict[str, tuple[str, ...]] = {}
    for nombre in ("ci.yml", "release.yml"):
        ruta = repo / ".github/workflows" / nombre
        if not ruta.exists():
            continue
        for job, cuerpo in jobs(ruta.read_text(encoding="utf-8")).items():
            runs_on = re.search(r"^    runs-on:\s*(.+?)\s*$", cuerpo, re.M)
            if runs_on is None:
                continue
            if runs_on[1] == MATRIZ:
                # transversal.md, «Distribución»: solo los sistemas que se publican.
                for sistema in ESCRITORIO:
                    if variables.get(f"RELEASE_DESKTOP_{sistema}") == "true":
                        sistemas[f"RUNNER_DESKTOP_{sistema}"] = (sistema.lower(),)
            elif MACOS.search(cuerpo):
                sistemas[variable_runner(job)] = ("macos",)
            else:
                sistemas[variable_runner(job)] = tuple(RUNNERS)
    fallas = []
    for nombre, admitidos in sorted(sistemas.items()):
        valores = [valor for sistema in admitidos for valor in RUNNERS[sistema][: 1 if publico else 2]]
        texto = " o ".join(json.dumps(valor) for valor in valores)
        if nombre not in variables:
            fallas.append(Falla("CI", f"repositorio.md: falta la variable {nombre}, con {texto}", cita="No hay valor"))
            continue
        try:
            valor = json.loads(variables[nombre])
        except json.JSONDecodeError:
            valor = None
        if valor not in valores:
            # Un repositorio público corre el pull request de cualquiera: en un runner propio, en esa máquina.
            fallas.append(
                Falla("CI", f"repositorio.md: la variable {nombre} vale {variables[nombre]!r}, no {texto}",
                cita="Un repositorio" if publico and isinstance(valor, list) else "Cada job corre")
            )
    for nombre in sorted(set(variables) - set(sistemas)):
        if nombre.startswith("RUNNER_"):
            fallas.append(Falla("CI", f"repositorio.md: la variable {nombre} no es de ningún job", cita="No hay valor"))
    return fallas


# autenticacion.md, «Contraseñas»: la lista de bloqueo de la plantilla son las contraseñas de la lista del
# NCSC con 8 puntos de código o más después de NFC, en minúsculas de casefold, sin repetir y en orden.
NCSC = CANONE / "fuentes" / "seclists" / "100k-most-used-passwords-NCSC.txt"
BLOQUEO = PLANTILLA / "server" / "src" / "app" / "blocklist.txt"


def lista_de_bloqueo() -> str:
    """Deriva de la lista del NCSC el texto de la lista de bloqueo."""
    contrasenas = set()
    for linea in NCSC.read_text(encoding="utf-8").splitlines():
        normalizada = unicodedata.normalize("NFC", linea)
        if len(normalizada) >= 8:
            contrasenas.add(normalizada.casefold())
    return "".join(f"{contrasena}\n" for contrasena in sorted(contrasenas))


def bloqueo() -> list[str]:
    """Comprueba que la lista de bloqueo de la plantilla salga de la del NCSC."""
    if BLOQUEO.read_text(encoding="utf-8") != lista_de_bloqueo():
        return ["autenticacion.md: plantilla/server/src/app/blocklist.txt no sale de la lista del NCSC; se escribe con scripts/bloqueo.py"]
    return []


# transversal.md, «Mapas»: el estilo oscuro de la plantilla es el dark de OpenFreeMap de fuentes/ con
# fondo azul noche, un color por cada tipo de vía y de superficie, los nombres de las calles al tamaño de
# positron y en mayúsculas y minúsculas, y las calles 1,5 veces más anchas.
DARK = CANONE / "fuentes" / "openfreemap" / "dark.json"
MAPA = PLANTILLA / "server" / "src" / "app" / "map_dark.json"
NOCHE = "#18202C"
AGUA = "#0F3554"
RELLENOS = {
    "background": ("background-color", NOCHE),
    "water": ("fill-color", AGUA),
    "landuse_residential": ("fill-color", "#1C2533"),
    "landcover_wood": ("fill-color", "#1B3A2A"),
    "landuse_park": ("fill-color", "#1B3A2A"),
    "landcover_ice_shelf": ("fill-color", "#22303F"),
    "landcover_glacier": ("fill-color", "#22303F"),
    "aeroway-area": ("fill-color", "#222B3A"),
    "road_area_pier": ("fill-color", NOCHE),
}
LINEAS = {
    "waterway": AGUA,
    "road_pier": NOCHE,
    "highway_path": "#5A6880",
    "highway_minor": "#6B7B96",
    "aeroway-taxiway": "#56657D",
    "highway_major_casing": "#2E3544",
    "highway_major_inner": "#6F948E",
    "highway_major_subtle": "#58766F",
    "highway_motorway_casing": "#2E3544",
    "highway_motorway_inner": ["interpolate", ["linear"], ["zoom"], 5.8, "hsla(43,14%,46%,0.53)", 6, "#857B63"],
    "highway_motorway_subtle": "#6B6450",
    "railway": "#6E5F82",
    "railway_minor": "#6E5F82",
    "railway_transit": "#6E5F82",
    "railway_dashline": NOCHE,
    "railway_minor_dashline": NOCHE,
    "railway_transit_dashline": NOCHE,
    "boundary_state": "#5A6A85",
    "boundary_country_z0-4": "#7A8AA5",
    "boundary_country_z5-": "#7A8AA5",
    "aeroway-runway": "#2E3A4E",
}
ANCHAS = {
    "highway_path",
    "highway_minor",
    "highway_major_casing",
    "highway_major_inner",
    "highway_motorway_casing",
    "highway_motorway_inner",
}
CIUDADES = {"place_city", "place_city_large", "place_town", "place_state"}


def escalado(valor: object, factor: float) -> object:
    """Un ancho o un tamaño por factor, también dentro de una expresión interpolate."""
    if isinstance(valor, (int, float)):
        return round(valor * factor, 2)
    if isinstance(valor, list) and valor and valor[0] == "interpolate":
        return valor[:3] + [paso if i % 2 == 0 else escalado(paso, factor) for i, paso in enumerate(valor[3:])]
    raise ValueError(f"expresión inesperada: {valor!r}")


def estilo_oscuro() -> str:
    """Deriva del dark de OpenFreeMap el texto del estilo oscuro."""
    estilo = json.loads(DARK.read_text(encoding="utf-8"))
    for capa in estilo["layers"]:
        nombre = capa["id"]
        pintura = capa.setdefault("paint", {})
        diseno = capa.setdefault("layout", {})
        if nombre in RELLENOS:
            clave, color = RELLENOS[nombre]
            pintura[clave] = color
        if nombre == "building":
            pintura["fill-color"] = "#212A3A"
            pintura["fill-outline-color"] = "#2C374B"
        if nombre in LINEAS:
            pintura["line-color"] = LINEAS[nombre]
        if nombre in ANCHAS:
            pintura["line-width"] = escalado(pintura["line-width"], 1.5)
        if nombre.startswith("highway_name_"):
            diseno["text-size"] = ["interpolate", ["linear"], ["zoom"], 13, 12, 14, 13]
            diseno["text-transform"] = "none"
            pintura["text-color"] = "#E3E8F0"
            pintura["text-halo-color"] = NOCHE
            pintura["text-halo-width"] = 1.5
        elif nombre.startswith("place_"):
            diseno["text-size"] = escalado(diseno["text-size"], 1.3)
            grande = nombre in CIUDADES or nombre.startswith("place_country")
            pintura["text-color"] = "#F0DFB4" if grande else "#B8C4D8"
            pintura["text-halo-color"] = NOCHE
            pintura["text-halo-width"] = 1.5
        elif nombre == "water_name":
            pintura["text-color"] = "#8EC3F0"
            pintura["text-halo-color"] = AGUA
    estilo["name"] = "Canone dark, from the dark style of OpenFreeMap"
    return json.dumps(estilo, ensure_ascii=False, indent=1) + "\n"


def mapa() -> list[str]:
    """Comprueba que el estilo oscuro de la plantilla salga del dark de OpenFreeMap."""
    if MAPA.read_text(encoding="utf-8") != estilo_oscuro():
        return ["transversal.md: plantilla/server/src/app/map_dark.json no sale del dark de OpenFreeMap; se escribe con scripts/mapa.py"]
    return []


# comprobaciones/README.md, «Versiones»: los proyectos de comprobaciones/ declaran las versiones de
# stack.md, y una fila con otra versión está por volver a comprobarse.
COMPROBACIONES = CANONE / "comprobaciones"


def versiones_comprobaciones() -> list[str]:
    fallas = versiones_pyproject(COMPROBACIONES, PAGINAS) + versiones_uv(COMPROBACIONES)
    fallas += versiones_pubspec(COMPROBACIONES)
    for paquete in sorted(COMPROBACIONES.glob("*/package.json")):
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        deps = {**datos.get("dependencies", {}), **datos.get("devDependencies", {})}
        fallas += versiones_package(paquete.parent, datos, deps)
    return [f"{falla}, en comprobaciones/" for falla in fallas]


def por_comprobar() -> list[str]:
    """Las filas de comprobaciones/ con una versión que no es la de stack.md."""
    vigentes: dict[str, set[str]] = {}
    for filas in STACK.values():
        for nombre, version in filas.items():
            vigentes.setdefault(nombre, set()).add(version)
    viejas = []
    for archivo in sorted(COMPROBACIONES.glob("*.md")):
        if archivo.name == "README.md":
            continue
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            celdas = [celda.strip() for celda in linea.strip().strip("|").split(" | ")]
            if len(celdas) != 6 or celdas[0] == "Qué se comprobó" or celdas[0].startswith(":---"):
                continue
            for dato in celdas[2].split("; "):
                nombre, _, version = dato.rpartition(" ")
                if nombre in vigentes and version not in vigentes[nombre]:
                    viejas.append(
                        f"comprobaciones/{archivo.name}: «{celdas[0]}» se comprobó con {nombre} {version},"
                        f" y stack.md tiene {' y '.join(sorted(vigentes[nombre]))}"
                    )
    return viejas


# README.md y documentacion.md, «Formato»: un ADR aceptado del repositorio nombra en «Se aparta de»
# cada incumplimiento del que se aparta, con el texto que reporta este script.
SE_APARTA = re.compile(r"^- \*\*Se aparta de:\*\* `(.+)`\s*$", re.M)
# Lo que este script no comprueba no tiene ese texto: se nombra su página y su sección.
SE_APARTA_SECCION = re.compile(r"^- \*\*Se aparta de:\*\* `?(?:plataformas/)?(\w+\.md)`?(?: de canone)?, «([^»]+)»", re.M)
VARIABLE = re.compile(r"^\w+\.md: (?:falta )?la variable ")
ACEPTADA = re.compile(r"^- \*\*Estado:\*\* Aceptada", re.M)


def desviaciones(repo: Path) -> dict[str, str]:
    """Devuelve cada incumplimiento del que el repositorio se aparta, con el ADR que lo dice."""
    apartados: dict[str, str] = {}
    for adr in sorted((repo / "docs/adr").glob("[0-9]*.md")):
        texto = adr.read_text(encoding="utf-8")
        if ACEPTADA.search(texto):
            for incumplimiento in SE_APARTA.findall(texto):
                apartados[incumplimiento] = adr.name
    return apartados


def apartadas(repo: Path) -> dict[tuple[str, str], str]:
    """Devuelve cada sección de la que el repositorio se aparta, con el ADR que lo dice."""
    apartados: dict[tuple[str, str], str] = {}
    for adr in sorted((repo / "docs/adr").glob("[0-9]*.md")):
        texto = adr.read_text(encoding="utf-8")
        if ACEPTADA.search(texto):
            for pagina, seccion in SE_APARTA_SECCION.findall(texto):
                apartados[pagina, seccion] = adr.name
    return apartados


def desconocidas(repo: Path) -> list[str]:
    """Las secciones de «Se aparta de» que ninguna página tiene."""
    return [
        Falla("`adr/`", f"documentacion.md: docs/adr/{adr} se aparta de {pagina}, «{seccion}», que no existe")
        for (pagina, seccion), adr in apartadas(repo).items()
        if not ruta_pagina(pagina).is_file() or seccion not in secciones(pagina)
    ]


# README.md, «Verificación»: el estado de cada sección de cada página en un repositorio.
SIGUE, FALTA, APARTA, SIN_COMPROBAR, NO_APLICA = "sigue", "falta", "aparta", "sin_comprobar", "no_aplica"
# Lo que dice una revisión, y no este script (scripts/revisar.py).
DICE_SIGUE, DICE_FALTA, POR_REVISAR = "dice_que_sigue", "dice_que_falta", "por_revisar"
REVISADO = {
    revisiones.SIGUE: DICE_SIGUE, revisiones.FALTA: DICE_FALTA,
    revisiones.NO_APLICA: NO_APLICA, revisiones.INDETERMINADA: SIN_COMPROBAR,
}
GENERALES = ("principios.md", "repositorio.md", "documentacion.md", "stack.md")
# Las de una máquina: no son de ningún repositorio.
DE_MAQUINA = {"nat.md", "runner.md", "pruebas.md", "equipo.md"}
# stack.md: la página de la que es cada bloque. Los que no están valen para todos.
BLOQUES = {
    "Python": "python.md", "FastAPI": "fastapi.md", "Autenticación": "autenticacion.md",
    "PostgreSQL": "postgres.md", "Despliegue": "despliegue.md", "Java": "java.md",
    "SvelteKit": "sveltekit.md", "Flutter": "flutter.md", "Android": "android.md", "Flet": "flet.md",
    "Qt": "qt.md", "Runner": "runner.md", "Equipo": "equipo.md",
}


def piezas(repo: Path) -> dict[str, list[Path]]:
    """Devuelve las carpetas del repositorio a las que aplica cada página de una pieza."""
    halladas: dict[str, list[Path]] = {}
    servidor = repo / "server"
    if servidor.is_dir():
        halladas["fastapi.md"] = [servidor]
    for paquete in sorted(repo.glob("*/package.json")):
        datos = json.loads(paquete.read_text(encoding="utf-8"))
        if "@sveltejs/kit" in {**datos.get("dependencies", {}), **datos.get("devDependencies", {})}:
            halladas.setdefault("sveltekit.md", []).append(paquete.parent)
    for archivo, pagina in (("pubspec.yaml", "flutter.md"), ("settings.gradle.kts", "android.md"), ("dependencies.txt", "java.md")):
        carpetas = [ruta.parent for ruta in sorted(repo.glob(f"*/{archivo}"))]
        if carpetas:
            halladas[pagina] = carpetas
    for pieza, pagina in piezas_python(repo).items():
        halladas.setdefault(pagina, []).append(repo / pieza)
    python = [carpeta for pagina in ("fastapi.md", "flet.md", "qt.md") for carpeta in halladas.get(pagina, [])]
    if python:
        halladas["python.md"] = python
    clientes = {"sveltekit.md", "flutter.md", "android.md", "flet.md", "qt.md"} & set(halladas)
    if servidor.is_dir():
        halladas["postgres.md"] = halladas["despliegue.md"] = [servidor]
    if servidor.is_dir() or clientes:
        halladas["transversal.md"] = halladas["autenticacion.md"] = [repo]
    en_uso = vigentes()
    return {pagina: carpetas for pagina, carpetas in halladas.items() if pagina in en_uso}


class Fila(NamedTuple):
    """Una fila de «Cumplimiento». Cada cita es un fragmento de una convención de su sección."""

    seccion: str
    citas: tuple[str, ...]
    convencion: str
    herramienta: str


@functools.cache
def filas_cumplimiento(nombre: str) -> tuple[Fila, ...]:
    """Devuelve las filas de «Cumplimiento» de una página."""
    _, _, tabla = ruta_pagina(nombre).read_text(encoding="utf-8").partition("\n## Cumplimiento")
    filas = [linea for linea in tabla.splitlines() if linea.startswith("|")][2:]
    partidas = []
    for fila in filas:
        seccion, _, resto = fila.strip().strip("|").strip().partition(" | ")
        citas, _, resto = resto.partition(" | ")
        convencion, _, herramienta = resto.rpartition(" | ")
        partidas.append(Fila(seccion, tuple(re.findall(r"«([^»]+)»", citas)), convencion, herramienta))
    return tuple(partidas)


def filas_sin_convencion() -> list[str]:
    """plataformas/README.md, «Cumplimiento»: cada fila cita las convenciones que comprueba."""
    fallas = []
    for nombre in (*GENERALES, *sorted(PAGINAS - {"README.md"})):
        for fila in filas_cumplimiento(nombre):
            inicio = f"plataformas/README.md: «Cumplimiento» de {nombre}"
            if fila.seccion not in secciones(nombre):
                fallas.append(f"{inicio} nombra «{fila.seccion}», que no es una sección de la página")
                continue
            if not fila.citas:
                fallas.append(f"{inicio} no cita la convención de «{fila.convencion[:80]}»")
            for cita in fila.citas:
                if (veces := texto_seccion(nombre, fila.seccion).count(cita)) != 1:
                    fallas.append(f"{inicio} cita «{cita}», que está {veces} veces en «{fila.seccion}», y no una")
    return fallas


def fallas_sin_convencion() -> list[str]:
    """La sección y las citas de cada Falla de este script, que si no se ven solo al fallar."""
    fallas = [
        f"scripts/verificar.py cita «{cita}», que no está una sola vez en «{seccion}» de {pagina}"
        for (pagina, seccion, _), cita in CITAS_COPIAS.items()
        if texto_seccion(pagina, seccion).count(cita) != 1
    ]
    for nodo in ast.walk(ast.parse(Path(__file__).read_text(encoding="utf-8"))):
        if not (isinstance(nodo, ast.Call) and getattr(nodo.func, "id", "") == "Falla" and len(nodo.args) == 2):
            continue
        seccion, texto = nodo.args
        inicio = next(hoja for hoja in ast.walk(texto) if isinstance(hoja, ast.Constant))
        pagina, dos_puntos, _ = str(inicio.value).partition(":")
        if not isinstance(seccion, ast.Constant) or not dos_puntos:
            continue  # la sección o la página se calculan
        pagina = pagina.rsplit("/", 1)[-1]
        lugar_ = f"scripts/verificar.py:{nodo.lineno}"
        if seccion.value not in secciones(pagina):
            fallas.append(f"{lugar_} nombra «{seccion.value}», que no es una sección de {pagina}")
            continue
        for clave in (clave for clave in nodo.keywords if clave.arg == "cita"):
            opciones = (clave.value.body, clave.value.orelse) if isinstance(clave.value, ast.IfExp) else (clave.value,)
            citas = [opcion.value for opcion in opciones if isinstance(opcion, ast.Constant)]
            if isinstance(clave.value, ast.Subscript):
                citas = list({"CITAS_CSP": CITAS_CSP, "CITAS_VARIABLES": CITAS_VARIABLES}[clave.value.value.id].values())
            for cita in citas:
                if texto_seccion(pagina, seccion.value).count(cita) != 1:
                    fallas.append(f"{lugar_} cita «{cita}», que no está una sola vez en «{seccion.value}» de {pagina}")
    return fallas


PRUEBA = re.compile(r"\btest_\w+")
CODIGO_RUFF = re.compile(r"`([A-Z]{1,5}\d+)`")
TRAMO = re.compile(r"`([^`]+)`")


@functools.cache
def pruebas_plantilla() -> dict[str, Path]:
    """Devuelve el archivo de plantilla/ que tiene cada prueba de Python."""
    halladas: dict[str, Path] = {}
    for carpeta in ("server", "qt", "flet"):
        for archivo in sorted((PLANTILLA / carpeta / "tests").glob("test_*.py")):
            for nombre in re.findall(r"^(?:async )?def (test_\w+)", archivo.read_text(encoding="utf-8"), re.M):
                halladas.setdefault(nombre, archivo)
    return halladas


# Lo que este script comprueba solo si el repositorio lo tiene: sin eso, no hay nada que seguir.
CONDICIONES = {
    ("autenticacion.md", "Passkeys"): passkey_en_web,
    ("fastapi.md", "Contacto"): lambda repo: (repo / "server/src/app/routers/contact.py").exists(),
    ("fastapi.md", "Verificación"): lambda repo: (repo / "server/src/app/routers/verifications.py").exists(),
    ("sveltekit.md", "Verificación"): lambda repo: any(
        (paquete.parent / marca).is_file() for paquete in repo.glob("*/package.json") for marca, _ in VERIFICACION_WEB.values()
    ),
    ("flutter.md", "Verificación"): lambda repo: bool(verifica_en_flutter(repo)),
    ("flutter.md", "Videollamada"): lambda repo: bool(llama_en_flutter(repo)),
    ("sveltekit.md", "Videollamada"): lambda repo: any(
        (paquete.parent / LLAMADA_WEB / "video-call.svelte.ts").is_file() for paquete in repo.glob("*/package.json")
    ),
    ("fastapi.md", "Idiomas"): lambda repo: (repo / "server/src/app/models/account").is_dir(),
    ("flutter.md", "Web"): lambda repo: any((pubspec.parent / "web").is_dir() for pubspec in repo.glob("*/pubspec.yaml")),
    ("transversal.md", "Mapas"): lambda repo: any((repo / rel).exists() for rel in OSCURO),
}


# despliegue.md: lo que hacen install.py, deploy.py y los demás no es de cada repositorio.
DE_CANONE = "lo hacen los programas de canone, y canone lo prueba"


class Revisor:
    """Dice si la herramienta de una fila de «Cumplimiento» comprueba el repositorio.

    Una prueba canónica o un paso del CI valen porque el repositorio los tiene y su CI los corre:
    aquí no se corren.
    """

    def __init__(self, repo: Path, variables: bool) -> None:
        self.repo = repo
        self.variables = variables
        self.piezas = piezas(repo)
        self.copias = {canonico: nombre for nombre, canonico in copias(repo)}
        ci = repo / ".github/workflows/ci.yml"
        self.ci = " ".join(ci.read_text(encoding="utf-8").split()) if ci.exists() else ""

    def fila(self, pagina: str, seccion: str, herramienta: str) -> tuple[str, str]:
        """Devuelve el estado de la fila y, si no la sigue, por qué."""
        if pagina == "despliegue.md" and "infra" in herramienta:
            return SIN_COMPROBAR, DE_CANONE
        motivos = [
            motivo
            for motivo in (self.script(pagina, seccion, herramienta), self.pruebas(herramienta), self.reglas(pagina, herramienta), self.pasos(herramienta))
            if motivo is not None
        ]
        if not motivos:
            return SIN_COMPROBAR, "ninguna herramienta la mira en el repositorio"
        for estado in (NO_APLICA, SIN_COMPROBAR):
            for hallado, motivo in motivos:
                if hallado == estado:
                    return estado, motivo
        return SIGUE, ""

    def script(self, pagina: str, seccion: str, herramienta: str) -> tuple[str, str] | None:
        if "verificar.py" not in herramienta:
            return None
        if "--canone" in herramienta:
            return NO_APLICA, "es de canone"
        if (condicion := CONDICIONES.get((pagina, seccion))) and not condicion(self.repo):
            return NO_APLICA, "el repositorio no lo tiene"
        if "--variables" in herramienta and not self.variables:
            return SIN_COMPROBAR, "pide las variables de GitHub: la comprueba el CI"
        return SIGUE, ""

    def pruebas(self, herramienta: str) -> tuple[str, str] | None:
        nombres = PRUEBA.findall(re.sub(r"\btest_\w+\.py\b", "", herramienta))
        if not nombres:
            return None
        for nombre in nombres:
            archivo = pruebas_plantilla().get(nombre)
            if archivo is None:
                return SIN_COMPROBAR, f"{nombre} no está en plantilla/"
            if archivo.is_relative_to(PLANTILLA / "server") and not (self.repo / "server").is_dir():
                return NO_APLICA, "el repositorio no tiene server/"
            if archivo in self.copias:
                copia = self.copias[archivo]
                if comparar(self.repo / copia, archivo, copia):
                    return SIN_COMPROBAR, f"{copia}, con {nombre}, no es el de la plantilla"
            elif archivo.relative_to(PLANTILLA) in CONTACTO:
                return NO_APLICA, "el repositorio no adoptó el contacto"
            elif archivo.relative_to(PLANTILLA) in VERIFICACION:
                return NO_APLICA, "el repositorio no adoptó la verificación"
            elif archivo.relative_to(PLANTILLA) in (*VIDEOLLAMADA, *VERIFICACION_POR_VIDEO):
                return NO_APLICA, "el repositorio no adoptó la videollamada"
            elif not self.tiene(nombre):
                return SIN_COMPROBAR, f"el repositorio no tiene {nombre}"
        return SIGUE, ""

    def tiene(self, prueba: str) -> bool:
        """Devuelve si una prueba que el repositorio completa está en alguna de sus piezas."""
        return any(
            re.search(rf"^(?:async )?def {prueba}\b", archivo.read_text(encoding="utf-8"), re.M)
            for carpeta in self.piezas.get("python.md", [])
            for archivo in sorted((carpeta / "tests").rglob("test_*.py"))
        )

    def reglas(self, pagina: str, herramienta: str) -> tuple[str, str] | None:
        """Las reglas de ruff y las de Pyrefly, en cada pieza de Python de la página."""
        codigos = CODIGO_RUFF.findall(herramienta) if re.search(r"\bruff\b", herramienta) else []
        pyrefly = "Pyrefly" in herramienta
        if not codigos and not pyrefly:
            return None
        carpetas = self.piezas.get(pagina, []) if pagina in ("fastapi.md", "flet.md", "qt.md") else self.piezas.get("python.md", [])
        for carpeta in carpetas:
            archivo = carpeta / "pyproject.toml"
            if not archivo.is_file():
                return SIN_COMPROBAR, f"falta {carpeta.name}/pyproject.toml"
            datos = tomllib.loads(archivo.read_text(encoding="utf-8")).get("tool", {})
            lint = datos.get("ruff", {}).get("lint", {})
            elegidas = [*lint.get("select", []), *lint.get("extend-select", [])]
            for codigo in codigos:
                if not any(codigo.startswith(regla) for regla in elegidas) or any(codigo.startswith(regla) for regla in lint.get("ignore", [])):
                    return SIN_COMPROBAR, f"{carpeta.name}/pyproject.toml no activa {codigo}"
            if "TID251" in codigos:
                prohibidas = archivo.read_text(encoding="utf-8") + "".join(
                    ruta.read_text(encoding="utf-8") for ruta in sorted((carpeta / "src").rglob("ruff.toml"))
                )
                for modulo_ in TRAMO.findall(herramienta):
                    if re.fullmatch(r"\w+(\.\w+)+", modulo_) and not modulo_.endswith((".toml", ".py")) and f'"{modulo_}"' not in prohibidas:
                        return SIN_COMPROBAR, f"{carpeta.name}/ no prohíbe {modulo_}"
            if pyrefly and datos.get("pyrefly", {}).get("preset") != "strict":
                return SIN_COMPROBAR, f"{carpeta.name}/pyproject.toml no lleva Pyrefly en modo strict"
        for programa, pedido in (("ruff check", codigos), ("pyrefly check", pyrefly)):
            if pedido and programa not in self.ci:
                return SIN_COMPROBAR, f"ci.yml no corre {programa}"
        return SIGUE, ""

    def pasos(self, herramienta: str) -> tuple[str, str] | None:
        """Los comandos que corre el CI: un tramo de código con un espacio que no es un script."""
        if not re.search(r"\bCI\b", herramienta) or "infra" in herramienta or "verificar.py" in herramienta:
            return None
        comandos = [tramo for tramo in TRAMO.findall(herramienta) if re.match(r"(\./)?[\w-]+ [\w./-]", tramo)]
        for comando in comandos:
            if comando not in self.ci:
                return SIN_COMPROBAR, f"ci.yml no corre {comando}"
        return (SIGUE, "") if comandos else None


@functools.cache
def convenciones_de(nombre: str) -> list[revisiones.Convencion]:
    """Devuelve las convenciones de una página, por su nombre."""
    pagina = nombre if nombre in GENERALES else f"plataformas/{nombre}"
    return revisiones.convenciones(pagina, ruta_pagina(nombre).read_text(encoding="utf-8"))


def revisadas(repo: Path) -> dict[tuple[str, str], list[dict[str, object]]]:
    """Devuelve el detalle de cada revisión del repositorio, por página y sección."""
    registradas = revisiones.cargar(repo)
    if not registradas:
        return {}
    todas = [c for nombre in (*GENERALES, *sorted(PAGINAS - {"README.md"})) for c in convenciones_de(nombre)]
    detalles: dict[tuple[str, str], list[dict[str, object]]] = {}
    for revision in registradas:
        convencion, misma = revisiones.ubicar(revision, todas)
        if convencion is None:
            continue
        nombre = Path(convencion.pagina).name
        motivo = revisiones.vencida(repo, revision, misma)
        detalles.setdefault((nombre, convencion.seccion), []).append({
            "estado": POR_REVISAR if motivo else REVISADO[revision["estado"]],
            "texto": revision["nota"],
            "motivo": motivo,
            "citas": (revisiones.citar(convencion, convenciones_de(nombre)),),
            "revision": {
                "estado": revision["estado"], "autor": revision["autor"], "ia": revision["ia"],
                "fecha": revision["fecha"], "evidencia": revision["evidencia"],
                "archivos": sorted(revision["archivos"]), "comprobable": revision["comprobable"],
                "vencida": bool(motivo),
            },
        })
    return detalles


def citas_de(falla: Falla) -> tuple[str, ...]:
    """Devuelve las convenciones de un incumplimiento, o ninguna si no se sabe cuál es.

    Si no la dice, es la de la fila que nombra su archivo, la estructura que lo lleva, o la
    única que `verificar.py` comprueba en la sección.
    """
    if falla.citas:
        return falla.citas
    filas = [
        fila
        for fila in filas_cumplimiento(falla.pagina)
        if fila.seccion == falla.seccion and "verificar.py" in fila.herramienta and "--canone" not in fila.herramienta
    ]
    nombrados = {Path(palabra).name for palabra in str(falla).split() if "." in palabra}
    del_archivo = {
        fila.citas for fila in filas if nombrados & {Path(tramo).name for tramo in TRAMO.findall(fila.convencion)}
    }
    if len(del_archivo) == 1:
        return del_archivo.pop()
    texto = texto_seccion(falla.pagina, falla.seccion)
    del_arbol = tuple(nombre for nombre in sorted(nombrados) if texto.count(nombre) == 1)
    if len(del_arbol) == 1:
        return del_arbol
    todas = {fila.citas for fila in filas}
    return todas.pop() if len(todas) == 1 and len(next(iter(todas), ())) == 1 else ()


def estados(repo: Path, fallas: list[str], apartados: dict[str, str], variables: bool) -> list[dict[str, object]]:
    """Devuelve el estado de cada sección de cada página, con lo que lo dice.

    Cada detalle lleva las citas de sus convenciones: con ellas se sabe el estado de cada una.
    """
    revisor = Revisor(repo, variables)
    por_seccion: dict[tuple[str, str], list[Falla]] = {}
    for falla in fallas:
        assert isinstance(falla, Falla), falla
        por_seccion.setdefault((falla.pagina, falla.seccion), []).append(falla)
    impedidas = {lugar_: falla for falla in fallas for lugar_ in falla.impide}
    enteras = apartadas(repo)
    de_revision = revisadas(repo)
    salida: list[dict[str, object]] = []
    for pagina in (*GENERALES, *sorted(PAGINAS - {"README.md"})):
        filas = filas_cumplimiento(pagina)
        for seccion in secciones(pagina):
            detalles: list[dict[str, object]] = []
            de_pagina = BLOQUES.get(seccion, pagina) if pagina == "stack.md" else pagina
            aplica = de_pagina in GENERALES or de_pagina in revisor.piezas
            propias = por_seccion.get((pagina, seccion), [])
            falladas: set[str] = set()
            imprecisa = ""
            if (pagina, seccion) in impedidas:
                imprecisa = f"no se miró: {impedidas[pagina, seccion]}"
            for falla in propias:
                citas = citas_de(falla)
                falladas.update(citas)
                if not citas and not imprecisa:
                    imprecisa = "hay un incumplimiento en la sección, y no se sabe de qué convención"
                adr = apartados.get(falla, "")
                detalles.append({"estado": APARTA if adr else FALTA, "texto": str(falla), "adr": adr, "citas": citas})
            if (pagina, seccion) in enteras:
                detalles.append({"estado": APARTA, "texto": "", "adr": enteras[pagina, seccion], "citas": ()})
            for fila in filas if aplica else ():
                if fila.seccion != seccion:
                    continue
                estado, motivo = revisor.fila(pagina, seccion, fila.herramienta)
                if "verificar.py" in fila.herramienta and estado == SIGUE:
                    if falladas & set(fila.citas):
                        continue
                    if imprecisa:
                        estado, motivo = SIN_COMPROBAR, imprecisa
                detalles.append({"estado": estado, "texto": fila.convencion, "motivo": motivo, "citas": fila.citas})
            if aplica:
                detalles.extend(de_revision.get((pagina, seccion), []))
            hallados = {detalle["estado"] for detalle in detalles}
            if not aplica and not hallados & {FALTA, APARTA}:
                estado = NO_APLICA
            elif detalles and all(d["estado"] == NO_APLICA and "revision" not in d for d in detalles):
                estado = NO_APLICA
            else:
                orden = (FALTA, APARTA, DICE_FALTA, SIGUE, DICE_SIGUE, POR_REVISAR)
                estado = next((e for e in orden if e in hallados), SIN_COMPROBAR)
            salida.append({
                "pagina": pagina if pagina in GENERALES else f"plataformas/{pagina}",
                "seccion": seccion,
                "estado": estado,
                "detalles": detalles,
            })
    return salida


def incumplimientos(
    repo: Path, tag: str | None = None, dadas: str | None = None, publico: bool = False
) -> tuple[list[str], list[str], dict[str, str]]:
    """Devuelve lo que falla, lo que de eso cuenta y lo que un ADR aparta. `dadas` son las variables, en JSON."""
    fallas = revisar(repo)
    fallas += version_del_repositorio(repo, tag)
    variables = json.loads(dadas) if dadas is not None else {}
    fallas += declarado(repo, variables)
    if dadas is not None:
        fallas += variables_release(repo, variables)
        fallas += variables_runner(repo, variables, publico)
    fallas += desconocidas(repo)
    apartados = desviaciones(repo)
    if dadas is None:
        # Sin las variables no se comprueban: el ADR que se aparta de una no sobra.
        apartados = {texto: adr for texto, adr in apartados.items() if not VARIABLE.search(texto) or texto in fallas}
    cuentan = [falla for falla in fallas if falla not in apartados] + [
        Falla("`adr/`", f"documentacion.md: docs/adr/{adr} se aparta de «{incumplimiento}», que no es un incumplimiento")
        for incumplimiento, adr in apartados.items()
        if incumplimiento not in fallas
    ]
    return fallas, cuentan, apartados


def examinar(repo: Path, tag: str | None = None, dadas: str | None = None, publico: bool = False) -> dict[str, object]:
    """Devuelve lo que --json escribe de un repositorio."""
    fallas, cuentan, apartados = incumplimientos(repo, tag, dadas, publico)
    vistas = fallas + [falla for falla in cuentan if falla not in fallas]
    return {"repo": repo.resolve().name, "secciones": estados(repo, vistas, apartados, dadas is not None)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path)
    parser.add_argument("--todos", type=Path, help="directorio que contiene los repositorios")
    parser.add_argument("--canone", action="store_true", help="comprueba las páginas, la plantilla y los workflows de canone")
    parser.add_argument("--variables", help="las variables de GitHub Actions del repositorio, en JSON")
    parser.add_argument("--publico", action="store_true", help="con --variables: el repositorio es público")
    parser.add_argument("--json", action="store_true", help="con --repo o --todos: el estado de cada sección, en JSON")
    parser.add_argument("--tag", help="el tag que se publica, vMAJOR.MINOR.PATCH: las piezas declaran su versión")
    args = parser.parse_args()

    # La consola de Windows no es UTF-8 y los nombres de archivo llevan acentos.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if args.canone:
        fallas = origenes()
        # La plantilla sigue todas las páginas, también las que están en desarrollo.
        fallas += versiones_pyproject(PLANTILLA, PAGINAS)
        fallas += versiones_pubspec(PLANTILLA)
        fallas += versiones_programas()
        fallas += versiones_workflows(PLANTILLA, PAGINAS)
        fallas += versiones_workflows(CANONE, PAGINAS)
        fallas += runner_propio(PLANTILLA)
        fallas += negaciones(CANONE, listar(CANONE))
        fallas += bloqueo()
        fallas += mapa()
        fallas += filas_sin_convencion()
        fallas += fallas_sin_convencion()
        fallas += sin_clasificar()
        fallas += colores_plantilla()
        fallas += repetidas()
        fallas += versiones_comprobaciones()
        print(f"\ncanone: {len(fallas)} incumplimientos")
        for falla in fallas:
            print(f"  - {falla}")
        viejas = por_comprobar()
        if viejas:
            print(f"\nComprobaciones por volver a probar, que no cuentan: {len(viejas)}")
            for vieja in viejas:
                print(f"  - {vieja}")
        return 1 if fallas else 0
    if args.todos:
        repos = [
            p
            for p in sorted(args.todos.iterdir())
            if (p / ".git").exists() and p.resolve() != CANONE and not p.name.startswith(".")
        ]
    elif args.repo:
        repos = [args.repo]
    else:
        parser.error("hace falta --repo o --todos")

    total = 0
    informe = []
    for repo in repos:
        if args.json:
            informe.append(examinar(repo, args.tag, args.variables, args.publico))
            continue
        fallas, cuentan, apartados = incumplimientos(repo, args.tag, args.variables, args.publico)
        total += len(cuentan)
        print(f"\n{repo.name}: {len(cuentan)} incumplimientos")
        for falla in cuentan:
            print(f"  - {falla}")
        for falla in fallas:
            if falla in apartados:
                print(f"  · se aparta por docs/adr/{apartados[falla]}: {falla}")
        sugeridas = recomendaciones(repo)
        if sugeridas:
            print(f"  Recomendaciones que no sigue, que no cuentan: {len(sugeridas)}")
            for sugerida in sugeridas:
                print(f"  · {sugerida}")

    if args.json:
        print(json.dumps(informe, ensure_ascii=False))
        # El informe es la respuesta: un incumplimiento no lo hace fallar.
        return 0
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
