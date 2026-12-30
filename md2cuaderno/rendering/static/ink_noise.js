/* InkNoiseEngine: deterministic physical ink noise, hand-drawn underlines & glyph jitter */
(function (global) {
  function createSeededRng(seed) {
    let a = (seed >>> 0) || 42;
    return function () {
      a |= 0;
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function makeHandWavySvgPath(widthPx, yCenter, rng, ampPx, segs) {
    const step = widthPx / segs;
    const drift = (rng() - 0.5) * ampPx * 1.4;
    const pts = [];
    for (let i = 0; i <= segs; i++) {
      const x = i * step;
      const prog = i / segs;
      const wave = Math.sin(prog * Math.PI * (1.8 + rng() * 0.9)) * ampPx * 0.45;
      const jitter = (rng() - 0.5) * ampPx * 1.1;
      const y = yCenter + drift * prog + wave + jitter;
      pts.push([x, y]);
    }
    let d = 'M ' + pts[0][0].toFixed(1) + ' ' + pts[0][1].toFixed(1);
    for (let i = 1; i < pts.length; i++) {
      const cx = ((pts[i - 1][0] + pts[i][0]) / 2).toFixed(1);
      const cy = ((pts[i - 1][1] + pts[i][1]) / 2).toFixed(1);
      d += ' Q ' + pts[i - 1][0].toFixed(1) + ' ' + pts[i - 1][1].toFixed(1) + ' ' + cx + ' ' + cy;
    }
    const last = pts[pts.length - 1];
    d += ' L ' + last[0].toFixed(1) + ' ' + last[1].toFixed(1);
    return d;
  }

  function applyHandDrawnLines(rng, noiseCfg) {
    const ns = 'http://www.w3.org/2000/svg';
    document.querySelectorAll('.page h1').forEach(h1 => {
      if (h1.querySelector('.hand-underline')) return;
      const range = document.createRange();
      range.selectNodeContents(h1);
      const rect = range.getBoundingClientRect();
      const w = Math.max(40, Math.round(rect.width || h1.getBoundingClientRect().width || 120));
      const color = window.getComputedStyle(h1).color || '#dc2626';
      const svg = document.createElementNS(ns, 'svg');
      svg.setAttribute('class', 'hand-underline');
      svg.setAttribute('width', w.toFixed(1));
      svg.setAttribute('height', '6');
      svg.setAttribute('viewBox', '0 0 ' + w.toFixed(1) + ' 6');
      svg.setAttribute('preserveAspectRatio', 'none');

      const path = document.createElementNS(ns, 'path');
      path.setAttribute('d', makeHandWavySvgPath(w, 3.0, rng, 1.15, Math.max(8, Math.round(w / 18))));
      path.setAttribute('fill', 'none');
      path.setAttribute('stroke', color);
      path.setAttribute('stroke-width', (1.15 + rng() * 0.3).toFixed(2));
      path.setAttribute('stroke-linecap', 'round');
      path.setAttribute('stroke-linejoin', 'round');
      path.setAttribute('opacity', (0.78 + rng() * 0.16).toFixed(2));
      if (noiseCfg.enabled && noiseCfg.texture_enabled) {
        path.setAttribute('filter', 'url(#ink-texture-red)');
      }
      svg.appendChild(path);
      h1.appendChild(svg);
    });
  }

  function applyInkNoise(rng, noiseCfg) {
    if (!noiseCfg || !noiseCfg.enabled) return;
    const randRange = (min, max) => min + rng() * (max - min);
    const skipSelector = '.katex, .katex-display, svg, pre, code, img, .hand-underline, .hand-hr-svg';

    if (noiseCfg.texture_enabled) {
      document.querySelectorAll('.page h1, .page h2, .page h3').forEach(el => {
        el.style.filter = 'url(#ink-texture-red)';
      });
    }

    document.querySelectorAll('.page p, .page li, .page h1, .page h2, .page h3, .page .prefix-label').forEach(container => {
      if (container.closest && container.closest(skipSelector)) return;
      const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, {
        acceptNode: function (node) {
          if (!node.nodeValue || !node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
          const parent = node.parentElement;
          if (!parent || parent.closest(skipSelector)) return NodeFilter.FILTER_REJECT;
          if (parent.classList && parent.classList.contains('ink-glyph')) return NodeFilter.FILTER_REJECT;
          return NodeFilter.FILTER_ACCEPT;
        }
      });
      const nodes = [];
      while (walker.nextNode()) nodes.push(walker.currentNode);
      nodes.forEach(textNode => {
        const frag = document.createDocumentFragment();
        const parts = textNode.nodeValue.split(/(\s+)/);
        parts.forEach(part => {
          if (!part) return;
          if (/^\s+$/.test(part)) {
            frag.appendChild(document.createTextNode(part));
            return;
          }
          const span = document.createElement('span');
          span.className = 'ink-glyph';
          span.textContent = part;
          if (noiseCfg.pressure_enabled) {
            span.style.opacity = randRange(noiseCfg.opacity_min, noiseCfg.opacity_max).toFixed(2);
          }
          const transforms = [];
          if (noiseCfg.pulse_enabled) {
            const dx = randRange(noiseCfg.h_jitter_min, noiseCfg.h_jitter_max).toFixed(2);
            const dy = randRange(noiseCfg.v_jitter_min, noiseCfg.v_jitter_max).toFixed(2);
            transforms.push('translate(' + dx + 'px, ' + dy + 'px)');
            span.style.letterSpacing = randRange(noiseCfg.ls_min, noiseCfg.ls_max).toFixed(3) + 'em';
          }
          if (noiseCfg.rotation_enabled) {
            const deg = randRange(-noiseCfg.max_rotation_deg, noiseCfg.max_rotation_deg).toFixed(2);
            transforms.push('rotate(' + deg + 'deg)');
          }
          if (transforms.length > 0) {
            span.style.transform = transforms.join(' ');
          }
          frag.appendChild(span);
        });
        if (textNode.parentNode) textNode.parentNode.replaceChild(frag, textNode);
      });
    });
  }

  global.InkNoiseEngine = {
    run: function (noiseCfg) {
      const rng = createSeededRng((noiseCfg && noiseCfg.seed) || 42);
      applyHandDrawnLines(rng, noiseCfg || {});
      applyInkNoise(rng, noiseCfg || {});
    }
  };
})(window);
