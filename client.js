// constellations, the night sky as a chart with a card beside or under it.
//
// The server hands over positions already projected into a 1000-unit circle
// (the horizon, or the edge of the field in the zodiac view), so this file
// only draws. Two looks come from the paperlesspaper frame app "Constellations
// in the Sky", rebuilt here from scratch: a dark sky with white stars, one
// constellation picked out in yellow, a dashed yellow horizon and the Milky
// Way as a warm band; and a plain, heavy-typed card that names what is
// highlighted, the season and the direction to look.
//
//   xs, sm          the chart alone, with the highlighted constellation
//                   written over its lower corner
//   near square     the same
//   portrait        the chart over the full width, the card under it in
//                   two columns (the OpenPaper L, 1200 x 1600)
//   wide            the chart on the left, the card as a column on the right
//
// Layout is chosen by the cell's shape (container queries), not by its pixel
// size, so a cell scales and nothing has to be measured.

const esc = (s) =>
  String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

const R = 1000;                    // horizon / field radius in viewBox units
const VIEW = 1080;                 // room for the cardinal letters, close to the ring

/* Palettes live in JS and are applied as custom properties, so the sheet
   refers only to var(--c-*) and stays free of literal colour. */
/* Palettes live in JS and are applied as custom properties, so the sheet
   refers only to var(--c-*) and stays free of literal colour.

   Every colour is one of the Spectra 6 panel's six inks (black, white, red,
   yellow, blue, green) or one of its measured blends. Anything else is
   dithered from mixed inks, which turns a near-black sky into visible speckle
   and small grey type into dots. */
const SKIES = {
  night: {
    sky: '#000000', ink: '#ffffff', grid: '#404040', halo: '#000000',
    hot: '#ffff00', line: ['#ffffff', '#ff0000', '#8c8cff', '#00ff00'],
    mw: '#4e3410', core: '#9a661b', card: '#000000', paper: '#ffffff',
  },
  paper: {
    sky: '#ffffff', ink: '#000000', grid: '#bfbfbf', halo: '#ffffff',
    hot: '#ff0000', line: ['#000000', '#0000ff', '#8c8c00', '#800080'],
    mw: '#ffff99', core: '#ffbf00', card: '#ffffff', paper: '#111111',
  },
};
const CARDS = {
  night: { bg: '#000000', fg: '#ffffff', muted: '#ffffff', accent: '#ffff00', box: '#ffffff' },
  blue:  { bg: '#c8c8ff', fg: '#0000ff', muted: '#0000ff', accent: '#0000ff', box: '#0000ff' },
  paper: { bg: '#ffffff', fg: '#000000', muted: '#000000', accent: '#000000', box: '#000000' },
};

const altR = (alt) => Math.tan(((90 - alt) / 2) * Math.PI / 180) * R;

/* A star's disc shrinks geometrically with magnitude, which is what makes a
   field read as depth. The floor matters as much as the curve: below about
   1 px a star dithers away to nothing on e-ink. */
const starR = (m) => Math.max(5.6, Math.min(34, 30 * Math.pow(0.76, m + 1.5)));

function moonPath(r, illum, waxing, flip) {
  const b = r * Math.abs(1 - 2 * illum);
  const lit = flip ? !waxing : waxing;
  const outer = lit ? 1 : 0;
  const inner = illum > 0.5 ? outer : 1 - outer;
  return `M0 ${-r} A ${r} ${r} 0 0 ${outer} 0 ${r} A ${b} ${r} 0 0 ${inner} 0 ${-r} Z`;
}

let clipId = 0;

function chartSvg(d, t, palette) {
  const id = `cclip${++clipId}`;
  const field = d.view === 'field';
  const bleed = d.layout === 'bleed';
  const parts = [];
  const order = [...new Set((d.lines || []).map((l) => l.a))].sort();
  const colourOf = (abbr) => palette.line[order.indexOf(abbr) % palette.line.length];

  parts.push(`<defs><clipPath id="${id}"><circle cx="0" cy="0" r="${R}"/></clipPath></defs>`);
  parts.push(`<circle class="sky" cx="0" cy="0" r="${R + 6}"/>`);

  /* The Milky Way is clipped to the horizon: the server projects the band
     whole, including the half that is below the horizon. */
  if (d.milky_way) {
    parts.push(`<g clip-path="url(#${id})"><path class="mw" d="${d.milky_way}"/>`
      + (d.milky_core ? `<path class="mwcore" d="${d.milky_core}"/>` : '') + '</g>');
  }

  if (!bleed) {
    if (field) {
      parts.push(`<circle class="grid" cx="0" cy="0" r="${R * 0.5}"/>`);
    } else {
      parts.push(`<path class="grid" d="M${-R} 0H${R}M0 ${-R}V${R}"/>`
        + `<circle class="grid" cx="0" cy="0" r="${altR(45).toFixed(1)}"/>`);
    }
    parts.push(`<circle class="horizon" cx="0" cy="0" r="${R}"/>`);
  }

  if (d.boundary) {
    parts.push(`<path class="boundary" d="${d.boundary}"/>`);
  }

  if (d.show_lines !== false) {
    for (const l of d.lines || []) {
      const hot = l.a === (d.hot || {}).a;
      parts.push(`<path class="fig${hot ? ' hot' : ''}" ${hot ? '' : `style="--c-line:${colourOf(l.a)}"`} d="${l.d}"/>`);
    }
    const vx = (p, r, cls) => `<circle class="${cls}" cx="${p[0]}" cy="${p[1]}" r="${r}"/>`;
    parts.push('<g class="verts">' + (d.vertices || []).map((p) => vx(p, 13, 'vx')).join('') + '</g>');
    parts.push('<g class="verts">' + (d.hot_vertices || []).map((p) => vx(p, 20, 'vx hot')).join('') + '</g>');
  }

  /* stars, faintest first so the bright ones sit on top */
  const stars = (d.stars || []).slice().sort((a, b) => b[2] - a[2]);
  parts.push('<g class="stars">' + stars.map(
    (s) => `<circle cx="${s[0]}" cy="${s[1]}" r="${starR(s[2]).toFixed(1)}"/>`).join('') + '</g>');

  const halo = (text, cls, x, y, extra = '') =>
    `<text class="${cls}" x="${x}" y="${y}"${extra}>${esc(text)}</text>`;

  if (d.show_labels !== false && !bleed) {
    parts.push('<g class="labels">' + (d.labels || []).map(
      (l) => halo(t(`const.${l.a}`, l.t), l.hot ? 'lbl hot' : 'lbl', l.x, l.y + 15)).join('') + '</g>');
  }
  if (d.show_star_names !== false && !bleed) {
    parts.push('<g class="labels">' + (d.starnames || []).map((s) => {
      const name = t(`star.${s.t}`, s.t);
      const x = Math.abs(s.x) > R * 0.6 ? (s.x > 0 ? s.x - 28 : s.x + 28) : s.x;
      const anchor = Math.abs(s.x) > R * 0.6 ? (s.x > 0 ? 'end' : 'start') : 'middle';
      return halo(name, 'slbl', x, s.y + (anchor === 'middle' ? 40 : 13), ` text-anchor="${anchor}"`);
    }).join('') + '</g>');
  }

  if (d.show_planets !== false && !field) {
    parts.push('<g class="planets">' + (d.planets || []).map((p) => `
      <circle class="pdot" cx="${p.x}" cy="${p.y}" r="${starR(Math.max(p.m, 0.2)).toFixed(1)}"/>
      <circle class="pring" cx="${p.x}" cy="${p.y}" r="${(starR(Math.max(p.m, 0.2)) + 13).toFixed(1)}"/>
      ${bleed || p.lbl === false ? '' : halo(t(`planet.${p.n}`, p.n), 'plbl', p.x, p.y - 26)}`).join('') + '</g>');
  }

  const m = d.moon || {};
  if (!field && m.up && m.x != null) {
    parts.push(`<g class="moon" transform="translate(${m.x} ${m.y})">
      <circle class="mdisc" cx="0" cy="0" r="36"/>
      <path class="mlit" d="${moonPath(36, m.illum, m.waxing, m.flip)}"/>
    </g>`);
  }
  const s = d.sun || {};
  if (!field && s.x != null) {
    parts.push(`<g class="sun" transform="translate(${s.x} ${s.y})">
      <circle cx="0" cy="0" r="34"/>${bleed ? '' : halo(t('sun', 'Sun'), 'plbl', 0, -56, ' text-anchor="middle"')}</g>`);
  }

  if (!field && !bleed) {
    const card = [['N', 0, -1], ['E', -1, 0], ['S', 0, 1], ['W', 1, 0]];
    parts.push('<g class="cardinal">' + card.map(([k, dx, dy]) =>
      halo(t(`cardinal.${k}`, k), 'cd', dx * 1044, dy === 0 ? 20 : (dy > 0 ? 1061 : -1024),
        ' text-anchor="middle"')).join('') + '</g>');
  }

  return `<svg class="chart" viewBox="${-VIEW} ${-VIEW} ${VIEW * 2} ${VIEW * 2}"
    preserveAspectRatio="xMidYMid ${bleed ? 'slice' : 'meet'}">${parts.join('')}</svg>`;
}

function fmt(str, values) {
  return String(str).replace(/\{(\w+)\}/g, (m, k) => (k in values ? values[k] : m));
}

function dateLabel(iso, locale) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(iso || ''));
  if (!m) return iso || '';
  try {
    return new Intl.DateTimeFormat(locale, { day: 'numeric', month: 'short', timeZone: 'UTC' })
      .format(new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]))));
  } catch {
    return iso;
  }
}

function card(d, t, locale) {
  const sign = d.mode === 'sign';
  const h = d.hot || {};
  const name = t(`const.${h.a}`, h.a);
  const meta = `${esc(d.label)} \u00b7 ${esc(dateLabel(d.date, locale))} \u00b7 ${esc(d.time)}`
    + (d.is_now ? '' : '');

  let note;
  if (sign) {
    note = esc(t(`sign_note.${h.a}`, ''));
  } else if (h.up) {
    note = esc(fmt(t('high_in', '{alt}\u00b0 high in the {dir}'), { alt: h.alt, dir: t(`dir.${h.dir}`, h.dir) }));
  } else {
    note = esc(t('below', 'Below the horizon at this hour'));
  }
  const guide = sign ? `<p class="hl-guide">${esc(t(`sign_guide.${h.a}`, ''))}</p>` : '';

  return `
    <aside class="panel"><div class="pbody">
      <header class="p-head">
        <p class="kicker">${esc(t('kicker', 'Constellations'))}</p>
        <h1 class="title">${esc(t('title', 'Constellations in the sky'))}</h1>
        <p class="sub">${esc(t(sign ? 'sub_sign' : 'sub_sky', ''))}</p>
        <p class="meta">${meta}</p>
      </header>
      <section class="hl">
        <p class="lab">${esc(t(sign ? 'hl_label_sign' : 'hl_label_sky', 'Highlighted'))}</p>
        <p class="hl-name">${esc(name)}</p>
        <p class="hl-note">${note}</p>
        ${guide}
      </section>
      <div class="facts">
        <div class="fact"><p class="lab">${esc(t('season', 'Season'))}</p><p class="v">${esc(t(`season.${d.season}`, d.season))}</p></div>
        <div class="fact"><p class="lab">${esc(t('direction', 'Sky'))}</p><p class="v">${esc(t(`dir.${h.dir}`, h.dir))}</p></div>
      </div>
      <div class="legend"><span class="sw"></span><span>${esc(t('legend', 'Highlighted figure'))}</span></div>
    </div></aside>`;
}

function mini(d, t) {
  const h = d.hot || {};
  return `<div class="mini">
    <p class="m-kicker">${esc(t(d.mode === 'sign' ? 'hl_label_sign' : 'kicker', 'Constellations'))}</p>
    <p class="m-name">${esc(t(`const.${h.a}`, h.a))}</p>
  </div>`;
}

export default function render(shadow, ctx) {
  const d = (ctx && ctx.data) || {};
  const t = (key, fallback) => (ctx && typeof ctx.t === 'function' ? ctx.t(key, fallback) : fallback);
  const locale = (ctx && ctx.locale) || 'en';
  const fragment = (ctx && ctx.cell && ctx.cell.fragment) || '';
  const size = (ctx && ctx.cell && ctx.cell.size) || 'lg';

  /* Fragments are offered by the canvas picker; the same modes are a cell
     option too, so full bleed is reachable in the plain widget view. */
  const layout = ['chart', 'bleed'].includes(fragment) ? fragment : (d.layout || 'board');
  const bare = layout === 'chart' || layout === 'bleed' || size === 'xs' || size === 'sm';

  const sky = SKIES[d.sky] || SKIES.night;
  const cardPal = CARDS[d.card] || CARDS.night;

  const body = d.error
    ? `<div class="msg"><p class="m-kicker">${esc(t('kicker', 'Constellations'))}</p><p class="m-name">${esc(t(d.error, d.error))}</p></div>`
    : `<div class="wrap${bare ? ' bare' : ''}${layout === 'bleed' ? ' bleed' : ''}">
         <div class="stage">${chartSvg(d, t, sky)}${layout !== 'bleed' ? mini(d, t) : ''}</div>
         ${bare ? '' : card(d, t, locale)}
       </div>`;

  shadow.innerHTML = `
    <link rel="stylesheet" href="/static/style/spectra-widgets.css">
    <div class="cw">${body}</div>
    <style>
      :host { display: block; height: 100%; }
      .cw {
        container-type: size; width: 100%; height: 100%; overflow: hidden;
        background: var(--c-sky); color: var(--c-ink);
        font-family: var(--font-family, inherit);
        font-variant-numeric: tabular-nums;
      }
      .wrap { display: grid; height: 100%; width: 100%; grid-template-columns: minmax(0, 1fr) auto; }

      /* ---- the chart ---- */
      .stage { position: relative; min-width: 0; min-height: 0; }
      .chart { display: block; width: 100%; height: 100%; }
      .sky { fill: var(--c-sky); }
      .grid { fill: none; stroke: var(--c-grid); stroke-width: 3; }
      .horizon { fill: none; stroke: var(--c-hot); stroke-width: 11; stroke-dasharray: 34 24; }
      .boundary { fill: none; stroke: var(--c-hot); stroke-width: 4; stroke-dasharray: 16 18; opacity: 0.7; }
      .mw { fill: var(--c-mw); }
      .mwcore { fill: var(--c-core); }
      .fig { fill: none; stroke: var(--c-line, var(--c-ink)); stroke-width: 11;
             stroke-linecap: round; stroke-linejoin: round; }
      .fig.hot { stroke: var(--c-hot); stroke-width: 18; }
      .vx { fill: var(--c-ink); stroke: var(--c-sky); stroke-width: 4; }
      .vx.hot { fill: var(--c-hot); stroke: var(--c-sky); stroke-width: 4; }
      .stars circle { fill: var(--c-ink); }
      .labels text {
        fill: var(--c-ink); font-size: 44px; font-weight: 800; letter-spacing: 4px;
        text-anchor: middle; text-transform: uppercase;
        paint-order: stroke; stroke: var(--c-halo); stroke-width: 10px; stroke-linejoin: round;
      }
      .labels .hot { fill: var(--c-hot); font-size: 52px; }
      .labels .slbl { font-size: 36px; font-weight: 700; letter-spacing: 1px; text-transform: none; }
      .labels .plbl, .sun text { font-size: 40px; letter-spacing: 2px; text-transform: none; }
      .pdot { fill: var(--c-ink); }
      .pring { fill: none; stroke: var(--c-ink); stroke-width: 5; }
      .moon .mdisc { fill: var(--c-grid); stroke: var(--c-ink); stroke-width: 5; }
      .moon .mlit { fill: var(--c-ink); }
      .sun circle { fill: none; stroke: var(--c-hot); stroke-width: 7; stroke-dasharray: 12 12; }
      .sun text { fill: var(--c-hot); }
      .cardinal text { fill: var(--c-hot); font-size: 52px; font-weight: 800; letter-spacing: 2px; }

      /* ---- the card ---- */
      /* .panel is the box and the query container; everything that follows
         the card's shape lives on .pbody inside it, because an element cannot
         query itself. */
      .panel {
        container: panel / size; box-sizing: border-box; overflow: hidden;
        background: var(--p-bg); color: var(--p-fg);
        border-left: 8px solid var(--p-fg);
      }
      /* --u follows the card's OWN shape: a column is sized by its width and
         capped by its height, a strip under the chart the other way round. */
      .pbody {
        --u: min(2.05cqw, 1.02cqh);
        box-sizing: border-box;
        height: 100%; display: flex; flex-direction: column;
        padding: calc(var(--u) * 3) calc(var(--u) * 3.2) calc(var(--u) * 2.6);
      }
      .kicker, .lab, .legend {
        margin: 0; font-size: calc(var(--u) * 1.9); font-weight: 800; line-height: 1.1;
        letter-spacing: 0.14em; text-transform: uppercase; color: var(--p-muted);
      }
      .title {
        margin: calc(var(--u) * 0.8) 0 0; font-size: calc(var(--u) * 7.4); font-weight: 800;
        line-height: 0.96; letter-spacing: -0.02em; color: var(--p-accent);
        display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden;
      }
      .sub { margin: calc(var(--u) * 1.4) 0 0; font-size: calc(var(--u) * 2.6); font-weight: 700; line-height: 1.2; }
      .meta { margin: calc(var(--u) * 0.6) 0 0; font-size: calc(var(--u) * 2.2); font-weight: 700; color: var(--p-muted); }
      /* centred in the room the column leaves between the title and the facts */
      .hl { border-top: 4px solid var(--p-fg); border-bottom: 4px solid var(--p-fg); padding: calc(var(--u) * 2) 0; margin: auto 0; }
      .hl-name { margin: calc(var(--u) * 0.8) 0 0; font-size: calc(var(--u) * 5.4); font-weight: 800; line-height: 1; overflow-wrap: anywhere; }
      .hl-note, .hl-guide { margin: calc(var(--u) * 1) 0 0; font-size: calc(var(--u) * 2.4); font-weight: 700; line-height: 1.25; }
      .hl-guide { color: var(--p-muted); }
      .facts { display: grid; grid-template-columns: 1fr 1fr; gap: calc(var(--u) * 1.4); margin-top: auto; padding-top: calc(var(--u) * 2.6); }
      .fact { border: 4px solid var(--p-box); padding: calc(var(--u) * 1.4) calc(var(--u) * 1.6); min-width: 0; }
      .fact .lab { color: var(--p-fg); }
      .v { margin: calc(var(--u) * 0.7) 0 0; font-size: calc(var(--u) * 3.4); font-weight: 800; line-height: 1.05; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
      .legend { display: flex; align-items: center; gap: calc(var(--u) * 1.2); margin-top: calc(var(--u) * 2); color: var(--p-fg); white-space: nowrap; }
      .sw { width: calc(var(--u) * 3.4); height: calc(var(--u) * 1.3); background: var(--p-accent); border: 3px solid var(--p-fg); flex: 0 0 auto; }
      .panel.night .sw { background: var(--c-hot); }

      /* A strip much wider than tall (the portrait cell, the OpenPaper L):
         title on the left, the highlighted constellation on the right, the
         facts and the legend in a row under them. */
      @container panel (min-aspect-ratio: 8/5) {
        .pbody {
          --u: min(1.25cqw, 2.5cqh);
          display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr);
          grid-template-rows: minmax(0, 1fr) auto; column-gap: calc(var(--u) * 3);
          padding: calc(var(--u) * 2.4) calc(var(--u) * 3.2) calc(var(--u) * 3);
        }
        .p-head { grid-column: 1; grid-row: 1; min-height: 0; }
        .hl {
          grid-column: 2; grid-row: 1; align-self: center; min-height: 0;
          border: 0; border-left: 4px solid var(--p-fg); padding: 0 0 0 calc(var(--u) * 2); margin: 0;
        }
        .hl-guide { display: none; }
        .facts { grid-column: 1 / 3; grid-row: 2; margin: 0; padding: 0; max-width: 62%; }
        .legend { grid-column: 2 / 3; grid-row: 2; justify-self: end; align-self: center; margin: 0; }
        .title { font-size: calc(var(--u) * 6.4); }
        .hl-name { font-size: calc(var(--u) * 5); }
      }

      /* ---- small cells: the name over the chart's corner ---- */
      .mini {
        position: absolute; left: 5cqmin; bottom: 5cqmin; max-width: 80cqmin; display: none;
        background: var(--c-sky); padding: 1.5cqmin 2.5cqmin;
      }
      .wrap.bare:not(.bleed) .mini { display: block; }
      .m-kicker { margin: 0; font-size: 2.6cqmin; font-weight: 800; letter-spacing: 0.14em; text-transform: uppercase; color: var(--c-ink); opacity: 0.7; }
      .m-name { margin: 0.4cqmin 0 0; font-size: 6.4cqmin; font-weight: 800; line-height: 1.05; color: var(--c-hot); }
      .msg { height: 100%; display: flex; flex-direction: column; justify-content: center; padding: 6cqmin; gap: 1.5cqmin; }
      .msg .m-name { color: var(--c-ink); }

      /* ---- wide: the card is a column on the right ---- */
      .wrap:not(.bare) .panel { width: max(31cqw, 100cqw - 100cqh); }

      /* ---- near square: no room beside or under the chart, so the card goes
         and the highlighted constellation is named over the chart instead ---- */
      @container (min-aspect-ratio: 1/1) and (max-aspect-ratio: 21/16) {
        .wrap:not(.bare) { grid-template-columns: 1fr; }
        .wrap:not(.bare) .panel { display: none; }
        .wrap:not(.bleed) .mini { display: block; }
      }

      /* ---- portrait: the chart over the full width, the card under it ---- */
      @container (max-aspect-ratio: 1/1) {
        .wrap:not(.bare) { grid-template-columns: 1fr; grid-template-rows: minmax(0, 100cqw) minmax(0, 1fr); }
        .wrap:not(.bare) .stage { height: 100cqw; }
        .wrap:not(.bare) .panel { width: 100%; height: 100%; border-left: 0; border-top: 8px solid var(--p-fg); }
      }
    </style>`;

  const root = shadow.querySelector('.cw');
  for (const [k, v] of Object.entries(sky)) {
    if (k !== 'line') root.style.setProperty(`--c-${k}`, v);
  }
  for (const [k, v] of Object.entries(cardPal)) root.style.setProperty(`--p-${k}`, v);
  const panel = shadow.querySelector('.panel');
  if (panel) panel.classList.add(CARDS[d.card] ? d.card : 'night');
}
