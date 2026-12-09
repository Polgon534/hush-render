"""ANILLOS — Hush Satisfy Lab (Pol 09-12: «hazlo igual que este», su vídeo de referencia de los mil anillos).

En el centro, un disco oscuro con un CONTADOR grande (1000, 800…). Alrededor, CIENTOS de anillos finísimos y muy juntos,
de colores pastel que cambian alrededor del círculo, cada uno con un HUECO grande; los huecos de anillos vecinos están
casi alineados y forman una «grieta» negra que gira. Una bolita blanca rebota con gravedad dentro del anillo de dentro:
  · cuando choca contra el anillo, el anillo se enciende en NEÓN (un color distinto cada vez que se queda atrapada);
  · cuando acierta en el hueco, lo atraviesa, el anillo desaparece, el contador baja y todos los anillos se acercan un
    paso (el siguiente pasa a ser el de dentro). Si los huecos siguientes coinciden, atraviesa decenas seguidos y el
    contador vuela.
Sonido (como la referencia): una canción sin copyright (shorts/musica_satisfy.py) que suena APAGADA, como bajo el agua,
mientras la bola rebota atrapada, y se ABRE con todo su brillo mientras la bola se escapa rompiendo anillos. Rebotes con
un «toc» suave. Al llegar a 0, golpe final.

Cada noche cambian: cuántos anillos (600-1200), su separación, el tamaño de los huecos, cómo se retuerce la grieta, la
gravedad, la paleta y la canción. Determinista: misma fecha → mismo vídeo.
"""
from __future__ import annotations

import datetime as dt
import math
import random

import numpy as np

from . import satisfy_base as SB

SR = SB.SR
MECANISMO = "anillos"
NOMBRE = "Mil anillos"
COMPOSICION = "Satisfy2D"
RECORTA_FINAL = False

PALETAS = {   # tonos HSL alrededor del círculo (se reparten en degradado cónico) + halo
    "pastel": ([200, 290, 330, 50, 140], "rgba(170,120,255,0.16)"),
    "aurora": ([150, 190, 280, 320, 170], "rgba(80,220,200,0.15)"),
    "atardecer": ([20, 330, 280, 45, 0], "rgba(255,120,120,0.15)"),
    "oceano": ([185, 210, 250, 170, 200], "rgba(70,160,255,0.16)"),
    "caramelo": ([320, 40, 180, 280, 60], "rgba(255,140,220,0.15)"),
    "lima": ([80, 130, 170, 60, 200], "rgba(160,255,120,0.13)"),
}
NEONES = ["#c45bff", "#3dff8f", "#4aa3ff", "#ff4f8b", "#2ee6ff", "#ffb02e", "#f4ff3a", "#a77bff", "#ff6b3d", "#5bffd8"]
FONDOS = {"noche": "#120c1b", "tinta": "#0b0b1d", "vino": "#170a14", "abismo": "#07101a"}

R0 = 150.0          # radio en pantalla del anillo de dentro (el disco del contador)
RB = 9.0            # radio de la bola
FPS, SUB = 60, 6

DEFECTO = dict(volumen=1.0, reverb=0.12, cama=False)


def disenar(fecha: dt.date, overrides: dict | None = None, historial: list[dict] | None = None, turno: int = 1) -> dict:
    rng = random.Random(f"anillos2-{fecha.isoformat()}-{turno}")
    hist = historial or []
    ult = hist[-1] if hist else {}
    d = dict(DEFECTO)
    d.update(fecha=fecha.isoformat(), mecanismo=MECANISMO,
             n=rng.choice([400, 500, 600, 600, 750]),          # (Pol 09-12) bola más lenta: algo menos de anillos
             sep=rng.choice([6.5, 7.5, 8.5]),
             paleta=rng.choice([p for p in PALETAS if p != ult.get("paleta")]),
             fondo=rng.choice(list(FONDOS)), semilla=rng.randrange(1 << 30))
    for k, v in (overrides or {}).items():
        if v is not None:
            d[k] = v
    d["slug"] = f"satisfy-{d['fecha']}-anillos-{d['n']}-{d['paleta']}"
    return d


def _envolver(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def _huecos(d: dict, p: dict, rng: random.Random):
    """ángulo inicial y velocidad de giro del hueco de cada anillo: paseo aleatorio (la grieta) + torsión + ondas"""
    n = d["n"]
    base, a = [], rng.uniform(-math.pi, math.pi)
    for j in range(n):
        a += p["tors"] + rng.gauss(0, p["sigma"])
        if rng.random() < p["salto"]:                   # de vez en cuando la grieta «se rompe»: atasco
            a += rng.uniform(0.6, 1.4) * rng.choice([-1, 1])
        base.append(a)
    om = [p["w"] * (1 + p["dw"] * math.sin(j / p["lam"])) for j in range(n)]
    return base, om


MODOS = ("abajo", "gira", "flota", "ladea")


def _gravedad(p: dict, t: float) -> tuple[float, float]:
    """(Pol 09-12: «que la bolita no vaya siempre igual») la gravedad cambia por TRAMOS: hacia abajo, girando alrededor
    del círculo, casi sin gravedad (flota) o inclinada; con 1 s de transición suave entre tramos."""
    def vec(modo, t_):
        g = p["g"]
        if modo == "gira":
            a = -math.pi / 2 + p["wg"] * t_
            return g * math.cos(a), g * math.sin(a)
        if modo == "flota":
            return 0.0, -g * 0.12
        if modo == "ladea":
            a = -math.pi / 2 + p["lado"]
            return g * math.cos(a), g * math.sin(a)
        return 0.0, -g
    tramos = p["tramos"]
    i = 0
    while i + 1 < len(tramos) and tramos[i + 1][0] <= t:
        i += 1
    gx, gy = vec(tramos[i][1], t)
    if i > 0 and t - tramos[i][0] < 1.0:
        u = (t - tramos[i][0])
        hx, hy = vec(tramos[i - 1][1], t)
        gx, gy = hx + (gx - hx) * u, hy + (gy - hy) * u
    return gx, gy


def _simula(d: dict, p: dict, semilla: int, max_seg: float = 52.0) -> dict:
    rng = random.Random(semilla)
    base, om = _huecos(d, p, rng)
    n, sep, hw, g = d["n"], d["sep"], p["hw"], p["g"]
    dt_ = 1.0 / (FPS * SUB)
    x, y = rng.uniform(-30, 30), -40.0
    vx, vy = rng.uniform(-300, 300), 200.0
    k = 0
    tray, t_rot, botes = [], [], []
    fuera = None
    F = int(max_seg * FPS)
    for f in range(F):
        for s in range(SUB):
            t = (f * SUB + s) * dt_
            gx, gy = _gravedad(p, t)
            vx += gx * dt_
            vy += gy * dt_
            x += vx * dt_
            y += vy * dt_
            if k < n:
                rr = math.hypot(x, y)
                lim = R0 - RB
                if rr > lim:
                    nx, ny = x / rr, y / rr
                    vn = vx * nx + vy * ny
                    if vn > 0:
                        ang = math.atan2(y, x)
                        if abs(_envolver(ang - (base[k] + om[k] * t))) < hw - math.asin(min(1.0, RB / rr)):
                            t_rot.append(t)
                            k += 1
                            x -= nx * sep; y -= ny * sep               # los anillos se acercan un paso
                            vx *= p["roce"]; vy *= p["roce"]
                            sp = math.hypot(vx, vy)
                            if sp > p["vmax"]:
                                vx, vy = vx * p["vmax"] / sp, vy * p["vmax"] / sp
                            if k == n:
                                fuera = t
                        else:
                            vx -= 2 * vn * nx
                            vy -= 2 * vn * ny
                            sp = math.hypot(vx, vy)
                            obj = min(max(sp, p["vmin"]), p["vmax"])
                            da = rng.uniform(-0.07, 0.07)
                            c, s_ = math.cos(da), math.sin(da)
                            vx, vy = (c * vx - s_ * vy) * obj / sp, (s_ * vx + c * vy) * obj / sp
                            x, y = nx * lim, ny * lim
                            botes.append((t, x, y, k))
        tray += [round(x, 2), round(y, 2)]
        if fuera is not None and t > fuera + 2.2:
            break
    return dict(tray=tray, t_rot=t_rot, botes=botes, rotos=k, fuera=fuera, base=base, om=om, F=len(tray) // 2)


def _rachas(t_rot: list[float]) -> list[tuple[float, float, int]]:
    """(inicio, fin, anillos) de cada racha: roturas separadas < 0,15 s"""
    out = []
    if not t_rot:
        return out
    a, c = t_rot[0], 1
    for u, v in zip(t_rot, t_rot[1:]):
        if v - u < 0.15:
            c += 1
        else:
            out.append((a, u, c)); a, c = v, 1
    out.append((a, t_rot[-1], c))
    return out


def plan(d: dict, log=print) -> dict:
    rng = random.Random(d["semilla"])
    mejor = None
    for intento in range(60):
        modo0 = MODOS[(d["semilla"] + intento) % len(MODOS)] if intento < 30 else rng.choice(MODOS)
        tramos, t_ = [(0.0, modo0)], 0.0
        while t_ < 60:
            t_ += rng.uniform(7.0, 12.0)
            tramos.append((t_, rng.choice([m for m in MODOS if m != tramos[-1][1]])))
        p = dict(hw=rng.choice([0.6, 0.7, 0.8]), sigma=rng.choice([0.03, 0.045, 0.06]), tors=rng.choice([0.0, 0.004, -0.004, 0.008]),
                 salto=rng.choice([0.004, 0.008, 0.012]), w=rng.choice([0.6, 0.8, -0.7, -0.9]), dw=rng.choice([0.0, 0.15, 0.3]),
                 lam=rng.choice([40.0, 90.0, 160.0]), g=rng.choice([700.0, 900.0, 1100.0]), vmin=rng.choice([400.0, 470.0]),
                 vmax=900.0, roce=rng.choice([0.985, 0.99, 0.995]), wg=rng.choice([0.5, -0.5, 0.8]),
                 lado=rng.choice([0.6, -0.6]), tramos=tramos)       # (Pol 09-12) MÁS LENTA y con tramos distintos
        sim = _simula(d, p, rng.randrange(1 << 30))
        ra = _rachas(sim["t_rot"])
        grandes = sum(1 for r in ra if r[2] >= 25)
        tr = [0.0] + sim["t_rot"]
        atasco = max(b - a for a, b in zip(tr, tr[1:])) if len(tr) > 1 else 99
        fin = sim["fuera"] or 99
        ok = sim["rotos"] == d["n"] and 28 <= fin <= 46 and atasco <= 4.0 and grandes >= 5
        nota = -abs(min(fin, 60) - 37) - 3 * max(0, atasco - 4.0) + min(grandes, 12) - 0.05 * (d["n"] - sim["rotos"])
        if mejor is None or nota > mejor[0]:
            mejor = (nota, sim, p)
        if ok:
            mejor = (1e9, sim, p)
            log(f"  simulación {intento + 1}: OK · {d['n']} anillos en {fin:.1f} s · {grandes} rachas grandes · atasco máx {atasco:.1f} s")
            break
    else:
        log(f"  simulación: ninguna perfecta, uso la mejor (fin {mejor[1]['fuera']})")
    _, sim, p = mejor
    d["_sim"], d["_p"] = sim, p
    d["tramos"] = [m for _, m in p["tramos"] if _ < (sim["fuera"] or 99)]
    # vista suave: z = índice «visual» del anillo de dentro (alcanza al real en ~0,05 s)
    zs, z, kk = [], 0.0, 0
    rot = sim["t_rot"]
    for f in range(sim["F"]):
        t = (f + 1) / FPS
        while kk < len(rot) and rot[kk] <= t:
            kk += 1
        z += (kk - z) * (1 - math.exp(-(1 / FPS) / 0.045))
        zs.append(round(z, 3))
    pal, halo = PALETAS[d["paleta"]]
    segundos = round(sim["F"] / FPS, 3)
    return dict(fps=FPS, frames=sim["F"], segundos=segundos, estilo="aros", total=d["n"], sep=d["sep"], r0=R0, rb=RB,
                hw=p["hw"], base=[round(a, 4) for a in sim["base"]], om=[round(w, 5) for w in sim["om"]],
                t_rotura=[round(t, 4) for t in rot], z=zs, tray=sim["tray"], tonos=pal, halo=halo,
                neones=NEONES[:], fondo=FONDOS[d["fondo"]], fuera=sim["fuera"],
                rachas=[[round(a, 3), round(b, 3), c] for a, b, c in _rachas(rot)])


def eventos(d: dict, pl: dict) -> list[dict]:
    sim = d["_sim"]
    ev = []
    ult = -1.0
    for t, x, y, k in sim["botes"]:
        if t - ult > 0.06:
            ev.append(dict(t=t, tipo="toc", pan=max(-0.6, min(0.6, x / R0 * 0.5)), gain=0.8, midi=0))
            ult = t
    for a, b, c in _rachas(sim["t_rot"]):
        ev.append(dict(t=a, tipo="racha", fin=b, n=c, pan=0.0, gain=min(1.0, 0.4 + c / 120), midi=0))
    if sim["fuera"]:
        ev.append(dict(t=sim["fuera"], tipo="final", pan=0.0, gain=1.0, midi=0))
    return sorted(ev, key=lambda e: e["t"])


def _toc(rng) -> np.ndarray:
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 210 * t) * np.exp(-t / 0.022) + 0.25 * SB.ruido_filtrado(n, rng, 400, 3000) * np.exp(-t / 0.004)
    return s / np.abs(s).max()


def _final(rng) -> np.ndarray:
    n = int(2.0 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(45 + 70 * np.exp(-t / 0.12)) / SR) * np.exp(-t / 0.6)
    s += 0.3 * SB.ruido_filtrado(n, rng, 2000, 9000) * np.exp(-t / 0.5)
    return s / np.abs(s).max()


def sintetiza(d: dict, ev: list[dict], segundos: float) -> np.ndarray:
    from . import musica_satisfy as MS
    n = int(round(segundos * SR))
    seco = np.zeros((n, 2))
    rng = np.random.default_rng(d["semilla"])
    tocs = [_toc(rng) for _ in range(4)]
    abierta = np.zeros(n)
    for t in d["_sim"]["t_rot"]:
        i = int(t * SR)
        abierta[i:i + int(0.12 * SR)] = 1.0
    if d["_sim"]["fuera"]:
        abierta[int(d["_sim"]["fuera"] * SR):] = 1.0
    # ataque rápido (0,03 s) y caída suave (0,35 s), por bloques de 64 muestras
    paso = 64
    nb = (n + paso - 1) // paso
    obj = np.array([abierta[i * paso:(i + 1) * paso].max() for i in range(nb)])
    ka, kr = 1 - math.exp(-paso / (0.03 * SR)), 1 - math.exp(-paso / (0.35 * SR))
    envb, a = np.zeros(nb), 0.0
    for i in range(nb):
        a += (obj[i] - a) * (ka if obj[i] > a else kr)
        envb[i] = a
    env = np.interp(np.arange(n) / paso, np.arange(nb), envb)
    mus = MS.cancion(segundos + 0.5, int(d["semilla"]))[:n]
    if len(mus) < n:
        mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    seco += 0.55 * MS.apagada(mus, env)
    for j, e in enumerate(ev):
        if e["tipo"] == "toc":
            SB.mezcla_en(seco, tocs[j % 4], e["t"], e["pan"], 0.10 * e["gain"])
        elif e["tipo"] == "final":
            SB.mezcla_en(seco, _final(rng), e["t"], 0.0, 0.7)
    return SB.acaba(seco, d["semilla"], d["reverb"], d["volumen"], ir_seg=1.4, fade=1.0, comprime=False)


def revisa(d: dict, pl: dict, ev: list[dict], mix: np.ndarray) -> list[str]:
    sim = d.pop("_sim", None)
    d.pop("_p", None)
    fallos = []
    if np.abs(mix).max() > 0.95:
        fallos.append("el audio satura")
    if sim["rotos"] < d["n"]:
        fallos.append(f"solo rompe {sim['rotos']} de {d['n']} anillos")
    if not sim["fuera"] or not 24 <= sim["fuera"] <= 48:
        fallos.append(f"llega a 0 a los {sim['fuera'] or 0:.1f} s (tiene que ser 24-48 s)")
    tr = [0.0] + sim["t_rot"]
    if max(b - a for a, b in zip(tr, tr[1:])) > 4.6:
        fallos.append(f"{max(b - a for a, b in zip(tr, tr[1:])):.1f} s atascada sin romper ninguno")
    # la bola nunca se sale del anillo de dentro por donde no hay hueco
    xy = np.array(sim["tray"]).reshape(-1, 2)
    hasta = int((sim["fuera"] or 0) * FPS) - 2
    if hasta > 0 and (np.hypot(xy[:hasta, 0], xy[:hasta, 1]) > R0 + 0.5).any():
        fallos.append("la bola se sale del anillo de dentro sin hueco")
    return fallos                                     # (la música suena siempre: no hay silencios)


TITULOS = ("¿Llegará a 0? 🤯", "{n} anillos… ¿los rompe todos?", "Mira cómo vuela el contador 😵‍💫",
           "No puedes dejar de mirarlo 👀", "{n} → 0 🌀")


def publicacion(d: dict, pl: dict) -> str:
    rng = random.Random(d["slug"])
    desc = (f"Una bolita atrapada dentro de {d['n']} anillos: cada vez que encuentra un hueco, rompe el anillo y el "
            f"contador baja. 🎧 Mejor con cascos: la música se abre cuando se escapa.")
    return f"{rng.choice(TITULOS).format(n=d['n'])}\n\n{desc}\n\n#satisfying #asmr #oddlysatisfying #satisfyingvideo #shorts\n"


def resumen(d: dict, pl: dict, ev: list[dict]) -> str:
    gr = [r[2] for r in pl["rachas"] if r[2] >= 25]
    return (f"{d['n']} anillos · separación {d['sep']} px · llega a 0 a los {pl['fuera'] or 0:.1f} s · "
            f"{len(gr)} rachas grandes · paleta {d['paleta']}")
