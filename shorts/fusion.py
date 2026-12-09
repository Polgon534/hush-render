"""FUSIÓN DE ESCUDOS — Hush Satisfy Lab (Pol 09-12, como su vídeo de referencia «Will the ball merge into final form?»).

Un círculo grande con un TUBO arriba. Por el tubo caen, uno a uno, escudos del equipo más «pequeño» de la cadena. Cuando
dos escudos IGUALES se tocan, se FUSIONAN en el siguiente equipo de la cadena (más grande), como el juego de las frutas,
hasta formar el equipo FINAL (Real Madrid, Barça, City…), que sale enorme con una explosión de luz.

Cada fusión suena con el «SIUUU» de Cristiano (motor3d/public/satisfy/siu.wav, lo pone Pol): los primeros, rápidos y
agudos; cuanto más grande es el equipo, más lento y grave (cámara lenta). Debajo, música sin copyright
(shorts/musica_satisfy.py). Cada noche cambian: la cadena de equipos y el final, cuántos niveles, la gravedad, el rebote,
cómo salen del tubo, los colores del aro y la música. Determinista: misma fecha → mismo vídeo.

La física (círculos con gravedad, rebote, rozamiento y una pizca de imán entre escudos iguales para que siempre
acabe) se simula AQUÍ; Remotion (Satisfy2D.tsx, «fusion») solo pinta lo que dice el plan.
"""
from __future__ import annotations

import base64
import datetime as dt
import math
import random
import subprocess
from pathlib import Path

import numpy as np

from . import particulas as PF
from . import satisfy_base as SB

SR = SB.SR
MECANISMO = "fusion"
NOMBRE = "Fusión de escudos"
COMPOSICION = "Satisfy2D"
RECORTA_FINAL = False

ESCUDOS_DIR = PF.MOTOR3D / "public" / "satisfy" / "escudos"
SIU = PF.MOTOR3D / "public" / "satisfy" / "siu.wav"

# de menos a más «grande» (el final siempre es el último de la cadena)
EQUIPOS = {   # id: (nombre en pantalla, color del borde)
    "porto": ("OPORTO", "#00428C"), "benfica": ("BENFICA", "#E83030"), "napoli": ("NÁPOLES", "#12A0D7"),
    "leverkusen": ("LEVERKUSEN", "#E32221"), "tottenham": ("TOTTENHAM", "#132257"), "atletico": ("ATLÉTICO", "#CB3524"),
    "dortmund": ("DORTMUND", "#FDE100"), "juventus": ("JUVENTUS", "#111111"), "inter": ("INTER", "#0068A8"),
    "milan": ("MILAN", "#FB090B"), "chelsea": ("CHELSEA", "#034694"), "arsenal": ("ARSENAL", "#EF0107"),
    "psg": ("PSG", "#004170"), "man-united": ("MAN UNITED", "#DA291C"), "liverpool": ("LIVERPOOL", "#C8102E"),
    "bayern": ("BAYERN", "#DC052D"), "man-city": ("MAN CITY", "#6CABDD"), "barcelona": ("BARÇA", "#A50044"),
    "real-madrid": ("REAL MADRID", "#FEBE10"),
}
ORDEN = list(EQUIPOS)
FINALES = ["real-madrid", "barcelona", "real-madrid", "barcelona", "real-madrid", "barcelona", "man-city", "bayern",
           "real-madrid", "barcelona", "psg", "liverpool"]
AROS = {   # colores del aro (degradado alrededor) y tinte del fondo
    "arcoiris": (["#ff3b6b", "#ffb13b", "#f7ff3b", "#3bff8a", "#3bd2ff", "#7b3bff", "#ff3bd5"], "#000000"),
    "oro": (["#ffd36b", "#fff3c4", "#ffb000", "#fff3c4"], "#07050a"),
    "neon": (["#00f0ff", "#ff00e5", "#00f0ff", "#7a00ff"], "#02010a"),
    "fuego": (["#ff2a00", "#ffae00", "#ff2a00", "#ffd000"], "#0a0302"),
    "hielo": (["#9ee7ff", "#ffffff", "#5ab8ff", "#ffffff"], "#02060c"),
    "esmeralda": (["#00ff9c", "#00b3ff", "#b6ff00", "#00ff9c"], "#010805"),
}

W, H = 1080, 1920
CX, CY, RC = 540.0, 1060.0, 470.0           # el círculo
YT0 = 420.0                                 # (Pol 09-12) arriba del tubo: los escudos aparecen AQUÍ y bajan enteros
FPS, SUB = 60, 8

DEFECTO = dict(niveles=8, r0=33.0, crece=1.27, g=2200.0, rebote=0.42, roce=0.02, cada=0.30, iman=1300.0,
               salida=140.0, volumen=1.0, reverb=0.18, cama=False)


def disenar(fecha: dt.date, overrides: dict | None = None, historial: list[dict] | None = None, turno: int = 1) -> dict:
    rng = random.Random(f"fusion-{fecha.isoformat()}-{turno}")
    d = dict(DEFECTO)
    hist = historial or []
    usados = {h.get("cadena") for h in hist}
    ult_final = next((h.get("final") for h in reversed(hist) if h.get("final")), None)
    for _ in range(300):
        final = FINALES[(fecha.toordinal() + rng.randrange(3)) % len(FINALES)]
        if final == ult_final and rng.random() < 0.8:
            continue
        niveles = rng.choice([7, 8, 8])
        pool = [e for e in ORDEN[:ORDEN.index(final)] if e not in ("real-madrid", "barcelona")]
        if final == "barcelona" and rng.random() < 0.7:     # el clásico: el Madrid justo antes del Barça (y al revés)
            fijo = ["real-madrid"]
        elif final == "real-madrid" and rng.random() < 0.7:
            fijo = ["barcelona"]
        else:
            fijo = []
        resto = [e for e in pool if e not in fijo]
        elegidos = rng.sample(resto, niveles - 1 - len(fijo))
        cadena = sorted(elegidos, key=ORDEN.index) + fijo + [final]
        if "-".join(cadena) not in usados:
            break
    aro = rng.choice([a for a in AROS if a != (hist[-1].get("aro") if hist else None)])
    d.update(fecha=fecha.isoformat(), mecanismo=MECANISMO, cadena=cadena, final=final, niveles=len(cadena), aro=aro,
             g=rng.choice([520.0, 640.0, 780.0]), rebote=rng.choice([0.5, 0.6, 0.7]),      # (Pol 09-12) gravedad de LUNA
             cada=rng.choice([0.22, 0.24, 0.26]), salida=rng.choice([90.0, 160.0, 240.0]),
             modo_salida=rng.choice(["azar", "vaiven", "alterno"]), semilla=rng.randrange(1 << 30))
    for k, v in (overrides or {}).items():
        if v is not None:
            d[k] = v
    d["slug"] = f"satisfy-{d['fecha']}-fusion-{d['final']}"
    return d


def _radios(d: dict) -> list[float]:
    r = [d["r0"] * d["crece"] ** k for k in range(d["niveles"])]
    r[-1] = r[-2] * 1.75                         # el final, ENORME
    return r


# ====================================================================== simulación
def _simula(d: dict, semilla: int, max_seg: float = 62.0) -> dict:
    rng = random.Random(semilla)
    N = d["niveles"]
    RAD = _radios(d)
    dt_ = 1.0 / (FPS * SUB)
    g, e_, roce, iman = d["g"], d["rebote"], d["roce"], d["iman"]
    top = CY - RC
    TW = RAD[0] + 12                         # media anchura del tubo (igual que en Satisfy2D.tsx)
    # cuerpos (listas paralelas; arrays por paso)
    P = np.zeros((0, 2)); V = np.zeros((0, 2)); L = np.zeros(0, int); Rr = np.zeros(0); A = np.zeros(0); Wg = np.zeros(0)
    ids = np.zeros(0, int); nac = np.zeros(0); salio = np.zeros(0, bool); kick_por_id = []
    sig_id = 0
    cuadros = []
    ev = []
    t_spawn, n_spawn = 0.6, 0
    t_final = None
    nivel_max = 0
    k_salida = 0
    F_max = int(max_seg * FPS)
    for f in range(F_max):
        for s in range(SUB):
            t = (f * SUB + s) * dt_
            # --- sale un escudo del tubo
            if t_final is None and t >= t_spawn:
                r0 = RAD[0]
                pos = np.array([CX, YT0 + r0 + 2])
                libre = not len(P) or (np.hypot(*(P - pos).T) > Rr + r0 + 2).all()
                if libre:
                    if d["modo_salida"] == "vaiven":
                        vx = d["salida"] * math.sin(n_spawn * 0.9)
                    elif d["modo_salida"] == "alterno":
                        vx = d["salida"] * (1 if n_spawn % 2 else -1) * rng.uniform(0.5, 1.0)
                    else:
                        vx = rng.uniform(-d["salida"], d["salida"])
                    P = np.vstack([P, pos + [rng.uniform(-2, 2), 0]]); V = np.vstack([V, [0.0, 120.0]])
                    kick_por_id.append(vx)
                    L = np.append(L, 0); Rr = np.append(Rr, r0); A = np.append(A, rng.uniform(-0.3, 0.3)); Wg = np.append(Wg, 0.0)
                    ids = np.append(ids, sig_id); nac = np.append(nac, t); sig_id += 1
                    salio = np.append(salio, False)
                    ev.append(dict(t=t, tipo="cae", x=float(pos[0]), n=n_spawn))
                    n_spawn += 1
                    t_spawn = t + d["cada"]
                    k_salida += 1
                else:
                    t_spawn = t + 0.05
            n = len(P)
            if not n:
                continue
            # radio que crece tras fusionarse (0,14 s, con un pelín de rebote)
            objetivo = np.array([RAD[l] for l in L])
            edad = t - nac
            fac = np.clip(edad / 0.14, 0, 1)
            Rr = np.where(fac < 1, objetivo * (0.78 + 0.22 * fac + 0.12 * np.sin(np.pi * fac)), objetivo)
            V[:, 1] += g * dt_
            # imán suave entre iguales (que siempre acabe)
            if n > 1 and iman > 0:
                D = P[None, :, :] - P[:, None, :]
                dist = np.hypot(D[..., 0], D[..., 1]) + 1e-9
                mismo = (L[:, None] == L[None, :]) & (dist < (Rr[:, None] + Rr[None, :]) * 2.4) & ~np.eye(n, dtype=bool)
                mismo &= salio[:, None] & salio[None, :]
                if t_final is None and mismo.any():
                    acc = (D / dist[..., None]) * mismo[..., None]
                    V += iman * acc.sum(1) * dt_
            V *= 0.9993
            P += V * dt_
            A += Wg * dt_
            # el TUBO: mientras un escudo está dentro, baja recto entre las dos paredes; al salir, su empujón lateral
            tubo = P[:, 1] < top + Rr
            if tubo.any():
                lo, hi = CX - TW + Rr, CX + TW - Rr
                P[:, 0] = np.where(tubo, np.clip(P[:, 0], lo, hi), P[:, 0])
                V[:, 0] = np.where(tubo, 0.0, V[:, 0])
            nuevos = (~salio) & ~tubo
            for i in np.nonzero(nuevos)[0]:
                salio[i] = True
                kk = int(ids[i])
                if kk < len(kick_por_id):
                    V[i, 0] += kick_por_id[kk]
            # pared del círculo (menos en la boca del tubo)
            Dc = P - [CX, CY]
            dc = np.hypot(Dc[:, 0], Dc[:, 1]) + 1e-9
            fuera = dc + Rr - RC
            fuera[(np.abs(P[:, 0] - CX) < TW) & (P[:, 1] < CY - RC * 0.8)] = -1
            m = fuera > 0
            if m.any():
                nn = Dc[m] / dc[m, None]
                P[m] -= nn * fuera[m, None]
                vn = (V[m] * nn).sum(1)
                vt = V[m] - vn[:, None] * nn
                golpe = vn > 0
                Vm = V[m]
                Vm[golpe] -= ((1 + e_) * vn[golpe])[:, None] * nn[golpe]
                Vm -= roce * vt
                V[m] = Vm
                tang = nn[:, 0] * Vm[:, 1] - nn[:, 1] * Vm[:, 0]
                Wg[m] += (-tang / Rr[m] - Wg[m]) * 0.25
                for i, vv in zip(np.nonzero(m)[0][golpe], vn[golpe]):
                    if vv > 420:
                        ev.append(dict(t=t, tipo="bote", x=float(P[i, 0]), v=float(vv), l=int(L[i])))
            # choques entre escudos (2 pasadas)
            fusion = None
            for _pas in range(2):
                if n < 2:
                    break
                D = P[None, :, :] - P[:, None, :]
                dist = np.hypot(D[..., 0], D[..., 1]) + 1e-9
                sol = (Rr[:, None] + Rr[None, :]) - dist
                iu = np.triu_indices(n, 1)
                over = sol[iu]
                k = over > 0
                if not k.any():
                    break
                I, J = iu[0][k], iu[1][k]
                ov = over[k]
                nn = D[I, J] / dist[I, J][:, None]        # de I hacia J
                if t_final is None and fusion is None:
                    igual = L[I] == L[J]
                    jov = (t - nac[I] > 0.05) & (t - nac[J] > 0.05) & salio[I] & salio[J]   # nunca dentro del tubo
                    c = np.nonzero(igual & jov)[0]
                    if len(c):
                        q = c[np.argmax(L[I][c])]
                        fusion = (int(I[q]), int(J[q]))
                mI, mJ = Rr[I] ** 2, Rr[J] ** 2
                tot = mI + mJ
                corr = (ov * 0.9)[:, None] * nn
                np.add.at(P, I, -corr * (mJ / tot)[:, None])
                np.add.at(P, J, corr * (mI / tot)[:, None])
                if _pas == 0:
                    rel = V[J] - V[I]
                    vn = (rel * nn).sum(1)
                    ac = vn < 0
                    if ac.any():
                        jimp = -(1 + e_ * 0.7) * vn[ac] / (1 / mI[ac] + 1 / mJ[ac])
                        np.add.at(V, I[ac], -(jimp / mI[ac])[:, None] * nn[ac])
                        np.add.at(V, J[ac], (jimp / mJ[ac])[:, None] * nn[ac])
                        fuertes = np.nonzero(-vn[ac] > 520)[0]
                        for q in fuertes[:2]:
                            ii = I[ac][q]
                            ev.append(dict(t=t, tipo="choque", x=float(P[ii, 0]), v=float(-vn[ac][q]), l=int(L[ii])))
                    tg = np.stack([-nn[:, 1], nn[:, 0]], 1)
                    vt = (rel * tg).sum(1)
                    np.add.at(Wg, I, (vt / Rr[I] - Wg[I]) * 0.05)
                    np.add.at(Wg, J, (-vt / Rr[J] - Wg[J]) * 0.05)
            Wg *= 0.998
            # fusión (una por paso como mucho)
            if fusion is not None:
                i, j = fusion
                lv = int(L[i]) + 1
                mi, mj = Rr[i] ** 2, Rr[j] ** 2
                pos = (P[i] * mi + P[j] * mj) / (mi + mj)
                vel = (V[i] * mi + V[j] * mj) / (mi + mj) * 0.6
                keep = np.ones(len(P), bool); keep[[i, j]] = False
                P, V, L, Rr, A, Wg, ids, nac, salio = P[keep], V[keep], L[keep], Rr[keep], A[keep], Wg[keep], ids[keep], nac[keep], salio[keep]
                P = np.vstack([P, pos]); V = np.vstack([V, vel]); L = np.append(L, lv); Rr = np.append(Rr, RAD[lv] * 0.78)
                A = np.append(A, 0.0); Wg = np.append(Wg, 0.0); ids = np.append(ids, sig_id); nac = np.append(nac, t)
                salio = np.append(salio, True); kick_por_id.append(0.0)
                sig_id += 1
                nivel_max = max(nivel_max, lv)
                ev.append(dict(t=t, tipo="fusion", l=lv, x=float(pos[0]), y=float(pos[1]), id=sig_id - 1))
                if lv == N - 1:
                    t_final = t
        # cuadro
        cuadros.append((ids.copy(), L.copy(), P.copy(), A.copy(), Rr.copy()))
        if t_final is not None and (f + 1) / FPS > t_final + 3.4:
            break
        if len(P) and ((P[:, 1] < top) & ((f + 1) / FPS - nac > 6.0)).any():
            return dict(ok=False, motivo="se llena hasta el tubo", ev=ev, cuadros=cuadros, t_final=None, n_caen=n_spawn)
    return dict(ok=t_final is not None, motivo=None if t_final else "no llega al final", ev=ev, cuadros=cuadros,
                t_final=t_final, n_caen=n_spawn, nivel_max=nivel_max)


def _empaqueta(cuadros) -> tuple[str, list[int]]:
    filas, cuantos = [], []
    for ids, L, P, A, Rr in cuadros:
        cuantos.append(len(ids))
        for k in range(len(ids)):
            filas += [int(ids[k]) % 32000, int(L[k]), int(round(P[k, 0] * 4)), int(round(P[k, 1] * 4)),
                      int(round(((A[k] + math.pi) % (2 * math.pi) - math.pi) * 5000)), int(round(Rr[k] * 8))]
    arr = np.array(filas, dtype="<i2")
    return base64.b64encode(arr.tobytes()).decode(), cuantos


def plan(d: dict, log=print) -> dict:
    rng = random.Random(d["semilla"])
    mejor = None
    for intento in range(14):
        sem = rng.randrange(1 << 30)
        sim = _simula(d, sem)
        dur = (sim["t_final"] or 99) + 3.4
        ok = sim["ok"] and 36 <= dur <= 56
        log(f"  simulación {intento + 1}: {'OK' if ok else (sim['motivo'] or 'duración')} · {sim['n_caen']} escudos · "
            f"final a los {sim['t_final'] or 0:.1f} s")
        if ok:
            mejor = sim
            break
        if mejor is None or (sim["ok"] and not mejor["ok"]):
            mejor = sim
    sim = mejor
    d["_sim"] = sim
    pos, cuantos = _empaqueta(sim["cuadros"])
    segundos = round(len(sim["cuadros"]) / FPS, 3)
    fus = [dict(t=round(e["t"], 4), l=e["l"], x=round(e["x"], 1), y=round(e["y"], 1), id=e["id"]) for e in sim["ev"] if e["tipo"] == "fusion"]
    caidas = [round(e["t"], 4) for e in sim["ev"] if e["tipo"] == "cae"]
    colores, fondo = AROS[d["aro"]]
    return dict(fps=FPS, frames=len(sim["cuadros"]), segundos=segundos, estilo="fusion", pos=pos, cuantos=cuantos,
                cadena=d["cadena"], nombres=[EQUIPOS[e][0] for e in d["cadena"]], bordes=[EQUIPOS[e][1] for e in d["cadena"]],
                radios=[round(r, 2) for r in _radios(d)], centro=[CX, CY, RC], yt0=YT0, fusiones=fus, caidas=caidas,
                t_final=round(sim["t_final"] or segundos, 4), aro=colores, fondo=fondo, total_caen=2 ** (d["niveles"] - 1),
                cada=d["cada"])


# ====================================================================== sonido
def _siu(rng) -> np.ndarray:
    """el «SIUUU»: el audio de Pol (motor3d/public/satisfy/siu.wav). Si no está, uno sintético de prueba."""
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(SIU), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                           capture_output=True, check=True)
        x = np.frombuffer(r.stdout, np.float32).astype(np.float64)
        if len(x) > SR * 0.2:
            return x / (np.abs(x).max() + 1e-9)
    except Exception:  # noqa: BLE001
        pass
    n = int(1.1 * SR)
    t = np.arange(n) / SR
    f0 = 260 + 160 * np.clip(t / 0.25, 0, 1) - 30 * np.clip((t - 0.25) / 0.8, 0, 1)
    fase = 2 * np.pi * np.cumsum(f0) / SR
    vowel = np.clip((t - 0.18) / 0.15, 0, 1)                 # «i» → «u»
    s = sum(a * np.sin(k * fase) for k, a in enumerate([1, 0.5, 0.35, 0.2, 0.25, 0.15, 0.08], 1))
    s = s * (0.5 + 0.5 * (1 - vowel)) + np.sin(fase) * vowel * 0.6
    s += 0.15 * SB.ruido_filtrado(n, np.random.default_rng(1), 2500, 6000) * np.exp(-t / 0.05)   # la «s»
    env = np.minimum(1, t / 0.02) * np.exp(-np.maximum(0, t - 0.7) / 0.18)
    return s * env / np.abs(s * env).max()


def _velocidad(x: np.ndarray, factor: float) -> np.ndarray:
    """cambia velocidad y tono a la vez (como un disco): factor > 1 rápido y agudo, < 1 cámara lenta y grave"""
    n = int(len(x) / factor)
    return np.interp(np.arange(n) * factor, np.arange(len(x)), x)


def eventos(d: dict, pl: dict) -> list[dict]:
    N = d["niveles"]
    ev = []
    for e in d["_sim"]["ev"]:
        pan = max(-0.8, min(0.8, (e["x"] - CX) / RC * 0.7))
        if e["tipo"] == "fusion":
            u = (e["l"] - 1) / max(1, N - 2)
            ev.append(dict(t=e["t"], tipo="siu", l=e["l"], rate=round(1.75 * (0.52 / 1.75) ** u, 4), pan=pan,
                           gain=0.45 + 0.55 * u, midi=0))
        elif e["tipo"] == "cae":
            ev.append(dict(t=e["t"], tipo="cae", pan=0.0, gain=0.5, midi=0))
        elif e["tipo"] in ("bote", "choque"):
            ev.append(dict(t=e["t"], tipo="toc", pan=pan, gain=min(1.0, e["v"] / 1400), midi=0))
    if d["_sim"]["t_final"]:
        ev.append(dict(t=d["_sim"]["t_final"], tipo="final", pan=0.0, gain=1.0, midi=0))
    ev.sort(key=lambda e: e["t"])
    # no más de 3 «siu» a la vez: si se amontonan, se quedan los de los equipos más grandes
    sonando, fuera = [], set()
    for k, e in enumerate(ev):
        if e["tipo"] != "siu":
            continue
        dur = 1.0 / e["rate"]
        sonando = [(te, l, kk) for te, l, kk in sonando if te > e["t"]]
        if len(sonando) >= 3:
            peor = min(sonando, key=lambda z: z[1])
            if peor[1] < e["l"]:
                fuera.add(peor[2]); sonando.remove(peor)
            else:
                fuera.add(k); continue
        sonando.append((e["t"] + dur * 0.6, e["l"], k))
    return [e for k, e in enumerate(ev) if k not in fuera]


def _pop(rng) -> np.ndarray:
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (520 - 2600 * t) * t) * np.exp(-t / 0.02)
    return s / np.abs(s).max()


def _toc(rng) -> np.ndarray:
    n = int(0.07 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 150 * t) * np.exp(-t / 0.02) + 0.3 * SB.ruido_filtrado(n, rng, 300, 2000) * np.exp(-t / 0.006)
    return s / np.abs(s).max()


def _boom(rng) -> np.ndarray:
    n = int(2.2 * SR)
    t = np.arange(n) / SR
    f = 40 + 80 * np.exp(-t / 0.15)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.7)
    s += 0.35 * SB.ruido_filtrado(n, rng, 80, 1500) * np.exp(-t / 0.4)
    s += 0.25 * SB.ruido_filtrado(n, rng, 3000, 9000) * np.exp(-t / 0.9) * np.clip(t / 0.05, 0, 1)
    return s / np.abs(s).max()


def sintetiza(d: dict, ev: list[dict], segundos: float) -> np.ndarray:
    from . import musica_satisfy as MS
    n = int(round(segundos * SR))
    seco = np.zeros((n, 2))
    rng = np.random.default_rng(d["semilla"])
    siu = _siu(rng)
    pops, tocs = [_pop(rng) for _ in range(3)], [_toc(rng) for _ in range(4)]
    cache = {}
    agacha = np.ones(n)
    for j, e in enumerate(ev):
        if e["tipo"] == "siu":
            if e["rate"] not in cache:
                cache[e["rate"]] = _velocidad(siu, e["rate"])
            s = cache[e["rate"]]
            SB.mezcla_en(seco, s, e["t"], e["pan"] * 0.5, 0.75 * e["gain"])
            i0 = int(e["t"] * SR); ln = min(len(s), n - i0)
            if ln > 0:
                agacha[i0:i0 + ln] = np.minimum(agacha[i0:i0 + ln], 1 - 0.35 * e["gain"])
        elif e["tipo"] == "cae":
            SB.mezcla_en(seco, pops[j % 3], e["t"], 0.0, 0.10)
        elif e["tipo"] == "toc":
            SB.mezcla_en(seco, tocs[j % 4], e["t"], e["pan"], 0.12 * e["gain"])
        elif e["tipo"] == "final":
            SB.mezcla_en(seco, _boom(rng), e["t"], 0.0, 0.9)
    w = int(0.05 * SR)
    agacha = np.convolve(agacha, np.ones(w) / w, "same")
    mus = MS.cancion(segundos + 0.5, int(d["semilla"]))[:n]
    if len(mus) < n:
        mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    seco += 0.30 * mus * agacha[:, None]
    return SB.acaba(seco, d["semilla"], d["reverb"], d["volumen"], ir_seg=1.6, fade=0.8, comprime=False)


def revisa(d: dict, pl: dict, ev: list[dict], mix: np.ndarray) -> list[str]:
    sim = d.pop("_sim", None)
    fallos = []
    if np.abs(mix).max() > 0.95:
        fallos.append("el audio satura")
    if not sim or not sim["ok"]:
        fallos.append(f"no llega a formar el {EQUIPOS[d['final']][0]} ({(sim or {}).get('motivo')})")
    elif not 34 <= pl["segundos"] <= 63:
        fallos.append(f"dura {pl['segundos']:.0f} s (tiene que ser 34-63)")
    if not (ESCUDOS_DIR / f"{d['final']}.png").is_file():
        fallos.append(f"falta el escudo {d['final']}.png en motor3d/public/satisfy/escudos")
    tf = (sim or {}).get("t_final") or 1e9
    ts = sorted(e["t"] for e in ev if e["t"] <= tf)          # (tras el final suena el golpe largo)
    if ts and max(b - a for a, b in zip([0.0] + ts, ts)) > 1.6:
        fallos.append("hueco de más de 1,6 s sin sonido")
    return fallos


TITULOS = ("¿Llegarán a formar el {f}? 🤯", "Se fusionan hasta formar el {f} 😱", "¿Cuánto tardan en formar el {f}? ⚽",
           "Fusiona escudos hasta el {f} 🔥")


def publicacion(d: dict, pl: dict) -> str:
    rng = random.Random(d["slug"])
    f = EQUIPOS[d["final"]][0].title().replace("Psg", "PSG")
    cad = " → ".join(EQUIPOS[e][0].title().replace("Psg", "PSG") for e in d["cadena"])
    desc = f"Dos escudos iguales se juntan y se convierten en el siguiente: {cad}. ¿Lo has visto hasta el final? 🔊 Con sonido."
    return f"{rng.choice(TITULOS).format(f=f)}\n\n{desc}\n\n#satisfying #futbol #football #siuuu #shorts\n"


def resumen(d: dict, pl: dict, ev: list[dict]) -> str:
    nf = sum(1 for e in ev if e["tipo"] == "siu")
    return (f"cadena {' > '.join(d['cadena'])} · {pl['segundos']:.1f} s · {nf} siu · aro {d['aro']} · "
            f"g {d['g']:.0f} · rebote {d['rebote']} · salida {d['modo_salida']}")
