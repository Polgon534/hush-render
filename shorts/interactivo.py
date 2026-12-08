"""Vídeos INTERACTIVOS (Pol 24-11): el 2.º vídeo diario de Skin, Football y History, hecho por el PC sin gastar límite
de Claude ni créditos de ElevenLabs (texto en pantalla + sonido sintetizado, como Satisfy).

  · Skin    → «Pon a prueba tu cerebro»: postimagen (mira el punto y luego la pared), efecto Troxler (los colores
              desaparecen), «lilac chaser» (aparece un punto verde que no existe) y «encuentra el distinto» (2 rondas).
              Todo programado: no hay datos que puedan estar mal.
  · Football / History → QUIZ de 4 preguntas con cuenta atrás y respuesta. Las preguntas salen de Wikipedia (es/en)
              con el modelo gratis (shorts/guionista_gemini.llamar) y OTRA llamada comprueba cada una contra el texto;
              la que no se pueda comprobar se tira. Si no quedan 4 buenas, ese día no hay quiz (mejor nada que un error).

    python -m shorts.interactivo [AAAA-MM-DD] [skin|football|history]     (sin canal: los 3)

Cada día es distinto: el tipo, la figura, los colores, el tema y la música cambian con la fecha y no se repiten
(registro en stories/interactivos-usados.json). Salen a videos-finales/<canal>/ con publicacion.txt → panel.
Render: composición Remotion «Interactivo2D» (motor3d/src/videos/interactivo/Interactivo2D.tsx), 1080x1920, 30 fps, 30 s.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

from . import particulas as PF
from . import satisfy_base as SB

ROOT = Path(__file__).resolve().parent.parent
REGISTRO = ROOT / "stories" / "interactivos-usados.json"
MECANISMO = "interactivo"
NOMBRE = "Interactivo"
COMPOSICION = "Interactivo2D"
RECORTA_FINAL = False      # (26-11) la ilusión necesita sus segundos tras el último sonido
SR = PF.SR
SEG, FPS = 30.0, 30
MARCAS = {"skin": "Hush Skin Lab", "football": "Hush Football Lab", "history": "Hush History Lab", "satisfy": "Hush Satisfy Lab"}
CARPETA = {"skin": "skin", "football": "football", "history": "history", "satisfy": "satisfy"}
# (Pol 26-11) sin quiz: retos de atención con la misma psicología que «mira el punto» (orden + promesa + respuesta al final)
TIPOS_RETO = {"football": ["sigue", "cuenta", "encuentra", "memoria"], "history": ["sigue", "cuenta", "encuentra", "memoria"],
              "satisfy": ["sigue", "cuenta"]}       # (Pol 08-12) + «memoria»: más ideas de vídeo
COLORES_MEM = [("ROJO", "#ff3b5c"), ("AZUL", "#3b7bff"), ("VERDE", "#2ecc71"), ("AMARILLO", "#ffd23f"),
               ("ROSA", "#ff5fb4"), ("NARANJA", "#ff8c2a"), ("LILA", "#a06bff"), ("CIAN", "#33e1ff")]
OBJ = {"football": dict(objeto="balon", trampa="basket", n1="EL BALÓN", n2="BALONES", trampa_n="balones de baloncesto"),
       "history": dict(objeto="oro", trampa="plata", n1="LA MONEDA", n2="MONEDAS DE ORO", trampa_n="monedas de plata"),
       "satisfy": dict(objeto="color", trampa="color2", n1="LA BOLA", n2="BOLAS", trampa_n="bolas del otro color")}
COLORES_SAT = [("#ff3bd4", "#33e1ff", ["#1a0630", "#05010c"]), ("#ffd23f", "#4dff88", ["#06231a", "#010806"]),
               ("#ff6b3b", "#7c5cff", ["#200a2e", "#05020a"]), ("#33e1ff", "#ffd23f", ["#071a33", "#01050c"]),
               ("#4dff88", "#ff3b5c", ["#0a2214", "#020703"])]
TIPOS_SKIN = ["postimagen", "stroop", "troxler", "encuentra", "lilac"]

TEMAS = {   # (Pol 24-11) temas que enganchen al público joven: récords, curiosidades, leyendas, dinero, momentos míticos
    "football": ["Copa Mundial de Fútbol (récords y curiosidades)", "Lionel Messi", "Cristiano Ronaldo", "Balón de Oro",
                 "Fichajes más caros de la historia del fútbol", "Liga de Campeones de la UEFA (récords)", "Pelé",
                 "Diego Armando Maradona", "Selección de fútbol de España (Mundial 2010 y Eurocopas)", "Estadios de fútbol más grandes",
                 "Kylian Mbappé", "Erling Haaland", "Zinedine Zidane", "Ronaldinho", "Clásico Real Madrid-Barcelona",
                 "Porteros de fútbol legendarios", "Remontadas históricas del fútbol", "Neymar", "Premier League (récords)",
                 "Andrés Iniesta"],
    "history": ["Titanic", "Antiguo Egipto y las pirámides", "Piratas famosos", "Gladiadores de Roma", "Vikingos",
                "Leonardo da Vinci", "Napoleón Bonaparte", "Carrera espacial y llegada a la Luna", "Cleopatra", "Inventos accidentales",
                "Espionaje en la Segunda Guerra Mundial", "Alejandro Magno", "Imperio romano", "Samuráis", "Caballeros templarios",
                "Gran Muralla China", "Julio César", "Pompeya", "Marco Polo", "Imperio azteca"],
}


# ============================================================ registro (para no repetir)
def _registro() -> list[dict]:
    try:
        return json.loads(REGISTRO.read_text(encoding="utf-8"))
    except Exception:
        return []


def _apunta(fila: dict) -> None:
    h = [x for x in _registro() if not (x.get("fecha") == fila["fecha"] and x.get("canal") == fila["canal"])]
    h.append(fila)
    REGISTRO.write_text(json.dumps(h[-400:], ensure_ascii=False, indent=1), encoding="utf-8")


def hecho(fecha: dt.date, canal: str) -> bool:
    return any(x.get("fecha") == fecha.isoformat() and x.get("canal") == canal and x.get("mp4") for x in _registro())


# ============================================================ diseño
PESOS = ROOT / "stories" / "pesos-retos.json"   # (Pol 26-11) lo ajusta Claude cada noche según las estadísticas


def _elige_tipo(rng: random.Random, canal: str, tipos: list[str], ult: str | None) -> str:
    """Tipo del día: sorteo con pesos (lo que funciona sale más; peso 0 = no sale) y nunca el mismo que ayer."""
    try:
        pesos = json.loads(PESOS.read_text(encoding="utf-8")).get(canal, {})
    except Exception:  # noqa: BLE001
        pesos = {}
    cand = [t for t in tipos if t != ult and float(pesos.get(t, 1)) > 0] or [t for t in tipos if t != ult] or tipos
    return rng.choices(cand, weights=[max(0.05, float(pesos.get(t, 1))) for t in cand])[0]


def disenar(fecha: dt.date, canal: str, overrides: dict | None = None) -> dict:
    rng = random.Random(f"interactivo-{canal}-{fecha.isoformat()}")
    usados = [x for x in _registro() if x.get("canal") == canal]
    d = dict(fecha=fecha.isoformat(), canal=canal, segundos=SEG, fps=FPS, semilla=rng.randrange(1 << 30), cama=False,
             marca=MARCAS[canal], escala=rng.choice(["re_menor", "la_menor", "mi_menor", "do_mayor", "sol_mayor"]))
    if canal == "skin":
        ult = usados[-1]["tipo"] if usados else None
        d["tipo"] = _elige_tipo(rng, canal, TIPOS_SKIN, ult)
        if d["tipo"] == "postimagen":
            d["figura"] = rng.choice(["corazon", "bandera", "atardecer", "bombilla", "estrella", "arcoiris"])
            d["cuenta"] = 20
        elif d["tipo"] == "troxler":
            d["n_manchas"] = rng.choice([8, 10, 12])
            d["paleta"] = rng.choice(["pastel", "vivos", "calidos", "frios"])
            d["cuenta"] = 20
        elif d["tipo"] == "stroop":
            colores = [("ROJO", "#ff3b3b"), ("AZUL", "#3b7bff"), ("VERDE", "#2ecc71"), ("AMARILLO", "#ffd23f"), ("ROSA", "#ff5fb4"), ("NARANJA", "#ff8c2a")]
            pal = []
            for k in range(14):
                w, c = rng.sample(colores, 2)
                pal.append(dict(palabra=w[0], color=c[1], nombre=c[0]))
            d["palabras"] = pal
        elif d["tipo"] == "lilac":
            d["color"] = rng.choice(["lila", "rosa", "azul"])
            d["cuenta"] = 20
        else:
            pares = [("O", "Q"), ("8", "B"), ("N", "M"), ("E", "F"), ("6", "9"), ("V", "U"), ("P", "R"), ("C", "G"), ("I", "l")]
            r1, r2 = rng.sample(pares, 2)
            d["rondas"] = [dict(base=r1[0], raro=r1[1], cols=8, filas=12, i=rng.randrange(96)),
                           dict(base=r2[0], raro=r2[1], cols=10, filas=15, i=rng.randrange(150))]
    else:
        tipos = TIPOS_RETO[canal]
        ult = usados[-1]["tipo"] if usados else None
        d["tipo"] = _elige_tipo(rng, canal, tipos, ult)
        if canal == "satisfy":
            c1, c2, fondo = COLORES_SAT[fecha.toordinal() % len(COLORES_SAT)]
            d.update(col1=c1, col2=c2, colores=fondo)
        if d["tipo"] == "sigue":
            d["n_swaps"] = rng.choice([13, 14, 15, 16])
            d["premio"] = rng.randrange(3)
        elif d["tipo"] == "cuenta":
            d["total"] = rng.randint(9, 16)
            d["trampas"] = rng.randint(7, 12)
        elif d["tipo"] == "memoria":
            rondas = []
            for cols, ncol in ((3, 5), (4, 6)):
                pal = rng.sample(COLORES_MEM, ncol)
                n = cols * cols
                cs = [pal[k % ncol][1] for k in range(n)]
                rng.shuffle(cs)
                i = rng.randrange(n)
                otros = [c for _, c in pal if c != cs[i]]
                ops = rng.sample(otros, 2) + [cs[i]]
                rng.shuffle(ops)
                rondas.append(dict(cols=cols, filas=cols, colores=cs, i=i, opciones=ops, correcta=ops.index(cs[i])))
            d["rondas_mem"] = rondas
        else:
            pares = [("O", "Q"), ("8", "B"), ("N", "M"), ("E", "F"), ("6", "9"), ("V", "U"), ("P", "R"), ("C", "G")]
            r1, r2 = rng.sample(pares, 2)
            d["rondas"] = [dict(base=r1[0], raro=r1[1], cols=8, filas=12, i=rng.randrange(96)),
                           dict(base=r2[0], raro=r2[1], cols=10, filas=15, i=rng.randrange(150))]
    for k, v in (overrides or {}).items():
        d[k] = v
    d["slug"] = f"{CARPETA[canal]}-{d['fecha']}-interactivo-{d['tipo']}"
    return d


# ============================================================ quiz (modelo gratis + Wikipedia + comprobación)
def preguntas(d: dict, log=print) -> list[dict] | None:
    from . import guionista_gemini as G
    canal, tema = d["canal"], d["tema"]
    fuentes = G.fuentes_wikipedia(tema, canal)
    if len(fuentes) < 1500:
        log(f"  quiz: pocas fuentes para «{tema}»"); return None
    extra = ("Nada de los últimos 10 años; nada violento ni morboso." if canal == "history"
             else "Solo hechos comprobables (años, récords, títulos, estadios, nacionalidades); nada de sueldos ni rumores.")
    for intento in range(3):
        try:
            txt = G.llamar(f"""Crea un QUIZ en español de España para un Short de {'fútbol' if canal == 'football' else 'historia'} sobre «{tema}».
Usa SOLO datos que estén escritos tal cual en los textos de Wikipedia de abajo. {extra}
8 preguntas SORPRENDENTES para un público joven de TikTok/Shorts (15-30 años): curiosidades, récords, cifras locas, anécdotas
y «esto no lo sabías», que den ganas de comentar. NADA de detalles de examen aburridos (traducciones, fechas de decretos,
nombres secundarios). Mejor: «¿Cuántos goles…?», «¿Qué le pasó a…?», «¿Cuánto costó…?», «¿Qué récord…?», «¿Por qué…?».
Ordénalas de la más fácil a la más difícil y que la respuesta NO se deduzca de la propia pregunta; opciones creíbles.
Cada pregunta tiene que entenderse sola, sin contexto (nada de «en la lista», «entre los citados», «cuántas veces aparece»).
Español de España impecable (revisa cada palabra: nada de palabras inventadas).
Cada pregunta: "q" (máx. 70 caracteres), "opciones" (3, máx. 22 caracteres cada una, plausibles, una correcta),
"correcta" (0, 1 o 2; repártelas), "dato" (curiosidad corta que se enseña al revelar, máx. 60 caracteres) y
"cita" (la frase EXACTA de los textos que lo demuestra).
Responde SOLO JSON: {{"preguntas": [...]}}

TEXTOS:
{fuentes[:40000]}""", G.MODELOS_ESCRIBIR, json_out=True, temp=0.5, calidad=True)
            qs = G._json(txt).get("preguntas", [])
        except Exception as e:
            log(f"  quiz: el modelo no respondió ({str(e)[:120]})"); continue
        buenas = []
        for q in qs:
            ops = [str(o).strip() for o in q.get("opciones", [])]
            if (len(ops) != 3 or len(set(o.lower() for o in ops)) != 3 or not isinstance(q.get("correcta"), int)
                    or not 0 <= q["correcta"] <= 2 or len(str(q.get("q", ""))) > 80 or max(len(o) for o in ops) > 26
                    or len(str(q.get("dato", ""))) > 72):
                continue
            cita = str(q.get("cita", ""))
            if len(cita) < 15 or cita[:40].lower() not in fuentes.lower():   # la cita tiene que estar de verdad en el texto
                continue
            buenas.append(dict(q=str(q["q"]).strip(), opciones=ops, correcta=q["correcta"], dato=str(q.get("dato", "")).strip(), cita=cita))
        if len(buenas) < 4:
            log(f"  quiz: solo {len(buenas)} preguntas con cita literal (intento {intento + 1})"); continue
        # segunda comprobación, independiente: ¿la respuesta marcada es la correcta según la cita?
        try:
            lista = "\n".join(f"{i}. {b['q']} → «{b['opciones'][b['correcta']]}» (otras: {', '.join(o for j, o in enumerate(b['opciones']) if j != b['correcta'])}). Cita: {b['cita']}"
                              for i, b in enumerate(buenas))
            r = G._json(G.llamar(f"""Eres un verificador muy estricto. Para cada pregunta, di si la respuesta marcada es CORRECTA y la
ÚNICA correcta según su cita (y según lo que sabes), si la pregunta es clara, se entiende sola, es interesante para un
público joven y está escrita en un español correcto (pregunta y opciones). Si falla cualquiera de esas cosas: false.
{lista}
Responde SOLO JSON: {{"ok": [true/false, ...]}} (una entrada por pregunta, en orden).""", G.MODELOS_RAPIDOS, json_out=True, temp=0.0, calidad=True))
            oks = r.get("ok", [])
            buenas = [b for b, ok in zip(buenas, oks) if ok is True]
        except Exception as e:
            log(f"  quiz: no se pudo verificar ({str(e)[:100]})"); continue
        if len(buenas) >= 4:
            # de fácil a difícil tal cual las dio; las 4 primeras verificadas
            return buenas[:4]
        log(f"  quiz: solo {len(buenas)} preguntas verificadas (intento {intento + 1})")
    return None


# ============================================================ línea de tiempo (la pinta Interactivo2D y suena igual)
def _obj(d: dict, cual: str) -> str:
    o = OBJ[d["canal"]][cual]
    return d["col1"] if o == "color" else d["col2"] if o == "color2" else o


W_, H_ = 1080, 1920


def _plan_reto(d: dict, pl: dict) -> None:
    """(Pol 26-11) sigue (trileros) y cuenta (cuántos pasan). Todo se calcula aquí: la respuesta es exacta."""
    rng = random.Random(d["semilla"])
    O = OBJ[d["canal"]]
    if d["canal"] == "satisfy":
        pl["colores"] = d["colores"]
    if d["tipo"] == "sigue":
        pl.update(objeto=_obj(d, "objeto"), premio=d["premio"], inicio=[0, 1, 2],
                  titulo1="SIGUE", titulo2=O["n1"], pregunta_txt="¿DÓNDE ESTÁ?")
        slot = [0, 1, 2]                    # slot de cada contenedor
        t, swaps, n = 3.7, [], d["n_swaps"]
        for k in range(n):
            dur = 0.66 - 0.36 * (k / max(1, n - 1)) ** 0.8      # cada vez más rápido
            sa, sb = rng.sample([0, 1, 2], 2)
            ca, cb = slot.index(sa), slot.index(sb)
            swaps.append(dict(t0=round(t, 3), d=round(dur, 3), ca=ca, cb=cb, sa=sa, sb=sb))
            slot[ca], slot[cb] = sb, sa
            t += dur + 0.05
        pl["swaps"] = swaps
        pl["slot_final"] = slot[d["premio"]]
        pl["levanta"] = [2.6, 3.5]
        pl["pregunta"] = [round(t + 0.3, 3), round(t + 5.3, 3)]
        pl["revela"] = [round(t + 5.3, 3), round(t + 7.0, 3)]
        pl["segundos"] = max(round(t + 9.6, 3), 21.0)      # (05-12) nunca por debajo de 20 s
    else:
        obj, tra = _obj(d, "objeto"), _obj(d, "trampa")
        pl.update(objetivo=obj, trampa=tra, total=d["total"], titulo1="¿CUÁNTOS", titulo2=f"{O['n2']} VAS A VER?",
                  cuenta_txt=f"CUENTA {O['n2']}")
        T0, T1 = 3.6, 21.0
        kinds = [obj] * d["total"] + [tra] * d["trampas"]
        rng.shuffle(kinds)
        n = len(kinds)
        objs = []
        for i, k in enumerate(kinds):       # repartidos en el tiempo; a veces dos a la vez (la trampa)
            t0 = max(T0, T0 + (T1 - T0 - 2.2) * (i + rng.uniform(-0.35, 0.35)) / n)
            dur = rng.uniform(1.5, 2.3)
            lado = rng.choice(["izq", "der", "arr", "aba"])
            y = rng.uniform(560, 1500)
            x = rng.uniform(220, 860)
            if lado == "izq":
                a, b = (-130, y), (W_ + 130, y + rng.uniform(-260, 260))
            elif lado == "der":
                a, b = (W_ + 130, y), (-130, y + rng.uniform(-260, 260))
            elif lado == "arr":
                a, b = (x, 380), (x + rng.uniform(-300, 300), H_ + 130)
            else:
                a, b = (x, H_ + 130), (x + rng.uniform(-300, 300), 380)
            objs.append(dict(k=k, t0=round(t0, 3), t1=round(t0 + dur, 3), x0=round(a[0]), y0=round(a[1]),
                             x1=round(b[0]), y1=round(b[1]), r=rng.choice([62, 70, 78]), curva=round(rng.uniform(-120, 120)),
                             giro=round(rng.uniform(-6, 6), 2)))
        pl["objs"] = objs
        fin = max(o["t1"] for o in objs)
        pl["juego"] = [T0, round(fin + 0.2, 3)]
        pl["pregunta"] = [round(fin + 0.3, 3), round(fin + 5.3, 3)]
        pl["revela"] = round(fin + 5.3, 3)
        pl["segundos"] = round(fin + 9.0, 3)
        assert sum(1 for o in objs if o["k"] == obj) == d["total"]


def plan(d: dict) -> dict:
    pl = dict(tipo=d["tipo"], canal=d["canal"], segundos=SEG, fps=FPS, marca_canal=d["marca"], semilla=d["semilla"])
    from .estilo_dia import escenario       # (Pol 08-12) escenario, tapas, colores y letra distintos cada día
    lk = escenario(dt.date.fromisoformat(d["fecha"]), d["canal"])
    if lk:
        pl["look"] = lk
    for k in ("figura", "cuenta", "n_manchas", "paleta", "color", "rondas", "tema", "palabras"):
        if k in d:
            pl[k] = d[k]
    if "tema" in pl:
        pl["tema"] = pl["tema"].split(" (")[0]
    if d["tipo"] == "quiz":
        T0, TQ, TR = 2.4, 6.5, 2.0          # (Pol 24-11) más tiempo para pensar: 6,5 s por pregunta; 4 preguntas (~38 s)
        pl["intro"] = [0.0, T0]
        pl["bloques"] = []
        t = T0
        for i, q in enumerate(d["_preguntas"]):
            pl["bloques"].append(dict(n=i + 1, t0=round(t, 3), tr=round(t + TQ, 3), t1=round(t + TQ + TR, 3),
                                      q=q["q"], opciones=q["opciones"], correcta=q["correcta"], dato=q["dato"]))
            t += TQ + TR
        pl["segundos"] = round(t + 2.6, 3)
        pl["outro"] = [round(t, 3), pl["segundos"]]
    elif d["tipo"] in ("sigue", "cuenta"):
        _plan_reto(d, pl)
    elif d["tipo"] == "memoria":            # (Pol 08-12) ronda 1 (3x3, 5 s) y ronda 2 (4x4, 6 s)
        t, rondas = 2.6, []
        for n_, r in enumerate(d["rondas_mem"], 1):
            ver = 5.0 if r["cols"] == 3 else 6.0
            tv = t + ver
            rondas.append(dict(r, n=n_, t0=round(t, 3), tv=round(tv, 3), tq=round(tv + 0.7, 3), tr=round(tv + 5.7, 3),
                               t1=round(tv + 7.9, 3)))
            t = tv + 7.9
        pl["rondas"] = rondas
        pl["outro"] = [round(t, 3), round(t + 3.0, 3)]
        pl["segundos"] = round(t + 3.0, 3)
    elif d["tipo"] == "stroop":
        pl["fases"] = [dict(t0=2.6, t1=14.0, nivel=1), dict(t0=14.6, t1=26.0, nivel=2)]
        pl["outro"] = [26.4, SEG]
    elif d["tipo"] == "encuentra":
        pl["fases"] = [dict(t0=2.2, t1=12.2, r=0), dict(t0=12.2, t1=14.2, r=0, revela=True),
                       dict(t0=14.2, t1=24.2, r=1), dict(t0=24.2, t1=26.4, r=1, revela=True)]
        pl["outro"] = [26.4, SEG]
    else:
        c = d.get("cuenta", 20)
        pl["intro"] = [0.0, 2.4]
        pl["mira"] = [2.4, 2.4 + c]
        pl["revela"] = [2.4 + c, 27.0]
        pl["outro"] = [27.0, SEG]
    return pl


def eventos(d: dict, pl: dict) -> list[dict]:
    ev = []
    if d["tipo"] == "quiz":
        ev.append(dict(t=0.05, tipo="whoosh"))
        for b in pl["bloques"]:
            ev.append(dict(t=b["t0"], tipo="whoosh"))
            for s in range(1, int(b["tr"] - b["t0"]) + 1):
                ev.append(dict(t=b["t0"] + s, tipo="tic", fuerte=(b["tr"] - b["t0"] - s) < 3))
            ev.append(dict(t=b["tr"], tipo="acierto"))
        ev.append(dict(t=pl["outro"][0], tipo="final"))
    elif d["tipo"] == "sigue":
        ev.append(dict(t=0.05, tipo="whoosh"))
        for s_ in pl["swaps"]:
            ev.append(dict(t=s_["t0"] + s_["d"] * 0.5, tipo="tic", fuerte=False))
        a, b = pl["pregunta"]
        ev.append(dict(t=a, tipo="whoosh"))
        for k in range(1, int(b - a)):
            ev.append(dict(t=a + k, tipo="tic", fuerte=(b - a - k) <= 3))
        ev.append(dict(t=pl["revela"][0], tipo="revela"))
        ev.append(dict(t=pl["revela"][1] + 1.0, tipo="final"))
    elif d["tipo"] == "cuenta":
        ev.append(dict(t=0.05, tipo="whoosh"))
        for o in pl["objs"]:                # todos suenan igual (objetivo o trampa): el sonido no chiva nada
            ev.append(dict(t=o["t0"] + 0.2, tipo="whoosh"))
        a, b = pl["pregunta"]
        for k in range(1, int(b - a)):
            ev.append(dict(t=a + k, tipo="tic", fuerte=(b - a - k) <= 3))
        ev.append(dict(t=pl["revela"], tipo="revela"))
        ev.append(dict(t=pl["revela"] + 1.4, tipo="final"))
    elif d["tipo"] == "memoria":
        ev.append(dict(t=0.05, tipo="whoosh"))
        for r in pl["rondas"]:
            ev.append(dict(t=r["t0"], tipo="whoosh"))
            for k in range(1, int(r["tv"] - r["t0"] - 0.4)):
                ev.append(dict(t=r["tv"] - k, tipo="tic", fuerte=k <= 3))
            ev.append(dict(t=r["tv"] + 0.25, tipo="whoosh"))
            for k in range(1, 5):
                ev.append(dict(t=r["tq"] + k, tipo="tic", fuerte=k >= 2))
            ev.append(dict(t=r["tr"], tipo="revela"))
        ev.append(dict(t=pl["outro"][0], tipo="final"))
    elif d["tipo"] == "stroop":
        ev.append(dict(t=0.05, tipo="whoosh"))
        for f in pl["fases"]:
            ev.append(dict(t=f["t0"], tipo="whoosh"))
            n = 7
            for k in range(n):
                ev.append(dict(t=f["t0"] + k * (f["t1"] - f["t0"]) / n, tipo="tic", fuerte=k == n - 1))
            ev.append(dict(t=f["t1"], tipo="acierto"))
        ev.append(dict(t=pl["outro"][0], tipo="final"))
    elif d["tipo"] == "encuentra":
        ev.append(dict(t=0.05, tipo="whoosh"))
        for f in pl["fases"]:
            if f.get("revela"):
                ev.append(dict(t=f["t0"], tipo="acierto"))
            else:
                ev.append(dict(t=f["t0"], tipo="whoosh"))
                for s in range(1, 10):
                    ev.append(dict(t=f["t0"] + s, tipo="tic", fuerte=s >= 7))
        ev.append(dict(t=pl["outro"][0], tipo="final"))
    else:
        ev.append(dict(t=0.05, tipo="whoosh"))
        a, b = pl["mira"]
        for s in range(1, int(b - a)):
            ev.append(dict(t=a + s, tipo="tic", fuerte=(b - a - s) <= 3))
        ev.append(dict(t=b, tipo="revela"))
        ev.append(dict(t=pl["outro"][0], tipo="final"))
    return sorted(ev, key=lambda e: e["t"])


# ============================================================ sonido (grave y suave, nada agudo: como Satisfy)
def _env(n, a, r):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)


def sintetiza(d: dict, ev: list[dict], segundos: float) -> np.ndarray:
    rng = np.random.default_rng(d["semilla"])
    n = int(segundos * SR)
    seco = np.zeros((n, 2))
    raiz = {"re_menor": 50, "la_menor": 45, "mi_menor": 52, "do_mayor": 48, "sol_mayor": 43}[d["escala"]]
    menor = "menor" in d["escala"]
    t = np.arange(n) / SR
    # cama: acorde grave que respira (tensión durante la cuenta atrás)
    acorde = [raiz, raiz + (3 if menor else 4), raiz + 7, raiz + 12]
    cama = sum(np.sin(2 * np.pi * SB.midi_hz(m - 12) * t + i) * (0.5 if i == 0 else 0.22) for i, m in enumerate(acorde))
    cama *= (0.55 + 0.45 * np.sin(2 * np.pi * t / 7.5)) * 0.055
    fade = np.minimum(1, np.minimum(t / 1.2, (segundos - t) / 1.5))
    seco += (cama * fade)[:, None] * 0.6
    seco += musica(d, segundos, raiz, menor) * fade[:, None]
    for e in ev:
        if e["tipo"] == "tic":
            m = int(0.06 * SR)
            s = SB.ruido_filtrado(m, rng, 600, 2400) * _env(m, 0.001, 0.012) * (0.5 if e.get("fuerte") else 0.32)
            s += np.sin(2 * np.pi * (220 if e.get("fuerte") else 160) * np.arange(m) / SR) * _env(m, 0.001, 0.03) * 0.3
            SB.mezcla_en(seco, s, e["t"], 0.0, 1.0)
        elif e["tipo"] == "whoosh":
            m = int(0.7 * SR)
            env = np.sin(np.linspace(0, np.pi, m)) ** 2
            s = SB.ruido_filtrado(m, rng, 200, 1500) * env * 0.22
            SB.mezcla_en(seco, s, max(0.0, e["t"] - 0.35), 0.0, 1.0)
        elif e["tipo"] in ("acierto", "revela", "final"):
            notas = [raiz + 12, raiz + 19, raiz + 24] if e["tipo"] != "final" else [raiz + 12, raiz + 16 - menor, raiz + 19, raiz + 24]
            for j, mm in enumerate(notas):
                m = int(1.6 * SR)
                tt = np.arange(m) / SR
                s = (np.sin(2 * np.pi * SB.midi_hz(mm) * tt) + 0.25 * np.sin(2 * np.pi * SB.midi_hz(mm) * 2.01 * tt)) * _env(m, 0.004, 0.45) * 0.22
                SB.mezcla_en(seco, s, e["t"] + 0.07 * j, (-0.3, 0.0, 0.3, 0.0)[j % 4], 1.0)
    mix = SB.acaba(seco, d["semilla"], 0.25)
    pico = float(np.abs(mix).max()) or 1.0
    return mix * (0.89 / pico)


def musica(d: dict, segundos: float, raiz: int, menor: bool) -> np.ndarray:
    """(Pol 24-11) musiquita de fondo propia (sintetizada aquí: gratis y sin derechos): bombo suave, charles, bajo y un
    arpegio pegadizo sobre una progresión que cambia cada día; más intensa en el último tercio."""
    rng = np.random.default_rng(d["semilla"] + 11)
    bpm = float(rng.choice([100, 106, 112, 118]))
    beat = 60.0 / bpm
    n = int(segundos * SR)
    out = np.zeros((n, 2))
    prog = [[0, 8, 3, 10], [0, 5, 8, 7], [0, 10, 8, 7], [0, 3, 8, 10]][int(rng.integers(4))] if menor else \
           [[0, 7, 9, 5], [0, 5, 9, 7], [0, 9, 5, 7], [0, 4, 9, 5]][int(rng.integers(4))]
    tercera = 3 if menor else 4
    patron = [0, 2, 1, 2, 0, 2, 1, 3][: 8] if rng.random() < 0.5 else [0, 1, 2, 1, 3, 2, 1, 2]
    nb = int(segundos / beat) + 1

    def nota(hz, dur, a, r, amp, armonicos=(1.0, 0.3, 0.1)):
        m = int(dur * SR)
        tt = np.arange(m) / SR
        w = sum(h * np.sin(2 * np.pi * hz * (i + 1) * tt) for i, h in enumerate(armonicos))
        return w * _env(m, a, r) * amp

    for b in range(nb):
        t0 = b * beat
        if t0 >= segundos:
            break
        compas = int(b // 4)
        grado = prog[compas % 4]
        sube = 1.0 if t0 < segundos * 0.62 else 1.35
        # bombo (grave y redondo) en cada pulso; charles en las corcheas a contratiempo
        m = int(0.25 * SR)
        tt = np.arange(m) / SR
        kick = np.sin(2 * np.pi * (48 + 70 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 14) * 0.32 * sube
        SB.mezcla_en(out, kick, t0, 0.0, 1.0)
        m = int(0.05 * SR)
        hat = SB.ruido_filtrado(m, rng, 5000, 11000) * _env(m, 0.001, 0.012) * 0.045 * sube
        SB.mezcla_en(out, hat, t0 + beat / 2, 0.25, 1.0)
        # bajo: la fundamental del acorde en el pulso 1 y 3
        if b % 2 == 0:
            SB.mezcla_en(out, nota(SB.midi_hz(raiz - 12 + grado), beat * 1.9, 0.01, 0.35, 0.16, (1.0, 0.45, 0.15)), t0, 0.0, 1.0)
        # arpegio pegadizo (corcheas) con las notas del acorde
        acorde = [raiz + 12 + grado, raiz + 12 + grado + tercera, raiz + 12 + grado + 7, raiz + 24 + grado]
        for k2 in range(2):
            mm = acorde[patron[(b * 2 + k2) % len(patron)]]
            SB.mezcla_en(out, nota(SB.midi_hz(mm), beat * 0.6, 0.004, 0.16, 0.075 * sube, (1.0, 0.18, 0.05)),
                         t0 + k2 * beat / 2, (-0.35, 0.35)[k2], 1.0)
    return out


def revisa(d: dict, pl: dict, ev: list[dict], mix: np.ndarray) -> list[str]:
    f = []
    if np.abs(mix).max() > 0.95:
        f.append("el audio satura")
    if d["tipo"] == "quiz":
        if len(pl.get("bloques", [])) != 4:
            f.append("el quiz no tiene 4 preguntas")
        for b in pl.get("bloques", []):
            if len(b["q"]) > 80 or max(len(o) for o in b["opciones"]) > 26:
                f.append(f"texto demasiado largo en la pregunta {b['n']}")
    if not 20 <= pl["segundos"] <= 45:
        f.append(f"dura {pl['segundos']} s")
    return f


def resumen(d: dict, pl: dict, ev: list[dict]) -> str:
    return f"{d['canal']} · {d['tipo']} · " + (f"tema «{d['tema']}»" if d["tipo"] == "quiz" else
                                              f"{d.get('figura') or d.get('paleta') or d.get('color') or ('palabras' if 'palabras' in d else 'rondas')}")


# ============================================================ publicación
def publicacion(d: dict, pl: dict) -> str:
    rng = random.Random(d["slug"])
    if d["tipo"] == "postimagen":
        tit = rng.choice(["Mira el punto 20 s y verás COLORES que no existen", "Tu cerebro PINTA esta imagen: mira el punto",
                          "Este truco ENGAÑA a tus ojos en 20 segundos"])
        desc = ("👁️ Mira el punto 20 segundos sin parpadear y luego la pantalla clara.\n"
                "🧠 Los conos de tu retina se cansan de un color y tu cerebro pinta el contrario: es una postimagen.\n"
                "¿La has visto en color? Dímelo en comentarios 👇")
    elif d["tipo"] == "troxler":
        tit = rng.choice(["Mira la cruz y los colores DESAPARECEN", "Tu cerebro BORRA estos colores en 20 s",
                          "No muevas los ojos: los colores se van a ESFUMAR"])
        desc = ("👁️ Mira la cruz fijamente sin mover los ojos.\n"
                "🧠 Efecto Troxler: tu cerebro deja de ver lo que no cambia y está borroso.\n¿Han desaparecido? 👇")
    elif d["tipo"] == "lilac":
        tit = rng.choice(["Mira la cruz: aparece un punto VERDE que no existe", "Este punto VERDE no existe… pero lo vas a ver",
                          "Ilusión ÓPTICA: mira la cruz 20 segundos"])
        desc = ("👁️ Mira la cruz y no muevas los ojos.\n"
                "🧠 Es el «lilac chaser»: cada hueco deja una postimagen verde y tu cerebro la ve girar.\n¿Lo has visto? 👇")
    elif d["tipo"] == "stroop":
        tit = rng.choice(["Di el COLOR, no la palabra: ¿lo consigues?", "Tu cerebro FALLA en este test de colores",
                          "Test de colores: casi nadie llega al final SIN FALLAR"])
        desc = ("🎨 Di en voz alta el COLOR de cada palabra, no lo que pone. Nivel 1 y nivel 2 (más rápido).\n"
                "🧠 Es el efecto Stroop: leer es tan automático que tu cerebro se pelea consigo mismo.\n¿Has fallado alguna? 👇")
    elif d["tipo"] == "encuentra":
        tit = rng.choice(["Encuentra la letra DISTINTA en 10 segundos", "Solo los de vista de LINCE encuentran las dos",
                          "¿Encuentras el carácter DISTINTO? 2 rondas"])
        desc = "👀 Dos rondas, 10 segundos cada una. ¿Las has encontrado las dos? Dímelo en comentarios 👇"
    elif d["tipo"] == "sigue":
        cosa = {"football": "el BALÓN", "history": "la MONEDA de oro", "satisfy": "la BOLA"}[d["canal"]]
        tit = rng.choice([f"Sigue {cosa}… ¿dónde está al final?", f"Solo el 10 % sigue {cosa} hasta el final",
                          f"No apartes la vista: ¿dónde está {cosa}?"])
        desc = (f"👀 Sigue {cosa.lower()} sin pestañear: cada vez va más rápido.\n"
                "¿En el 1, el 2 o el 3? Ponlo en comentarios ANTES de ver el final 👇")
    elif d["tipo"] == "cuenta":
        cosa = {"football": "BALONES", "history": "MONEDAS DE ORO", "satisfy": "BOLAS"}[d["canal"]]
        trampa = OBJ[d["canal"]]["trampa_n"]
        tit = rng.choice([f"¿Cuántos {cosa} cuentas? Casi nadie acierta", f"Cuenta los {cosa}: el número te va a sorprender",
                          f"Test de atención: ¿cuántos {cosa} pasan?"])
        desc = (f"👀 Cuenta solo los {cosa.lower()} (no los {trampa}). Algunos pasan a la vez…\n"
                "¿Cuántos te salen? Pon tu número en comentarios 👇")
    elif d["tipo"] == "memoria":
        tit = rng.choice(["Memoriza los COLORES… ¿qué había debajo?", "Test de MEMORIA: solo tienes 5 segundos",
                          "¿Tienes memoria FOTOGRÁFICA? Compruébalo", "Casi nadie acierta las 2 rondas de MEMORIA"])
        desc = ("🧠 Memoriza los colores antes de que se tapen y di cuál había debajo: A, B o C.\n"
                "Ronda 1 fácil, ronda 2 difícil. ¿Cuántas has acertado? Dímelo en comentarios 👇")
    elif d["tipo"] == "encuentra" and d["canal"] != "skin":
        tit = rng.choice(["Encuentra la letra DISTINTA en 10 segundos", "Solo los de vista de LINCE encuentran las dos",
                          "¿Encuentras el carácter DISTINTO? 2 rondas"])
        desc = "👀 Dos rondas, 10 segundos cada una. ¿Las has encontrado las dos? Dímelo en comentarios 👇"
    else:
        tema = d["tema"]
        tema = tema.split(" (")[0]
        tit = rng.choice([f"Quiz de {tema}: ¿aciertas las 4?", f"4 PREGUNTAS sobre {tema}", f"¿Sabes tanto de {tema}? QUIZ"])
        if len(tit) > 60:
            tit = "QUIZ: ¿aciertas las 4 preguntas?"
        desc = (f"🧠 Quiz de {tema}: 4 preguntas con cuenta atrás.\n"
                "¿Cuántas has acertado? Dímelo en comentarios 👇 (datos de Wikipedia)")
    tags = {"skin": "#cerebro #ilusionoptica #curiosidades #shorts", "football": "#futbol #reto #atencion #shorts",
            "history": "#historia #reto #atencion #shorts", "satisfy": "#satisfying #reto #atencion #shorts"}[d["canal"]]
    return f"{tit}\n\n{desc}\n\n{tags}\n"


# ============================================================ producción
def producir(fecha: dt.date, canal: str, log=print) -> str | None:
    d = disenar(fecha, canal)
    log("\n" + "=" * 70 + f"\n  INTERACTIVO · {MARCAS[canal]} · {fecha.isoformat()} · {d['tipo']}\n" + "=" * 70)
    if d["tipo"] == "quiz":
        qs = preguntas(d, log)
        if not qs:
            log("  >> Sin 4 preguntas comprobadas: hoy no hay quiz (mejor nada que un dato mal).")
            return None
        d["_preguntas"] = qs
    import sys as _s
    M = _s.modules[__name__]
    pl, fallos = SB.preparar(M, d, log)
    if fallos:
        for f in fallos:
            log(f"  ✗  {f}")
        return None
    mp4 = SB.renderizar(M, d, pl, log)
    if not mp4:
        log("  >> FALLÓ el render del interactivo."); return None
    fallos = PF.comprueba_mp4(mp4, pl["segundos"])
    fallos = [f for f in fallos if "negros" not in f]          # (el fondo oscuro del quiz no es un fotograma negro)
    if fallos:
        for f in fallos:
            log(f"  ✗  {f}")
        return None
    from .final import organiza
    fin = organiza(CARPETA[canal], d["slug"], mp4, prefijo=f"{d['slug']}_")
    (fin / "publicacion.txt").write_text(publicacion(d, pl), encoding="utf-8")
    if d["tipo"] == "quiz":
        (fin / "preguntas.json").write_text(json.dumps(d["_preguntas"], ensure_ascii=False, indent=1), encoding="utf-8")
    _apunta(dict(fecha=d["fecha"], canal=canal, tipo=d["tipo"], tema=d.get("tema"), slug=d["slug"], mp4=str(fin / f"{d['slug']}.mp4")))
    log(f"  >> OK: {fin / (d['slug'] + '.mp4')}")
    return str(fin)


def diario(fecha: dt.date | None = None, log=print) -> int:
    hoy = fecha or dt.date.today()
    mal = 0
    for canal in ("skin", "football", "history"):
        if hecho(hoy, canal):
            log(f"  Interactivo de {canal} del {hoy} ya hecho"); continue
        try:
            if not producir(hoy, canal, log):
                mal += 1
        except Exception as e:      # nunca tumba el lote
            log(f"  ✗  interactivo {canal}: {e!r}"); mal += 1
    return 1 if mal else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    f = dt.date.fromisoformat(a[0]) if a and a[0][:2] == "20" else dt.date.today()
    c = [x for x in a if x in MARCAS]
    if c:
        print(producir(f, c[0]))
    else:
        print(diario(f))
