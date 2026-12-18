// Keep scroll as the source of time. Only one decoder seek may be in flight.
(() => {
  const root = document.querySelector('#flight');
  const el = selector => root.querySelector(selector);
  const screen = el('.screen'), video = el('video'), parts = el('.parts');
  const intro = el('.flight-copy'), handoff = el('.handoff'), result = el('.outcome');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const portrait = matchMedia('(orientation: portrait)');
  const headings = ['Project Wigand', 'Components', 'Lift-off', 'Pullback', 'Relay swarm'];
  const base = 'assets/hero/';
  let data, view, pending = 0, target = 0, displayed = -1, canSeek = false;
  const active = () => root.classList.contains('playing');
  const labels = [...parts.querySelectorAll('p')].map(p => {
    const svg = name => {
      const node = document.createElementNS('http://www.w3.org/2000/svg', name);
      el('.parts svg').append(node);
      return node;
    };
    return {p, line:svg('polyline'), dot:svg('circle')};
  });

  function draw(points) {
    const rect = screen.getBoundingClientRect();
    labels.forEach(({p, line, dot}, i) => {
      const box = p.getBoundingClientRect();
      const x = points[i][0] * rect.width, y = points[i][1] * rect.height;
      let a, b, elbow;
      if (portrait.matches) {
        const up = box.top < rect.top + rect.height / 2;
        a = box.left - rect.left + box.width / 2;
        b = (up ? box.bottom + 7 : box.top - 7) - rect.top;
        elbow = [a, b + (y - b) * .55];
      } else {
        const left = box.left < rect.left + rect.width / 2;
        a = (left ? box.right + 8 : box.left - 8) - rect.left;
        b = box.top - rect.top + box.height / 2;
        elbow = [a + (x - a) * .48, b];
      }
      line.setAttribute('points', [a,b,...elbow,x,y].join(' '));
      dot.setAttribute('cx', x);
      dot.setAttribute('cy', y);
      dot.setAttribute('r', 3);
    });
  }

  function paint(f) {
    displayed = f;
    const chapter = [30,120,190,280].filter(n => f >= n).length;
    el('.readout span').textContent = '0' + (chapter + 1) + ' / 05';
    el('.readout b').textContent = headings[chapter];
    el('.readout span:last-child').textContent = f >= 380 ? 'Live chart ↓' : 'Scroll ↓';
    intro.hidden = f >= 50;
    intro.style.opacity = Math.min(1, (50 - f) / 15);
    handoff.hidden = f < 186 || f > 242;
    handoff.style.opacity = Math.min(1, (f-186)/14, (242-f)/12);
    result.hidden = f < 373;
    result.style.opacity = Math.min(1, (f-373)/11);
    parts.hidden = f < 75 || f > 142;
    if (!parts.hidden) {
      parts.style.opacity = Math.min(1, (f-75)/11, (142-f)/11);
      draw(data[view].frames[f-data[view].start]);
    }
    // Keep the studio exposure even as the curved walls move out of the shot.
    const t = Math.max(0, Math.min(1, (f-193)/45));
    const climb = Math.max(0, Math.min(1, (f-186)/10));
    video.style.filter = climb ? 'brightness(' + (1 + climb * (.115 - .075*t)) + ')' : '';
    video.style.opacity = f <= 22 ? 0 : '';
    root.style.setProperty('--wash', 'color-mix(in srgb, var(--studio), var(--land) '+ (t*100) +'%)');
  }

  function seek() {
    if (!canSeek || video.seeking || !active()) return;
    const actual = Math.round(video.currentTime * data.fps / data.step) * data.step;
    if (actual !== target) {
      video.currentTime = target / data.fps;
      return;
    }
    screen.classList.add('ready');
    if (displayed !== target) paint(target);
  }

  function update() {
    pending = 0;
    if (!active()) return;
    const range = root.offsetHeight - el('.flight-view').offsetHeight;
    const progress = Math.min(1, Math.max(0, -root.getBoundingClientRect().top / range));
    root.style.setProperty('--at', progress*100 + '%');
    target = Math.round(progress * (data.count/data.step - 1)) * data.step;
    seek();
  }
  function schedule() {
    if (!pending && active()) pending = requestAnimationFrame(update);
  }

  function fallback() {
    canSeek = false;
    root.classList.remove('playing');
    screen.classList.remove('ready');
    intro.hidden = false;
    intro.style.opacity = 1;
    parts.hidden = handoff.hidden = result.hidden = true;
    video.removeAttribute('src');
    video.load();
  }

  function load() {
    if (reduce.matches || !data || !video.canPlayType('video/mp4')) return fallback();
    view = portrait.matches ? 'phone' : 'wide';
    canSeek = false;
    screen.classList.remove('ready');
    root.classList.add('playing');
    paint(0);
    video.src = base + view + '.mp4';
    video.load();
    schedule();
  }

  video.addEventListener('loadeddata', () => {
    canSeek = video.readyState >= 2;
    schedule();
  });
  video.addEventListener('seeked', () => {
    if (!active() || !canSeek) return;
    paint(Math.round(video.currentTime * data.fps / data.step) * data.step);
    seek();
  });
  video.addEventListener('error', () => { if (video.hasAttribute('src')) fallback(); });
  addEventListener('scroll', schedule, {passive:true});
  addEventListener('resize', () => {
    if (active()) displayed = -1;
    schedule();
  });
  document.fonts.ready.then(() => { displayed = -1; schedule(); });
  portrait.addEventListener('change', load);
  reduce.addEventListener('change', load);
  fetch(base+'labels.json').then(r => r.json()).then(d => { data = d; load(); }).catch(fallback);
})();
