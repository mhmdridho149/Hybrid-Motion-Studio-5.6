/* HMS Particles Engine v2 — deterministic, canvas-only, low-load. */
(function (global) {
  "use strict";
  const PRESETS = {
    "ambient-dust": {
      n: 22,
      color: [255, 205, 126],
      speed: 0.12,
      size: 2.0,
      kind: "dot",
      alpha: 0.18,
    },
    "digital-pulse": {
      n: 18,
      color: [80, 220, 255],
      speed: 0.24,
      size: 2.2,
      kind: "square",
      alpha: 0.15,
    },
    "bokeh-night": {
      n: 12,
      color: [163, 176, 255],
      speed: 0.07,
      size: 10,
      kind: "bokeh",
      alpha: 0.11,
    },
    "rain-mist": {
      n: 18,
      color: [177, 208, 224],
      speed: 0.34,
      size: 1.6,
      kind: "rain",
      alpha: 0.13,
    },
    "rising-sparks": {
      n: 16,
      color: [255, 154, 85],
      speed: 0.28,
      size: 2.0,
      kind: "spark",
      alpha: 0.16,
    },
    "sakura-petals": {
      n: 16,
      color: [255, 183, 206],
      speed: 0.16,
      size: 4,
      kind: "petal",
      alpha: 0.22,
    },
    starfield: {
      n: 26,
      color: [226, 236, 255],
      speed: 0.02,
      size: 1.4,
      kind: "star",
      alpha: 0.2,
    },
    "ember-glow": {
      n: 18,
      color: [255, 138, 64],
      speed: 0.2,
      size: 3,
      kind: "ember",
      alpha: 0.18,
    },
    "tech-grid": {
      n: 16,
      color: [70, 200, 235],
      speed: 0.16,
      size: 2.4,
      kind: "square",
      alpha: 0.14,
    },
    "snow-soft": {
      n: 24,
      color: [236, 244, 255],
      speed: 0.1,
      size: 2.2,
      kind: "snow",
      alpha: 0.2,
    },
  };
  function rand(seed) {
    let x = seed >>> 0;
    return () => {
      x = (x * 1664525 + 1013904223) >>> 0;
      return x / 4294967296;
    };
  }
  function draw(canvas, preset, time, seed = 7, density = 0.5) {
    if (!canvas) return;
    const ctx = canvas.getContext("2d", { alpha: true });
    if (!ctx) return;
    const w = canvas.width || 1080,
      h = canvas.height || 1920;
    ctx.clearRect(0, 0, w, h);
    const p = PRESETS[preset] || PRESETS["ambient-dust"];
    const r = rand(seed);
    const count = Math.max(
      0,
      Math.min(30, Math.round(p.n * Math.max(0, Math.min(1, density)))),
    );
    const beatPhase = ((time % 3) + 3) % 3;
    const beat = 1 + 0.055 * Math.exp(-beatPhase * 2.8);
    for (let i = 0; i < count; i++) {
      const x0 = r() * w,
        y0 = r() * h,
        phase = r() * Math.PI * 2,
        rate = p.speed * (0.55 + r());
      const dir = p.kind === "rain" ? 1 : -1;
      const y =
        ((((y0 + dir * time * rate * 340) % (h + 100)) + (h + 100)) %
          (h + 100)) -
        50;
      const x = x0 + Math.sin(time * 0.22 + phase) * 22;
      const pulse = (0.68 + 0.32 * Math.sin(time * 0.9 + phase)) * beat;
      const [cr, cg, cb] = p.color;
      ctx.globalAlpha = p.alpha * pulse;
      ctx.fillStyle = `rgb(${cr},${cg},${cb})`;
      if (p.kind === "rain") ctx.fillRect(x, y, 1.4, 10 + r() * 9);
      else if (p.kind === "square") ctx.fillRect(x, y, p.size, p.size);
      else if (p.kind === "bokeh") {
        ctx.beginPath();
        ctx.arc(x, y, p.size * (0.7 + 0.3 * pulse), 0, Math.PI * 2);
        ctx.fill();
      } else if (p.kind === "spark") {
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(-0.32);
        ctx.fillRect(0, 0, p.size, p.size * 3.2);
        ctx.restore();
      } else if (p.kind === "petal") {
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(time * 0.5 + phase);
        ctx.beginPath();
        ctx.ellipse(0, 0, p.size * 1.6, p.size * 0.8, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      } else if (p.kind === "star") {
        ctx.globalAlpha =
          p.alpha *
          Math.max(0, 0.15 + 0.85 * Math.abs(Math.sin(time * 0.7 + phase)));
        ctx.beginPath();
        ctx.arc(x, y, p.size * (0.6 + 0.4 * pulse), 0, Math.PI * 2);
        ctx.fill();
      } else if (p.kind === "ember") {
        const g = ctx.createRadialGradient(x, y, 0, x, y, p.size * 3.2);
        g.addColorStop(0, `rgba(${cr},${cg},${cb},${p.alpha * pulse})`);
        g.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(x, y, p.size * 2.2, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = `rgb(${cr},${cg},${cb})`;
      } else if (p.kind === "snow") {
        ctx.beginPath();
        ctx.arc(x, y, p.size * (0.6 + 0.4 * pulse), 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.beginPath();
        ctx.arc(x, y, p.size * (0.55 + 0.45 * pulse), 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
  }
  global.HMSParticles = { draw, PRESETS: Object.keys(PRESETS) };
})(window);
