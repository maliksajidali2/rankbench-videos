// Motion for the mixed styles (style3.py). Everything is on the GSAP timeline or a pure function of the
// composition time, so any frame can be rendered in any order. q holds the times the cue words are spoken.
(function () {
  const seekers = [], clamp = (x) => Math.min(1, Math.max(0, x)), P = (t, a, b) => clamp((t - a) / (b - a));
  const W = window.__W || 1920, H = window.__H || 1080, TALL = H > W;
  const io = (x) => (x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2), out = (x) => 1 - Math.pow(1 - x, 4);
  let last = -1; const run = (t) => { if (t !== last) { last = t; seekers.forEach((f) => f(t)); } };
  window.addEventListener('hf-seek', (e) => run(e.detail.time)); window.__onTime = window.__onTime || []; window.__onTime.push(run);
  const rand = (s) => () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  const all = (el, s) => [...el.querySelectorAll(s)], one = (el, s) => el.querySelector(s);
  const type = (tl, list, at, len) => list.forEach((c, i) => tl.fromTo(c, { opacity: 0 }, { opacity: 1, duration: .01 }, at + (len * i) / list.length));
  const shake = (tl, el, at, d) => tl.fromTo(el, { x: -d }, { x: d, duration: .045, repeat: 5, yoyo: true, ease: 'none', immediateRender: false }, at).to(el, { x: 0, duration: .05 }, at + .28);

  // coloured squares that fly between two shapes; shapes are drawn on a small canvas and read back
  function dots(draw, w, h, step) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: true }); draw(g);
    const d = g.getImageData(0, 0, w, h).data, r = [];
    for (let y = 0; y < h; y += step) for (let x = 0; x < w; x += step) { const o = (y * w + x) * 4; if (d[o + 3] > 130) r.push([x, y, `rgb(${d[o]},${d[o + 1]},${d[o + 2]})`]); }
    return r;
  }

  const K = {
    burst(tl, el, st, dur, q) {
      const ch = all(el, '.q'), at = q[0], box = one(el, '.x-box'), b = all(el, '.g'), r = rand(77);
      tl.fromTo(box, { opacity: 0, scale: .9 }, { opacity: 1, scale: 1, duration: .2 }, st); type(tl, ch, st + .3, Math.max(1.4, at - .35 - st) - .3);
      // the caret follows the last typed letter (measured on every frame, because the font may load after this runs)
      const u = one(el, '.x-box u'), T = Math.max(1.4, at - .35 - st) - .3;
      seekers.push((t) => { if (t < st - .1 || t > at + 1) return; const c = ch[Math.min(ch.length - 1, Math.floor(clamp((t - st - .3) / T) * ch.length))], on = t > st + .3; u.style.transform = `translate(${c.offsetLeft + (on ? c.offsetWidth + 6 : 0)}px,${c.offsetTop - ch[0].offsetTop}px)`; });
      ch.forEach((c) => { const a = r() * 6.28, d = 420 + r() * 700;
        tl.to(c, { x: Math.cos(a) * d, y: Math.sin(a) * d * .6, rotation: r() * 500 - 250, scale: .8 + r() * 1.6, duration: .7, ease: 'power3.out' }, at).to(c, { opacity: 0, duration: .3 }, at + .4); });
      tl.to(box, { scale: 1.5, opacity: 0, duration: .3, ease: 'power2.out' }, at);
      b.forEach((c, i) => { const a = r() * 6.28, d = 500 + r() * 500; tl.fromTo(c, { x: Math.cos(a) * d, y: Math.sin(a) * d * .6, rotation: r() * 300 - 150, opacity: 0 }, { x: 0, y: 0, rotation: 0, opacity: 1, duration: .65, ease: 'power3.inOut' }, at + .12 + i * .022); });
      tl.fromTo(one(el, '.x-big'), { scale: 1 }, { scale: 1.06, duration: Math.max(.5, st + dur - at - .8), ease: 'none' }, at + .8);
    },
    film(tl, el, st, dur, q) {
      const fr = all(el, '.x-fr'), n = q.length, k = [[st, -3.2], [q[0] - .1, 0]]; q.slice(1).forEach((t, i) => k.push([Math.max(t - .32, k[k.length - 1][0] + .02), i], [t + .05, i + 1]));
      const pos = (t) => { if (t <= k[0][0]) return k[0][1]; for (let i = 1; i < k.length; i++) if (t < k[i][0]) { const x = (t - k[i - 1][0]) / (k[i][0] - k[i - 1][0]); return k[i - 1][1] + (k[i][1] - k[i - 1][1]) * (i === 1 ? out(x) : io(x)); } return n - 1 + 5 * Math.pow(P(t, st + dur - .5, st + dur), 3); };
      seekers.push((t) => { if (t < st - .1 || t > st + dur + .1) return; const p = pos(t);
        fr.forEach((f) => { const o = +f.dataset.j - p, a = o * .4, on = Math.abs(o) < 2.6; f.style.visibility = on ? 'visible' : 'hidden'; if (!on) return;
          f.style.transform = `translate3d(${1800 * Math.sin(a)}px,${Math.sin(t * .8) * 8}px,${1800 * (1 - Math.cos(a)) - 60}px) rotateY(${-a}rad)`; const hot = Math.abs(o) < .5; f.style.filter = `brightness(${hot ? 1.15 : .55})`; }); });
      tl.fromTo(one(el, '.x-film'), { rotationZ: -5, y: 60 }, { rotationZ: 1.5, y: 0, duration: dur, ease: 'power1.out' }, st);
    },
    slam(tl, el, st, dur, q) {
      const cv = one(el, '.x-cv'), g = cv.getContext('2d'), w = one(el, '.x-word'), r = rand(5), hit = q[0], txt = w.textContent, from = Math.max(0, st - .1); let D = null;
      const fs = parseFloat(getComputedStyle(w).fontSize), cy = w.offsetTop + w.offsetHeight / 2 + 10 * fs / 380;
      const init = () => { D = dots((c) => { c.font = `700 ${fs}px "Instrument Sans"`; c.letterSpacing = `${-fs * .03}px`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillStyle = '#ffb547'; c.fillText(txt, W / 2 - 5, cy); }, W, H, Math.max(8, Math.round(15 * fs / 380))).map(([x, y]) => { const a = r() * 6.28, d = 500 + r() * 900; return [x, y, x + Math.cos(a) * d, y + Math.sin(a) * d * .7, r() * .25, ['#ffb547', '#2f6bff', '#ef4a3c'][Math.floor(r() * 3)], Math.cos(a), Math.sin(a), 200 + r() * 700]; }); };
      seekers.push((t) => { if (t < from || t > st + dur + .1) return; if (!D) init(); g.clearRect(0, 0, W, H); const o = P(t, hit, hit + .8); if (o >= 1) return;
        for (const d of D) { const k = io(P(t, from + d[4], hit)), e = out(o); g.globalAlpha = Math.min(1, P(t, from, from + .3)) * (1 - o); g.fillStyle = k > .7 ? '#ffb547' : d[5]; g.fillRect(d[2] + (d[0] - d[2]) * k + d[6] * d[8] * e, d[3] + (d[1] - d[3]) * k + d[7] * d[8] * e, 11, 11); } g.globalAlpha = 1; });
      tl.fromTo(w, { opacity: 0, scale: 2.6 }, { opacity: 1, scale: 1, duration: .16, ease: 'power3.in' }, hit - .16); shake(tl, one(el, '.xv'), hit, 9);
      tl.fromTo(one(el, '.x-kick'), { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: .3 }, st + .2);
      all(el, '.x-chips div').forEach((c, i) => tl.fromTo(c, { opacity: 0, y: 60, scale: .6 }, { opacity: 1, y: 0, scale: 1, duration: .4, ease: 'back.out(2)' }, q[i + 1] || hit + 1 + i));
    },
    specs(tl, el, st, dur, q) {
      tl.fromTo(one(el, '.x-term'), { opacity: 0, y: 240, rotationX: -24 }, { opacity: 1, y: 0, rotationX: 0, duration: .6, ease: 'power3.out' }, st + .05);
      all(el, '.x-row').forEach((r, i) => { const c = all(r, '.q'), L = Math.min(1.5, .045 * c.length); type(tl, c, q[i] - .1, L);
        tl.fromTo(one(r, '.x-ok'), { opacity: 0, scale: 0 }, { opacity: 1, scale: 1, duration: .3, ease: 'back.out(3)' }, q[i] + L + .1);
        tl.fromTo(r, { backgroundColor: '#2f6bff00' }, { backgroundColor: '#2f6bff33', duration: .2, repeat: 1, yoyo: true, repeatDelay: L }, q[i] - .1); });
    },
    flow(tl, el, st, dur, q) {
      const N = all(el, '.x-node'), pl = one(el, '.x-pulse'), ln = one(el, '.x-line i'), e = N.length - 1, ax = TALL ? 'y' : 'x', sc = TALL ? 'scaleY' : 'scaleX', d = (TALL ? 900 : 1340) / e;
      N.forEach((n, i) => { tl.fromTo(n, { opacity: 0, y: 50 }, { opacity: .5, y: 0, duration: .4, ease: 'power3.out' }, st + .15 + i * .08);
        const c = one(n, '.x-ic'); tl.to(n, { opacity: 1, duration: .15 }, q[i]).to(c, { backgroundColor: i === e ? '#0f4a37' : '#1c3a80', borderColor: i === e ? '#33d49a' : '#5b8cff', color: '#ffffff', duration: .2 }, q[i]).fromTo(c, { scale: 1 }, { scale: 1.16, duration: .16, repeat: 1, yoyo: true, ease: 'power2.out' }, q[i]);
        if (i) { const L = Math.min(.5, q[i] - q[i - 1]); tl.fromTo(pl, { [ax]: d * (i - 1) }, { [ax]: d * i, duration: L, ease: 'power2.inOut', immediateRender: false }, q[i] - L); tl.fromTo(ln, { [sc]: (i - 1) / e }, { [sc]: i / e, duration: L, ease: 'power2.inOut', immediateRender: i === 1 }, q[i] - L); } });
      tl.fromTo(pl, { scale: 0 }, { scale: 1, duration: .25 }, q[0] - .1); tl.to(pl, { scale: 0, duration: .3 }, q[e] + .1);
    },
    cards(tl, el, st, dur, q) {
      all(el, '.x-hole').forEach((c, i) => tl.fromTo(c, { opacity: 0, scale: .9 }, { opacity: 1, scale: 1, duration: .3 }, st + .3 + i * .1).to(c, { opacity: 0, duration: .15 }, q[i]));
      all(el, '.x-card').forEach((c, i) => { const m = (q.length - 1) / 2, s = TALL ? (i % 2 ? 2 : -2) : (i - m) * 3; tl.fromTo(c, { x: W / 2 - 100 - c.offsetLeft, y: 900, rotationZ: 40 - i * 20, rotationY: 170, opacity: 0 }, { x: 0, y: TALL ? 0 : Math.abs(i - m) * 12, rotationZ: s, rotationY: 0, opacity: 1, duration: .55, ease: 'power3.out' }, q[i] - .28);
        tl.to(c, { y: '-=14', duration: .22, yoyo: true, repeat: 1, ease: 'sine.inOut' }, Math.min(st + dur - 1, q[q.length - 1] + 1) + i * .08); });
    },
    count(tl, el, st, dur, q) {
      const L = 1.3; tl.fromTo(one(el, '.x-num'), { opacity: 0, scale: .8 }, { opacity: 1, scale: 1, duration: .4, ease: 'power3.out' }, st + .2);
      const fs = parseFloat(getComputedStyle(one(el, '.x-num')).fontSize); all(el, '.x-reel').forEach((r, i) => tl.fromTo(r.firstChild, { y: 0 }, { y: -fs * (+r.dataset.n + 10 * Math.min(3, i + 1)), duration: L, ease: 'power2.out' }, q[0]));
      tl.fromTo(one(el, '.x-num em'), { opacity: 0, x: -30 }, { opacity: 1, x: 0, duration: .25 }, q[0] + L); tl.fromTo(one(el, '.x-num'), { filter: 'brightness(1)' }, { filter: 'brightness(1.7)', duration: .1, yoyo: true, repeat: 1, immediateRender: false }, q[0] + L);
      tl.fromTo(one(el, '.x-lab'), { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: .4 }, q[0] - .6); tl.fromTo(one(el, '.x-note'), { opacity: 0 }, { opacity: 1, duration: .4 }, st + .6);
    },
    dialog(tl, el, st, dur, q) {
      const A = all(el, '.x-asks div'), yes = one(el, '.yes'), cur = one(el, '.x-cur'), go = q[q.length - 1] + .1;
      tl.fromTo(one(el, '.x-dlg'), { opacity: 0, scale: .7 }, { opacity: 1, scale: 1, duration: .4, ease: 'back.out(1.6)' }, st + .25); tl.fromTo(one(el, '.x-eg'), { opacity: 0 }, { opacity: 1, duration: .3 }, st + .7);
      A.forEach((a, i) => { tl.fromTo(a, { opacity: 0, y: 60 }, { opacity: 1, y: 0, duration: .22, ease: 'power3.out' }, i ? q[i] : Math.min(q[0], st + .9)); if (i < A.length - 1) tl.to(a, { opacity: 0, y: -60, duration: .16 }, q[i + 1] - .06); });
      tl.fromTo(cur, { x: 420, y: 260, opacity: 0 }, { x: 0, y: 0, opacity: 1, duration: 1, ease: 'power2.inOut' }, go - 1.1); tl.to(cur, { scale: .8, duration: .08, yoyo: true, repeat: 1 }, go);
      tl.to(yes, { scale: .92, backgroundColor: '#33d49a', duration: .1 }, go).to(yes, { scale: 1.08, duration: .2, ease: 'back.out(3)' }, go + .1);
    },
    toggle(tl, el, st, dur, q) {
      const at = q[0] + .1; tl.fromTo(one(el, '.x-tog'), { opacity: 0, x: -500 }, { opacity: 1, x: 0, duration: .5, ease: 'power3.out' }, st + .1);
      tl.fromTo(one(el, '.x-sw i'), { x: 0 }, { x: 96, duration: .18, ease: 'power2.inOut' }, at - .09); tl.to(one(el, '.x-sw'), { backgroundColor: '#ef4a3c', duration: .15 }, at); tl.to(one(el, '.x-tog'), { borderColor: '#ef4a3c', duration: .2 }, at);
      all(el, '.x-sh').forEach((c, i) => { tl.fromTo(c, { opacity: 0, rotationX: -80, transformOrigin: '50% 0%' }, { opacity: 1, rotationX: 0, duration: .5, ease: 'back.out(1.5)' }, q[i + 1] - .1); tl.fromTo(one(c, 'b'), { scale: 1 }, { scale: 1.12, duration: .5, repeat: Math.max(1, Math.floor((st + dur - q[i + 1] - .8) / .5)), yoyo: true, ease: 'sine.inOut' }, q[i + 1] + .4); });
    },
    receipt(tl, el, st, dur, q) {
      const r = one(el, ".x-rec"); tl.fromTo(one(el, '.x-slot'), { opacity: 0, scaleX: .3 }, { opacity: 1, scaleX: 1, duration: .4 }, st + .1);
      tl.fromTo(r, { y: 570 }, { y: 156 + 92 * all(el, '.x-rr').length, duration: .5, ease: 'steps(5)' }, st + .5);
      const R = all(el, '.x-rr'); R.forEach((x, i) => { type(tl, all(x, '.q'), q[i] - .15, .55); tl.to(r, { y: 156 + 92 * (R.length - 1 - i), duration: .3, ease: 'steps(5)' }, q[i] - .3); });
      tl.to(r, { y: 6, duration: .5, ease: 'steps(6)' }, q[q.length - 1] + .8); tl.to(r, { y: -14, rotation: 1.5, duration: .25, ease: 'power2.out' }, st + dur - 1);
    },
    alerts(tl, el, st, dur, q) { all(el, '.x-al').forEach((a, i) => { tl.fromTo(a, { opacity: 0, scale: 1.5, y: -120 }, { opacity: 1, scale: 1, y: 0, duration: .22, ease: 'power3.in' }, q[i] - .12); shake(tl, a, q[i] + .1, 10); }); },
    doors(tl, el, st, dur, q) { all(el, '.x-door').forEach((d, i) => { tl.fromTo(d, { opacity: 0, rotationY: i ? 95 : -95 }, { opacity: 1, rotationY: 0, duration: .65, ease: 'power3.out' }, q[i] - .15); }); tl.to(one(el, '.yes'), { opacity: .4, duration: .4 }, q[1]).to(one(el, '.yes'), { opacity: 1, duration: .4 }, st + dur - 1.2); },
    stamp(tl, el, st, dur, q) {
      const s = one(el, '.x-stamp'), p = one(el, '.x-paper'), at = q[0] + .12; tl.fromTo(p, { opacity: 0, y: 500, rotationZ: 5 }, { opacity: 1, y: 0, rotationZ: 0, duration: .55, ease: 'power3.out' }, st + .05);
      tl.fromTo(s, { opacity: 0, scale: 2.8, rotationZ: -14 }, { opacity: .92, scale: 1, rotationZ: -4, duration: .18, ease: 'power3.in' }, at - .18); tl.fromTo(p, { scale: 1 }, { scale: .97, duration: .06, yoyo: true, repeat: 1, immediateRender: false }, at);
      tl.fromTo(one(el, '.x-note'), { opacity: 0 }, { opacity: 1, duration: .4 }, Math.min(st + .8, at + .6));
    },
    write(tl, el, st, dur, q) {
      const w = all(el, '.wd'), g = Math.min(.3, dur * .45 / w.length), u = one(el, '.x-mk u');
      w.forEach((x, i) => tl.fromTo(x, { opacity: 0, y: 46, rotationX: -50 }, { opacity: 1, y: 0, rotationX: 0, duration: .4, ease: 'power3.out' }, st + .25 + i * g));
      tl.fromTo(u, { scaleX: 0 }, { scaleX: 1, duration: .35, ease: 'power2.inOut' }, st + .3 + g * w.length + .1);
      tl.fromTo(one(el, '.x-write'), { scale: 1 }, { scale: 1.04, duration: dur, ease: 'none' }, st);
    },
  };

  window.scene3 = function (sel, kind, st, dur, q) {
    const el = document.querySelector(sel); tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: .2 }, st);
    all(el, '.a').forEach((x, i) => tl.fromTo(x, { opacity: 0, x: -50 }, { opacity: 1, x: 0, duration: .45, ease: 'power3.out' }, st + .1 + i * .08));
    K[kind](tl, el, st, dur, q); tl.to(el, { opacity: 0, duration: .22 }, st + dur - .22);
  };
  window.chapter3 = function (sel, kind, a, L) {
    const el = document.querySelector(sel), h = one(el, '.y-h'), b = a + L;
    if (kind === 'tiles') all(el, '.y-t i').forEach((x, i) => { const d = ((i % 16) + Math.floor(i / 16)) * .018; tl.fromTo(x, { scale: 0, rotation: 90 }, { scale: 1.02, rotation: 0, duration: .22, ease: 'power2.out' }, a + d).to(x, { scale: 0, rotation: -90, duration: .2, ease: 'power2.in' }, b - .62 + d); });
    if (kind === 'roll') { const r = one(el, '.y-r'); tl.fromTo(r, { yPercent: 100 }, { yPercent: 0, duration: .4, ease: 'power3.out' }, a).to(r, { yPercent: -100, duration: .4, ease: 'power3.in' }, b - .4); }
    if (kind === 'fold') { const l = one(el, '.y-l'), g = one(el, '.y-g'); tl.fromTo(l, { rotationY: -100 }, { rotationY: 0, duration: .42, ease: 'power2.in' }, a).fromTo(g, { rotationY: 100 }, { rotationY: 0, duration: .42, ease: 'power2.in' }, a).to(l, { rotationY: -100, duration: .4, ease: 'power2.in' }, b - .4).to(g, { rotationY: 100, duration: .4, ease: 'power2.in' }, b - .4); }
    tl.fromTo(h, { opacity: 0, y: kind === 'roll' ? 300 : 0, scale: kind === 'roll' ? 1 : 1.3 }, { opacity: 1, y: 0, scale: 1, duration: .25, ease: 'power3.out' }, a + .34).to(h, { opacity: 0, duration: .15 }, b - .5);
  };
  // outro: coloured squares gather into the logo before the lockup
  window.outro3 = function (tl, st) {
    const box = document.getElementById('outro'), cv = document.createElement('canvas'); cv.width = W; cv.height = H; cv.style.cssText = 'position:absolute;inset:0;z-index:2'; box.appendChild(cv);
    const g = cv.getContext('2d'), logo = one(box, '.logo'), r = rand(91); let D = null, img = new Image(); img.src = 'assets/logo.png';
    window.__hf.buildReady.outro3 = img.decode().then(() => document.fonts.ready).then(() => { const a = logo.getBoundingClientRect(); const cy = logo.offsetTop + 130 + (logo.offsetParent === box ? 0 : logo.offsetParent.offsetTop);
      D = dots((c) => c.drawImage(img, 0, 0, 260, 260), 260, 260, 7).map(([x, y, c]) => { const a = r() * 6.28, d = 500 + r() * 900; return [W / 2 - 130 + x, cy - 130 + y, c, W / 2 + Math.cos(a) * d, H / 2 + Math.sin(a) * d * .7, r() * .25]; }); });
    seekers.push((t) => { if (!D || t < st - .1) return; g.clearRect(0, 0, W, H); if (t > st + 1.25) return; g.globalAlpha = P(t, st, st + .25) * (1 - P(t, st + 1, st + 1.2)); for (const d of D) { const k = io(P(t, st + d[5], st + 1)); g.fillStyle = d[2]; g.fillRect(d[3] + (d[0] - d[3]) * k, d[4] + (d[1] - d[4]) * k, 7.4, 7.4); } });
  };
})();
