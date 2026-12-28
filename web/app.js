/* User interface. All game rules are in engine.js. */
(() => {
  const engine = createEngine();
  const SYMBOLS = { s: '♠', h: '♥', d: '♦', c: '♣' };
  const SUIT_NAMES = { s: 'spades', h: 'hearts', d: 'diamonds', c: 'clubs' };
  const ZONES = {
    p1: { name: 'Player 1', size: 5, tag: 'P1' },
    p2: { name: 'Player 2', size: 5, tag: 'P2' },
    p3: { name: 'Player 3', size: 5, tag: 'P3' },
    board: { name: 'Board', size: 3, tag: 'Board' },
    // 3 hands + board need 18 cards, so at most 34 can be out of play.
    excluded: { name: 'Excluded', size: 34, tag: 'Out' },
  };

  const cards = { p1: [], p2: [], p3: [], board: [], excluded: [] };
  let playerCount = 2;
  let active = 'p1';
  let worker = null;
  let result = null; // the run on screen: { setup, stats, time }
  const HISTORY_KEY = 'hand-analyzer-history';
  let history = loadHistory(); // finished runs, newest first
  let message = '';

  const $ = (id) => document.getElementById(id);
  const label = (card) => (card[0] === 'T' ? '10' : card[0]) + SYMBOLS[card[1]];
  const spoken = (card) => `${card[0] === 'T' ? '10' : card[0]} of ${SUIT_NAMES[card[1]]}`;
  const visibleZones = () => Object.keys(ZONES).filter((z) => z !== 'p3' || playerCount === 3);
  const zoneOf = (card) => visibleZones().find((z) => cards[z].includes(card));
  const currentSetup = () => ({
    players: ['p1', 'p2', 'p3'].slice(0, playerCount).map((z) => [...cards[z]]),
    board: [...cards.board],
    excluded: [...cards.excluded],
  });

  /* ---------- Choosing cards ---------- */

  function removeCard(card) {
    const zone = zoneOf(card);
    cards[zone] = cards[zone].filter((c) => c !== card);
    active = zone;
  }

  function addCard(card) {
    if (cards[active].length >= ZONES[active].size) {
      message = `${ZONES[active].name} is full. Remove a card or choose another row.`;
      return;
    }
    cards[active].push(card);
    // When a row fills up, move on to the next hand or board with space.
    if (cards[active].length === ZONES[active].size) {
      const next = visibleZones().find((z) => z !== 'excluded' && cards[z].length < ZONES[z].size);
      if (next) active = next;
    }
  }

  function cardHtml(card, title, extra = '', owner = '') {
    const face = `<span>${label(card).slice(0, -1)}</span><span>${SYMBOLS[card[1]]}</span>`;
    return `<button type="button" class="card ${card[1]} ${extra}" data-card="${card}"
      title="${title}" aria-label="${title}">${owner ? `<span>${label(card)}</span><b>${owner}</b>` : face}</button>`;
  }

  function renderSetup() {
    // Rendering replaces the buttons, so keep keyboard focus where it was.
    const focused = document.activeElement;
    const focusKey = ['card', 'zone', 'clear'].find((k) => focused?.dataset?.[k]);
    const focusSelector = focusKey &&
      `${focused.closest('#deck') ? '#deck ' : '#zones '}button[data-${focusKey}="${focused.dataset[focusKey]}"]`;

    $('zones').innerHTML = visibleZones().map((z) => {
      const { name, size } = ZONES[z];
      const isPlayer = z[0] === 'p';
      const filled = cards[z].map((c) => cardHtml(c, `Remove ${spoken(c)} from ${name}`)).join('');
      const blanks = z === 'excluded'
        ? (cards[z].length ? '' : '<span class="empty">Known cards that are out of the deck</span>')
        : '<span class="slot" title="Dealt at random">?</span>'.repeat(size - cards[z].length);
      return `<div class="zone ${z === active ? 'active' : ''}" data-row="${z}">
        <button type="button" class="zone-name" data-zone="${z}" aria-pressed="${z === active}">
          ${isPlayer ? `<span class="dot" style="background:var(--${z})"></span>` : ''}${name}
          <small>${z === 'excluded' ? `${cards[z].length} cards` : `${cards[z].length} of ${size}`}</small>
        </button>
        <div class="slots">${filled}${blanks}</div>
        ${cards[z].length ? `<button type="button" class="clear" data-clear="${z}" aria-label="Clear ${name}">Clear</button>` : ''}
      </div>`;
    }).join('');

    $('deck').innerHTML = [...engine.SUITS].flatMap((s) =>
      [...engine.RANKS].reverse().map((r) => {
        const card = r + s;
        const zone = zoneOf(card);
        return zone
          ? cardHtml(card, `Remove ${spoken(card)} from ${ZONES[zone].name}`, 'used', ZONES[zone].tag)
          : cardHtml(card, `Add ${spoken(card)} to ${ZONES[active].name}`);
      })).join('');

    $('hint').textContent = message || `Click a card to add it to ${ZONES[active].name}. Click it again to take it back.`;
    message = '';
    document.querySelectorAll('[data-players]').forEach((b) =>
      b.setAttribute('aria-pressed', String(Number(b.dataset.players) === playerCount)));
    if (focusSelector) document.querySelector(focusSelector)?.focus();
    if (result) renderResults();
  }

  $('deck').addEventListener('click', (e) => {
    const card = e.target.closest('[data-card]')?.dataset.card;
    if (!card) return;
    if (zoneOf(card)) removeCard(card); else addCard(card);
    renderSetup();
  });

  $('zones').addEventListener('click', (e) => {
    const card = e.target.closest('[data-card]')?.dataset.card;
    const clear = e.target.closest('[data-clear]')?.dataset.clear;
    const row = e.target.closest('[data-row]')?.dataset.row;
    if (!row) return;
    if (card) removeCard(card);
    if (clear) cards[clear] = [];
    active = row;
    renderSetup();
  });

  document.querySelectorAll('[data-players]').forEach((button) =>
    button.addEventListener('click', () => {
      playerCount = Number(button.dataset.players);
      if (playerCount === 2) {
        cards.p3 = [];
        if (active === 'p3') active = 'p1';
      }
      renderSetup();
    }));

  $('clear-all').addEventListener('click', () => {
    for (const z in cards) cards[z] = [];
    active = 'p1';
    renderSetup();
  });

  /* ---------- Running ---------- */

  // Built from source text so the page also works when opened as a local file.
  const workerUrl = URL.createObjectURL(new Blob([`
    const engine = (${createEngine})();
    onmessage = ({ data }) => {
      const sim = engine.createSimulation(data.setup);
      let last = Date.now();
      while (sim.stats.iterations < data.iterations) {
        sim.run(Math.min(5000, data.iterations - sim.stats.iterations));
        if (Date.now() - last > 100) { postMessage(sim.stats); last = Date.now(); }
      }
      postMessage(sim.stats);
    };`], { type: 'text/javascript' }));

  // Ends the run (finished or stopped early) and adds it to the history.
  function stop() {
    worker?.terminate();
    worker = null;
    $('run').textContent = 'Run simulation';
    if (result) {
      history.unshift(result);
      saveHistory();
      renderResults();
    } else {
      $('output').innerHTML = '<p class="empty">Stopped before any games were counted.</p>';
    }
    renderHistory();
  }

  function showError(text) {
    $('error').textContent = text;
    $('error').hidden = !text;
  }

  $('run').addEventListener('click', () => {
    if (worker) return stop();
    const setup = currentSetup();
    const iterations = Number($('iterations').value);
    showError('');
    result = null;
    $('progress').value = 0;
    $('output').innerHTML = '<p class="empty">Simulating…</p>';
    $('run').textContent = 'Stop';
    worker = new Worker(workerUrl);
    const time = new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', second: '2-digit' });
    renderHistory();
    $('results').scrollIntoView({ behavior: 'smooth', block: 'start' });
    worker.onmessage = ({ data }) => {
      result = { setup, stats: data, time };
      $('progress').value = data.iterations / iterations;
      if (data.iterations >= iterations) stop();
      else renderResults();
    };
    worker.onerror = (e) => {
      stop();
      showError(`The simulation failed: ${e.message}`);
    };
    worker.postMessage({ setup, iterations });
  });

  /* ---------- Results ---------- */

  function renderResults() {
    const { setup, stats } = result;
    const total = stats.iterations;
    const num = (n) => n.toLocaleString('en-US');
    const pct = (n) => `${((n / total) * 100).toFixed(2)}%`;
    const three = setup.players.length === 3;
    const text = (list) => list.length ? list.map(label).join(' ') : 'random';
    const dot = (i) => `<span class="dot" style="background:var(--p${i + 1})"></span>`;
    const heads = setup.players.map((p, i) =>
      `<th scope="col">${dot(i)}Player ${i + 1}<br><span class="cards-text">${text(p)}</span></th>`).join('');
    const cell = (n) => `<td>${pct(n)}<small>${num(n)}</small></td>`;

    const parts = [
      ...stats.wins.map((n, i) => ({ name: `Player ${i + 1} wins`, n, color: `var(--p${i + 1})` })),
      { name: 'Tie', n: stats.ties, color: 'var(--tie)' },
    ].filter((p) => p.n > 0);
    const outcome = parts.map((p) => {
      const about = `${p.name}: ${pct(p.n)} (${num(p.n)} games)`;
      return `<div style="flex:${p.n} 1 0;background:${p.color};${p.n / total < 0.12 ? 'padding:0' : ''}" title="${about}">${
        p.n / total < 0.12 ? '' : `${((p.n / total) * 100).toFixed(0)}%`}</div>`;
    }).join('');

    // Shared scale across players so the bars can be compared.
    const longest = Math.max(...stats.handTypes.flat());
    const types = engine.HAND_TYPES.map((name, type) => ({ name, type }))
      .filter(({ type }) => stats.handTypes.some((h) => h[type] > 0))
      .reverse()
      .map(({ name, type }) => `<tr><th scope="row">${name}</th>${stats.handTypes.map((h, i) =>
        h[type]
          ? `<td title="Player ${i + 1}, ${name}: ${num(h[type])} games">${pct(h[type])}
              <div class="bar" style="width:${(h[type] / longest) * 100}%;background:var(--p${i + 1})"></div></td>`
          : '<td class="zero">0</td>').join('')}</tr>`).join('');

    const stale = !worker && JSON.stringify(setup) !== JSON.stringify(currentSetup());
    $('output').innerHTML = `
      <p class="note">${num(total)} games · Board: ${text(setup.board)}${
        setup.excluded.length ? ` · Excluded: ${text(setup.excluded)}` : ''}${
        stale ? '<br><strong>You have changed the cards since this run.</strong>' : ''}</p>
      <div class="columns"><div>
      <h2>Who wins</h2>
      <div class="outcome" role="img" aria-label="${parts.map((p) => `${p.name} ${pct(p.n)}`).join(', ')}">${outcome}</div>
      <table class="summary">
        <thead><tr><th></th>${heads}<th scope="col"><span class="dot" style="background:var(--tie)"></span>Tie</th></tr></thead>
        <tbody>
          <tr><th scope="row">Wins</th>${stats.wins.map(cell).join('')}${cell(stats.ties)}</tr>
          <tr><th scope="row">Aces or better</th>${stats.qualifies.map(cell).join('')}<td></td></tr>
        </tbody>
      </table>
      <p class="note">${three ? 'All three' : 'Both'} have Aces or better in ${pct(stats.allQualify)} of games.
        Nobody does in ${pct(stats.noneQualify)}, which counts as a tie.</p>
      </div><div>
      <h2>Best hand made</h2>
      <table class="types">
        <thead><tr><th scope="col">Hand</th>${heads}</tr></thead>
        <tbody>${types}</tbody>
      </table>
      </div></div>`;
  }

  /* ---------- History (kept until the browser tab is closed) ---------- */

  function loadHistory() {
    try { return JSON.parse(sessionStorage.getItem(HISTORY_KEY)) || []; } catch { return []; }
  }

  function saveHistory() {
    // If the browser blocks storage, history still works until the page reloads.
    try { sessionStorage.setItem(HISTORY_KEY, JSON.stringify(history)); } catch { /* ignore */ }
  }

  function renderHistory() {
    $('history').hidden = history.length === 0;
    $('clear-history').disabled = Boolean(worker);
    $('runs').innerHTML = history.map((run, index) => {
      const { setup, stats } = run;
      const pct = (n) => `${((n / stats.iterations) * 100).toFixed(2)}%`;
      const text = (list) => list.length ? list.map(label).join(' ') : 'random';
      const item = (color, name, value) =>
        `<span class="run-item"><span><span class="dot" style="background:var(--${color})"></span>${name}</span><b>${value}</b></span>`;
      return `<button type="button" class="run" data-run="${index}" aria-pressed="${run === result}" ${worker ? 'disabled' : ''}>
        <span class="run-info">${run.time}<small>${stats.iterations.toLocaleString('en-US')} games</small></span>
        ${setup.players.map((p, i) => item(`p${i + 1}`, text(p), pct(stats.wins[i]))).join('')}
        ${item('tie', 'Tie', pct(stats.ties))}
        <span class="run-board">Board: ${text(setup.board)}${
          setup.excluded.length ? `<br>Excluded: ${text(setup.excluded)}` : ''}</span>
      </button>`;
    }).join('');
  }

  $('runs').addEventListener('click', (e) => {
    const index = e.target.closest('[data-run]')?.dataset.run;
    if (index === undefined) return;
    result = history[index];
    const { players, board, excluded } = result.setup;
    playerCount = players.length;
    ['p1', 'p2', 'p3'].forEach((z, i) => { cards[z] = [...(players[i] || [])]; });
    cards.board = [...board];
    cards.excluded = [...excluded];
    active = 'p1';
    showError('');
    $('progress').value = 0;
    renderSetup();
    renderHistory();
    $('runs').querySelector(`[data-run="${index}"]`).focus({ preventScroll: true });
    $('results').scrollIntoView({ behavior: 'smooth', block: 'start' });
  });

  $('clear-history').addEventListener('click', () => {
    history = [];
    saveHistory();
    renderHistory();
  });

  renderHistory();
  renderSetup();
})();
