/* Hero chart: plays one recorded sortie (assets/sortie.json, exported from uav-swarm/replay/trace.json,
   condition T3, learned policy). Positions, links, channels and the jammer are simulator output;
   only the dots that run along the links are decoration. */
(() => {
  const cv = document.getElementById('chart'), g = cv.getContext('2d'), btn = document.getElementById('toggle');
  const C = { land:'#d3e2cb', grid:'#8fa98a', ink:'#14263a', blue:'#134b93', mag:'#a01860', city:'#f4dc5c' };
  const RATE = 2.2;                                   // epochs per second (one epoch = 5 s of flight)
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let D, W, H, S, ox, oy, t = 60, last = 0, playing = !still, visible = true, raf = 0;

  const X = m => ox + m / D.area * S, Y = m => oy + S - m / D.area * S;

  function size() {
    const r = cv.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2);
    W = r.width; H = r.height; cv.width = W * dpr; cv.height = H * dpr; g.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (innerWidth <= 820) { S = W * .94; ox = W * .03; oy = (H - S) / 2; }
    else { S = Math.min(H * .94, W * .58); ox = W - S - Math.max(W * .03, (W - 1320) / 2); oy = (H - S) / 2; }
  }

  function graticule() {
    const km = S / 5, fade = innerWidth <= 820 ? () => 1 : x => Math.max(0, Math.min(1, (x - ox + km * 1.1) / (km * 1.6)));
    g.lineWidth = 1; g.strokeStyle = C.grid;
    for (let i = Math.floor(-ox / km); ox + i * km < W; i++) {
      const x = Math.round(ox + i * km) + .5; g.globalAlpha = .75 * fade(x); if (!g.globalAlpha) continue;
      g.beginPath(); g.moveTo(x, 0); g.lineTo(x, H);
      for (let k = Math.floor(-oy / km * 10); oy + k * km / 10 < H; k++) { const y = oy + k * km / 10, l = k % 5 ? 3 : 6; g.moveTo(x - l, y); g.lineTo(x + l, y); }
      g.stroke();
    }
    for (let j = Math.floor(-oy / km); oy + j * km < H; j++) {
      const y = Math.round(oy + j * km) + .5;
      for (let k = Math.floor(-ox / km * 10); ox + k * km / 10 < W; k++) {
        const x = ox + k * km / 10, l = k % 5 ? 3 : 6; g.globalAlpha = .75 * fade(x); if (!g.globalAlpha) continue;
        g.beginPath(); g.moveTo(x, y); g.lineTo(x + km / 10, y); g.moveTo(x, y - l); g.lineTo(x, y + l); g.stroke();
      }
    }
    g.globalAlpha = 1;
  }

  function label(s, x, y, color, align = 'left') {
    g.font = '700 13px B612, Verdana, sans-serif'; g.textAlign = align; g.textBaseline = 'middle';
    g.lineWidth = 4; g.lineJoin = 'round'; g.strokeStyle = C.land; g.strokeText(s, x, y); g.fillStyle = color; g.fillText(s, x, y);
  }
  function line(x1, y1, x2, y2, color, w, dash) {
    g.strokeStyle = color; g.lineWidth = w; g.setLineDash(dash || []); g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke(); g.setLineDash([]);
  }
  function quad(x, y, color) {
    const a = 7.5, r = 4.6; g.strokeStyle = color; g.lineWidth = 2; g.fillStyle = C.land;
    g.beginPath(); g.arc(x, y, 15, 0, 7); g.fill();
    g.beginPath(); g.moveTo(x - a, y - a); g.lineTo(x + a, y + a); g.moveTo(x + a, y - a); g.lineTo(x - a, y + a); g.stroke();
    for (const [i, j] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { g.beginPath(); g.arc(x + i * a, y + j * a, r, 0, 7); g.fill(); g.stroke(); }
    g.fillStyle = color; g.beginPath(); g.arc(x, y, 3.4, 0, 7); g.fill();
  }

  function draw() {
    const n = D.frames.length, i = Math.floor(t) % n, j = Math.min(i + 1, n - 1), f = t - Math.floor(t), e = f * f * (3 - 2 * f);
    const A = D.frames[i], B = D.frames[j], mix = (a, b) => a + (b - a) * e;
    const [, par, ch, , jc, , att, up] = A;
    const u = [...Array(6)].map((_, k) => [mix(A[0][2 * k], B[0][2 * k]), mix(A[0][2 * k + 1], B[0][2 * k + 1])]);
    const sq = [...Array(4)].map((_, k) => [mix(A[5][2 * k], B[5][2 * k]), mix(A[5][2 * k + 1], B[5][2 * k + 1])]);
    const jam = [mix(A[3][0], B[3][0]), mix(A[3][1], B[3][1])];
    const hit = k => jc.includes(ch[k]);              // sender's channel is being jammed, same rule as the 3D replay

    g.fillStyle = C.land; g.fillRect(0, 0, W, H); graticule();

    // Jammer's 2 km sensing range, drawn like a magenta airspace boundary: solid at the edge, fading inward
    const jx = X(jam[0]), jy = Y(jam[1]), R = D.r / D.area * S, v = g.createRadialGradient(jx, jy, R * .84, jx, jy, R);
    v.addColorStop(0, 'rgba(160,24,96,0)'); v.addColorStop(1, 'rgba(160,24,96,.34)');
    g.save(); g.beginPath(); g.arc(jx, jy, R, 0, 7); g.fillStyle = v; g.fill(); g.restore();

    const ground = [...sq, ...D.shelters];
    ground.forEach((p, k) => { if (att[k] >= 0 && up[att[k]] === 1) line(X(p[0]), Y(p[1]), X(u[att[k]][0]), Y(u[att[k]][1]), C.ink, 1, [2, 4]); });
    for (let k = 0; k < 6; k++) {
      if (par[k] < 0 || up[k] !== 1) continue;
      const q = par[k] === 6 ? D.cp : u[par[k]], c = hit(k) ? C.mag : C.blue, x1 = X(u[k][0]), y1 = Y(u[k][1]), x2 = X(q[0]), y2 = Y(q[1]);
      line(x1, y1, x2, y2, c, 2.5);
      const s = (t * .9 + k * .37) % 1; g.fillStyle = c; g.beginPath(); g.arc(x1 + (x2 - x1) * s, y1 + (y2 - y1) * s, 4, 0, 7); g.fill();
    }
    for (const p of D.shelters) { const x = X(p[0]), y = Y(p[1]); g.fillStyle = C.city; g.strokeStyle = C.ink; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x - 9, y + 7); g.lineTo(x, y - 9); g.lineTo(x + 9, y + 7); g.closePath(); g.fill(); g.stroke(); }
    for (const p of sq) { g.fillStyle = C.ink; g.fillRect(X(p[0]) - 4.5, Y(p[1]) - 4.5, 9, 9); }
    const cx = X(D.cp[0]), cy = Y(D.cp[1]); g.strokeStyle = C.blue; g.fillStyle = C.blue; g.lineWidth = 3;
    for (let a = 0; a < 4; a++) { const s = Math.sin(a * Math.PI / 2), c = Math.cos(a * Math.PI / 2); g.beginPath(); g.moveTo(cx + c * 9, cy + s * 9); g.lineTo(cx + c * 15, cy + s * 15); g.stroke(); }
    g.beginPath(); g.arc(cx, cy, 10, 0, 7); g.fill();
    g.strokeStyle = C.mag; g.lineWidth = 2.5; g.beginPath(); g.moveTo(jx - 8, jy + 9); g.lineTo(jx, jy - 10); g.lineTo(jx + 8, jy + 9); g.stroke(); g.fillStyle = C.mag; g.beginPath(); g.arc(jx, jy + 6, 2.6, 0, 7); g.fill();
    for (let k = 0; k < 6; k++) if (up[k] === 1) quad(X(u[k][0]), Y(u[k][1]), hit(k) ? C.mag : C.blue);

    label('Command post', cx - 12, cy + 28, C.blue);
    label('Jammer', jx + 15, jy, C.mag);
    label('Shelters', X(D.shelters[2][0]) + 16, Y(D.shelters[2][1]), C.ink);
  }

  function loop(now) {
    raf = 0; if (!playing || !visible) return;
    t = (t + Math.min(.05, (now - last) / 1000) * RATE) % (D.frames.length - 1); last = now; draw(); raf = requestAnimationFrame(loop);
  }
  const start = () => { if (!raf && playing && visible) { last = performance.now(); raf = requestAnimationFrame(loop); } };
  const sync = () => { btn.textContent = playing ? 'Pause' : 'Play'; };

  btn.addEventListener('click', () => { playing = !playing; sync(); start(); });
  sync();
  fetch('assets/sortie.json').then(r => r.json()).then(d => {
    D = d; size(); draw(); start();
    addEventListener('resize', () => { size(); draw(); });
    document.fonts.ready.then(draw);
    new IntersectionObserver(([x]) => { visible = x.isIntersecting; start(); }).observe(cv);
  });
})();
