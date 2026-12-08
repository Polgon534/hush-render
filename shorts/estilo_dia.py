"""VARIEDAD VISUAL (Pol 08-12): «que los vídeos de GitHub vayan variando y no sean siempre tan parecidos:
más variedad de colores, de formas, de idea de vídeo».

Cada día y canal se elige un «look» (fondo, forma de las bolas, estilo del aro, metal de las pinzas, letra, acento…).
Sin registro que sincronizar: cada rasgo recorre su lista entera en orden (un paso por día, con un desfase distinto
por canal y turno), así NINGÚN rasgo se repite hasta que ha salido toda su lista (5-8 días según el rasgo) y, como
las listas tienen largos distintos, la COMBINACIÓN no se repite en meses.

    from shorts import estilo_dia
    look = estilo_dia.look(fecha, "satisfy", turno=1, mecanismo="pinzas")   # → dict que va al plan.json («look»)

El renderer (Satisfy2D.tsx / Interactivo2D.tsx) lo pinta; si un plan no trae «look», se ve como antes.
"""
from __future__ import annotations

import datetime as dt
import hashlib

# --- fondos: (tipo, color 1, color 2). Oscuros y claros; los claros llevan «claro»: True (aro/textos oscuros)
FONDOS = [
    dict(nombre="noche", tipo="liso", c1="#05050a", c2="#05050a"),
    dict(nombre="aurora", tipo="degradado", c1="#0b1a3a", c2="#2a0b3a"),
    dict(nombre="foco", tipo="radial", c1="#24304d", c2="#04050a"),
    dict(nombre="puntos", tipo="puntos", c1="#0d0f1c", c2="#2a2f4a"),
    dict(nombre="papel", tipo="liso", c1="#f3eee4", c2="#e6dfd1", claro=True),
    dict(nombre="rejilla", tipo="rejilla", c1="#07131a", c2="#123543"),
    dict(nombre="atardecer", tipo="degradado", c1="#3a1033", c2="#f0784a"),
    dict(nombre="pastel", tipo="degradado", c1="#ffe3f1", c2="#d9ecff", claro=True),
    dict(nombre="estrellas", tipo="estrellas", c1="#020311", c2="#0c1033"),
    dict(nombre="menta", tipo="radial", c1="#d8f7ea", c2="#9fd8c3", claro=True),
]
BOLAS = ["esfera", "plana", "neon", "cuadrado", "estrella", "rombo", "hexagono", "anillo"]
AROS = ["fino", "neon", "doble", "discontinuo", "grueso", "puntos"]
METALES = {  # pinzas: (sombra, cuerpo)
    "plata": ("#5c6168", "#a9aeb5"), "oro": ("#7a5a12", "#e7c15a"), "cobre": ("#6b3418", "#d98a5b"),
    "grafito": ("#141418", "#3a3d45"), "neon": (None, None), "rosa": ("#7a3c55", "#f2a7c3"),
}
LETRAS = ["Jakarta", "Anton", "Playfair"]
ACENTOS = ["#ffffff", "#ffd23f", "#33e1ff", "#ff3bd4", "#4dff88", "#ff6b3b", "#b18cff"]


def _desfase(*claves: str) -> int:
    return int(hashlib.md5("|".join(claves).encode()).hexdigest()[:6], 16)


def _toca(lista, fecha: dt.date, rasgo: str, canal: str, turno: int):
    """El elemento de HOY: recorre la lista entera, uno por día (no se repite hasta pasar toda la lista). El 2.º vídeo
    del día va media lista por delante del 1.º (nunca iguales el mismo día)."""
    return lista[(fecha.toordinal() + _desfase(rasgo, canal) + (turno - 1) * (len(lista) // 2)) % len(lista)]


def look(fecha: dt.date, canal: str, turno: int = 1, mecanismo: str = "") -> dict:
    k = (canal, turno)                                       # (el mecanismo NO cuenta: cambia por días y rompería la rueda)
    fondo = dict(_toca(FONDOS, fecha, "fondo", *k))
    claro = bool(fondo.get("claro"))
    metal_n = _toca(list(METALES), fecha, "metal", *k)
    if claro and metal_n in ("plata", "rosa"):
        metal_n = "grafito"                                  # en fondo claro, pinzas oscuras (que se vean)
    acento = _toca(ACENTOS, fecha, "acento", *k)
    if claro and acento in ("#ffffff", "#ffd23f", "#4dff88", "#33e1ff"):
        acento = "#1b1b24"
    return dict(
        fondo=fondo, claro=claro,
        bola=_toca(BOLAS, fecha, "bola", *k),
        aro=_toca(AROS, fecha, "aro", *k),
        metal=metal_n, metal_c=METALES[metal_n],
        letra=_toca(LETRAS, fecha, "letra", *k),
        acento=acento,
        tinta="#14141c" if claro else "#ffffff",            # color de aro, textos y marca de agua
    )


# --- retos de Football / History (sigue, cuenta, encuentra, memoria): escenario, tapas, colores y letra del día
ESCENARIOS = {"football": ["campo", "campo-noche", "pizarra", "vestuario", "cesped-cenital"],
              "history": ["piedra", "desierto", "templo", "mapa"]}
TAPAS = {"football": ["cono", "vaso", "caja"], "history": ["cuenco", "cofre", "vaso", "caja"]}
ACENTOS_R = {"football": [("#ffd23f", "#ffffff"), ("#33e1ff", "#ffd23f"), ("#ff5f7e", "#ffffff"), ("#4dff88", "#ffd23f"),
                          ("#ff8c2a", "#33e1ff")],
             "history": [("#f2c14e", "#ffe7a8"), ("#ff8c5a", "#ffd9a8"), ("#7cd6ff", "#f2c14e"), ("#c58cff", "#ffe7a8"),
                         ("#e85d5d", "#f2c14e")]}
LETRAS_T = ["Anton", "Playfair", "Jakarta"]


def escenario(fecha: dt.date, canal: str) -> dict | None:
    """Look de los retos de un canal (None si el canal no tiene: Skin usa sus propias pantallas)."""
    if canal not in ESCENARIOS:
        return None
    a1, a2 = _toca(ACENTOS_R[canal], fecha, "acento-r", canal, 1)
    return dict(fondo=_toca(ESCENARIOS[canal], fecha, "escenario", canal, 1),
                contenedor=_toca(TAPAS[canal], fecha, "tapa", canal, 1),
                acento=a1, acento2=a2, titulo=_toca(LETRAS_T, fecha, "letra-r", canal, 1))


def resumen(lk: dict) -> str:
    if "contenedor" in lk:
        return f"look: escenario {lk['fondo']} · tapas {lk['contenedor']} · acento {lk['acento']} · letra {lk['titulo']}"
    return f"look: fondo {lk['fondo']['nombre']} · bolas {lk['bola']} · aro {lk['aro']} · pinzas {lk['metal']} · letra {lk['letra']}"


if __name__ == "__main__":                                   # python -m shorts.estilo_dia  → los próximos 10 días
    hoy = dt.date.today()
    for i in range(10):
        f = hoy + dt.timedelta(days=i)
        for c, t, m in (("satisfy", 1, "x"), ("satisfy", 2, "x")):
            print(f, c, t, resumen(look(f, c, t, m)))
        for c in ("football", "history"):
            print(f, c, resumen(escenario(f, c)))
