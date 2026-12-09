// SATISFY 2D · Hush Satisfy Lab, estilo nuevo (Pol 22-11, como sus vídeos de referencia). 1080x1920 a 60 fps, sin voz.
// Plano FIJO (Pol: en Satisfy, sin movimiento de cámara). El plan (public/particulas/<slug>/plan.json) dice el estilo:
//   «pinzas»  (shorts/pinzas.py): círculo blanco, pinzas en el borde que se cierran y DUPLICAN las bolas atrapadas.
//   «anillos» (shorts/anillos.py): anillos con hueco alrededor de un contador; la bolita los rompe uno a uno.
//   (Pol 09-12) «aros» = los MIL anillos nuevos (shorts/anillos.py) y «fusion» = escudos que se fusionan (shorts/fusion.py).
// Todo sale de la MISMA simulación que el audio: aquí solo se pinta.
import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, delayRender, continueRender, getInputProps } from "remotion";

export type S2Props = { plan: string; mute?: boolean };
// (24-11) la duración la manda el plan (pinzas ~40 s, notas según la canción)
export const metadatosSatisfy = async ({ props }: { props: S2Props }) => {
  const ruta = props.plan || (getInputProps() as S2Props).plan;
  try {
    const p = await fetch(staticFile(ruta)).then((r) => r.json());
    return { durationInFrames: Math.round((p.segundos || 30) * (p.fps || 60)) };
  } catch { return { durationInFrames: 1800 }; }
};
const W = 1080, H = 1920, CX = 540;
const FUENTE = "'Jakarta', 'Plus Jakarta Sans', Arial, sans-serif";

const fuentes = (() => {
  if (typeof document === "undefined") return null;
  const h = delayRender("fuentes-s2");
  const ff = [new FontFace("Jakarta", `url(${staticFile("fuentes/PlusJakartaSans-Bold.ttf")})`, { weight: "700" }),
    new FontFace("Anton", `url(${staticFile("fuentes/Anton-Regular.ttf")})`, { weight: "700" }),   // (Pol 08-12) letras variadas
    new FontFace("Playfair", `url(${staticFile("fuentes/PlayfairDisplay-Bold.ttf")})`, { weight: "700" })];
  Promise.all(ff.map((x) => x.load().then((y) => (document as any).fonts.add(y)).catch(() => null)))
    .then(() => continueRender(h)).catch(() => continueRender(h));
  return h;
})();
void fuentes;

// ======================================================================== LOOK (Pol 08-12: «más variedad de colores y
// formas»). shorts/variedad.py elige cada día fondo, forma de bola, aro, metal de las pinzas y letra. Sin look → como antes.
const letraDe = (P: any) => (P.look ? `'${P.look.letra}', ${FUENTE}` : FUENTE);
const tintaDe = (P: any, a = 1) => (P.look?.claro ? `rgba(20,20,28,${a})` : `rgba(255,255,255,${a})`);
function pintaFondo(g: CanvasRenderingContext2D, P: any, porDefecto: string): void {
  const F = P.look?.fondo;
  if (!F) { g.fillStyle = P.fondo || porDefecto; g.fillRect(0, 0, W, H); return; }
  if (F.tipo === "degradado") {
    const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, F.c1); gr.addColorStop(1, F.c2); g.fillStyle = gr;
  } else if (F.tipo === "radial") {
    const gr = g.createRadialGradient(CX, 960, 60, CX, 960, 1250); gr.addColorStop(0, F.c1); gr.addColorStop(1, F.c2); g.fillStyle = gr;
  } else g.fillStyle = F.c1;
  g.fillRect(0, 0, W, H);
  g.save();
  if (F.tipo === "puntos") {
    g.fillStyle = F.c2;
    for (let y = 30; y < H; y += 60) for (let x = (y / 60) % 2 ? 60 : 30; x < W; x += 60) { g.beginPath(); g.arc(x, y, 3.2, 0, Math.PI * 2); g.fill(); }
  } else if (F.tipo === "rejilla") {
    g.strokeStyle = F.c2; g.lineWidth = 2;
    for (let x = 0; x <= W; x += 90) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, H); g.stroke(); }
    for (let y = 0; y <= H; y += 90) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
  } else if (F.tipo === "estrellas") {
    const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, F.c1); gr.addColorStop(1, F.c2); g.fillStyle = gr; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 260; i++) {
      const x = (i * 397.3) % W, y = (i * 733.7 + (i % 7) * 91) % H, r = 0.8 + ((i * 13) % 10) / 7;
      g.fillStyle = `rgba(255,255,255,${0.25 + ((i * 29) % 10) / 16})`; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill();
    }
  } else if (F.tipo === "liso" && F.claro) {                 // papel: grano muy suave
    g.fillStyle = "rgba(0,0,0,0.025)";
    for (let i = 0; i < 900; i++) g.fillRect((i * 571.1) % W, (i * 311.9) % H, 3, 3);
  }
  g.restore();
}
function formaBola(g: CanvasRenderingContext2D, forma: string, o: number, r: number): void {
  g.beginPath();
  if (forma === "cuadrado") { const q = r * 0.86, k = r * 0.28; (g as any).roundRect(o - q, o - q, 2 * q, 2 * q, k); }
  else if (forma === "rombo") { g.moveTo(o, o - r); g.lineTo(o + r * 0.8, o); g.lineTo(o, o + r); g.lineTo(o - r * 0.8, o); g.closePath(); }
  else if (forma === "hexagono") { for (let i = 0; i < 6; i++) { const a = (i / 6) * Math.PI * 2 + Math.PI / 6; g.lineTo(o + Math.cos(a) * r, o + Math.sin(a) * r); } g.closePath(); }
  else if (forma === "estrella") { for (let i = 0; i < 10; i++) { const a = (i / 10) * Math.PI * 2 - Math.PI / 2, rr = i % 2 ? r * 0.48 : r * 1.05; g.lineTo(o + Math.cos(a) * rr, o + Math.sin(a) * rr); } g.closePath(); }
  else g.arc(o, o, r, 0, Math.PI * 2);
}

const ease = (x: number) => { const u = Math.min(1, Math.max(0, x)); return u * u * (3 - 2 * u); };
const wrap = (a: number) => ((a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;

// ======================================================================== PINZAS
type EstadoP = { f: number; k: number; col: Int16Array };

function cierre(P: any, t: number, t0: number) {
  const tc = P.t_cierra, ts = P.t_sujeta, ta = P.t_abre, u = t - t0;
  if (u < 0) return 0;
  if (u < tc) return ease(u / tc);
  if (u < tc + ts) return 1;
  if (u < tc + ts + ta) return 1 - ease((u - tc - ts) / ta);
  return 0;
}

function brazos(P: any, k: number, s: number, t = 0): [number, number][][] {
  const th = P.angulos[k] + (P.giros ? P.giros[k] : (P.giro || 0)) * t, ux = Math.cos(th), uy = Math.sin(th), nx = -uy, ny = ux;   // (Pol 09-12) cada pinza a su velocidad
  const rp = P.R - 0.005 + (P.fuera || 0);                                                // (Pol 09-12) asoman por fuera del aro
  const px = ux * rp, py = uy * rp, a = P.brazo, b = P.brazo;
  const al = ((48 * Math.PI) / 180) * (1 - 0.82 * s), a2 = al * s + ((16 * Math.PI) / 180) * s * s * s;   // (Pol 24-11) se cierra del todo y las puntas se cruzan
  const out: [number, number][][] = [];
  for (const lado of [1, -1]) {
    const ex = px + a * (-ux * Math.cos(al) + lado * nx * Math.sin(al)), ey = py + a * (-uy * Math.cos(al) + lado * ny * Math.sin(al));
    const tx = ex + b * (-ux * Math.cos(a2) - lado * nx * Math.sin(a2)), ty = ey + b * (-uy * Math.cos(a2) - lado * ny * Math.sin(a2));
    out.push([[px, py], [ex, ey], [tx, ty]]);
  }
  return out;
}

function sprites(colores: string[], radio: number, forma = "esfera"): HTMLCanvasElement[] {
  return colores.map((c) => {
    const cv = document.createElement("canvas");
    if (forma !== "esfera") {                               // (Pol 08-12) bolas de otras formas
      const glow = forma === "neon" ? radio * 0.9 : 2, d2 = Math.ceil(radio * 2 + 2 * glow + 4);
      cv.width = cv.height = d2;
      const g2 = cv.getContext("2d")!, o2 = d2 / 2;
      if (forma === "neon") {
        g2.shadowColor = c; g2.shadowBlur = glow; g2.fillStyle = c; formaBola(g2, "esfera", o2, radio * 0.82); g2.fill();
        g2.shadowBlur = 0; g2.fillStyle = "rgba(255,255,255,0.85)"; formaBola(g2, "esfera", o2, radio * 0.38); g2.fill();
      } else if (forma === "anillo") {
        g2.strokeStyle = c; g2.lineWidth = radio * 0.42; formaBola(g2, "esfera", o2, radio * 0.75); g2.stroke();
      } else {
        g2.fillStyle = c; formaBola(g2, forma === "plana" ? "esfera" : forma, o2, radio); g2.fill();
        g2.strokeStyle = "rgba(0,0,0,0.28)"; g2.lineWidth = Math.max(1.5, radio * 0.14); g2.stroke();
        g2.fillStyle = "rgba(255,255,255,0.35)"; formaBola(g2, forma === "plana" ? "esfera" : forma, o2 - radio * 0.18, radio * 0.32); g2.fill();
      }
      return cv;
    }
    const d = Math.ceil(radio * 2 + 4);
    cv.width = cv.height = d;
    const g = cv.getContext("2d")!;
    const r = radio, o = d / 2;
    const grad = g.createRadialGradient(o - r * 0.35, o - r * 0.4, r * 0.1, o, o, r);
    grad.addColorStop(0, "rgba(255,255,255,0.95)");
    grad.addColorStop(0.18, c);
    grad.addColorStop(0.75, c);
    grad.addColorStop(1, "rgba(0,0,0,0.55)");
    g.fillStyle = grad;
    g.beginPath(); g.arc(o, o, r, 0, Math.PI * 2); g.fill();
    // sombreado de esfera: oscurece el borde de abajo a la derecha
    const sh = g.createRadialGradient(o + r * 0.3, o + r * 0.35, r * 0.2, o, o, r * 1.05);
    sh.addColorStop(0, "rgba(0,0,0,0)"); sh.addColorStop(1, "rgba(0,0,0,0.35)");
    g.fillStyle = sh; g.beginPath(); g.arc(o, o, r, 0, Math.PI * 2); g.fill();
    return cv;
  });
}

function engranaje(g: CanvasRenderingContext2D, x: number, y: number, r: number, giro: number) {
  g.save(); g.translate(x, y); g.rotate(giro);
  g.fillStyle = "#9aa0a8"; g.strokeStyle = "#5f646b"; g.lineWidth = 2;
  g.beginPath();
  const dientes = 10;
  for (let i = 0; i < dientes * 2; i++) {
    const a = (i / (dientes * 2)) * Math.PI * 2, rr = i % 2 ? r : r * 1.28;
    const a2 = ((i + 1) / (dientes * 2)) * Math.PI * 2;
    g.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); g.lineTo(Math.cos(a2) * rr, Math.sin(a2) * rr);
  }
  g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#2b2e33"; g.beginPath(); g.arc(0, 0, r * 0.38, 0, Math.PI * 2); g.fill();
  g.restore();
}

function pintaPinzas(g: CanvasRenderingContext2D, P: any, f: number, est: EstadoP, pos: Int16Array, inicio: number[], spr: HTMLCanvasElement[]) {
  const S = 470, CY = 960, t = f / P.fps;
  pintaFondo(g, P, "#000");
  // colores: se aplican los cambios hasta f (incremental; si se va hacia atrás, desde el principio)
  if (f < est.f) { est.col.fill(0); est.k = 0; }
  while (est.k < P.recolor.length && P.recolor[est.k][0] <= f) {
    const [, c, atr, n0, n1] = P.recolor[est.k];
    for (const i of atr) est.col[i] = c;
    for (let i = n0; i < n1; i++) est.col[i] = c;
    est.k++;
  }
  est.f = f;
  // aro (blanco fino o, con look, el estilo del día)
  {
    const A = P.look?.aro || "fino", rr = P.R * S, ac = P.look?.acento || "#fff";
    g.save(); g.strokeStyle = tintaDe(P, 0.92); g.lineWidth = 3.2;
    if (A === "neon") { g.strokeStyle = ac; g.lineWidth = 6; g.shadowColor = ac; g.shadowBlur = 28; }
    else if (A === "grueso") { const cg = (g as any).createConicGradient(0, CX, CY); /* (Pol 09-12) el aro NO gira */ P.colores.forEach((c: string, i: number) => cg.addColorStop(i / P.colores.length, c)); cg.addColorStop(1, P.colores[0]); g.strokeStyle = cg; g.lineWidth = 14; }
    else if (A === "discontinuo") { g.lineWidth = 5; }                 // (Pol 09-12 tarde) nada de rayas: línea seguida
    else if (A === "puntos") { g.lineWidth = 9; }                      // (Pol 09-12 tarde) línea seguida
    g.beginPath(); g.arc(CX, CY, rr + (A === "grueso" ? 7 : 0), 0, Math.PI * 2); g.stroke();
    if (A === "doble") { g.lineWidth = 2; g.globalAlpha = 0.55; g.beginPath(); g.arc(CX, CY, rr + 16, 0, Math.PI * 2); g.stroke(); }
    g.restore();
  }
  // bolas (claves cada 2 fotogramas, interpoladas)
  const kf = f / P.paso_claves, k0 = Math.min(Math.floor(kf), P.cuantas.length - 1), k1 = Math.min(k0 + 1, P.cuantas.length - 1);
  const u = Math.min(1, kf - k0);
  const n0 = P.cuantas[k0], n1 = P.cuantas[k1];
  const off0 = inicio[k0], off1 = inicio[k1];
  const rpx = P.r * S, d = spr[0].width;
  // (Pol 23-11) las atrapadas se aplastan mientras la pinza se cierra y salen disparadas con una mini explosión
  const escala = new Map<number, number>();
  const explos: [number, number, number, number][] = [];
  for (const ev of P.recolor) {
    const fe = ev[0], t0 = ev[5], te = fe / P.fps;
    if (t0 === undefined || t < t0 || t > te + 0.5) continue;
    const atr: number[] = ev[2];
    if (t < te) {
      const q = 1 - 0.7 * ease((t - t0) / Math.max(0.01, te - t0));
      for (const i of atr) escala.set(i, q);
    } else {
      const q = 0.35 + 0.65 * ease((t - te) / 0.12) + 0.15 * Math.sin(Math.min(1, (t - te) / 0.2) * Math.PI);
      for (const i of atr) escala.set(i, q);
      for (let i = ev[3]; i < ev[4]; i++) escala.set(i, q);
      explos.push([t - te, ev[6], ev[7], ev[1]]);
    }
  }
  for (const [e, ox, oy, c] of explos) {                  // destello + chispas del color nuevo
    const sx = CX + ox * S, sy = CY - oy * S, u = e / 0.5, uf = Math.min(1, e / 0.18);
    g.save();
    g.globalAlpha = Math.max(0, 0.9 * (1 - uf) * (1 - uf));   // destello corto (0,18 s)
    {                                                       // (24-11) destello con degradado: blanco → color → transparente (nada de mancha gris)
      const rf = 14 + 60 * ease(uf), gr = g.createRadialGradient(sx, sy, 0, sx, sy, rf);
      gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(0.35, P.colores[c]); gr.addColorStop(1, "rgba(0,0,0,0)");
      g.globalCompositeOperation = "lighter"; g.fillStyle = gr; g.beginPath(); g.arc(sx, sy, rf, 0, Math.PI * 2); g.fill();
      g.globalCompositeOperation = "source-over";
    }
    g.globalAlpha = Math.max(0, 0.85 * (1 - u));             // (Pol 24-11) onda de choque del color nuevo
    g.strokeStyle = P.colores[c]; g.lineWidth = 7 * (1 - u) + 1;
    g.beginPath(); g.arc(sx, sy, 18 + 190 * ease(u), 0, Math.PI * 2); g.stroke();
    g.globalAlpha = Math.max(0, 1 - u);
    g.lineWidth = 4;
    for (let q = 0; q < 22; q++) {
      const a = (q / 22) * Math.PI * 2 + c, r0 = 20 + (140 + 50 * ((q * 7) % 3)) * ease(u), r1 = r0 + 30 * (1 - u);
      g.beginPath(); g.moveTo(sx + Math.cos(a) * r0, sy + Math.sin(a) * r0); g.lineTo(sx + Math.cos(a) * r1, sy + Math.sin(a) * r1); g.stroke();
    }
    g.fillStyle = P.colores[c];
    for (let q = 0; q < 12; q++) {                          // confeti redondo que sale despedido y cae un poco
      const a = (q / 12) * Math.PI * 2 + 0.26 + c, r = 30 + 230 * ease(u);
      g.beginPath(); g.arc(sx + Math.cos(a) * r, sy + Math.sin(a) * r + 60 * u * u, 6 * (1 - u) + 1.5, 0, Math.PI * 2); g.fill();
    }
    g.restore();
  }
  for (let i = 0; i < n1; i++) {
    let x: number, y: number;
    if (i < n0) {
      x = pos[off0 + 2 * i] + (pos[off1 + 2 * i] - pos[off0 + 2 * i]) * u;
      y = pos[off0 + 2 * i + 1] + (pos[off1 + 2 * i + 1] - pos[off0 + 2 * i + 1]) * u;
    } else { if (u < 0.5) continue; x = pos[off1 + 2 * i]; y = pos[off1 + 2 * i + 1]; }
    const sx = CX + (x / 10000) * S, sy = CY - (y / 10000) * S;
    const q = escala.get(i) ?? 1;
    if (q === 1) g.drawImage(spr[est.col[i]], sx - d / 2, sy - d / 2);
    else g.drawImage(spr[est.col[i]], sx - (d * q) / 2, sy - (d * q) / 2, d * q, d * q);
  }
  void rpx;
  // pinzas (por encima de las bolas, como en la referencia)
  P.angulos.forEach((th0: number, k: number) => {
    const th = th0 + (P.giros ? P.giros[k] : (P.giro || 0)) * t;   // (Pol 09-12) órbita: cada pinza a su velocidad y sentido
    let s = 0;
    for (const [t0, kk] of P.cierres) if (kk === k && t0 <= t) s = Math.max(s, cierre(P, t, t0));
    const br = brazos(P, k, s, t);
    g.lineCap = "round"; g.lineJoin = "round";
    const mc = P.look?.metal_c || ["#5c6168", "#a9aeb5"], neonP = P.look?.metal === "neon";
    const capas: [number, string][] = neonP ? [[0.03 * S, P.look.acento], [0.012 * S, "#ffffff"]] : [[0.034 * S, mc[0]], [0.024 * S, mc[1]]];
    if (neonP) { g.save(); g.shadowColor = P.look.acento; g.shadowBlur = 24; }
    for (const [w, c] of capas) {
      g.strokeStyle = c; g.lineWidth = w;
      for (const tramo of br) {
        g.beginPath();
        tramo.forEach(([x, y], j) => { const sx = CX + x * S, sy = CY - y * S; if (j) g.lineTo(sx, sy); else g.moveTo(sx, sy); });
        g.stroke();
      }
    }
    if (neonP) g.restore();
    const gx = CX + Math.cos(th) * (P.R + 0.02 + (P.fuera || 0)) * S, gy = CY - Math.sin(th) * (P.R + 0.02 + (P.fuera || 0)) * S;
    engranaje(g, gx, gy, 0.045 * S, s * 1.4 + k);
  });
}

// ======================================================================== ANILLOS (Pol 23-11: con gravedad; la bola SALE
// de verdad por el hueco y, si los huecos coinciden, atraviesa varios anillos seguidos; anillos fijos, plano fijo)
function pintaAnillos(g: CanvasRenderingContext2D, P: any, f: number) {
  // (Pol 09-12) la cámara se ALEJA: P.vista = píxeles por unidad en cada fotograma (sin vista, plano fijo como antes)
  const S = P.vista ? P.vista[Math.min(f, P.vista.length - 1)] : 480, CY = 1010, t = f / P.fps, LZ = P.look?.claro ? -22 : 0;
  const disc: number[] = P.discont || [];
  pintaFondo(g, P, "#0d0913");
  if (!P.look?.claro) {
  const vg = g.createRadialGradient(CX, CY, 100, CX, CY, 1100);
  vg.addColorStop(0, P.halo || "rgba(60,30,90,0.35)"); vg.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = vg; g.fillRect(0, 0, W, H);
  }
  const rot = P.t_rotura as number[];
  let k = 0;
  while (k < rot.length && rot[k] <= t + 1 / P.fps) k++;   // como la simulación: posición del final del fotograma
  const hw = ((P.hueco * Math.PI) / 180) / 2;
  const [h0, h1] = P.tonos;
  const tono = (a: number) => h0 + (h1 - h0) * (0.5 - 0.5 * Math.cos(a));
  // anillos que quedan: cada uno con su hueco donde dice la simulación
  for (let j = k; j < P.total; j++) {
    const rr = P.radios[j] * S;
    const hueco = P.g0[j] + P.om[j] * t;
    const cg = (g as any).createConicGradient(0, CX, CY);
    for (let q = 0; q <= 8; q++) cg.addColorStop(q / 8, `hsla(${tono((q / 8) * Math.PI * 2)}, 80%, ${64 + LZ + 8 * Math.sin(j * 0.9)}%, 0.95)`);
    const gw = P.grosor || 3; g.strokeStyle = cg; g.lineWidth = j === k ? gw * 1.4 : gw; g.lineCap = "round";
    if (j === k) { g.save(); g.shadowColor = `hsla(${tono(j)}, 90%, 70%, 0.9)`; g.shadowBlur = 14; }
    if (rr > 2600) continue;                                         // muy fuera de la pantalla: no se pinta
    const rayado = false && disc.includes(j);                         // (Pol 09-12 tarde) TODOS los anillos con línea seguida (solo el hueco)
    if (rayado) { g.setLineDash([24, 16]); g.lineWidth = (j === k ? gw * 1.4 : gw) * 1.25; }
    g.beginPath();
    g.arc(CX, CY, rr, -(hueco + hw), -(hueco - hw + Math.PI * 2), true);   // en pantalla el ángulo va al revés
    g.stroke();
    if (rayado) g.setLineDash([]);
    if (j === k) g.restore();
  }
  // anillos rotos: se parten en trozos que caen con la gravedad y se apagan (1,1 s)
  for (let j = 0; j < k; j++) {
    const e = t - rot[j];
    if (e > 1.1 || e < 0) continue;
    const hueco = P.g0[j] + P.om[j] * rot[j];
    const n = 22, rr = P.radios[j];
    for (let q = 0; q < n; q++) {
      const a0 = hueco + hw + ((q + 0.5) / n) * (Math.PI * 2 - 2 * hw), da = ((Math.PI * 2 - 2 * hw) / n) * 0.42;
      const vx = Math.cos(a0) * 0.55, vy = Math.sin(a0) * 0.55 + 0.6;
      const x = Math.cos(a0) * rr + vx * e, y = Math.sin(a0) * rr + vy * e - 0.5 * P.g * 0.6 * e * e;
      g.save(); g.translate(CX + x * S, CY - y * S); g.rotate(-a0 + e * (q % 2 ? 4 : -4));
      g.strokeStyle = `hsla(${tono(a0)}, 90%, ${72 + LZ}%, ${Math.max(0, 1 - e / 1.1)})`; g.lineWidth = 3.4;
      g.beginPath(); g.arc(-Math.cos(0) * rr * S, 0, rr * S, -da, da); g.stroke(); g.restore();
    }
    // destello en el punto por donde ha salido
    if (e < 0.25) {
      const fx = Math.round(rot[j] * P.fps);
      const bx = CX + P.tray[2 * fx] * S, by = CY - P.tray[2 * fx + 1] * S;
      g.fillStyle = `rgba(255,255,255,${0.5 * (1 - e / 0.25)})`;
      g.beginPath(); g.arc(bx, by, 10 + 60 * e, 0, Math.PI * 2); g.fill();
    }
  }
  // contador arriba: los anillos que quedan
  const quedan = P.total - k;
  const pulso = k ? Math.max(0, 1 - (t - rot[k - 1]) / 0.3) : 0;
  g.save(); g.translate(CX, 300); const es = 1 + 0.18 * pulso; g.scale(es, es);
  g.fillStyle = P.look ? P.look.tinta : "#fff"; g.textAlign = "center"; g.textBaseline = "middle";
  g.shadowColor = `hsla(${tono(k * 0.7)}, 90%, 65%, ${0.5 + 0.5 * pulso})`; g.shadowBlur = 25 + 25 * pulso;
  g.font = `700 150px ${letraDe(P)}`; g.fillText(String(quedan), 0, 0); g.restore();
  // la bola con estela (si ya se ha escapado, sigue cayendo hasta salir de la pantalla)
  const tr = P.tray as number[];
  for (let q = 12; q >= 1; q--) {
    const ff = Math.max(0, f - q);
    g.fillStyle = tintaDe(P, 0.3 * (1 - q / 13));
    g.beginPath(); g.arc(CX + tr[2 * ff] * S, CY - tr[2 * ff + 1] * S, Math.max(P.rb * S, 9) * (1 - q / 16), 0, Math.PI * 2); g.fill();
  }
  g.save(); g.shadowColor = P.look ? P.look.acento : "rgba(255,255,255,0.95)"; g.shadowBlur = 20; g.fillStyle = P.look ? P.look.tinta : "#fff";
  g.beginPath(); g.arc(CX + tr[2 * f] * S, CY - tr[2 * f + 1] * S, Math.max(P.rb * S, 9), 0, Math.PI * 2); g.fill(); g.restore();
}

// ======================================================================== NOTAS (Pol 24-11): el cuadrado que excava y toca una canción
function posNotas(P: any, t: number): [number, number, number] {
  const v = P.verts as number[][];
  let i = 0;
  while (i < v.length - 2 && v[i + 1][0] <= t) i++;
  const [t0, x0, y0] = v[i], [t1, x1, y1] = v[i + 1];
  const u = t1 > t0 ? Math.max(0, Math.min(1.2, (t - t0) / (t1 - t0))) : 0;
  return [x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, i];
}
function pintaNotas(g: CanvasRenderingContext2D, P: any, f: number) {
  const t = f / P.fps, L = P.lado, cols: string[] = P.colores;
  // cámara: sigue al cuadrado con suavidad (media de los últimos 0,7 s)
  let cx = 0, cy = 0; const N = 8;
  for (let k = 0; k < N; k++) { const [x, y] = posNotas(P, Math.max(0, t - (k * 0.7) / N)); cx += x / N; cy += y / N; }
  const SX = (x: number) => 540 + (x - cx), SY = (y: number) => 930 - (y - cy);
  if (P.look?.claro || P.look?.fondo?.tipo === "degradado") pintaFondo(g, P, "#77777e"); else { g.fillStyle = P.fondo || "#77777e"; g.fillRect(0, 0, W, H); }
  // textura sutil del bloque
  g.fillStyle = "rgba(0,0,0,0.05)";
  for (let k = 0; k < 40; k++) { const gx = ((k * 211 - cx * 0.5) % 1300 + 1300) % 1300 - 100, gy = ((k * 383 + cy * 0.5) % 2100 + 2100) % 2100 - 100; g.fillRect(gx, gy, 180, 120); }
  const [px, py, iseg] = posNotas(P, t);
  const v = P.verts as number[][], golpes = P.golpes as any[];
  // (Pol 24-11) el pasillo ENTERO se ve desde el principio (como la referencia); el color se pinta al pasar
  g.lineJoin = "miter"; g.lineCap = "square";
  g.strokeStyle = "#0d0d12"; g.lineWidth = L * 1.9;
  g.beginPath(); v.forEach((q: number[], k: number) => (k ? g.lineTo(SX(q[1]), SY(q[2])) : g.moveTo(SX(q[1]), SY(q[2])))); g.stroke();
  for (const gp of golpes) {                       // las paredes, apagadas hasta que las toca
    if (gp.t <= t) continue;
    const off = L * 0.95, bar = L * 1.3; let x0 = gp.x, y0 = gp.y, x1 = gp.x, y1 = gp.y;
    if (gp.pared === "der" || gp.pared === "izq") { x0 = x1 = gp.x + (gp.pared === "der" ? off : -off); y0 = gp.y - bar / 2; y1 = gp.y + bar / 2; }
    else { y0 = y1 = gp.y + (gp.pared === "arriba" ? off : -off); x0 = gp.x - bar / 2; x1 = gp.x + bar / 2; }
    g.strokeStyle = "rgba(255,255,255,0.22)"; g.lineWidth = 6; g.lineCap = "round";
    g.beginPath(); g.moveTo(SX(x0), SY(y0)); g.lineTo(SX(x1), SY(y1)); g.stroke();
  }
  const camino: [number, number][] = [];
  for (let i = 0; i <= iseg; i++) camino.push([v[i][1], v[i][2]]);
  camino.push([px, py]);
  // chevrones de color dentro del pasillo (cada tramo, el color del choque que lo empezó)
  for (let i = 0; i < camino.length - 1; i++) {
    const [ax, ay] = camino[i], [bx, by] = camino[i + 1], dx = bx - ax, dy = by - ay, len = Math.hypot(dx, dy);
    if (len < 1) continue;
    const ux = dx / len, uy = dy / len, nx = -uy, ny = ux, col = cols[i === 0 ? 0 : golpes[i - 1].c % cols.length];
    g.strokeStyle = col; g.lineWidth = 5; g.shadowColor = col; g.shadowBlur = 10;
    for (let s = 14; s < len; s += 24) {
      const qx = ax + ux * s, qy = ay + uy * s, w = L * 0.55;
      g.beginPath(); g.moveTo(SX(qx - ux * 8 + nx * w), SY(qy - uy * 8 + ny * w)); g.lineTo(SX(qx + ux * 6), SY(qy + uy * 6));
      g.lineTo(SX(qx - ux * 8 - nx * w), SY(qy - uy * 8 - ny * w)); g.stroke();
    }
    g.shadowBlur = 0;
  }
  // paredes encendidas donde chocó (+ destello y chispas al chocar)
  for (const gp of golpes) {
    if (gp.t > t) break;
    const e = t - gp.t, col = cols[gp.c % cols.length];
    const off = L * 0.95, bar = L * 1.3;
    let x0 = gp.x, y0 = gp.y, x1 = gp.x, y1 = gp.y;
    if (gp.pared === "der") { x0 = x1 = gp.x + off; y0 = gp.y - bar / 2; y1 = gp.y + bar / 2; }
    if (gp.pared === "izq") { x0 = x1 = gp.x - off; y0 = gp.y - bar / 2; y1 = gp.y + bar / 2; }
    if (gp.pared === "arriba") { y0 = y1 = gp.y + off; x0 = gp.x - bar / 2; x1 = gp.x + bar / 2; }
    if (gp.pared === "abajo") { y0 = y1 = gp.y - off; x0 = gp.x - bar / 2; x1 = gp.x + bar / 2; }
    const brillo = 0.55 + 0.45 * Math.exp(-e / 0.25);
    g.save(); g.globalAlpha = brillo; g.strokeStyle = col; g.lineWidth = 9; g.lineCap = "round"; g.shadowColor = col; g.shadowBlur = 22 + 30 * Math.exp(-e / 0.2);
    g.beginPath(); g.moveTo(SX(x0), SY(y0)); g.lineTo(SX(x1), SY(y1)); g.stroke(); g.restore();
    if (e < 0.6) {
      const u = e / 0.6;
      g.save(); g.fillStyle = col; g.globalAlpha = 1 - u;
      for (let q = 0; q < 14; q++) {
        const a = q * 2.399 + gp.t * 7, r = 12 + 90 * Math.sqrt(u) * (0.5 + ((q * 37) % 10) / 20);
        g.beginPath(); g.arc(SX((x0 + x1) / 2) + Math.cos(a) * r, SY((y0 + y1) / 2) + Math.sin(a) * r + 40 * u * u, 3.5 * (1 - u) + 1, 0, Math.PI * 2); g.fill();
      }
      g.restore();
    }
  }
  // el cuadrado (rebota un poco al chocar)
  const ult = golpes.filter((x) => x.t <= t).pop(), eh = ult ? t - ult.t : 9, sq = 1 + 0.25 * Math.exp(-eh / 0.07);
  const colAct = cols[ult ? ult.c % cols.length : 0];
  g.save(); g.translate(SX(px), SY(py)); g.scale(sq, 2 - sq);
  g.shadowColor = colAct; g.shadowBlur = 35; g.fillStyle = "#ffffff";
  g.fillRect(-L / 2, -L / 2, L, L); g.shadowBlur = 0; g.strokeStyle = colAct; g.lineWidth = 4; g.strokeRect(-L / 2 + 3, -L / 2 + 3, L - 6, L - 6);
  g.restore();
}

// ======================================================================== FUSIÓN DE ESCUDOS (Pol 09-12, shorts/fusion.py)
// Escudos que caen por un tubo a un círculo; dos iguales se juntan en el siguiente equipo hasta el FINAL.
// pos (Int16 base64): por fotograma, por cuerpo [id, nivel, x*4, y*4, ángulo*5000, radio*8].
type DatosF = { pos: Int16Array; ini: number[]; spr: HTMLCanvasElement[]; img: HTMLImageElement[] };
const hashF = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

function spritesFusion(P: any, img: HTMLImageElement[]): HTMLCanvasElement[] {
  return P.radios.map((r0: number, k: number) => {
    const r = Math.ceil(r0 * 1.15), c = document.createElement("canvas");
    c.width = c.height = 2 * r + 8;
    const g = c.getContext("2d")!, o = r + 4;
    const gr = g.createRadialGradient(o - r * 0.3, o - r * 0.35, r * 0.1, o, o, r);
    gr.addColorStop(0, "#ffffff"); gr.addColorStop(0.75, "#f1f1f5"); gr.addColorStop(1, "#d9d9e2");
    g.fillStyle = gr; g.beginPath(); g.arc(o, o, r * 0.97, 0, Math.PI * 2); g.fill();
    g.lineWidth = Math.max(3, r * 0.085); g.strokeStyle = P.bordes[k];
    g.beginPath(); g.arc(o, o, r * 0.97 - g.lineWidth / 2, 0, Math.PI * 2); g.stroke();
    const im = img[k];
    if (im && im.naturalWidth) {
      const lado = r * 1.36, esc = Math.min(lado / im.naturalWidth, lado / im.naturalHeight);
      const w = im.naturalWidth * esc, h = im.naturalHeight * esc;
      g.imageSmoothingQuality = "high"; g.drawImage(im, o - w / 2, o - h / 2, w, h);
    }
    // brillo de «bola»
    const br = g.createLinearGradient(0, o - r, 0, o);
    br.addColorStop(0, "rgba(255,255,255,0.35)"); br.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = br; g.beginPath(); g.ellipse(o, o - r * 0.45, r * 0.62, r * 0.36, 0, 0, Math.PI * 2); g.fill();
    return c;
  });
}

function pintaFusion(g: CanvasRenderingContext2D, P: any, f: number, D: DatosF) {
  const t = f / P.fps, [cx, cy, rc] = P.centro, N = P.radios.length, r0 = P.radios[0];
  const tf = P.t_final as number, fin = t >= tf;
  // fondo con un halo muy suave
  g.fillStyle = P.fondo || "#000"; g.fillRect(0, 0, W, H);
  const hv = g.createRadialGradient(cx, cy, rc * 0.2, cx, cy, rc * 1.9);
  hv.addColorStop(0, "rgba(255,255,255,0.05)"); hv.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = hv; g.fillRect(0, 0, W, H);
  // nivel más alto conseguido hasta ahora
  let maxL = 0, ultF = -1;
  for (let i = 0; i < P.fusiones.length; i++) if (P.fusiones[i].t <= t) { maxL = Math.max(maxL, P.fusiones[i].l); ultF = i; }
  // ---- final: rayos dorados detrás de todo
  if (fin) {
    const e = t - tf, fb = P.fusiones[P.fusiones.length - 1];
    g.save(); g.translate(fb.x, fb.y); g.rotate(e * 0.5);
    const al = Math.min(1, e / 0.4) * 0.55;
    for (let k = 0; k < 16; k++) {
      g.rotate((Math.PI * 2) / 16);
      const gr = g.createLinearGradient(0, 0, 900, 0);
      gr.addColorStop(0, `rgba(255,215,90,${al})`); gr.addColorStop(1, "rgba(255,215,90,0)");
      g.fillStyle = gr; g.beginPath(); g.moveTo(0, 0); g.lineTo(900, -70); g.lineTo(900, 70); g.closePath(); g.fill();
    }
    g.restore();
  }
  // ---- el tubo y la cola de escudos que esperan
  const tw = r0 + 12, ytop = cy - rc, yt0 = 420;
  const cad: number[] = P.caidas;
  let nC = 0; while (nC < cad.length && cad[nC] <= t) nC++;
  const sig = nC < cad.length ? cad[nC] : null, prev = nC ? cad[nC - 1] : 0;
  const baja = sig !== null ? Math.min(1, Math.max(0, (t - prev) / Math.max(0.05, Math.min(P.cada, sig - prev)))) : 0;
  if (!fin) {
    g.save(); g.beginPath(); g.rect(cx - tw, yt0, 2 * tw, ytop - yt0 + 4); g.clip();
    const paso = 2 * r0 + 8;
    for (let q = 0; q < 8; q++) {
      const y = ytop - r0 - 6 - (q - baja + 1) * paso + paso;
      if (y < yt0 - r0) break;
      const s = D.spr[0]; const k = (r0 * 1.0) / (s.width / 2 - 4) * (s.width / 2);
      g.drawImage(s, cx - k, y - k, 2 * k, 2 * k);
    }
    g.restore();
  }
  g.save();
  g.strokeStyle = "rgba(255,255,255,0.92)"; g.lineWidth = 5; g.lineCap = "round";
  const aTubo = Math.asin(Math.min(0.99, tw / rc));
  g.beginPath(); g.moveTo(cx - tw, yt0); g.lineTo(cx - tw, ytop + rc - Math.cos(aTubo) * rc); g.stroke();
  g.beginPath(); g.moveTo(cx + tw, yt0); g.lineTo(cx + tw, ytop + rc - Math.cos(aTubo) * rc); g.stroke();
  g.restore();
  // ---- el aro (degradado que gira)
  const cg = (g as any).createConicGradient(t * 0.6, cx, cy);
  const cols: string[] = P.aro;
  cols.forEach((c, i) => cg.addColorStop(i / cols.length, c)); cg.addColorStop(1, cols[0]);
  g.save(); g.strokeStyle = cg; g.lineWidth = 7; g.shadowColor = cols[Math.floor(t * 2) % cols.length]; g.shadowBlur = 22;
  g.beginPath(); g.arc(cx, cy, rc + 4, -Math.PI / 2 + aTubo, -Math.PI / 2 - aTubo + Math.PI * 2); g.stroke(); g.restore();
  // ---- los escudos
  const n = P.cuantos[Math.min(f, P.cuantos.length - 1)], o = D.ini[Math.min(f, D.ini.length - 1)], ps = D.pos;
  const orden: number[] = [];
  for (let k = 0; k < n; k++) orden.push(k);
  orden.sort((a, b) => ps[o + 6 * a + 1] - ps[o + 6 * b + 1]);
  for (const k of orden) {
    const b = o + 6 * k, id = ps[b], lv = ps[b + 1], x = ps[b + 2] / 4, y = ps[b + 3] / 4, a = ps[b + 4] / 5000, r = ps[b + 5] / 8;
    if (!(r > 0.5)) continue;
    const s = D.spr[lv], esc = r / (s.width / 2 - 4);
    g.save(); g.translate(x, y); g.rotate(a);
    if (lv === N - 1) { g.shadowColor = "rgba(255,210,80,0.95)"; g.shadowBlur = 40 + 20 * Math.sin(t * 6); }
    g.drawImage(s, -s.width / 2 * esc, -s.height / 2 * esc, s.width * esc, s.height * esc);
    g.restore();
    void id;
  }
  // ---- destellos de cada fusión
  for (let i = Math.max(0, ultF - 12); i <= ultF; i++) {
    const F = P.fusiones[i], e = t - F.t;
    if (e < 0 || e > 0.7) continue;
    const r = P.radios[F.l], col = P.bordes[F.l], u = e / 0.7;
    g.save();
    g.globalAlpha = Math.max(0, 1 - u);
    g.strokeStyle = col; g.lineWidth = 6 * (1 - u) + 1; g.shadowColor = col; g.shadowBlur = 20;
    g.beginPath(); g.arc(F.x, F.y, r * (1 + 1.4 * Math.sqrt(u)), 0, Math.PI * 2); g.stroke();
    g.strokeStyle = "rgba(255,255,255,0.9)"; g.lineWidth = 3 * (1 - u);
    g.beginPath(); g.arc(F.x, F.y, r * (1 + 0.8 * Math.sqrt(u)), 0, Math.PI * 2); g.stroke();
    if (e < 0.12) { g.fillStyle = `rgba(255,255,255,${0.55 * (1 - e / 0.12)})`; g.beginPath(); g.arc(F.x, F.y, r * 1.1, 0, Math.PI * 2); g.fill(); }
    for (let q = 0; q < 12; q++) {
      const an = (q / 12) * Math.PI * 2 + hashF(i * 13 + q) * 0.5, v = r * (1.2 + 1.6 * hashF(i * 7 + q));
      const px = F.x + Math.cos(an) * (r + v * u), py = F.y + Math.sin(an) * (r + v * u) + 260 * e * e;
      g.fillStyle = q % 2 ? col : "#fff"; g.beginPath(); g.arc(px, py, 4.5 * (1 - u) + 1, 0, Math.PI * 2); g.fill();
    }
    g.restore();
  }
  // ---- título arriba (y el grito final)
  const fx = P.nombres[N - 1] as string, fc = P.bordes[N - 1] as string;
  g.save(); g.textAlign = "center"; g.textBaseline = "middle";
  if (!fin) {
    g.font = `700 58px ${FUENTE}`; g.fillStyle = "#fff"; g.fillText("¿LLEGARÁN A FORMAR EL", cx, 205);
    g.font = `700 118px 'Anton', ${FUENTE}`; g.lineJoin = "round";
    g.lineWidth = 16; g.strokeStyle = fc === "#111111" ? "#444" : fc; g.shadowColor = fc === "#111111" ? "#fff" : fc; g.shadowBlur = 35;
    g.strokeText(fx + "?", cx, 320); g.shadowBlur = 0; g.fillStyle = "#fff"; g.fillText(fx + "?", cx, 320);
  } else {
    const e = t - tf, s = 1 + 0.5 * Math.exp(-e * 6) * Math.cos(e * 18);
    g.translate(cx, 310); g.scale(s, s);
    g.font = `700 150px 'Anton', ${FUENTE}`; g.shadowColor = "rgba(255,210,80,1)"; g.shadowBlur = 50;
    g.lineWidth = 10; g.strokeStyle = "rgba(0,0,0,0.9)"; g.strokeText("¡" + fx + "!", 0, 0);
    g.fillStyle = "#ffd75a"; g.fillText("¡" + fx + "!", 0, 0);
  }
  g.restore();
  // ---- la escalera de equipos abajo (se iluminan los que ya se han formado)
  const yL = 1655, paso = Math.min(118, 980 / N), x0 = cx - (paso * (N - 1)) / 2, rl = Math.min(44, paso * 0.4);
  for (let k = 0; k < N; k++) {
    const x = x0 + k * paso, hecho = k <= maxL, s = D.spr[k], esc = rl / (s.width / 2 - 4);
    const nuevo = ultF >= 0 && P.fusiones[ultF].l === k && t - P.fusiones[ultF].t < 0.5 ? 1 - (t - P.fusiones[ultF].t) / 0.5 : 0;
    g.save(); g.globalAlpha = hecho ? 1 : 0.28; g.translate(x, yL); g.scale(1 + 0.35 * nuevo, 1 + 0.35 * nuevo);
    if (nuevo > 0) { g.shadowColor = P.bordes[k]; g.shadowBlur = 30 * nuevo; }
    g.drawImage(s, -s.width / 2 * esc, -s.height / 2 * esc, s.width * esc, s.height * esc);
    g.restore();
    if (k < N - 1) {
      g.fillStyle = `rgba(255,255,255,${k < maxL ? 0.8 : 0.25})`; g.beginPath();
      g.moveTo(x + paso / 2 - 7, yL - 9); g.lineTo(x + paso / 2 + 7, yL); g.lineTo(x + paso / 2 - 7, yL + 9); g.closePath(); g.fill();
    }
  }
  // ---- final: destello y confeti
  if (fin) {
    const e = t - tf;
    if (e < 0.6) { g.fillStyle = `rgba(255,245,210,${0.75 * (1 - e / 0.6) ** 2})`; g.fillRect(0, 0, W, H); }
    const fb = P.fusiones[P.fusiones.length - 1];
    for (let q = 0; q < 3; q++) {
      const u = (e - q * 0.18) / 1.2;
      if (u < 0 || u > 1) continue;
      g.strokeStyle = `rgba(255,215,90,${1 - u})`; g.lineWidth = 10 * (1 - u) + 2;
      g.beginPath(); g.arc(fb.x, fb.y, P.radios[N - 1] * (1 + 3.5 * u), 0, Math.PI * 2); g.stroke();
    }
    const confeti = ["#ffd75a", "#ffffff", fc === "#111111" ? "#cccccc" : fc, "#ff4f7a", "#4fd1ff"];
    for (let q = 0; q < 140; q++) {
      const x = W * hashF(q * 3.1) + Math.sin(e * 3 + q) * 30, y = -40 + (e * (380 + 420 * hashF(q * 5.7)) - 200 * hashF(q * 9.3)) ;
      if (y < -30 || y > H + 30) continue;
      g.save(); g.translate(x, y); g.rotate(e * (2 + 6 * hashF(q)) + q);
      g.fillStyle = confeti[q % confeti.length]; g.fillRect(-9, -5, 18, 10); g.restore();
    }
  }
}

// ======================================================================== MIL ANILLOS (Pol 09-12, shorts/anillos.py)
// Cientos de anillos finos con hueco; la bola rebota dentro del de dentro (radio fijo r0 en pantalla) y, al pasar por
// un hueco, el anillo desaparece y todos se acercan un paso (z = índice «visual» suavizado).
const arosGrad: Record<string, CanvasGradient[]> = {};
function pintaAros(g: CanvasRenderingContext2D, P: any, f: number) {
  const t = f / P.fps, CY = 1010, r0 = P.r0, sep = P.sep, fz = Math.min(f, P.z.length - 1), z = P.z[fz];
  const rot = P.t_rotura as number[];
  let k = 0;
  while (k < rot.length && rot[k] <= t + 1 / P.fps) k++;
  const tonos: number[] = P.tonos;
  g.fillStyle = P.fondo || "#120c1b"; g.fillRect(0, 0, W, H);
  // halo de color alrededor del disco
  const hv = g.createRadialGradient(CX, CY, r0 * 0.8, CX, CY, 1150);
  hv.addColorStop(0, P.halo); hv.addColorStop(0.55, P.halo.replace(/[\d.]+\)$/, "0.10)")); hv.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = hv; g.fillRect(0, 0, W, H);
  // degradados cónicos (8 variantes de luz que se alternan por anillo); giran muy despacio
  const clave = `${P.tonos.join(",")}|${Math.round(t * 20)}`;
  if (!arosGrad[clave]) {
    for (const kk of Object.keys(arosGrad)) delete arosGrad[kk];
    arosGrad[clave] = [0, 1, 2, 3, 4, 5, 6, 7].map((q) => {
      const cg = (g as any).createConicGradient(t * 0.15 + q * 0.04, CX, CY);
      tonos.forEach((h, i) => cg.addColorStop(i / tonos.length, `hsla(${h}, ${70 + q * 2}%, ${68 + (q % 4) * 4}%, 0.95)`));
      cg.addColorStop(1, `hsla(${tonos[0]}, ${70 + q * 2}%, ${68 + (q % 4) * 4}%, 0.95)`);
      return cg;
    });
  }
  const grads = arosGrad[clave];
  const hw = P.hw;
  // anillos que quedan (de fuera a dentro), hasta salir de la pantalla
  const rmax = Math.hypot(Math.max(CX, W - CX), Math.max(CY, H - CY)) + 4;
  const jmax = Math.min(P.total - 1, k + Math.ceil((rmax - r0) / sep) + 2);
  g.lineWidth = Math.max(1.6, sep * 0.34); g.lineCap = "butt";
  for (let j = jmax; j > k; j--) {
    const rr = r0 + (j - z) * sep;
    if (rr < r0 - 0.5) continue;
    const hc = P.base[j] + P.om[j] * t;
    g.strokeStyle = grads[j % 8];
    g.beginPath(); g.arc(CX, CY, rr, -(hc + hw), -(hc - hw + Math.PI * 2), true); g.stroke();
  }
  // el disco del contador (dentro del anillo de dentro)
  const rIn = k < P.total ? r0 + (k - z) * sep : r0;
  const fin = P.fuera !== null && t >= P.fuera;
  const ef = fin ? t - P.fuera : 0;
  const disco = g.createRadialGradient(CX, CY, 0, CX, CY, rIn);
  disco.addColorStop(0, "rgba(28,22,44,0.97)"); disco.addColorStop(1, "rgba(18,14,30,0.97)");
  g.fillStyle = disco; g.beginPath(); g.arc(CX, CY, rIn - 1, 0, Math.PI * 2); g.fill();
  // anillo de dentro: blanco fino mientras vuela, NEÓN cuando la bola se queda atrapada
  const tUlt = k ? rot[k - 1] : -9, quieta = Math.min(1, Math.max(0, (t - tUlt - 0.12) / 0.25));
  let epis = 0; for (const r of P.rachas) if (r[1] <= t) epis++;
  const neon = P.neones[epis % P.neones.length];
  if (k < P.total) {
    const hc = P.base[k] + P.om[k] * t;
    g.save();
    g.lineWidth = 2.5 + 4.5 * quieta; g.strokeStyle = quieta > 0.05 ? neon : "rgba(255,255,255,0.9)";
    g.shadowColor = quieta > 0.05 ? neon : "rgba(255,255,255,0.8)"; g.shadowBlur = 10 + 26 * quieta;
    g.globalAlpha = 0.75 + 0.25 * quieta;
    g.beginPath(); g.arc(CX, CY, rIn, -(hc + hw), -(hc - hw + Math.PI * 2), true); g.stroke();
    g.restore();
  }
  // contador
  const quedan = P.total - k;
  g.save(); g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#fff";
  const pul = fin ? 1 + 0.25 * Math.exp(-ef * 5) : 1;
  g.translate(CX, CY + 4); g.scale(pul, pul);
  g.font = `700 ${quedan >= 1000 ? 88 : 104}px ${FUENTE}`;
  if (fin) { g.shadowColor = neon; g.shadowBlur = 40 * Math.exp(-ef * 2); }
  g.fillText(String(quedan), 0, 0); g.restore();
  // la bola con estela (pantalla = sim + desfase de la vista)
  const tr = P.tray as number[];
  const pos = (ff: number) => {
    const x = tr[2 * ff], y = tr[2 * ff + 1], r = Math.hypot(x, y) || 1;
    let kf = 0; const tf = (ff + 1) / P.fps; while (kf < rot.length && rot[kf] <= tf) kf++;
    const extra = (kf - P.z[Math.min(ff, P.z.length - 1)]) * sep;
    const s = (r + (kf < P.total ? extra : 0)) / r;
    return [CX + x * s, CY - y * s];
  };
  for (let q = 9; q >= 1; q--) {
    const ff = Math.max(0, f - q), [x, y] = pos(ff);
    g.fillStyle = quieta > 0.05 ? neon : "#ffffff"; g.globalAlpha = 0.35 * (1 - q / 10);
    g.beginPath(); g.arc(x, y, P.rb * (1 - q / 14), 0, Math.PI * 2); g.fill();
  }
  g.globalAlpha = 1;
  const [bx, by] = pos(f);
  g.save(); g.shadowColor = "rgba(255,255,255,0.95)"; g.shadowBlur = 18; g.fillStyle = "#fff";
  g.beginPath(); g.arc(bx, by, P.rb, 0, Math.PI * 2); g.fill(); g.restore();
  // final: onda de luz
  if (fin && ef < 1.4) {
    const u = ef / 1.4;
    g.strokeStyle = neon; g.globalAlpha = 1 - u; g.lineWidth = 14 * (1 - u) + 2;
    g.beginPath(); g.arc(CX, CY, r0 * (1 + 5 * u), 0, Math.PI * 2); g.stroke(); g.globalAlpha = 1;
  }
}

// ======================================================================== composición
const cache: Record<string, any> = {};

const Lienzo: React.FC<{ plan: any }> = ({ plan }) => {
  const f = useCurrentFrame();
  const ref = useRef<HTMLCanvasElement>(null);
  // (Pol 09-12) fusión: escudos (PNG) cargados antes de pintar
  const [imgs, setImgs] = useState<HTMLImageElement[] | null>(null);
  useEffect(() => {
    if (plan.estilo !== "fusion") return;
    const h = delayRender("escudos");
    Promise.all((plan.cadena as string[]).map((id) => new Promise<HTMLImageElement>((ok) => {
      const im = new Image(); im.onload = () => ok(im); im.onerror = () => ok(im); im.src = staticFile(`satisfy/escudos/${id}.png`);
    }))).then((l) => { setImgs(l); continueRender(h); });
  }, [plan]);
  const datosF = useMemo(() => {
    if (plan.estilo !== "fusion" || !imgs) return null;
    const bin = atob(plan.pos);
    const u8 = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    const pos = new Int16Array(u8.buffer);
    const ini: number[] = [];
    let o = 0;
    for (const c of plan.cuantos) { ini.push(o); o += 6 * c; }
    return { pos, ini, img: imgs, spr: spritesFusion(plan, imgs) } as DatosF;
  }, [plan, imgs]);
  const datos = useMemo(() => {
    if (plan.estilo !== "pinzas") return null;
    const bin = atob(plan.pos);
    const buf = new ArrayBuffer(bin.length);
    const u8 = new Uint8Array(buf);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    const pos = new Int16Array(buf);
    const inicio: number[] = [];
    let o = 0;
    for (const c of plan.cuantas) { inicio.push(o); o += 2 * c; }
    return { pos, inicio, spr: sprites(plan.colores, plan.r * 470, plan.look?.bola || "esfera"), est: { f: -1, k: 0, col: new Int16Array(plan.max_bolas + 8) } as EstadoP };
  }, [plan]);
  useLayoutEffect(() => {
    const g = ref.current?.getContext("2d");
    if (!g) return;
    if (plan.estilo === "pinzas" && datos) pintaPinzas(g, plan, f, datos.est, datos.pos, datos.inicio, datos.spr);
    else if (plan.estilo === "fusion") { if (datosF) pintaFusion(g, plan, f, datosF); }
    else if (plan.estilo === "aros") pintaAros(g, plan, f);
    else if (plan.estilo === "notas") pintaNotas(g, plan, f);
    else pintaAnillos(g, plan, f);
    // marca de agua (como en los demás vídeos del canal)
    g.font = `700 32px ${letraDe(plan)}`; g.textAlign = "left"; g.textBaseline = "top";
    g.fillStyle = tintaDe(plan, 0.45); g.fillText(plan.marca || "Hush Satisfy Lab", 1080 * 0.03, 1920 * 0.042 - 16);
  }, [f, plan, datos, datosF]);
  return <canvas ref={ref} width={W} height={H} style={{ width: W, height: H }} />;
};

export const Satisfy2D: React.FC<S2Props> = (props) => {
  const ruta = props.plan || (getInputProps() as S2Props).plan;
  const [plan, setPlan] = useState<any>(cache[ruta] ?? null);
  const [h] = useState(() => (cache[ruta] ? null : delayRender(`plan ${ruta}`)));
  useEffect(() => {
    if (plan) return;
    fetch(staticFile(ruta)).then((r) => r.json()).then((p) => { cache[ruta] = p; setPlan(p); if (h !== null) continueRender(h); });
  }, [ruta, plan, h]);
  if (!plan) return <AbsoluteFill style={{ background: "#000" }} />;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Lienzo plan={plan} />
      {!props.mute && <Audio src={staticFile(plan.audio)} />}
    </AbsoluteFill>
  );
};
