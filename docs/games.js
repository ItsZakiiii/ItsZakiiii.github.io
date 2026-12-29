// Connect 4 (browser port of connect4_game.py, with alpha-beta pruning)
(() => {
  const ROWS = 6, COLS = 7, ORDER = [3, 2, 4, 1, 5, 0, 6];
  const boardEl = document.getElementById('c4-board'), statusEl = document.getElementById('c4-status');
  const modeEl = document.getElementById('c4-mode'), depthEl = document.getElementById('c4-depth');
  let board, player, over, timer;

  const WINDOWS = [];
  for (let r = 0; r < ROWS; r++)
    for (let c = 0; c < COLS; c++)
      for (const [dr, dc] of [[0, 1], [1, 0], [1, 1], [1, -1]]) {
        const cells = [0, 1, 2, 3].map(i => [r + dr * i, c + dc * i]);
        if (cells.every(([y, x]) => y < ROWS && x >= 0 && x < COLS)) WINDOWS.push(cells);
      }

  const won = p => WINDOWS.some(w => w.every(([r, c]) => board[r][c] === p));
  const openRow = c => { for (let r = ROWS - 1; r >= 0; r--) if (!board[r][c]) return r; return -1; };

  function score() { // from the AI's (player 2) point of view
    let s = 0;
    for (let r = 0; r < ROWS; r++) s += board[r][3] === 2 ? 6 : board[r][3] === 1 ? -6 : 0;
    for (const w of WINDOWS) {
      let ai = 0, you = 0;
      for (const [r, c] of w) { if (board[r][c] === 2) ai++; else if (board[r][c] === 1) you++; }
      if (ai && you) continue;
      if (ai === 3) s += 100; else if (ai === 2) s += 10;
      if (you === 3) s -= 120; else if (you === 2) s -= 12;
    }
    return s;
  }

  function search(depth, alpha, beta, p) {
    if (won(3 - p)) return (p === 2 ? -1 : 1) * (100000 + depth);
    const moves = ORDER.filter(c => openRow(c) >= 0);
    if (!moves.length) return 0;
    if (!depth) return score();
    let best = p === 2 ? -Infinity : Infinity;
    for (const c of moves) {
      const r = openRow(c);
      board[r][c] = p;
      const v = search(depth - 1, alpha, beta, 3 - p);
      board[r][c] = 0;
      if (p === 2) { best = Math.max(best, v); alpha = Math.max(alpha, v); }
      else { best = Math.min(best, v); beta = Math.min(beta, v); }
      if (alpha >= beta) break;
    }
    return best;
  }

  function aiMove() {
    let best = -Infinity, pick;
    for (const c of ORDER) {
      const r = openRow(c);
      if (r < 0) continue;
      board[r][c] = 2;
      const v = search(+depthEl.value - 1, -Infinity, Infinity, 1);
      board[r][c] = 0;
      if (v > best) { best = v; pick = c; }
    }
    drop(pick);
  }

  const aiTurn = () => modeEl.value === 'ai' && player === 2;

  function drop(c) {
    const r = openRow(c);
    if (over || r < 0) return;
    board[r][c] = player;
    if (won(player)) { over = true; draw(`Player ${player} (${player === 1 ? 'red' : 'yellow'}) wins!`); return; }
    if (board[0].every(Boolean)) { over = true; draw("It's a draw!"); return; }
    player = 3 - player;
    draw();
    if (aiTurn()) timer = setTimeout(aiMove, 400);
  }

  function draw(message) {
    [...boardEl.children].forEach((cell, i) => {
      const v = board[Math.floor(i / COLS)][i % COLS];
      cell.className = v ? 'p' + v : '';
      cell.setAttribute('aria-label', `Column ${i % COLS + 1}, row ${Math.floor(i / COLS) + 1}: ${['empty', 'red', 'yellow'][v]}`);
    });
    statusEl.textContent = message || (aiTurn() ? 'AI is thinking…' : `Current turn: Player ${player} (${player === 1 ? 'red' : 'yellow'})`);
  }

  function reset() {
    clearTimeout(timer);
    board = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
    player = 1; over = false; draw();
  }

  for (let i = 0; i < ROWS * COLS; i++) {
    const b = document.createElement('button');
    b.type = 'button';
    b.onclick = () => { if (!aiTurn()) drop(i % COLS); };
    boardEl.append(b);
  }
  document.getElementById('c4-new').onclick = reset;
  modeEl.onchange = depthEl.onchange = reset;
  reset();
})();

// Color Simulator (browser port of color_simulator_game.py)
(() => {
  const SIZE = 800, PLAYER = 30, STEP = 8;
  const canvas = document.getElementById('d-canvas'), ctx = canvas.getContext('2d');
  const status = document.getElementById('d-status');
  const value = id => +document.getElementById(id).value;
  const keys = new Set();
  const KEYMAP = { w: 'w', a: 'a', s: 's', d: 'd', arrowup: 'w', arrowleft: 'a', arrowdown: 's', arrowright: 'd' };
  let balls = [], me = { x: 400, y: 400 }, running = false, frame, start, last, lag, best = 0;

  const rand = (a, b) => a + Math.random() * (b - a);
  const touching = (a, b) => Math.hypot(a.x - b.x, a.y - b.y) < a.r + b.r;

  function makeBalls(count, min, max, speed) {
    const out = [];
    for (let i = 0; i < 5000 && out.length < count; i++) {
      const r = Math.floor(rand(min, max + 1));
      let vx = rand(-speed, speed), vy = rand(-speed, speed);
      if (Math.abs(vx) < 1) vx = Math.sign(vx) || 1;
      if (Math.abs(vy) < 1) vy = Math.sign(vy) || 1;
      const b = { x: rand(r, SIZE - r), y: rand(r, SIZE - r), vx, vy, r,
                  color: `rgb(${[0, 0, 0].map(() => Math.floor(rand(50, 256)))})` };
      if (Math.hypot(b.x - 400, b.y - 400) < PLAYER * 3 + r || out.some(o => touching(b, o))) continue;
      out.push(b);
    }
    return out;
  }

  function collide(a, b) { // elastic collision, mass proportional to area
    const d = Math.hypot(b.x - a.x, b.y - a.y);
    if (!d) return;
    const nx = (b.x - a.x) / d, ny = (b.y - a.y) / d, push = (a.r + b.r - d) / 2;
    a.x -= nx * push; a.y -= ny * push; b.x += nx * push; b.y += ny * push;
    const m1 = a.r ** 2, m2 = b.r ** 2;
    const n1 = a.vx * nx + a.vy * ny, n2 = b.vx * nx + b.vy * ny;
    const p = (n1 * (m1 - m2) + 2 * m2 * n2) / (m1 + m2) - n1;
    const q = (n2 * (m2 - m1) + 2 * m1 * n1) / (m1 + m2) - n2;
    a.vx += p * nx; a.vy += p * ny; b.vx += q * nx; b.vy += q * ny;
  }

  const clamp = v => Math.max(PLAYER / 2, Math.min(SIZE - PLAYER / 2, v));

  function update() {
    for (const b of balls) {
      b.x += b.vx; b.y += b.vy;
      if ((b.x - b.r <= 0 && b.vx < 0) || (b.x + b.r >= SIZE && b.vx > 0)) b.vx *= -1;
      if ((b.y - b.r <= 0 && b.vy < 0) || (b.y + b.r >= SIZE && b.vy > 0)) b.vy *= -1;
    }
    for (let i = 0; i < balls.length; i++)
      for (let j = i + 1; j < balls.length; j++)
        if (touching(balls[i], balls[j])) collide(balls[i], balls[j]);
    me.x = clamp(me.x + STEP * (keys.has('d') - keys.has('a')));
    me.y = clamp(me.y + STEP * (keys.has('s') - keys.has('w')));
    return balls.some(b => {
      const h = PLAYER / 2;
      const cx = Math.max(me.x - h, Math.min(b.x, me.x + h)), cy = Math.max(me.y - h, Math.min(b.y, me.y + h));
      return Math.hypot(b.x - cx, b.y - cy) < b.r;
    });
  }

  function draw() {
    ctx.clearRect(0, 0, SIZE, SIZE);
    for (const b of balls) { ctx.fillStyle = b.color; ctx.beginPath(); ctx.arc(b.x, b.y, b.r, 0, 7); ctx.fill(); }
    ctx.fillStyle = '#fff';
    ctx.fillRect(me.x - PLAYER / 2, me.y - PLAYER / 2, PLAYER, PLAYER);
  }

  function loop(now) {
    lag += Math.min(now - last, 100); last = now;
    let hit = false;
    while (lag >= 1000 / 60 && !hit) { hit = update(); lag -= 1000 / 60; } // same speed on any screen
    draw();
    const seconds = Math.floor((now - start) / 1000);
    if (hit) {
      running = false; canvas.classList.remove('live'); keys.clear();
      best = Math.max(best, seconds);
      status.textContent = `Game over. Score: ${seconds}s · High score: ${best}s`;
      return;
    }
    status.textContent = `Time: ${seconds}s · High score: ${best}s`;
    frame = requestAnimationFrame(loop);
  }

  document.getElementById('d-start').onclick = e => {
    if (value('d-min') >= value('d-max')) { status.textContent = 'Minimum size must be smaller than maximum size.'; return; }
    cancelAnimationFrame(frame);
    e.target.blur(); keys.clear();
    me = { x: 400, y: 400 };
    balls = makeBalls(value('d-count'), value('d-min'), value('d-max'), value('d-speed'));
    running = true; canvas.classList.add('live');
    start = last = performance.now(); lag = 0;
    frame = requestAnimationFrame(loop);
    canvas.scrollIntoView({ block: 'nearest' });
  };

  addEventListener('keydown', e => {
    const k = KEYMAP[e.key.toLowerCase()];
    if (running && k) { keys.add(k); e.preventDefault(); }
  });
  addEventListener('keyup', e => keys.delete(KEYMAP[e.key.toLowerCase()]));
  addEventListener('blur', () => keys.clear());

  let drag = null;
  canvas.onpointerdown = e => { drag = e; canvas.setPointerCapture(e.pointerId); };
  canvas.onpointerup = canvas.onpointercancel = () => drag = null;
  canvas.onpointermove = e => {
    if (!drag || !running) return;
    const k = SIZE / canvas.clientWidth;
    me.x = clamp(me.x + (e.clientX - drag.clientX) * k);
    me.y = clamp(me.y + (e.clientY - drag.clientY) * k);
    drag = e;
  };
  draw();
})();
