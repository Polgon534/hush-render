"""MÚSICA DE FONDO de los Satisfy (Pol 09-12: «una música que mole, sin copyright»).

Dos fuentes, por orden:
  1. Una canción de `assets/musica/satisfy/` (mp3/wav que ponga Pol, SIN copyright), elegida por la fecha.
  2. Si la carpeta está vacía, una canción HECHA AQUÍ con síntesis (siempre libre de derechos), distinta cada noche:
     tempo, tono, progresión de acordes, patrón de batería, timbres y arpegio salen de la semilla.

`cancion(segundos, semilla)` devuelve estéreo float (n, 2) a SB.SR, con pico ~0,9.
`apagada(mix, abierta)` = la versión «bajo el agua» (pasa bajos) mezclada según la envolvente abierta (0 = apagada,
1 = abierta): es lo que hace el vídeo de los anillos (la música se abre cuando la bola se escapa).
"""
from __future__ import annotations

import math
import random
import subprocess
from pathlib import Path

import numpy as np

from . import particulas as PF

SR = PF.SR
CARPETA = PF.ROOT / "assets" / "musica" / "satisfy"

# progresiones (grados en semitonos desde la tónica, y si el acorde es menor)
PROGRESIONES = {
    "pop":      [(9, 1), (5, 0), (0, 0), (7, 0)],      # vi-IV-I-V
    "epica":    [(0, 1), (8, 0), (3, 0), (10, 0)],     # i-VI-III-VII
    "nostalgia": [(0, 0), (7, 0), (9, 1), (5, 0)],     # I-V-vi-IV
    "noche":    [(0, 1), (5, 1), (8, 0), (7, 0)],      # i-iv-VI-V
    "sueno":    [(5, 0), (7, 0), (4, 1), (9, 1)],      # IV-V-iii-vi
}
ESTILOS = ("future", "lofi", "house", "synthwave")


def _de_carpeta(segundos: float, semilla: int) -> np.ndarray | None:
    try:
        fs = sorted(p for p in CARPETA.iterdir() if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg", ".flac"))
    except Exception:  # noqa: BLE001
        return None
    if not fs:
        return None
    f = fs[semilla % len(fs)]
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                           capture_output=True, check=True)
        x = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)
    except Exception:  # noqa: BLE001
        return None
    n = int(segundos * SR)
    if len(x) < SR * 5:
        return None
    ini = 0
    if len(x) > n + 20 * SR:                       # se salta la intro lenta si la canción es larga
        ini = int(min(len(x) - n, 12 * SR))
    while len(x) - ini < n:                        # si es corta, se repite
        x = np.concatenate([x, x])
    y = x[ini:ini + n]
    k = int(0.4 * SR)
    y[:k] *= np.linspace(0, 1, k)[:, None]
    return 0.9 * y / (np.abs(y).max() + 1e-9)


# ------------------------------------------------------------------ síntesis
def _hz(m):
    return 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)


def _sierra(f: float, n: int, armonicos: int = 14, det: float = 0.0, fase: float = 0.0) -> np.ndarray:
    t = np.arange(n) / SR
    s = np.zeros(n)
    for k in range(1, armonicos + 1):
        if f * k > SR / 2.2:
            break
        s += np.sin(2 * np.pi * f * k * (1 + det) * t + fase * k) / k
    return s


def _lp(x: np.ndarray, fc: float, orden: int = 2) -> np.ndarray:
    n = len(x)
    sp = np.fft.rfft(x, axis=0)
    fr = np.fft.rfftfreq(n, 1 / SR)
    h = 1 / np.sqrt(1 + (fr / fc) ** (2 * orden))
    return np.fft.irfft(sp * (h[:, None] if x.ndim == 2 else h), n, axis=0)


def _hp(x: np.ndarray, fc: float) -> np.ndarray:
    n = len(x)
    sp = np.fft.rfft(x)
    fr = np.fft.rfftfreq(n, 1 / SR)
    return np.fft.irfft(sp * (1 - 1 / np.sqrt(1 + (fr / fc) ** 4)), n)


def _pon(buf: np.ndarray, s: np.ndarray, t: float, g: float = 1.0) -> None:
    i = int(t * SR)
    if i >= len(buf):
        return
    m = min(len(s), len(buf) - i)
    buf[i:i + m] += g * s[:m]


def _sintetiza(segundos: float, semilla: int) -> np.ndarray:
    rng = random.Random(semilla * 31 + 7)
    nrng = np.random.default_rng(semilla)
    estilo = ESTILOS[semilla % len(ESTILOS)]
    bpm = {"future": rng.choice([122, 126, 128]),
           "lofi": rng.choice([84, 88, 90]), "house": rng.choice([120, 124]), "synthwave": rng.choice([100, 104, 108])}[estilo]
    beat = 60.0 / bpm
    ton = 45 + rng.randrange(12)                      # tónica entre la2 y sol#3
    p1, p2 = rng.sample(list(PROGRESIONES), 2)
    prog, prog2 = PROGRESIONES[p1], PROGRESIONES[p2]
    n = int(segundos * SR) + SR
    bar = 4 * beat
    nbar = int(math.ceil((segundos + 1) / bar))
    # (Pol 09-12: «que la canción vaya variando») SECCIONES de 4 compases: intro → A → B → parón → subidón …
    orden = ["intro"]
    while len(orden) * 4 < nbar + 4:
        orden += rng.choice([["A", "B", "parada", "subidon"], ["A", "parada", "subidon", "B"], ["B", "A", "parada", "subidon"]])
    if rng.random() < 0.5:
        orden[0] = "A"
    secs = [orden[b // 4] for b in range(nbar)]
    sube = rng.choice([0, 2, 3])                     # el subidón puede subir de tono
    con_bateria = lambda b: secs[b] in ("A", "B", "subidon")
    L = np.zeros(n); R = np.zeros(n)
    kick_t, snare_t = [], []
    # --- batería
    k_n = int(0.35 * SR); tt = np.arange(k_n) / SR
    fk = 45 + 90 * np.exp(-tt / 0.035)
    kick = np.sin(2 * np.pi * np.cumsum(fk) / SR) * np.exp(-tt / 0.22)
    kick += 0.3 * np.sin(2 * np.pi * np.cumsum(fk * 2) / SR) * np.exp(-tt / 0.02)
    kick[:int(0.003 * SR)] += 0.5 * nrng.standard_normal(int(0.003 * SR))      # «click» que se oye en el móvil
    s_n = int(0.25 * SR); ts = np.arange(s_n) / SR
    clap = _hp(nrng.standard_normal(s_n), 900) * np.exp(-ts / 0.07) * 0.5 + np.sin(2 * np.pi * 190 * ts) * np.exp(-ts / 0.05) * 0.4
    h_n = int(0.05 * SR); th = np.arange(h_n) / SR
    hat = _hp(nrng.standard_normal(h_n), 7000) * np.exp(-th / 0.012)
    oh = _hp(nrng.standard_normal(int(0.2 * SR)), 6000) * np.exp(-np.arange(int(0.2 * SR)) / SR / 0.06)
    swing = 0.06 if estilo == "lofi" else 0.0
    for b in range(nbar):
        t0 = b * bar
        intro = not con_bateria(b)
        for q in range(4):
            tq = t0 + q * beat
            if estilo in ("house", "future") or q in (0, 2) or (estilo == "synthwave"):
                if not intro and (estilo != "lofi" or q in (0, 2)):
                    _pon(L, kick, tq, 0.5); _pon(R, kick, tq, 0.5); kick_t.append(tq)
            if estilo == "lofi" and q == 2 and rng.random() < 0.5 and not intro:
                _pon(L, kick, tq + beat / 2, 0.35); _pon(R, kick, tq + beat / 2, 0.35)
            if q in (1, 3) and not intro:
                _pon(L, clap, tq, 0.6); _pon(R, clap, tq + 0.004, 0.6); snare_t.append(tq)
            if secs[b] in ("B", "subidon") and estilo != "lofi":       # semicorcheas de charles: más energía
                for e4 in (1, 3):
                    _pon(L, hat, tq + e4 * beat / 4, 0.12); _pon(R, hat, tq + e4 * beat / 4 + 0.002, 0.10)
            for e in (0, 1):
                th_ = tq + e * beat / 2 + (swing * beat if e else 0)
                if estilo == "house" and e == 1:
                    _pon(L, oh, th_, 0.30); _pon(R, oh, th_, 0.34)
                elif not intro or e == 1:
                    _pon(L, hat, th_, 0.30 if e else 0.18); _pon(R, hat, th_ + 0.003, 0.26 if e else 0.16)
    # --- acordes, bajo y arpegio
    pad = np.zeros(n); bajo = np.zeros(n); arp = np.zeros(n)
    patrones = rng.sample([[0, 1, 2, 1, 3, 2, 1, 2], [0, 2, 1, 3, 0, 2, 1, 3], [0, 1, 2, 3, 2, 1, 0, 1], [3, 2, 1, 0, 1, 2, 3, 2],
                           [0, 0, 2, 1, 3, 3, 2, 1]], 2)
    lead = np.zeros(n)
    riser_t = [b * bar for b in range(1, nbar) if secs[b] == "subidon" and secs[b - 1] == "parada"]
    arm_pad = 10 if estilo != "lofi" else 6
    for b in range(nbar):
        pr = prog2 if secs[b] == "B" else prog
        grado, menor = pr[b % len(pr)]
        raiz = ton + grado + (sube if secs[b] == "subidon" else 0)
        patron = patrones[1] if secs[b] in ("B", "subidon") else patrones[0]
        notas = [raiz, raiz + (3 if menor else 4), raiz + 7, raiz + 12]
        t0 = b * bar
        dur = int(bar * SR) + int(0.05 * SR)
        env = np.minimum(1, np.arange(dur) / (0.08 * SR)) * np.minimum(1, (dur - np.arange(dur)) / (0.06 * SR))
        acorde = sum(_sierra(float(_hz(m + 12)), dur, arm_pad, det=d_, fase=rng.random() * 6)
                     for m in notas[:3] for d_ in (-0.004, 0.004)) * env
        _pon(pad, acorde, t0, 0.13)
        # bajo: corcheas (house/future), negras (lofi/synthwave), con su propia envolvente
        paso = beat / 2 if estilo in ("house", "future", "synthwave") else beat
        npaso = int(round(bar / paso))
        for q in range(npaso if secs[b] not in ("intro", "parada") else 0):
            if estilo == "house" and q % 2 == 0:
                continue
            m = raiz - 12 if raiz - 12 >= 33 else raiz
            ln = int(paso * SR * 0.9); tb = np.arange(ln) / SR
            s = _sierra(float(_hz(m)), ln, 6) * np.exp(-tb / (paso * 0.6))
            s[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
            _pon(bajo, s, t0 + q * paso, 0.30)
        # arpegio en semicorcheas (entra en el compás 2)
        if secs[b] == "subidon":                     # melodía arriba en el subidón
            for q in range(8):
                m = notas[patron[(q * 3) % len(patron)]] + 36
                ln = int(beat * 0.5 * SR); ta = np.arange(ln) / SR
                s = (np.sin(2 * np.pi * _hz(m) * ta) + 0.2 * np.sin(6 * np.pi * _hz(m) * ta)) * np.exp(-ta / 0.25)
                s[:int(0.005 * SR)] *= np.linspace(0, 1, int(0.005 * SR))
                _pon(lead, s, t0 + q * beat / 2, 0.10)
        if b >= 1 or secs[b] != "intro":
            p16 = beat / 4 if estilo != "lofi" else beat / 2
            for q in range(int(round(bar / p16))):
                m = notas[patron[q % len(patron)]] + 24
                ln = int(0.22 * SR); ta = np.arange(ln) / SR
                s = (np.sin(2 * np.pi * _hz(m) * ta) + 0.3 * np.sin(4 * np.pi * _hz(m) * ta)) * np.exp(-ta / 0.07)
                _pon(arp, s, t0 + q * p16, 0.20)
    pad = _lp(pad, 1500 if estilo != "synthwave" else 2200)
    bajo = _lp(bajo, 600)
    # sidechain: todo lo melódico «respira» con el bombo
    sc = np.ones(n)
    for tk in kick_t:
        i = int(tk * SR); ln = min(int(beat * SR), n - i)
        if ln > 0:
            sc[i:i + ln] = np.minimum(sc[i:i + ln], 1 - 0.55 * np.exp(-np.arange(ln) / (0.09 * SR)))
    mel = (pad + bajo) * sc
    eco = np.zeros(n); d_ = int(beat * 0.75 * SR)
    eco[d_:] = arp[:-d_] * 0.35
    for tr in riser_t:                               # «whoosh» que sube antes del subidón
        ln = int(bar * SR); tr0 = max(0.0, tr - bar)
        ru = _hp(nrng.standard_normal(ln), 800) * np.linspace(0, 1, ln) ** 2.5
        _pon(L, ru, tr0, 0.10); _pon(R, ru[::-1][::-1], tr0, 0.10)
    L += mel + arp * 0.9 + eco * 0.6 + lead * 0.8
    R += mel + arp * 0.6 + eco * 0.9 + lead
    out = np.stack([L, R], 1)[: int(segundos * SR)]
    out = np.tanh(out * 1.4) / np.tanh(1.4)
    k = int(0.3 * SR)
    out[:k] *= np.linspace(0, 1, k)[:, None]
    return 0.9 * out / (np.abs(out).max() + 1e-9)


def cancion(segundos: float, semilla: int, log=print) -> np.ndarray:
    x = _de_carpeta(segundos, semilla)
    if x is not None:
        log("  música: de assets/musica/satisfy")
        return x
    log(f"  música: propia ({ESTILOS[semilla % len(ESTILOS)]}, sin copyright)")
    return _sintetiza(segundos, semilla)


def apagada(mix: np.ndarray, abierta: np.ndarray, corte: float = 420.0, nivel_apagada: float = 0.55) -> np.ndarray:
    """Mezcla la música normal con su versión «bajo el agua» según abierta(t) ∈ [0, 1]."""
    baja = _lp(mix, corte, 3) * nivel_apagada
    a = np.clip(abierta[: len(mix)], 0, 1)[:, None]
    return baja * (1 - a) + mix * a
