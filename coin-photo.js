/* Photos come first (optional). The best identity fills the search box but never
   starts a search: the user reviews it, then searches. Photos and results never
   enter local storage. */
/* Finds the coin in a photo, so that a small coin in a large picture is sent at
   full resolution instead of being shrunk with its background. Circular Hough
   transform on a small greyscale copy. Returns {x,y,r,score} in the copy's
   pixels, or null when no clear circle exists (the whole photo is then sent). */
function detectCoinCircle(gray, w, h) {
  const n = w * h, blur = new Float32Array(n), gx = new Float32Array(n), gy = new Float32Array(n), mag = new Float32Array(n);
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    const i = y * w + x;
    blur[i] = (gray[i-w-1] + 2*gray[i-w] + gray[i-w+1] + 2*gray[i-1] + 4*gray[i] + 2*gray[i+1] + gray[i+w-1] + 2*gray[i+w] + gray[i+w+1]) / 16;
  }
  const mags = [];
  for (let y = 2; y < h - 2; y++) for (let x = 2; x < w - 2; x++) {
    const i = y * w + x;
    gx[i] = blur[i-w+1] + 2*blur[i+1] + blur[i+w+1] - blur[i-w-1] - 2*blur[i-1] - blur[i+w-1];
    gy[i] = blur[i+w-1] + 2*blur[i+w] + blur[i+w+1] - blur[i-w-1] - 2*blur[i-w] - blur[i-w+1];
    mag[i] = Math.hypot(gx[i], gy[i]); mags.push(mag[i]);
  }
  mags.sort((a, b) => a - b);
  const limit = Math.max(12, mags[Math.floor(mags.length * 0.9)] || 0);
  const edges = [];
  for (let i = 0; i < n; i++) if (mag[i] >= limit) edges.push(i);
  if (edges.length < 30) return null;
  const minR = Math.max(8, Math.round(Math.min(w, h) * 0.05)), maxR = Math.floor(Math.min(w, h) * 0.52);
  // Votes are counted per direction sector: a circle needs support all around,
  // which a straight table edge or a strip of glare never gives.
  const SECTORS = 16, found = [];
  const acc = new Uint16Array(n);
  for (let r = minR; r <= maxR; r++) {
    acc.fill(0);
    for (const i of edges) {
      const x = i % w, y = (i - x) / w, ux = gx[i] / mag[i], uy = gy[i] / mag[i];
      for (const sign of [1, -1]) {
        const cx = Math.round(x + sign * r * ux), cy = Math.round(y + sign * r * uy);
        if (cx >= 0 && cy >= 0 && cx < w && cy < h) acc[cy * w + cx]++;
      }
    }
    let best = 0, at = -1;
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      const i = y * w + x;
      const v = acc[i] + acc[i-1] + acc[i+1] + acc[i-w] + acc[i+w];
      if (v > best) {best = v; at = i;}
    }
    if (at >= 0) found.push({x: at % w, y: Math.floor(at / w), r, votes: best / (2 * Math.PI * r)});
  }
  const support = c => {
    const hit = new Uint8Array(SECTORS * 4);
    for (let k = 0; k < hit.length; k++) {
      const a = 2 * Math.PI * k / hit.length, ux = Math.cos(a), uy = Math.sin(a);
      for (let d = -2; d <= 2 && !hit[k]; d++) {
        const x = Math.round(c.x + (c.r + d) * ux), y = Math.round(c.y + (c.r + d) * uy);
        if (x < 0 || y < 0 || x >= w || y >= h) continue;
        const i = y * w + x;
        if (mag[i] >= limit && Math.abs(gx[i] * ux + gy[i] * uy) >= 0.8 * mag[i]) hit[k] = 1;
      }
    }
    return hit.reduce((a, b) => a + b, 0) / hit.length;
  };
  found.sort((a, b) => b.votes - a.votes);
  let main = null;
  for (const c of found.slice(0, 25)) {
    c.score = support(c);
    if (!main || c.score > main.score) main = c;
  }
  if (!main || main.score < 0.7) return null;
  // Inner rings (bimetallic core, beading) are circles too: take the outermost
  // well supported circle with the same centre.
  for (const c of found) {
    if (c.r <= main.r || Math.hypot(c.x - main.x, c.y - main.y) > Math.max(3, main.r * 0.12)) continue;
    c.score = support(c);
    if (c.score >= 0.6) main = c;
  }
  return main;
}

(() => {
  function mount(targetId) {
    const target = document.getElementById(targetId);
    if (!target) return;
    const panel = document.createElement('details');
    panel.open = false; // optional path: many users have no photo at hand
    panel.className = 'panel';
    const summary = document.createElement('summary');
    summary.textContent = 'Have photos? Start by identifying the coin from both sides (optional)';
    panel.append(summary);
    const help = document.createElement('p');
    help.textContent = 'Upload both sides of the same coin, upright and in focus. Claude AI fills the search box below with its best identification — check it, especially the year, before searching. Photos cannot verify authenticity or metal purity.';
    panel.append(help);
    const grid = document.createElement('div');
    grid.className = 'grid2';
    panel.append(grid);
    const inputs = [];
    const previews = [];
    let revision = 0;
    let controller;
    for (const side of ['Side 1', 'Side 2']) {
      const label = document.createElement('label');
      label.textContent = side;
      const input = document.createElement('input');
      input.type = 'file'; input.accept = 'image/jpeg,image/png';
      const preview = document.createElement('img');
      preview.alt = `${side} preview`; preview.hidden = true;
      preview.style.cssText = 'max-width:100%;height:160px;object-fit:contain';
      input.addEventListener('change', () => {
        revision++; controller?.abort(); results.replaceChildren();
        if (preview.dataset.url) URL.revokeObjectURL(preview.dataset.url);
        preview.hidden = !input.files[0];
        if (input.files[0]) {
          preview.dataset.url = URL.createObjectURL(input.files[0]);
          preview.src = preview.dataset.url;
        }
      });
      label.append(input, preview); grid.append(label); inputs.push(input); previews.push(preview);
    }
    const button = document.createElement('button');
    button.type = 'button'; button.className = 'primary'; button.textContent = 'Identify coin';
    const results = document.createElement('div');
    results.setAttribute('aria-live', 'polite');
    panel.append(button, results);
    target.closest('.field').before(panel);
    button.addEventListener('click', async () => {
      const current = ++revision;
      controller?.abort(); controller = new AbortController();
      const activeController = controller;
      const signal = activeController.signal;
      button.disabled = true; results.textContent = 'Reading photos…';
      const timer = setTimeout(() => activeController.abort(), 50000);
      try {
        const images = await Promise.all(inputs.map(input => prepare(input.files[0])));
        if (current !== revision) return;
        const endpoint = new URL(getApiEndpoint(), location.href);
        endpoint.pathname = endpoint.pathname.replace(/\/api\/coin-search\/?$/, '/api/coin-identify-images');
        endpoint.search = ''; endpoint.hash = '';
        const response = await fetch(endpoint, {method:'POST', signal,
          headers:{'Content-Type':'application/json'}, body:JSON.stringify({images})});
        const data = await response.json();
        if (current !== revision) return;
        if (!response.ok) throw new Error(data.error || 'Photo recognition is unavailable.');
        results.replaceChildren();
        const note = document.createElement('p');
        const candidates = data.candidates || [];
        note.textContent = candidates.length ? '' : 'No matching type found. Try clearer photos or write the coin in the box below.';
        results.append(note);
        const fill = (candidate, yearText) => {
          target.value = [candidate.country, candidate.title, yearText].filter(Boolean).join(' ');
          target.dispatchEvent(new Event('input', {bubbles:true}));
          target.dispatchEvent(new Event('change', {bubbles:true}));
          target.focus();
        };
        // Pre-fill the search box with the best identification. Searching still
        // requires the user's own click, so nothing runs on an unchecked guess.
        if (candidates.length) {
          const best = candidates[0];
          const bestYear = best.year != null && /^-?\d{1,4}$/.test(String(best.year).trim()) ? String(best.year).trim() : '';
          fill(best, bestYear);
          note.textContent = bestYear && best.year_from_design
            ? `Search box filled with Claude AI's best identification: "${target.value}". The year was deduced from the design, not read on the coin — check it before searching.`
            : bestYear
            ? `Search box filled with Claude AI's best identification: "${target.value}". Check it, then search.`
            : `Search box filled with Claude AI's best identification, but the year could not be read — add the year visible on your coin before searching.`;
          // What the identification rests on, so a wrong country is easy to spot.
          const why = document.createElement('p');
          why.className = best.certain === false ? 'warn' : 'muted';
          why.textContent = (best.certain === false ? 'Not certain about the country — please check. ' : '') + (best.evidence ? `Seen on the coin: ${best.evidence}` : '');
          if (why.textContent) results.append(why);
          if (!bestYear) {
            const row = document.createElement('div');
            const year = document.createElement('input');
            year.type = 'text'; year.inputMode = 'numeric'; year.placeholder = 'Year on your coin, e.g. 2020';
            year.setAttribute('aria-label', 'Year on your coin');
            year.addEventListener('input', () => {
              const text = year.value.trim(), ok = /^\d{4}$/.test(text);
              target.value = [best.country, best.title, ok ? text : ''].filter(Boolean).join(' ');
              target.dispatchEvent(new Event('input', {bubbles:true}));
              if (ok) note.textContent = `Search box filled: "${target.value}". Check it, then search.`;
            });
            row.append(year); results.append(row);
            year.focus({preventScroll:true});
          }
          if (candidates.length > 1) {
            const other = document.createElement('p');
            other.textContent = 'Not this coin? Other possible identities:';
            results.append(other);
          }
        }
        for (const [index, candidate] of candidates.entries()) {
          if (index === 0) continue;
          const row = document.createElement('div');
          const link = document.createElement('p');
          link.textContent = `${candidate.country} ${candidate.title} — ${candidate.evidence || 'Please verify the identity.'}`;
          const year = document.createElement('input');
          year.type = 'text'; year.inputMode = 'numeric'; year.placeholder = 'Year visible on your coin';
          year.setAttribute('aria-label', 'Year visible on your coin');
          if (candidate.year != null) year.value = candidate.year;
          const use = document.createElement('button');
          use.type = 'button'; use.textContent = 'Use this instead';
          use.addEventListener('click', () => {
            if (!/^-?\d{1,4}$/.test(year.value.trim())) {year.setCustomValidity('Enter the year visible on your coin.'); year.reportValidity(); return;}
            year.setCustomValidity('');
            fill(candidate, year.value.trim());
            note.textContent = `Search box changed to "${target.value}". Check it, then search.`;
          });
          year.addEventListener('input', () => year.setCustomValidity(''));
          row.append(link, year, use); results.append(row);
        }
      } catch (error) {
        if (current === revision) results.textContent = error.name === 'AbortError' ? 'Recognition timed out. Please try again.' : error.message;
      } finally {clearTimeout(timer); button.disabled = false;}
    });
  }
  // The square around the coin with a margin, or the whole photo if unsure.
  function coinArea(bitmap) {
    const whole = {x: 0, y: 0, w: bitmap.width, h: bitmap.height};
    try {
      const k = Math.min(1, 240 / Math.max(bitmap.width, bitmap.height));
      const canvas = document.createElement('canvas');
      const w = canvas.width = Math.max(1, Math.round(bitmap.width * k));
      const h = canvas.height = Math.max(1, Math.round(bitmap.height * k));
      const ctx = canvas.getContext('2d', {willReadFrequently: true});
      ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(bitmap, 0, 0, w, h);
      const px = ctx.getImageData(0, 0, w, h).data, gray = new Float32Array(w * h);
      for (let i = 0; i < gray.length; i++) gray[i] = 0.299 * px[4*i] + 0.587 * px[4*i+1] + 0.114 * px[4*i+2];
      const c = detectCoinCircle(gray, w, h);
      if (!c) return whole;
      const half = c.r * 1.2 / k, x = Math.max(0, c.x / k - half), y = Math.max(0, c.y / k - half);
      return {x, y, w: Math.min(bitmap.width, c.x / k + half) - x, h: Math.min(bitmap.height, c.y / k + half) - y};
    } catch {return whole;}
  }
  async function prepare(file) {
    if (!file) throw new Error('Please upload both sides of the coin.');
    if (!['image/jpeg', 'image/png'].includes(file.type) || file.size > 10 * 1024 * 1024)
      throw new Error('Use JPEG or PNG photos up to 10 MB each.');
    const bitmap = await createImageBitmap(file);
    try {
      const area = coinArea(bitmap);
      const scale = Math.min(1, 1000 / Math.max(area.w, area.h));
      const canvas = document.createElement('canvas');
      canvas.width = Math.max(1, Math.round(area.w * scale));
      canvas.height = Math.max(1, Math.round(area.h * scale));
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(bitmap, area.x, area.y, area.w, area.h, 0, 0, canvas.width, canvas.height);
      return {mime_type:'image/jpeg', image_data:canvas.toDataURL('image/jpeg', .88).split(',')[1]};
    } finally {bitmap.close();}
  }
  mount('rFreeText'); mount('aCoin');
})();
