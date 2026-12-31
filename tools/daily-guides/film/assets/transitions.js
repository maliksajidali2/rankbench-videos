// Motion (motion.dev) spring transitions for RankBench guides.
// Motion's spring() generator gives the physically based curve; we sample it at the
// composition time on every seek, so each frame is exact and renders are repeatable.
//  - each scene opens with an iris reveal from the side the 3D camera swings to
//  - title words rise in one by one on a soft spring
//  - the main card settles in with a small spring overshoot
// Called as initTransitions(tl) after the scenes are on the timeline.
(function () {
  const M = window.Motion;
  const curves = {};
  // spring from 0 to 1; returns value at seconds s (0 before start, 1 after it settles)
  function springAt(name, opts, s) {
    if (s <= 0) return 0;
    const g = curves[name] || (curves[name] = M.spring(Object.assign({ keyframes: [0, 1] }, opts)));
    return g.next(s * 1000).value;
  }
  const IRIS = { stiffness: 70, damping: 17, mass: 1 };      // smooth, no visible bounce
  const WORD = { stiffness: 170, damping: 16, mass: 0.9 };   // lively but settles fast
  const CARD = { stiffness: 120, damping: 11, mass: 1 };     // a small overshoot

  const items = [];

  function setup() {
    const cuts = window.__CUTS || [];
    cuts.forEach((c, i) => {
      const el = document.getElementById('s' + i);
      if (!el || c.x) return;   // mixed-style scenes (fx3.js) bring their own entrances
      const side = i % 2 ? 72 : 28;   // matches the camera swinging left/right in scene3d.js
      items.push({ kind: 'iris', el, st: c.t, x: c.k === 'hook' ? 50 : side });
      const title = el.querySelector('.title');
      if (title) {
        const words = title.textContent.trim().split(/\s+/);
        title.textContent = '';
        words.forEach((w, j) => {
          const s = document.createElement('span');
          s.className = 'tw'; s.textContent = w;
          s.style.cssText = 'display:inline-block;will-change:transform';
          title.appendChild(s); if (j < words.length - 1) title.appendChild(document.createTextNode(' '));
          items.push({ kind: 'word', el: s, st: c.t + 0.18 + j * 0.07 });
        });
      }
      const card = el.querySelector('.vis > *');
      if (card && c.k !== 'hook') items.push({ kind: 'card', el: card, st: c.t + 0.15 });
      if (c.k === 'hook') el.querySelectorAll('.hook-big').forEach((h) => items.push({ kind: 'card', el: h, st: c.t + 0.1 }));
    });
    const out = document.getElementById('outro');
    if (out && window.__OUTRO != null) items.push({ kind: 'iris', el: out, st: window.__OUTRO, x: 50 });
  }

  function apply(t) {
    for (const it of items) {
      const s = t - it.st;
      if (it.kind === 'iris') {
        const v = springAt('iris', IRIS, s);
        // fully open once settled, so nothing is ever clipped while the scene is read
        it.el.style.clipPath = v >= 0.999 || s > 2.5 ? 'none' : `circle(${(v * 135).toFixed(2)}% at ${it.x}% 50%)`;
      } else if (it.kind === 'word') {
        const v = springAt('word', WORD, s);
        it.el.style.transform = `translateY(${((1 - v) * 0.55).toFixed(4)}em)`;
        it.el.style.opacity = Math.min(1, Math.max(0, s * 4)).toFixed(3);
      } else if (it.kind === 'card') {
        const v = springAt('card', CARD, s);
        it.el.style.transform = `scale(${(0.9 + 0.1 * v).toFixed(4)})`;
      }
    }
  }

  window.initTransitions = function (tl) {
    if (!M || !M.spring) return;
    setup();
    let last = -1;
    const seek = (t) => { if (t !== last) { last = t; apply(t); } };
    window.addEventListener('hf-seek', (e) => seek(e.detail.time));
    window.__onTime = window.__onTime || [];
    window.__onTime.push(seek);
    tl.eventCallback('onUpdate', () => window.__onTime.forEach((f) => f(tl.time())));
    apply(0);
  };
})();
