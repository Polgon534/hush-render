"""PINZAS — Hush Satisfy Lab, estilo nuevo (Pol 22-11, como sus vídeos de referencia de nexusboxlab).

Un círculo blanco fino sobre negro. En el borde, dos (o tres, o cuatro) PINZAS grises montadas en un engranaje: cada
pinza son dos brazos con codo que se abren y se CIERRAN de golpe formando un rombo. Las bolas (esferas de color
brillante) rebotan dentro del círculo y chocan entre sí; cuando una pinza se cierra con bolas dentro, cada bola
atrapada SE DUPLICA y todas cogen el color nuevo de esa pinza. Se empieza con UNA bola y se acaba con cientos que llenan
el círculo de manchas de colores.

Sonido (como las referencias, nada agudo): al cerrarse, un golpe grave y seco («clunk»); al duplicarse, un crujido
satisfactorio hecho de muchos «pops» suaves (uno por bola duplicada: cuantas más, más largo y más denso) y una nota
grave de marimba de la escala del día. Los choques de las bolas no suenan (silencio entre golpe y golpe).

La CÁMARA NO SE MUEVE (Pol: en Satisfy, sin animación de cámara). Todo es determinista: misma fecha → mismo vídeo, y
cada sonido sale de un suceso de la misma simulación que se pinta (Satisfy2D.tsx).
"""
from __future__ import annotations

import base64
import datetime as dt
import math
import random

import numpy as np

from . import satisfy_base as SB

SR = SB.SR
MECANISMO = "pinzas"
NOMBRE = "Pinzas que duplican"
COMPOSICION = "Satisfy2D"

FONDOS = {"negro": "#000000", "noche": "#04050d", "abismo": "#01090e", "vino": "#0b0306", "bosque": "#020905",
          "tinta": "#06040f", "carbon": "#0a0a0a"}   # (25-11) fondos muy oscuros distintos cada día
PALETAS = {   # colores vivos de las bolas (las referencias: rojo, azul, verde, amarillo, cian, magenta, naranja...)
    "arcoiris": ["#ff2d55", "#2f6bff", "#2ee86b", "#ffd60a", "#19d3ff", "#c13bff", "#ff8a00", "#ff4fd8"],
    "caramelo": ["#ff5c8a", "#5ad1ff", "#7dff6a", "#ffe14d", "#b67bff", "#ff9f43", "#3dffc5", "#ff6bd6"],
    "neon": ["#ff1f6b", "#1fa2ff", "#39ff14", "#fff01f", "#00f5d4", "#9b5de5", "#ff7b00", "#f15bb5"],
    "joyas": ["#e0115f", "#0f52ba", "#21c45a", "#ffbf00", "#00b4d8", "#8e44ad", "#ff6f3c", "#d63384"],
}
ESCALAS = {"la_menor": (45, [0, 3, 5, 7, 10]), "re_menor": (50, [0, 3, 5, 7, 10]), "do_mayor": (48, [0, 2, 4, 7, 9]),
           "mi_menor": (40, [0, 3, 5, 7, 10]), "fa_mayor": (41, [0, 2, 4, 7, 9])}
DISPOSICIONES = {2: [math.pi, 0.0], 3: [math.pi / 2 + 2 * math.pi * k / 3 for k in range(3)],
                 4: [math.pi / 4 + math.pi / 2 * k for k in range(4)]}

DEFECTO = dict(segundos=40.0, fps=60, sub=2, R=1.0, r=0.03, v=0.55, tope=520, pinzas=2, brazo=0.3, abre=1.0,
               t_cierra=1.1, t_sujeta=0.25, t_abre=0.7, espera=0.55, forzar=4.4, intervalo=3.3, succion=0.55, fuerza_succion=0.0, reverb=0.22, volumen=1.0,
               cama=False)
# (Pol 24-11) A CÁMARA LENTA: las pinzas se cierran de una en una, despacio (1,1 s), cada 3,3-4,4 s, y se cruzan al final;
# lo que entra en la pinza mientras se cierra se queda atrapado. Pocas bolas casi todo el vídeo y la explosión de bolas
# al final (x2 al principio, x8 en los últimos segundos).


def disenar(fecha: dt.date, overrides: dict | None = None, historial: list[dict] | None = None, turno: int = 1) -> dict:
    ult = SB.ultimo(fecha, historial)
    rng = random.Random(f"pinzas-{fecha.isoformat()}-{turno}")
    d = dict(DEFECTO)
    previos = [h for h in (historial or []) if h.get("fecha", "") < fecha.isoformat()]   # (25-11) nada repetido de cerca
    evita_p = {h.get("paleta") for h in previos[-4:]}
    evita_f = {h.get("fondo") for h in previos[-3:]}
    d.update(fecha=fecha.isoformat(), mecanismo=MECANISMO,
             paleta=rng.choice([p for p in PALETAS if p not in evita_p] or list(PALETAS)),
             fondo=rng.choice([f for f in FONDOS if f not in evita_f] or list(FONDOS)),
             escala=SB.elige(rng, list(ESCALAS), ult.get("escala")),
             pinzas=rng.choice([2, 2, 3, 4]),                 # (Pol 08-12) que vaya cambiando el formato
             giro=rng.choice([0.16, -0.16, 0.19, -0.19]),        # (Pol 08-12) las pinzas dan la vuelta entera (360°) al aro
             # (Pol 09-12) ritmo ALTERNO: «primero clica una, pum, y luego la otra, pum», sin parar nunca de girar; las
             # bolas que dispara una pinza van hacia donde estará la siguiente cuando le toque cerrar
             ritmo=True, alterna=True, golpe=round(rng.uniform(0.78, 0.95), 2),
             t_cierra=0.6, t_sujeta=0.1, t_abre=0.5,
             r=rng.choice([0.031, 0.033, 0.035]), v=round(rng.uniform(0.66, 0.78), 3), semilla=rng.randrange(1 << 30))
    # (Pol 09-12 tarde) ÓRBITA: el aro NO gira; las pinzas NO abren y cierran sin parar: dan vueltas enteras alrededor
    # del aro, cada una a su velocidad y unas en sentido contrario a otras, asomando por fuera del aro. Cuando dos se
    # CRUZAN se cierran de golpe (clac) y las bolas que pillan en medio EXPLOTAN y se duplican.
    K_ = d["pinzas"] = rng.choice([2, 2, 3])
    base = rng.uniform(0.95, 1.15)                     # una vuelta cada ~6 s: se cruzan cada ~3 s
    signos = [1, -1, 1][:K_]
    d["giros"] = [round(signos[k] * base * (1 + 0.35 * k + rng.uniform(-0.08, 0.08)), 3) for k in range(K_)]
    d.update(orbita=True, ritmo=False, alterna=False, giro=0.0, fuera=0.13, t_cierra=0.16, t_sujeta=0.08, t_abre=0.32)
    d["periodo"] = round(d["golpe"] * d["pinzas"], 3)    # cada pinza cierra una vez por vuelta de golpes
    d["tope"] = int(0.45 * (1.0 / d["r"]) ** 2)         # tope de bolas (el final llena casi medio círculo)
    d["brazo"] = {2: 0.46, 3: 0.4, 4: 0.34}[d["pinzas"]]   # (24-11) pinzas grandes: atrapan sin imán
    if d.get("orbita"):
        d["brazo"] = {2: 0.36, 3: 0.32}[d["pinzas"]]
    for k, v in (overrides or {}).items():
        if v is not None:
            d[k] = v
    d["slug"] = f"satisfy-{d['fecha']}-pinzas-{d['paleta']}"
    return d


# ============================================================ geometría de las pinzas
def _th(d: dict, k: int) -> float:
    """(Pol 08-12) ángulo de la pinza k AHORA: las pinzas pueden girar alrededor del aro (d["giro"] rad/s; d["_t"] = tiempo)"""
    w = d["giros"][k] if d.get("giros") else d.get("giro", 0.0)        # (Pol 09-12) cada pinza con su velocidad
    return DISPOSICIONES[d["pinzas"]][k] + w * d.get("_t", 0.0)


def _brazos(d: dict, k: int, s: float) -> list[tuple]:
    """Segmentos de la pinza k con cierre s (0 abierta → 1 cerrada). Cada brazo: pivote → codo → punta.
    Cerrada: las dos puntas se juntan en el eje y forman un rombo."""
    th = _th(d, k)
    u = np.array([math.cos(th), math.sin(th)])            # hacia fuera
    n = np.array([-u[1], u[0]])                           # lateral
    P = u * (d["R"] - 0.005 + d.get("fuera", 0.0))                              # pivote en el aro
    a = b = d["brazo"]
    al = math.radians(48) * (1 - 0.82 * s)                # (Pol 23-11) se cierra DEL TODO: los brazos acaban casi juntos
    a2 = al * s + math.radians(16) * s ** 3               # (Pol 24-11) y al final las puntas se CRUZAN (tijera)
    segs = []
    for lado in (1, -1):
        E = P + a * (-u * math.cos(al) + lado * n * math.sin(al))
        T = E + b * (-u * math.cos(a2) - lado * n * math.sin(a2))
        segs += [(P, E), (E, T)]
    return segs


def _bolsa(d: dict, k: int) -> np.ndarray:
    """polígono del rombo cerrado (zona donde una bola queda atrapada)"""
    th = _th(d, k)
    u = np.array([math.cos(th), math.sin(th)])
    n = np.array([-u[1], u[0]])
    P = u * (d["R"] - 0.005 + d.get("fuera", 0.0))
    a = d["brazo"]
    al = math.radians(48)                                 # la zona que atrapa: el rombo con la pinza a medio cerrar
    E1, E2 = P + a * (-u * math.cos(al) + n * math.sin(al)), P + a * (-u * math.cos(al) - n * math.sin(al))
    T = P - u * 2 * a * math.cos(al)
    return np.array([P, E1, T, E2])


def _bolsa_actual(d: dict, k: int, s: float) -> np.ndarray:
    """(Pol 24-11) el hueco que dejan los brazos AHORA (se va estrechando al cerrar): solo lo que está aquí se atrapa"""
    (P, E1), (_, T1), (_, E2), (_, T2) = _brazos(d, k, s)
    return np.array([P, E1, T1, T2, E2])


def _punta(d: dict, k: int) -> np.ndarray:
    """punto justo delante de la punta de la pinza cerrada (de ahí salen las bolas al explotar)"""
    th = _th(d, k)
    u = np.array([math.cos(th), math.sin(th)])
    al = math.radians(48) * 0.18
    return u * (d["R"] - 0.005 + d.get("fuera", 0.0)) - u * (2 * d["brazo"] * math.cos(al) + 2.2 * d["r"])


def _dentro(poly: np.ndarray, P: np.ndarray) -> np.ndarray:
    x, y = P[:, 0], P[:, 1]
    res = np.zeros(len(P), bool)
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        c = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi)
        res ^= c
        j = i
    return res


def _cierre(d: dict, t: float, t0: float) -> float:
    """curva de cierre de una pinza que empezó a cerrarse en t0"""
    tc, ts, ta = d["t_cierra"], d["t_sujeta"], d["t_abre"]
    u = t - t0
    if u < 0:
        return 0.0
    if u < tc:
        x = u / tc
        return x * x * (3 - 2 * x)
    if u < tc + ts:
        return 1.0
    if u < tc + ts + ta:
        x = (u - tc - ts) / ta
        return 1 - x * x * (3 - 2 * x)
    return 0.0


# ============================================================ simulación
def _encuentros(d: dict, t: float, horizonte: float = 12.0) -> list[tuple]:
    """(órbita) próximos cruces de pinzas: [(t_cruce, i, j, ángulo)] ordenados, desde t"""
    K = d["pinzas"]
    out = []
    for i in range(K):
        for j in range(i + 1, K):
            th0 = DISPOSICIONES[K][i] - DISPOSICIONES[K][j]
            dw = d["giros"][i] - d["giros"][j]
            if abs(dw) < 1e-6:
                continue
            m_ini = math.floor((th0 + dw * t) / (2 * math.pi)) - 2
            for m in range(m_ini, m_ini + 12):
                tc = (2 * math.pi * m - th0) / dw
                if t < tc <= t + horizonte:
                    out.append((tc, i, j, DISPOSICIONES[K][i] + d["giros"][i] * tc))
    return sorted(out)


def _simula_orbita(d: dict) -> dict:
    """(Pol 09-12 tarde) pinzas que orbitan en sentidos contrarios; al cruzarse, clac + explosión + duplicación"""
    if d.get("_intento") and not d.get("_giros0"):       # reintento: otra semilla = velocidades un pelín distintas
        d["_giros0"] = list(d["giros"])
    if d.get("_giros0"):
        _rg = random.Random(d["semilla"])
        d["giros"] = [round(g * (1 + 0.05 * _rg.uniform(-1, 1)), 3) for g in d["_giros0"]]
    fps, sub = d["fps"], d["sub"]
    dt_ = 1.0 / (fps * sub)
    R, r, v = d["R"], d["r"], d["v"]
    cap, K = d["tope"], d["pinzas"]
    pos, vel, col = np.zeros((cap, 2)), np.zeros((cap, 2)), np.zeros(cap, int)
    turbo = np.zeros(cap)
    n = 1
    ncol = len(PALETAS[d["paleta"]])
    color_pinza = [(1 + k) % ncol for k in range(K)]
    inicio = [-99.0] * K
    F = int(round(d["segundos"] * fps))
    claves, recolor, ev = [], [], []
    hecho = set()
    fu = d.get("fuera", 0.0)

    def centro_bolsa(ang):
        u = np.array([math.cos(ang), math.sin(ang)])
        return u * (R - 0.005 + fu) - u * d["brazo"] * 1.05

    def apunta(idx, origen, t):
        prox = [e for e in _encuentros(d, t + 0.9) if e[0] < d["segundos"] - 1.0]
        if not prox:
            return
        tc, i, j, ang = prox[0]
        dv = centro_bolsa(ang) - origen
        dist = float(np.hypot(*dv)) or 1e-6
        sp = min(1.7 * v, max(0.7 * v, dist / max(0.3, tc - t)))
        base = math.atan2(dv[1], dv[0])
        nt = len(idx)
        abre = min(0.6, 0.15 + 0.04 * nt)
        for q, b in enumerate(idx):
            a = base + (-abre + 2 * abre * (q + 0.5) / nt if nt > 1 else 0.0)
            pos[b] = origen + np.array([math.cos(a), math.sin(a)]) * (1.2 * r + 2.1 * r * (q % 3))
            vel[b] = (sp * math.cos(a), sp * math.sin(a))
            turbo[b] = t + max(0.6, tc - t)

    e0 = _encuentros(d, 0.0)[0]                       # la primera bola arranca cerca del primer cruce: pasa algo YA
    c0 = centro_bolsa(e0[3])
    pos[0] = c0 * (0.45 + 0.3 * random.Random(d["semilla"]).random())
    dv0 = c0 - pos[0]
    vel[0] = dv0 / max(1e-6, float(np.hypot(*dv0))) * min(v, float(np.hypot(*dv0)) / max(0.4, e0[0]))
    turbo[0] = e0[0]
    presas = {}
    for f in range(F):
        for s_ in range(sub):
            t = (f * sub + s_) * dt_
            d["_t"] = t
            for (tc, i, j, ang) in _encuentros(d, t - dt_ - 1e-9, horizonte=dt_ * 1.5):
                key = (round(tc, 4), i, j)
                if tc > t or key in hecho:
                    continue
                hecho.add(key)
                if tc > d["segundos"] - 1.0:
                    continue
                dentro = np.nonzero(_dentro(_bolsa(d, i), pos[:n]) | _dentro(_bolsa(d, j), pos[:n]))[0]
                for k in (i, j):
                    inicio[k] = t
                    ev.append(dict(t=t, tipo="cierra", k=k, m=len(dentro)))
                presas[key] = (t, dentro, ang)
            prox = _encuentros(d, t, horizonte=0.9)
            if prox:                                        # imán suave hacia el próximo cruce
                c = centro_bolsa(prox[0][3])
                dd_ = c - pos[:n]
                dist_ = np.maximum(np.hypot(dd_[:, 0], dd_[:, 1]), 1e-6)
                m_ = dist_ < 0.6
                if m_.any():
                    vel[:n][m_] += (dd_[m_] / dist_[m_][:, None]) * 2.2 * dt_
            for key in list(presas):
                t0, dentro, ang = presas[key]
                _, i, j = key
                if t - t0 < d["t_cierra"]:
                    if len(dentro):
                        pos[dentro] += (centro_bolsa(ang) - pos[dentro]) * min(1.0, dt_ * 8)
                        vel[dentro] = 0
                    continue
                del presas[key]
                if not len(dentro):
                    continue
                fr = t / d["segundos"]
                mult = 3 if fr < 0.4 else 4 if fr < 0.6 else 6 if fr < 0.8 else 10
                limite = cap if fr >= 0.75 else int(4 + 120 * (fr / 0.75) ** 2.0)
                c = color_pinza[i]
                todas, nuevas = list(dentro), []
                for b in dentro:
                    for _ in range(mult - 1):
                        if n >= cap or n >= limite:
                            break
                        todas.append(n); nuevas.append(n); n += 1
                u = np.array([math.cos(ang), math.sin(ang)])
                origen = u * min(R - 3 * r, R - 0.005 + fu - d["brazo"] * 1.5)
                apunta(todas, origen, t)
                col[todas] = c
                recolor.append([f, c, [int(x) for x in dentro], (nuevas[0] if nuevas else n), n,
                                round(t0, 4), round(float(origen[0]), 4), round(float(origen[1]), 4)])
                ev.append(dict(t=t, tipo="duplica", k=i, m=len(dentro), nuevas=len(nuevas), x=float(origen[0]), y=float(origen[1])))
                color_pinza[i] = (c + K) % ncol if ncol > K else (c + 1) % ncol
                color_pinza[j] = color_pinza[i]
            P = pos[:n]
            V = vel[:n]
            P += V * dt_
            libres = np.ones(n, bool)
            for (_, dentro, _a) in presas.values():
                libres[dentro[dentro < n]] = False
            for k in range(K):
                sc = _cierre(d, t, inicio[k])
                for A, B in _brazos(d, k, sc):
                    AB = B - A
                    L2 = AB @ AB
                    uu = np.clip(((P - A) @ AB) / L2, 0, 1)
                    C = A + uu[:, None] * AB
                    D = P - C
                    dist = np.hypot(D[:, 0], D[:, 1])
                    lim = r + 0.012
                    m = (dist < lim) & libres
                    if m.any():
                        nr = D[m] / np.maximum(dist[m], 1e-9)[:, None]
                        P[m] = C[m] + nr * lim
                        vn = (V[m] * nr).sum(1)
                        V[m] -= (2 * np.minimum(vn, 0))[:, None] * nr
            rr = np.hypot(P[:, 0], P[:, 1])
            m = rr > R - r
            if m.any():
                nr = P[m] / rr[m][:, None]
                vn = (V[m] * nr).sum(1)
                V[m] -= (2 * np.maximum(vn, 0))[:, None] * nr
                P[m] = nr * (R - r)
            for pasada in range(3 if n > 1 else 0):          # (09-12) 3 pasadas: con 400 bolas una sola no las separa
                dx = P[:, None, :] - P[None, :, :]
                d2 = (dx ** 2).sum(2)
                ii, jj = np.nonzero(np.triu(d2 < (2 * r) ** 2, 1))
                ok_ = libres[ii] | libres[jj]
                ii, jj = ii[ok_], jj[ok_]
                if not len(ii):
                    break
                if True:
                    dd = P[ii] - P[jj]
                    dn = np.maximum(np.hypot(dd[:, 0], dd[:, 1]), 1e-9)
                    nn = dd / dn[:, None]
                    sep = ((2 * r - dn) / 2)[:, None] * nn * 0.9
                    np.add.at(P, ii, sep)
                    np.add.at(P, jj, -sep)
                    rv = ((V[ii] - V[jj]) * nn).sum(1)
                    q = (rv < 0) & (pasada == 0)
                    imp = (rv * q)[:, None] * nn
                    np.add.at(V, ii, -imp)
                    np.add.at(V, jj, imp)
            rr = np.hypot(P[:, 0], P[:, 1])
            m = rr > R - r
            if m.any():
                P[m] = P[m] / rr[m][:, None] * (R - r)
            sp = np.maximum(np.hypot(V[:, 0], V[:, 1]), 1e-9)
            vt = v * (1 - 0.72 * (n / cap) ** 1.3)
            ex = np.where(turbo[:n] > t, 0.0, 0.15)
            V *= ((vt / sp) ** ex)[:, None]
        if f % 2 == 0:
            claves.append(np.round(pos[:n] * 10000).astype(np.int16).ravel())
    cierres = [[e["t"], e["k"]] for e in ev if e["tipo"] == "cierra"]
    d["_t"] = 0.0
    return dict(claves=claves, recolor=recolor, ev=ev, n=n, cierres=cierres, F=F)



def _simula(d: dict) -> dict:
    if d.get("orbita"):
        return _simula_orbita(d)
    rng = np.random.default_rng(d["semilla"])
    fps, sub = d["fps"], d["sub"]
    dt_ = 1.0 / (fps * sub)
    R, r, v = d["R"], d["r"], d["v"]
    cap = d["tope"]
    pos = np.zeros((cap, 2))
    vel = np.zeros((cap, 2))
    col = np.zeros(cap, int)
    n = 1
    a0 = rng.uniform(0, 2 * math.pi)
    pos[0] = (0.15 * math.cos(a0), 0.15 * math.sin(a0))
    K0 = int(rng.integers(d["pinzas"]))                    # la primera bola sale hacia una pinza: arranca rápido
    obj = _bolsa(d, K0).mean(0)
    dv = obj - pos[0]
    vel[0] = dv / np.linalg.norm(dv) * v
    K = d["pinzas"]
    ncol = len(PALETAS[d["paleta"]])
    color_pinza = [(1 + k) % ncol for k in range(K)]
    inicio = [-99.0] * K                                  # cuándo empezó a cerrarse cada pinza
    presas = [np.array([], int) for _ in range(K)]
    turbo = np.zeros(cap)                                 # hasta cuándo va «disparada» cada bola tras una explosión
    ultima = [0.0] * K
    ult_global, turno_k, union_t = -1.0, K0, [0.0] * K
    bolsas = [_bolsa(d, k) for k in range(K)]
    dur = d["t_cierra"] + d["t_sujeta"] + d["t_abre"]
    prox = 0.6                                            # (ritmo) primer cierre
    F = int(round(d["segundos"] * fps))
    claves, recolor, ev = [], [], []
    for f in range(F):
        for s_ in range(sub):
            t = (f * sub + s_) * dt_
            if d.get("giro"):                            # (Pol 08-12) las pinzas giran: su bolsa se mueve con ellas
                d["_t"] = t
                bolsas = [_bolsa(d, k) for k in range(K)]
            # --- (Pol 08-12) RITMO: todas las pinzas a la vez, sin parar (tiki, tiki, tiki), giran 360° alrededor del aro
            if d.get("ritmo"):
                if t >= prox and t < d["segundos"] - 1.4:
                    # (Pol 09-12) ALTERNAS: en cada golpe cierra UNA pinza (la siguiente), nunca todas a la vez
                    quien = range(K) if not d.get("alterna") else [turno_k % K]
                    for k in quien:
                        inicio[k] = t
                        presas[k] = np.nonzero(_dentro(bolsas[k], pos[:n]))[0]
                        union_t[k] = t
                        ev.append(dict(t=t, tipo="cierra", k=k, m=len(presas[k])))
                    if d.get("alterna"):
                        turno_k += 1
                    ult_global = t
                    prox += d["golpe"] if d.get("alterna") else d["periodo"]
                ocupada = True
            else:
                # --- las pinzas deciden si cierran (si tienen alguna bola en la bolsa, o si llevan mucho sin cerrar)
                ocupada = any(0 <= t - inicio[j] < dur for j in range(K))
            if not ocupada and 0.5 < t < d["segundos"] - 2.4 and (t - ult_global >= d["intervalo"] or ult_global < 0):
                cand = []
                k = turno_k % K                          # (Pol 24-11) se cierran POR TURNOS: una, luego la otra
                ya = int(_dentro(bolsas[k], pos[:n]).sum())
                luego = int(_dentro(bolsas[k], pos[:n] + vel[:n] * 0.35).sum())
                if ya and luego:
                    cand.append((ya + luego, k))
                forzada = ult_global >= 0 and t - ult_global >= d["forzar"]
                if cand or forzada:
                    turno_k = k + 1
                    inicio[k] = t
                    ult_global = t
                    presas[k] = np.nonzero(_dentro(bolsas[k], pos[:n]))[0]
                    union_t[k] = t
                    ev.append(dict(t=t, tipo="cierra", k=k, m=len(presas[k])))
            # --- mientras se cierra (despacio), la pinza SUCCIONA las bolas cercanas y lo que entra se queda atrapado
            for k in range(K):
                u_ = t - inicio[k]
                if d["fuerza_succion"] > 0 and 0 <= u_ < d["t_cierra"] * 0.75:
                    cen = bolsas[k].mean(0)
                    dd_ = cen - pos[:n]
                    dist_ = np.maximum(np.hypot(dd_[:, 0], dd_[:, 1]), 1e-6)
                    m_ = dist_ < d["succion"]
                    if m_.any():
                        vel[:n][m_] += (dd_[m_] / dist_[m_][:, None]) * d["fuerza_succion"] * dt_
                if 0 <= u_ < d["t_cierra"] * 0.8:
                    otras = set()
                    for j in range(K):
                        if j != k:
                            otras |= set(presas[j].tolist())
                    hueco = _bolsa_actual(d, k, _cierre(d, t, inicio[k]))
                    nuevo = [i for i in np.nonzero(_dentro(hueco, pos[:n]))[0] if i not in otras and i not in set(presas[k].tolist())]
                    if nuevo:
                        presas[k] = np.concatenate([presas[k], np.array(nuevo, int)])
                        union_t[k] = t
            # --- (Pol 23-11) mientras se cierra, lo atrapado se aplasta hacia el centro del rombo; al cerrarse del todo
            #     ¡mini explosión!: salen por la punta las aplastadas y sus copias, disparadas hacia dentro del círculo
            for k in range(K):
                if inicio[k] < 0 or not len(presas[k]):
                    continue
                u_ = t - inicio[k]
                if 0 <= u_ < d["t_cierra"]:
                    cen = bolsas[k].mean(0)
                    pos[presas[k]] += (cen - pos[presas[k]]) * min(1.0, dt_ * 6)
                    vel[presas[k]] = 0
                if abs(u_ - d["t_cierra"]) < dt_ / 2:
                    atrapadas = presas[k]
                    c = color_pinza[k]
                    nuevas = []
                    fr = t / d["segundos"]                                       # (Pol 24-11) pocas bolas hasta el final
                    mult = 4 if fr < 0.5 else 5 if fr < 0.7 else 8 if fr < 0.85 else 14
                    if d.get("ritmo"):                                           # cierra mucho más a menudo: duplica menos
                        mult = 2 if fr < 0.55 else 3 if fr < 0.75 else 5 if fr < 0.88 else 9
                    origen = _punta(d, k)
                    th = _th(d, k)
                    haciadentro = math.atan2(-math.sin(th), -math.cos(th))
                    todas = list(atrapadas)
                    limite = cap
                    if d.get("alterna") and fr < 0.75:            # (Pol 09-12) con el ritmo alterno las bolas acertan
                        limite = int(2 + 80 * (fr / 0.75) ** 2.2)  # siempre: pocas hasta el final y luego la explosión
                    for i in atrapadas:
                        for _ in range(mult - 1):
                            if n >= cap or n >= limite:
                                break
                            todas.append(n)
                            nuevas.append(n)
                            n += 1
                    nt = len(todas)
                    if d.get("alterna"):                              # (Pol 09-12) apunta a donde ESTARÁ la siguiente
                        sp_m = v * 1.45                               # cuando le toque cerrar (las pinzas giran): la
                        for m_ in range(5):                           # primera vez que las bolas llegan a tiempo
                            tc_ = t + d["golpe"] * (1 + K * m_)
                            d["_t"] = tc_
                            sig = _bolsa(d, (k + 1) % K).mean(0) - origen
                            if t + float(np.hypot(*sig)) / sp_m <= tc_ + 0.3:
                                break
                        d["_t"] = t
                    else:
                        sig = bolsas[(k + 1) % K].mean(0) - origen    # (Pol 24-11) el abanico apunta a la SIGUIENTE pinza:
                    haciadentro = math.atan2(sig[1], sig[0])          # las bolas viajan hacia ella y esa es la que se cierra
                    if d.get("alterna"):
                        haciadentro = math.atan2(sig[1], sig[0])
                    abre = min(0.75, 0.25 + 0.05 * nt)
                    for j, i in enumerate(todas):     # abanico ordenado: cada bola sale en su dirección, se ve clara
                        ang = haciadentro + (-abre + 2 * abre * (j + 0.5) / nt if nt > 1 else 0.0)
                        sp = v * (1.35 + 0.25 * (j % 3) / 2)
                        pos[i] = origen + np.array([math.cos(ang), math.sin(ang)]) * (1.2 * r + 2.1 * r * (j % 3))
                        vel[i] = (sp * math.cos(ang), sp * math.sin(ang))
                        turbo[i] = t + 0.9
                    if len(atrapadas):
                        col[todas] = c
                        recolor.append([f, c, [int(x) for x in atrapadas], (nuevas[0] if nuevas else n), n,
                                        round(min(max(inicio[k], union_t[k]), t - 0.35), 4), round(float(origen[0]), 4), round(float(origen[1]), 4)])
                        ev.append(dict(t=t, tipo="duplica", k=k, m=len(atrapadas), nuevas=len(nuevas),
                                       x=float(origen[0]), y=float(origen[1])))
                        ultima[k] = t
                    presas[k] = np.array([], int)
                    color_pinza[k] = (c + K) % ncol if ncol > K else (c + 1) % ncol
            P = pos[:n]
            V = vel[:n]
            P += V * dt_
            libres = np.ones(n, bool)                         # las que se están aplastando no chocan con nada
            for k in range(K):
                if len(presas[k]):
                    libres[presas[k][presas[k] < n]] = False
            # --- brazos de las pinzas (sólidos: las bolas no los atraviesan)
            for k in range(K):
                sc = _cierre(d, t, inicio[k])
                for A, B in _brazos(d, k, sc):
                    AB = B - A
                    L2 = AB @ AB
                    u = np.clip(((P - A) @ AB) / L2, 0, 1)
                    C = A + u[:, None] * AB
                    D = P - C
                    dist = np.hypot(D[:, 0], D[:, 1])
                    lim = r + 0.012
                    m = (dist < lim) & libres
                    if m.any():
                        nr = D[m] / np.maximum(dist[m], 1e-9)[:, None]
                        P[m] = C[m] + nr * lim
                        vn = (V[m] * nr).sum(1)
                        V[m] -= (2 * np.minimum(vn, 0))[:, None] * nr
            # --- aro
            rr = np.hypot(P[:, 0], P[:, 1])
            m = rr > R - r
            if m.any():
                nr = P[m] / rr[m][:, None]
                vn = (V[m] * nr).sum(1)
                V[m] -= (2 * np.maximum(vn, 0))[:, None] * nr
                P[m] = nr * (R - r)
            # --- choques entre bolas (elásticos) + separación
            if n > 1:
                dx = P[:, None, :] - P[None, :, :]
                d2 = (dx ** 2).sum(2)
                ii, jj = np.nonzero(np.triu(d2 < (2 * r) ** 2, 1))
                ok_ = libres[ii] & libres[jj]
                ii, jj = ii[ok_], jj[ok_]
                if len(ii):
                    dd = P[ii] - P[jj]
                    dn = np.maximum(np.hypot(dd[:, 0], dd[:, 1]), 1e-9)
                    nn = dd / dn[:, None]
                    sep = ((2 * r - dn) / 2)[:, None] * nn * 0.9
                    np.add.at(P, ii, sep)
                    np.add.at(P, jj, -sep)
                    rv = ((V[ii] - V[jj]) * nn).sum(1)
                    q = rv < 0
                    imp = (rv * q)[:, None] * nn
                    np.add.at(V, ii, -imp)
                    np.add.at(V, jj, imp)
            # --- y al final otra vez el aro (el empujón entre bolas no puede sacar a ninguna)
            rr = np.hypot(P[:, 0], P[:, 1])
            m = rr > R - r
            if m.any():
                P[m] = P[m] / rr[m][:, None] * (R - r)
            # --- todas a la misma velocidad (vivas pero sin explotar)
            sp = np.maximum(np.hypot(V[:, 0], V[:, 1]), 1e-9)
            vt = v * (1 - 0.72 * (n / cap) ** 1.3)              # cuanto más lleno, más despacio: se ven las manchas de color
            ex = np.where(turbo[:n] > t, 0.012, 0.15)           # tras la explosión frenan poco a poco
            V *= ((vt / sp) ** ex)[:, None]
        if f % 2 == 0:
            claves.append(np.round(pos[:n] * 10000).astype(np.int16).ravel())
    cierres = [[e["t"], e["k"]] for e in ev if e["tipo"] == "cierra"]
    d["_t"] = 0.0
    return dict(claves=claves, recolor=recolor, ev=ev, n=n, cierres=cierres, F=F)


def plan(d: dict, log=print) -> dict:
    sim = _simula(d)
    d["_sim"] = sim
    cuantas = [len(c) // 2 for c in sim["claves"]]
    blob = np.concatenate(sim["claves"]).astype("<i2").tobytes()
    return dict(fps=d["fps"], frames=int(round(d["segundos"] * d["fps"])), segundos=d["segundos"], estilo="pinzas",
                R=d["R"], r=d["r"], colores=PALETAS[d["paleta"]], cuantas=cuantas, pos=base64.b64encode(blob).decode(),
                paso_claves=2, recolor=sim["recolor"], pinzas=d["pinzas"], brazo=d["brazo"],
                angulos=DISPOSICIONES[d["pinzas"]], giro=d.get("giro", 0.0), giros=d.get("giros"), fuera=d.get("fuera", 0.0), cierres=sim["cierres"], t_cierra=d["t_cierra"], t_sujeta=d["t_sujeta"],
                t_abre=d["t_abre"], max_bolas=sim["n"], fondo=FONDOS.get(d.get("fondo", "negro"), "#000000"))


# ============================================================ sonido
def eventos(d: dict, pl: dict) -> list[dict]:
    raiz, grados = ESCALAS[d["escala"]]
    notas = [raiz + 12 * (i // len(grados)) + grados[i % len(grados)] for i in range(10)]
    ev, k = [], 0
    for e in d["_sim"]["ev"]:
        pan = 0.0 if e["tipo"] == "cierra" else max(-0.7, min(0.7, e["x"] * 0.6))
        if e["tipo"] == "cierra":
            w_ = pl["giros"][e["k"]] if pl.get("giros") else pl.get("giro", 0.0)
            lado = 0.6 * math.cos(pl["angulos"][e["k"]] + w_ * e["t"])
            ev.append(dict(t=e["t"], tipo="clunk", midi=raiz - 12, pan=lado, gain=1.0))
            if e.get("m"):
                ev.append(dict(t=e["t"] + 0.02, tipo="aplasta", midi=0, m=e["m"], pan=lado, gain=1.0))
        else:
            m = e["m"]
            ev.append(dict(t=e["t"], tipo="crujido", midi=notas[k % len(notas)], m=m, pan=pan,
                           gain=min(1.0, 0.45 + 0.12 * math.log2(1 + m))))
            ev.append(dict(t=e["t"] + 0.005, tipo="nota", midi=notas[k % len(notas)], pan=pan, gain=0.7))
            ev.append(dict(t=e["t"], tipo="boom", midi=raiz - 24, pan=pan, gain=min(1.0, 0.55 + 0.1 * math.log2(1 + m))))
            k += 1
    return sorted(ev, key=lambda e: e["t"])


def _clunk(midi: float, rng) -> np.ndarray:
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = SB.midi_hz(midi) * (1 + 0.6 * np.exp(-t / 0.02))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.09)
    s += 0.35 * SB.ruido_filtrado(n, rng, 150, 1400) * np.exp(-t / 0.012)          # el «clac» metálico, apagado
    return s / np.abs(s).max()


def _pop(rng) -> np.ndarray:
    """un «pop» blandito de bola (como burbuja de plástico): grave-medio, sin agudos"""
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    f0 = rng.uniform(260, 620)
    f = f0 * (1 + 0.5 * np.exp(-t / 0.006))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.012)
    s += 0.25 * SB.ruido_filtrado(n, rng, 200, 2400) * np.exp(-t / 0.004)
    return s / np.abs(s).max()


def _aplasta(rng, dur: float) -> np.ndarray:
    """el «crrrr» de las bolas apretándose mientras la pinza se cierra (grave, apagado)"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.minimum(1, t / (dur * 0.7)) * np.exp(-np.maximum(0, t - dur * 0.7) / 0.03)
    s = SB.ruido_filtrado(n, rng, 120, 1300) * env * (1 + 0.8 * (rng.random(n) < 0.004))
    return s / (np.abs(s).max() + 1e-9)


def _boom(midi: float, rng) -> np.ndarray:
    """mini explosión: golpe grave redondo + soplo corto (nada agudo)"""
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    f = SB.midi_hz(midi) * (1 + 1.2 * np.exp(-t / 0.03))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.16)
    s += 0.45 * SB.ruido_filtrado(n, rng, 80, 1800) * np.exp(-t / 0.06)
    return s / np.abs(s).max()


def _marimba_grave(midi: float) -> np.ndarray:
    f = SB.midi_hz(midi)
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.55) + 0.25 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / 0.08)
         + 0.35 * np.sin(2 * np.pi * f * 0.5 * t) * np.exp(-t / 0.35))
    a = int(0.003 * SR)
    s[:a] *= np.linspace(0, 1, a)
    return s / np.abs(s).max()


def sintetiza(d: dict, ev: list[dict], segundos: float) -> np.ndarray:
    n = int(round(segundos * SR))
    seco = np.zeros((n, 2))
    rng = np.random.default_rng(d["semilla"])
    pops = [_pop(rng) for _ in range(24)]
    for e in ev:
        if e["tipo"] == "clunk":
            SB.mezcla_en(seco, _clunk(e["midi"], rng), e["t"], e["pan"], 0.55)
        elif e["tipo"] == "aplasta":
            SB.mezcla_en(seco, _aplasta(rng, d["t_cierra"]), e["t"], e["pan"], 0.22 * min(1.0, 0.5 + 0.1 * e["m"]))
        elif e["tipo"] == "boom":
            SB.mezcla_en(seco, _boom(e["midi"], rng), e["t"], e["pan"], 0.6 * e["gain"])
        elif e["tipo"] == "nota":
            SB.mezcla_en(seco, _marimba_grave(e["midi"]), e["t"], e["pan"], 0.42 * e["gain"])
        elif e["tipo"] == "crujido":                        # tantos pops como bolas duplicadas, más largo si son más
            m = max(1, e["m"])
            largo = min(0.55, 0.06 + 0.035 * math.sqrt(m) * 3)
            for j in range(min(m * 2, 160)):
                tt = e["t"] + largo * (rng.random() ** 1.6)
                SB.mezcla_en(seco, pops[int(rng.integers(len(pops)))], tt, e["pan"] + rng.uniform(-0.25, 0.25),
                             0.16 * e["gain"] / math.sqrt(1 + j * 0.02))
    # pasa-bajos suave: nada chillón (Pol: «no tan agudos»)
    for c in (0, 1):
        sp = np.fft.rfft(seco[:, c])
        fr = np.fft.rfftfreq(n, 1 / SR)
        sp *= 1 / (1 + (fr / 3800) ** 4)
        seco[:, c] = np.fft.irfft(sp, n)
    return SB.acaba(seco, d["semilla"], d["reverb"], d["volumen"], ir_seg=1.8, fade=0.8)


# ============================================================ control
def revisa(d: dict, pl: dict, ev: list[dict], mix: np.ndarray) -> list[str]:
    sim = d.pop("_sim", None)
    fallos = []
    if np.abs(mix).max() > 0.95:
        fallos.append("el audio satura")
    dup = [e for e in sim["ev"] if e["tipo"] == "duplica"]
    gusto = d.get("_intento", 0) < 5                     # (Pol 08-12) los controles de gusto no pueden dejar el día sin vídeo
    if (not dup or dup[0]["t"] > 3.5) and gusto:
        fallos.append("la primera duplicación llega tarde (más de 3,5 s sin nada)")
    if sim["n"] < (110 if gusto else 60):
        fallos.append(f"solo llegan a {sim['n']} bolas (el final tiene que ser una explosión de bolas)")
    n60 = 1 + sum(e["nuevas"] for e in dup if e["t"] < 0.6 * d["segundos"])
    # (Pol 08-12) muchas bolas pronto NO es un error: se prefiere que exploten al final (los 5 primeros intentos lo
    # piden), pero si no sale, el vídeo vale igual. Nunca más un Satisfy sin hacer por esto.
    if n60 > 0.3 * sim["n"] and d.get("_intento", 0) < 5:
        fallos.append(f"a los {0.6 * d['segundos']:.0f} s ya hay {n60} bolas: tienen que ser pocas hasta el final")
    if len(dup) < 5 and gusto:
        fallos.append(f"solo {len(dup)} cierres con bolas dentro")
    ts = [e["t"] for e in sim["ev"] if e["tipo"] == "cierra"]
    huecos = np.diff([0.0] + ts + [d["segundos"]])
    if (huecos[1:] > 4.8).any() and gusto:
        fallos.append(f"hueco de {huecos.max():.1f} s sin que pase nada")
    # coherencia: ninguna bola fuera del círculo ni metida dentro de un brazo (se mira en las claves)
    R, r = d["R"], d["r"]
    for kf in range(0, len(sim["claves"]), 15):
        P = sim["claves"][kf].reshape(-1, 2) / 10000
        if (np.hypot(P[:, 0], P[:, 1]) > R - r + 0.01).any():
            fallos.append(f"una bola se sale del círculo ({kf * 2 / d['fps']:.1f} s)")
            break
    # bolas muy metidas unas en otras (se ve feo): como mucho un 3 %
    P = sim["claves"][-1].reshape(-1, 2) / 10000
    dd = np.hypot(*(P[:, None] - P[None]).transpose(2, 0, 1))
    np.fill_diagonal(dd, 9)
    if (dd.min(1) < 1.2 * r).mean() > 0.03:
        fallos.append("demasiadas bolas solapadas al final")
    return fallos


TITULOS = ("Cada vez que la pinza se cierra… se DUPLICAN 🤯", "De 1 bola a cientos 🔴🔵🟢", "¿Qué color se queda el círculo?",
           "La pinza que multiplica bolas 😮‍💨")


def publicacion(d: dict, pl: dict) -> str:
    rng = random.Random(d["slug"])
    desc = ("Empieza con una sola bola. Las pinzas dan vueltas en sentidos contrarios: cada vez que se cruzan y atrapan bolas, explotan y se duplican. "
            "🎧 Mejor con cascos.")
    return f"{rng.choice(TITULOS)}\n\n{desc}\n\n#satisfying #asmr #oddlysatisfying #satisfyingvideo #shorts\n"


def resumen(d: dict, pl: dict, ev: list[dict]) -> str:
    return (f"{pl['max_bolas']} bolas · {d['pinzas']} pinzas · {len(pl['cierres'])} cierres · "
            f"{sum(1 for e in ev if e['tipo'] == 'crujido')} duplicaciones · paleta {d['paleta']} · escala {d['escala']}")
