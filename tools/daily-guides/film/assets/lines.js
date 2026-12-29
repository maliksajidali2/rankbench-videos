// svg.js line layer for RankBench guides: hand-drawn underlines, chapter icons,
// stat gauges, bar trend lines, strike-throughs and an outro orbit.
// svg.js builds the shapes; every motion is a GSAP tween on the main timeline,
// so HyperFrames can seek any frame exactly (svg.js's own runner is never started).
// Called from the page as drawLines(tl) after the scenes are on the timeline.
(function () {
  const AMBER = '#ffb547', BLUE = '#5b8cff', GREEN = '#33d49a', RED = '#ef4a3c';

  function svgIn(el, w, h, css) {
    const d = SVG().addTo(el).size(w, h).viewbox(0, 0, w, h);
    d.node.setAttribute('class', 'lines-svg');
    d.node.style.cssText = 'position:absolute;overflow:visible;pointer-events:none;' + (css || '');
    return d;
  }
  function stroke(p, color, width) {
    return p.fill('none').stroke({ color, width, linecap: 'round', linejoin: 'round' });
  }
  // draw a path on from its start, at time `at`, over `dur`
  function drawOn(tl, p, at, dur, ease) {
    const len = Math.ceil(p.length ? p.length() : p.node.getTotalLength());
    p.attr({ 'stroke-dasharray': len + ' ' + len, 'stroke-dashoffset': len });
    tl.fromTo(p.node, { attr: { 'stroke-dashoffset': len } }, { attr: { 'stroke-dashoffset': 0 }, duration: dur, ease: ease || 'power2.inOut' }, at);
    return len;
  }
  // a hand-drawn underline: a slightly wavy stroke with a little overshoot hook
  function squiggle(w) {
    const y = 14;
    return `M4 ${y + 4} C ${w * 0.25} ${y - 6}, ${w * 0.5} ${y + 10}, ${w * 0.78} ${y - 2} S ${w - 8} ${y - 6}, ${w - 4} ${y + 2}`;
  }
  const ICONS = {
    // warning triangle, magnifier, wrench, check in circle (24x24 grid)
    'The problem': ['M12 3 L22 20 L2 20 Z', 'M12 9 L12 14', 'M12 17 L12 17.2'],
    'Diagnosis': ['M10.5 3.5 A7 7 0 1 1 10.49 3.5', 'M15.5 15.5 L21 21'],
    'The fix': ['M14.5 6.5 A4.5 4.5 0 1 0 17.5 9.5 L21 6 L18 3 Z', 'M14 10 L4 20'],
    'Check it worked': ['M12 2.5 A9.5 9.5 0 1 1 11.99 2.5', 'M7.5 12.5 L10.5 15.5 L16.5 9'],
  };

  function scene(tl, el, c, i) {
    const st = c.t, dur = c.d;
    // 1. chapter icon drawn beside the chapter label
    const chap = el.querySelector('.chap');
    if (chap) {
      const name = Object.keys(ICONS).find((k) => chap.textContent.toLowerCase().includes(k.toLowerCase()));
      if (name) {
        chap.style.display = 'flex'; chap.style.alignItems = 'center'; chap.style.gap = '14px';
        const s = svgIn(chap, 34, 34, 'position:relative;order:-1');
        const g = s.group().transform({ scale: 34 / 24, origin: [0, 0] });
        ICONS[name].forEach((d, j) => drawOn(tl, stroke(g.path(d), AMBER, 2.2), st + 0.3 + j * 0.25, 0.7));
      }
    }
    // 2. hand-drawn underline under every title
    const title = el.querySelector('.title');
    if (title) {
      const w = Math.min(420, Math.max(220, title.offsetWidth * 0.5));
      const s = svgIn(title, w, 30, 'left:4px;bottom:-34px');
      drawOn(tl, stroke(s.path(squiggle(w)), c.k === 'hook' ? AMBER : RED, 7), st + 0.75, 0.8, 'power3.out');
    }
    // 3. hook: a big amber swoosh under the headline
    const big = el.querySelector('.hook-big');
    if (big) {
      big.style.position = 'relative';
      const w = Math.min(900, big.offsetWidth * 0.6);
      const s = svgIn(big, w, 40, 'left:0;bottom:-46px');
      drawOn(tl, stroke(s.path(squiggle(w)), AMBER, 10), st + 1.1, 1.0, 'power3.out');
    }
    // 4. stat: a gauge line under the number, filled to the percentage when there is one
    const num = el.querySelector('.stat .num');
    if (num) {
      const card = num.parentElement; card.style.position = 'relative';
      const m = /(\d+(?:\.\d+)?)\s*%/.exec(num.textContent);
      const pct = m ? Math.min(100, parseFloat(m[1])) / 100 : 1;
      const w = Math.min(620, card.clientWidth - 120);
      const s = svgIn(card, w, 20, `left:50%;margin-left:${-w / 2}px;top:${num.offsetTop + num.offsetHeight + 6}px`);
      stroke(s.line(10, 10, w - 10, 10), '#22314f', 12);
      const fill = stroke(s.line(10, 10, 10 + (w - 20) * pct, 10), m ? AMBER : BLUE, 12);
      drawOn(tl, fill, st + 1.0, 1.3, 'power3.out');
    }
    // 5. bars: a trend line with dots joining the bar tops, drawn after the bars grow
    const bw = el.querySelector('.bars .bw');
    if (bw) {
      bw.style.position = 'relative';
      const bars = [...bw.querySelectorAll('.b')];
      const pts = bars.map((b) => [b.offsetLeft + b.offsetWidth / 2, b.offsetTop - 22]);
      if (pts.length > 1) {
        const s = svgIn(bw, bw.clientWidth, bw.clientHeight, 'left:0;top:0');
        const d = 'M' + pts.map((p) => p.join(' ')).join(' L');
        drawOn(tl, stroke(s.path(d), AMBER, 6), st + 1.6, 1.2);
        pts.forEach((p, j) => {
          const dot = s.circle(18).center(p[0], p[1]).fill(AMBER).stroke({ color: '#0a1120', width: 4 });
          tl.fromTo(dot.node, { opacity: 0, scale: 0, transformOrigin: '50% 50%' }, { opacity: 1, scale: 1, duration: 0.35, ease: 'back.out(3)' }, st + 1.6 + (1.2 * j) / (pts.length - 1));
        });
      }
    }
    // 6. compare: strike through the wrong side's answer
    el.querySelectorAll('.side.bad .sv').forEach((sv) => {
      sv.style.position = 'relative';
      const w = sv.offsetWidth, h = sv.offsetHeight;
      const s = svgIn(sv, w, h, 'left:0;top:0');
      drawOn(tl, stroke(s.path(`M-6 ${h * 0.62} C ${w * 0.3} ${h * 0.5}, ${w * 0.7} ${h * 0.58}, ${w + 6} ${h * 0.44}`), RED, 7), st + Math.min(dur * 0.45, 3.2), 0.6);
    });
    // 7. list marked done: a green ring drawn around each tick
    el.querySelectorAll('.tick.ok').forEach((tk, j) => {
      tk.style.position = 'relative';
      const s = svgIn(tk, 96, 96, 'left:-13px;top:-13px');
      drawOn(tl, stroke(s.path('M48 6 A42 42 0 1 1 47.9 6'), GREEN, 4), st + 1.2 + j * 0.45, 0.7);
    });
  }

  function outro(tl, st) {
    const el = document.getElementById('outro'), logo = el && el.querySelector('.logo');
    if (!logo) return;
    const box = document.createElement('div');
    box.style.cssText = 'position:relative;width:260px;height:260px';
    logo.parentNode.insertBefore(box, logo); box.appendChild(logo);
    const s = svgIn(box, 420, 420, 'left:-80px;top:-80px');
    const a = stroke(s.path('M210 20 A190 190 0 1 1 209.9 20'), BLUE, 4);
    const b = stroke(s.path('M210 48 A162 162 0 1 0 210.1 48'), RED, 3);
    drawOn(tl, a, st + 0.3, 1.4, 'power2.out');
    drawOn(tl, b, st + 0.55, 1.4, 'power2.out');
    tl.fromTo(s.node, { rotation: -30, transformOrigin: '50% 50%' }, { rotation: 30, duration: 6.5, ease: 'sine.inOut' }, st);
  }

  window.drawLines = function (tl) {
    const cuts = window.__CUTS || [];
    const run = () => {
      cuts.forEach((c, i) => { const el = document.getElementById('s' + i); if (el) scene(tl, el, c, i); });
      if (window.__OUTRO != null) outro(tl, window.__OUTRO);
      tl.seek(tl.time(), false);
    };
    // measure after the brand font has loaded, so lines fit the real text
    window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
    window.__hf.buildReady.lines = document.fonts.ready.then(run);
  };
})();
