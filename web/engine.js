/*
 * Game engine: a port of hand_evaluator_treys.py + monte_carlo_simulation.py.
 *
 * Rules:
 *  - each player has 5 cards, the board has 3
 *  - a player's best hand uses 0 or 1 board card
 *  - only a pair of Aces or better can win; if nobody qualifies it is a tie
 *  - if the best qualifying hands are equal it is a tie
 *
 * Everything lives inside createEngine() because app.js also turns this
 * function's source into a Web Worker. It must not use anything outside itself.
 */
function createEngine() {
  const RANKS = '23456789TJQKA';
  const SUITS = 'shdc';

  // Weakest to strongest; the index is the hand class.
  const HAND_TYPES = [
    'High Card', 'Pair', 'Two Pair', 'Three of a Kind', 'Straight',
    'Flush', 'Full House', 'Four of a Kind', 'Straight Flush', 'Royal Flush',
  ];

  // Same order as create_deck() in Python.
  const DECK = [];
  for (const r of RANKS) for (const s of SUITS) DECK.push(r + s);

  // A card is encoded as (suit bit << 13) | rank bit.
  const encode = (card) =>
    (1 << (13 + SUITS.indexOf(card[1]))) | (1 << RANKS.indexOf(card[0]));

  const RANK_MASK = 0x1fff;
  const WHEEL = 0x100f; // A-2-3-4-5
  const BROADWAY = 0x1f00; // T-J-Q-K-A

  // A score is class << 26 | main ranks << 13 | kickers. HIGHER is better
  // (treys is the other way round: lower is better).
  const makeScore = (type, main, kickers) => (type << 26) | (main << 13) | kickers;
  const scoreType = (score) => score >> 26;

  // Pair of Aces with no kickers: every qualifying hand scores at least this.
  const QUALIFYING_SCORE = makeScore(1, 1 << 12, 0);
  const qualifies = (score) => score >= QUALIFYING_SCORE;

  function score5(a, b, c, d, e) {
    // Bit masks of the ranks seen at least once / twice / 3 times / 4 times.
    let ones = a & RANK_MASK, twos = 0, threes = 0, fours = 0, r;
    r = b & RANK_MASK; twos |= ones & r; ones |= r;
    r = c & RANK_MASK; threes |= twos & r; twos |= ones & r; ones |= r;
    r = d & RANK_MASK; fours |= threes & r; threes |= twos & r; twos |= ones & r; ones |= r;
    r = e & RANK_MASK; fours |= threes & r; threes |= twos & r; twos |= ones & r; ones |= r;

    if (twos === 0) {
      const flush = (a & b & c & d & e) >> 13 !== 0;
      const low = ones & -ones;
      if (ones === low * 31 || ones === WHEEL) {
        const high = ones === WHEEL ? 1 << 3 : low << 4; // the wheel is 5-high
        const type = !flush ? 4 : ones === BROADWAY ? 9 : 8;
        return makeScore(type, high, 0);
      }
      return makeScore(flush ? 5 : 0, 0, ones);
    }
    if (fours) return makeScore(7, fours, ones ^ fours);
    if (threes) {
      const pair = twos ^ threes;
      return pair ? makeScore(6, threes, pair) : makeScore(3, threes, ones ^ threes);
    }
    const twoPair = (twos & (twos - 1)) !== 0;
    return makeScore(twoPair ? 2 : 1, twos, ones ^ twos);
  }

  // Best of: all 5 hand cards, or any 4 hand cards + 1 board card.
  // Reads 5 hand cards at h and 3 board cards at b from one array.
  function bestScore(cards, h, b) {
    const c0 = cards[h], c1 = cards[h + 1], c2 = cards[h + 2], c3 = cards[h + 3], c4 = cards[h + 4];
    let best = score5(c0, c1, c2, c3, c4);
    for (let i = b; i < b + 3; i++) {
      const x = cards[i];
      best = Math.max(
        best,
        score5(x, c1, c2, c3, c4),
        score5(c0, x, c2, c3, c4),
        score5(c0, c1, x, c3, c4),
        score5(c0, c1, c2, x, c4),
        score5(c0, c1, c2, c3, x)
      );
    }
    return best;
  }

  // Returns 0 for a tie, otherwise the winning player's number (1-based).
  function findWinner(scores) {
    let best = QUALIFYING_SCORE - 1, winner = 0;
    for (let p = 0; p < scores.length; p++) {
      if (scores[p] > best) { best = scores[p]; winner = p + 1; }
      else if (scores[p] === best) winner = 0;
    }
    return qualifies(best) ? winner : 0;
  }

  function evaluateHand(hand, board) {
    const score = bestScore([...hand, ...board].map(encode), 0, 5);
    return { score, type: HAND_TYPES[scoreType(score)], qualifies: qualifies(score) };
  }

  function compareHands(hands, board) {
    return findWinner(hands.map((hand) => evaluateHand(hand, board).score));
  }

  function validate({ players, board, excluded }) {
    if (players.length < 2 || players.length > 3) throw new Error('The game needs 2 or 3 players.');
    for (const p of players) if (p.length > 5) throw new Error('A hand can have at most 5 cards.');
    if (board.length > 3) throw new Error('The board can have at most 3 cards.');
    const known = [...players.flat(), ...board, ...excluded];
    for (const card of known) if (!DECK.includes(card)) throw new Error(`Unknown card: ${card}`);
    if (new Set(known).size !== known.length) throw new Error('The same card is used twice.');
    if (players.length * 5 + 3 + excluded.length > 52) throw new Error('Too many cards are out of play.');
  }

  /*
   * setup: { players: [[...], [...]], board: [...], excluded: [...] }
   * Returns { stats, run(n) }. Each run(n) plays n more games into stats.
   */
  function createSimulation(setup, random = Math.random) {
    validate(setup);
    const { players, board, excluded } = setup;
    const n = players.length;
    const known = new Set([...players.flat(), ...board, ...excluded]);
    const stub = DECK.filter((card) => !known.has(card)).map(encode);

    // Table layout: 5 slots per player, then 3 for the board.
    const table = new Array(n * 5 + 3).fill(0);
    const openSlots = [];
    const place = (cards, start, size) => {
      for (let i = 0; i < size; i++) {
        if (i < cards.length) table[start + i] = encode(cards[i]);
        else openSlots.push(start + i);
      }
    };
    players.forEach((cards, p) => place(cards, p * 5, 5));
    place(board, n * 5, 3);

    const stats = {
      iterations: 0,
      wins: new Array(n).fill(0),
      ties: 0,
      qualifies: new Array(n).fill(0),
      allQualify: 0,
      noneQualify: 0,
      handTypes: players.map(() => new Array(HAND_TYPES.length).fill(0)),
    };
    const scores = new Array(n).fill(0);

    function run(count) {
      for (let game = 0; game < count; game++) {
        // Partial shuffle: deal one random unused card to each open slot.
        for (let i = 0; i < openSlots.length; i++) {
          const j = i + Math.floor(random() * (stub.length - i));
          const card = stub[j];
          stub[j] = stub[i];
          stub[i] = card;
          table[openSlots[i]] = card;
        }

        let qualified = 0;
        for (let p = 0; p < n; p++) {
          const score = bestScore(table, p * 5, n * 5);
          scores[p] = score;
          stats.handTypes[p][scoreType(score)]++;
          if (qualifies(score)) { stats.qualifies[p]++; qualified++; }
        }
        if (qualified === n) stats.allQualify++;
        if (qualified === 0) stats.noneQualify++;

        const winner = findWinner(scores);
        if (winner) stats.wins[winner - 1]++;
        else stats.ties++;
      }
      stats.iterations += count;
      return stats;
    }

    return { stats, run };
  }

  return { RANKS, SUITS, DECK, HAND_TYPES, encode, score5, evaluateHand, compareHands, createSimulation };
}

if (typeof module !== 'undefined') module.exports = { createEngine };
