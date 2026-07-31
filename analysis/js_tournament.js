// Headless computer strength test: smart (expectimax) pegging vs greedy, both using
// the same exact EV discard, reported with a 95% Wilson interval. The engine is
// loaded straight from cribbage_game.html, so it tests the shipped code.
//
//   node analysis/js_tournament.js [games] [samples] [seed]

const fs = require("fs");
const path = require("path");

const html = fs.readFileSync(path.join(__dirname, "..", "cribbage_game.html"), "utf8");
const code = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const mod = { exports: {} };
new Function("module", "exports", "document", code)(mod, mod.exports, undefined);
const { fullDeck, shuffle, val, bestDiscard, choosePlay, pegPoints, scoreHand, smartPlay } = mod.exports;

function mkRng(seed) {
  let a = (seed >>> 0) || 1;
  return () => {
    a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function wilson(wins, n, z = 1.96) {
  if (!n) return [0, 0];
  const p = wins / n, d = 1 + z * z / n;
  const c = (p + z * z / (2 * n)) / d;
  const h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d;
  return [Math.max(0, c - h), Math.min(1, c + h)];
}


function playGame(smartSeat, samples, rng) {
  const score = [0, 0];
  let dealer = rng() < 0.5 ? 0 : 1, guard = 0;
  while (score[0] < 121 && score[1] < 121 && guard++ < 200) {
    const deck = shuffle(fullDeck(), rng);
    const hands = [deck.slice(0, 6), deck.slice(6, 12)], cut = deck[12], pone = 1 - dealer;
    const kept = [null, null], crib = [];
    for (const p of [0, 1]) { const d = bestDiscard(hands[p], p === dealer); kept[p] = d.keep; crib.push(...d.throw); }
    if (cut.rank === 11) { score[dealer] += 2; if (score[dealer] >= 121) break; }

    const rem = [kept[0].slice(), kept[1].slice()];
    let turn = pone, pile = [], count = 0, last = null;
    while (rem[0].length || rem[1].length) {
      const opp = 1 - turn;
      const legal = rem[turn].filter(c => count + val(c.rank) <= 31);
      if (legal.length) {
        const card = turn === smartSeat
          ? smartPlay(rem[turn], turn, pile, count, last, hands[turn].concat([cut], pile), rem[opp].length, samples, rng)
          : choosePlay(rem[turn], pile, count);
        rem[turn] = rem[turn].filter(c => c.id !== card.id);
        pile.push(card); count += val(card.rank); last = turn;
        score[turn] += pegPoints(pile, count);
        if (score[turn] >= 121) return turn;
        if (count === 31) { pile = []; count = 0; last = null; turn = opp; }
        else if (!(rem[0].length || rem[1].length)) { score[turn] += 1; break; }
        else turn = opp;
      } else {
        const ol = rem[opp].filter(c => count + val(c.rank) <= 31);
        if (!ol.length) { if (last !== null && count !== 31) score[last] += 1; turn = last !== null ? 1 - last : opp; pile = []; count = 0; last = null; }
        else turn = opp;
      }
    }
    if (Math.max(score[0], score[1]) >= 121) break;
    score[pone] += scoreHand(kept[pone], cut, false); if (score[pone] >= 121) break;
    score[dealer] += scoreHand(kept[dealer], cut, false); if (score[dealer] >= 121) break;
    score[dealer] += scoreHand(crib, cut, true); if (score[dealer] >= 121) break;
    dealer = 1 - dealer;
  }
  return score[0] >= score[1] ? 0 : 1;
}

function main() {
  const games = parseInt(process.argv[2] || "300", 10);
  const samples = parseInt(process.argv[3] || "30", 10);
  const seed = parseInt(process.argv[4] || "1", 10);
  const rng = mkRng(seed);
  let smartWins = 0;
  const t0 = Date.now();
  for (let i = 0; i < games; i++) {
    const smartSeat = i % 2;
    if (playGame(smartSeat, samples, rng) === smartSeat) smartWins++;
  }
  const rate = smartWins / games, [lo, hi] = wilson(smartWins, games);
  const sig = lo > 0.5 ? "SIGNIFICANT edge" : (hi < 0.5 ? "worse" : "not significant");
  console.log(`smart (expectimax, ${samples} samples) vs greedy (${games} games)`);
  console.log(`  smart wins: ${smartWins} (${(rate * 100).toFixed(1)}%, 95% CI ${(lo * 100).toFixed(1)}-${(hi * 100).toFixed(1)}%)`);
  console.log(`  ${sig};  ${((Date.now() - t0) / 1000).toFixed(1)}s`);
}

main();
