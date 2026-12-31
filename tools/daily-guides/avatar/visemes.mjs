// vis.ts
import { readFileSync, writeFileSync } from "fs";

// visemeModel.ts
function parseVisemeModel(buffer) {
  const headLen = new DataView(buffer).getUint32(0, true);
  const header = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, headLen)));
  const tensors = {};
  for (const { name, shape, offset } of header.tensors) {
    tensors[name] = new Float32Array(buffer, 4 + headLen + offset * 4, shape.reduce((a, b2) => a * b2, 1));
  }
  return { ...header, tensors };
}
function melFilterbank({ SR, NFFT, N_MELS, FMIN, FMAX }) {
  const toMel = (f2) => 2595 * Math.log10(1 + f2 / 700);
  const toHz = (m) => 700 * (10 ** (m / 2595) - 1);
  const step = (toMel(FMAX) - toMel(FMIN)) / (N_MELS + 1);
  const edges = Array.from({ length: N_MELS + 2 }, (_, i) => toHz(toMel(FMIN) + step * i));
  const bins = NFFT / 2 + 1;
  const fb = new Float32Array(N_MELS * bins);
  for (let m = 0; m < N_MELS; m += 1) {
    const [a, b2, c] = [edges[m], edges[m + 1], edges[m + 2]];
    for (let k = 0; k < bins; k += 1) {
      const hz = k * SR / NFFT;
      fb[m * bins + k] = Math.max(0, Math.min((hz - a) / (b2 - a), (c - hz) / (c - b2)));
    }
  }
  return fb;
}
function fft(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i += 1) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      [re[i], re[j]] = [re[j], re[i]];
      [im[i], im[j]] = [im[j], im[i]];
    }
  }
  for (let len = 2; len <= n; len <<= 1) {
    const ang = -2 * Math.PI / len;
    const half = len / 2;
    for (let i = 0; i < n; i += len) {
      for (let k = 0; k < half; k += 1) {
        const wr = Math.cos(ang * k);
        const wi = Math.sin(ang * k);
        const vr = re[i + k + half] * wr - im[i + k + half] * wi;
        const vi = re[i + k + half] * wi + im[i + k + half] * wr;
        re[i + k + half] = re[i + k] - vr;
        im[i + k + half] = im[i + k] - vi;
        re[i + k] += vr;
        im[i + k] += vi;
      }
    }
  }
}
function matAdd(y, W, x, outs, ins, kernel, tap) {
  for (let o2 = 0; o2 < outs; o2 += 1) {
    let sum = 0;
    const row = o2 * ins * kernel + tap;
    for (let i = 0; i < ins; i += 1) sum += W[row + i * kernel] * x[i];
    y[o2] += sum;
  }
}
var VisemeStream = class {
  constructor(m) {
    this.m = m;
    const { WIN, NFFT, N_MELS, channels, kernel, dilations, classes } = m;
    this.window = Float32Array.from({ length: WIN }, (_, n) => 0.5 - 0.5 * Math.cos(2 * Math.PI * n / WIN));
    this.filters = melFilterbank(m);
    this.frame = new Float32Array(WIN);
    this.re = new Float64Array(NFFT);
    this.im = new Float64Array(NFFT);
    this.mel = new Float32Array(N_MELS);
    this.history = dilations.map((d2) => Array.from({ length: (kernel - 1) * d2 + 1 }, () => new Float32Array(channels)));
    this.x = new Float32Array(channels);
    this.y = new Float32Array(channels);
    this.logits = new Float32Array(classes);
  }
  m;
  window;
  filters;
  frame;
  // ring of the last WIN samples
  filled = 0;
  sinceHop = 0;
  re;
  im;
  mel;
  history;
  // per block: last (kernel-1)*dilation+1 inputs, zero-initialised
  x;
  y;
  logits;
  /** Feed 16 kHz samples; calls onFrame(visemeId) once per completed 10 ms frame. */
  push(samples, onFrame) {
    const { WIN, HOP } = this.m;
    for (const sample of samples) {
      this.frame.copyWithin(0, 1);
      this.frame[WIN - 1] = sample;
      this.filled = Math.min(WIN, this.filled + 1);
      this.sinceHop += 1;
      if (this.filled === WIN && this.sinceHop >= HOP) {
        this.sinceHop = 0;
        onFrame(this.step());
      }
    }
  }
  step() {
    const { NFFT, N_MELS, LOG_FLOOR, channels, kernel, dilations, classes, tensors: t } = this.m;
    const { re, im, mel } = this;
    re.fill(0);
    im.fill(0);
    for (let n = 0; n < this.frame.length; n += 1) re[n] = this.frame[n] * this.window[n];
    fft(re, im);
    const bins = NFFT / 2 + 1;
    for (let m = 0; m < N_MELS; m += 1) {
      let sum = 0;
      for (let k = 0; k < bins; k += 1) sum += this.filters[m * bins + k] * (re[k] * re[k] + im[k] * im[k]);
      mel[m] = (Math.log(sum + LOG_FLOOR) - t.mean[m]) / t.std[m];
    }
    let { x, y } = this;
    x.set(t["inp.bias"]);
    matAdd(x, t["inp.weight"], mel, channels, N_MELS, 1, 0);
    dilations.forEach((d2, l) => {
      const hist = this.history[l];
      hist.push(hist.shift());
      hist[hist.length - 1].set(x);
      y.set(t[`blocks.${l}.bias`]);
      for (let k = 0; k < kernel; k += 1) {
        matAdd(y, t[`blocks.${l}.weight`], hist[hist.length - 1 - (kernel - 1 - k) * d2], channels, channels, kernel, k);
      }
      for (let c = 0; c < channels; c += 1) y[c] = x[c] + Math.max(0, y[c]);
      [x, y] = [y, x];
    });
    [this.x, this.y] = [x, y];
    this.logits.set(t["out.bias"]);
    matAdd(this.logits, t["out.weight"], x, classes, channels, 1, 0);
    let best = 0;
    for (let c = 1; c < classes; c += 1) if (this.logits[c] > this.logits[best]) best = c;
    return best;
  }
};

// resampler.ts
var ZERO_CROSSINGS = 12;
var PHASES = 128;
var Resampler = class {
  step;
  // input samples per output sample
  half;
  // taps per side, in input samples
  kernels;
  input;
  pos;
  // next output position, in `input` samples
  constructor(inRate, outRate) {
    this.step = inRate / outRate;
    const cutoff = 0.9 * Math.min(inRate, outRate) / 2 / inRate;
    this.half = Math.ceil(ZERO_CROSSINGS / (2 * cutoff));
    this.kernels = Array.from({ length: PHASES }, (_, p) => {
      const frac = p / PHASES;
      return Float32Array.from({ length: 2 * this.half }, (_2, i) => {
        const d2 = i - this.half + 1 - frac;
        const x = 2 * cutoff * d2;
        const sinc = x === 0 ? 1 : Math.sin(Math.PI * x) / (Math.PI * x);
        const w = 0.42 + 0.5 * Math.cos(Math.PI * d2 / this.half) + 0.08 * Math.cos(2 * Math.PI * d2 / this.half);
        return 2 * cutoff * sinc * w;
      });
    });
    this.input = new Float32Array(this.half - 1);
    this.pos = this.half - 1;
  }
  push(samples) {
    const input = new Float32Array(this.input.length + samples.length);
    input.set(this.input);
    input.set(samples, this.input.length);
    const out2 = [];
    const { half } = this;
    for (; ; ) {
      let base = Math.floor(this.pos);
      let phase = Math.round((this.pos - base) * PHASES);
      if (phase === PHASES) {
        base += 1;
        phase = 0;
      }
      if (base + half >= input.length) break;
      const kernel = this.kernels[phase];
      let sum = 0;
      for (let i = 0; i < kernel.length; i += 1) sum += kernel[i] * input[base - half + 1 + i];
      out2.push(sum);
      this.pos += this.step;
    }
    const keep = Math.max(0, Math.floor(this.pos) - half + 1);
    this.input = input.slice(keep);
    this.pos -= keep;
    return Float32Array.from(out2);
  }
};

// visemeDetector.ts
var MIN_RUN_FRAMES = 2;
var SILENCE = 0;
var PP = 21;
var VisemeDetector = class {
  constructor(model2, inRate, startMs, onViseme) {
    this.model = model2;
    this.inRate = inRate;
    this.startMs = startMs;
    this.onViseme = onViseme;
    this.resampler = new Resampler(inRate, model2.SR);
    this.stream = new VisemeStream(model2);
  }
  model;
  inRate;
  startMs;
  onViseme;
  resampler;
  stream;
  frames = 0;
  last = -1;
  candidate = -1;
  candidateRun = 0;
  push(samples) {
    this.stream.push(this.resampler.push(samples), (viseme) => this.onFrame(viseme));
  }
  /** Push silence through so the last sounds (held back by the model's lookahead) are reported. */
  flush() {
    const { lookahead, HOP, WIN, SR } = this.model;
    this.push(new Float32Array(Math.ceil(((lookahead + MIN_RUN_FRAMES) * HOP + WIN) * this.inRate / SR) + 64));
  }
  onFrame(viseme) {
    this.frames += 1;
    if (this.frames <= this.model.lookahead) return;
    this.candidateRun = viseme === this.candidate ? this.candidateRun + 1 : 1;
    this.candidate = viseme;
    if (viseme === this.last) return;
    if (this.candidateRun < MIN_RUN_FRAMES && !(viseme === PP && this.last === SILENCE)) return;
    this.last = viseme;
    const { lookahead, HOP, WIN, SR } = this.model;
    const first = this.frames - this.candidateRun;
    this.onViseme({ id: viseme, ms: this.startMs + ((first - lookahead) * HOP + WIN / 2) / SR * 1e3 });
  }
};

// coarticulation.ts
var VISEME_TO_OCULUS = [
  "sil",
  "aa",
  "aa",
  "O",
  "E",
  "E",
  "I",
  "U",
  "O",
  "aa",
  "O",
  "aa",
  "kk",
  "RR",
  "nn",
  "SS",
  "CH",
  "TH",
  "FF",
  "DD",
  "kk",
  "PP"
];
var TONGUE_ONLY_IDS = /* @__PURE__ */ new Set([12, 14, 19, 20]);
var LIP_HEAVY_IDS = /* @__PURE__ */ new Set([7, 8, 10, 16]);
var CLOSURES = /* @__PURE__ */ new Set(["PP", "FF"]);
var LOOK_MS = 250;
var NARROW_JAW = 0.25;
function buildSegments(events) {
  const items = events.map(({ id, ms }) => ({
    viseme: VISEME_TO_OCULUS[id] ?? "sil",
    ms,
    tongue: TONGUE_ONLY_IDS.has(id),
    lipHeavy: LIP_HEAVY_IDS.has(id),
    level: 1
  }));
  const blocks = (i) => items[i].viseme === "sil" || CLOSURES.has(items[i].viseme);
  items.forEach((item, i) => {
    if (!item.tongue) return;
    let source = null;
    for (let j = i + 1; j < items.length && items[j].ms - item.ms <= LOOK_MS && !blocks(j); j += 1) {
      if (!items[j].tongue) {
        source = j;
        break;
      }
    }
    for (let j = i - 1; source === null && j >= 0 && item.ms - items[j].ms <= LOOK_MS && !blocks(j); j -= 1) {
      if (!items[j].tongue) source = j;
    }
    if (source !== null) {
      item.viseme = items[source].viseme;
      item.lipHeavy = items[source].lipHeavy;
      item.level = NARROW_JAW;
    }
  });
  const segments = [];
  items.forEach((item, i) => {
    const end = items[i + 1]?.ms ?? Number.POSITIVE_INFINITY;
    const last = segments[segments.length - 1];
    if (last && last.viseme === item.viseme && last.level === item.level) {
      last.end = end;
      last.lipHeavy ||= item.lipHeavy;
    } else {
      segments.push({ viseme: item.viseme, start: item.ms, end, lipHeavy: item.lipHeavy, level: item.level });
    }
  });
  return segments;
}

// vis.ts
var [, , wav, model, out] = process.argv;
var b = readFileSync(wav);
var o = 12;
var sr = 24e3;
var d;
while (o < b.length) {
  const id = b.toString("ascii", o, o + 4), n = b.readUInt32LE(o + 4);
  if (id === "fmt ") sr = b.readUInt32LE(o + 12);
  if (id === "data") {
    d = b.subarray(o + 8, o + 8 + n);
    break;
  }
  o += 8 + n;
}
var f = new Float32Array(d.length / 2);
for (let i = 0; i < f.length; i++) f[i] = d.readInt16LE(i * 2) / 32768;
var mb = readFileSync(model);
var ev = [];
var det = new VisemeDetector(parseVisemeModel(mb.buffer.slice(mb.byteOffset, mb.byteOffset + mb.length)), sr, 0, (e) => ev.push(e));
det.push(f);
det.flush();
var S = buildSegments(ev);
writeFileSync(out, JSON.stringify(S.map((s) => [s.viseme, Math.round(s.start), Number.isFinite(s.end) ? Math.round(s.end) : Math.round(s.start + 100), s.lipHeavy ? 1 : 0, s.level])));
console.log("mouth shapes:", S.length);
