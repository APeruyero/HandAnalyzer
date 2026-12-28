"""
Check that web/engine.js behaves like the Python version.

Run from anywhere (needs treys and node):  python3 web/tests/verify_against_python.py

1. Every possible 5-card hand (2,598,960) ranks in the same order as treys.
2. Random full deals give the same hand types, qualification and winner.
"""
import json
import random
import subprocess
import sys
from array import array
from itertools import combinations
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WEB.parent))

from treys import Card  # noqa: E402
from hand_evaluator_treys import HandEvaluatorTreys  # noqa: E402
from monte_carlo_simulation import compare_three_hands, create_deck  # noqa: E402

DEALS = 20000


def node(script, payload=None):
    prelude = (
        f"const {{createEngine}}=require({json.dumps(str(WEB / 'engine.js'))});"
        "const E=createEngine();"
        "const input=()=>JSON.parse(require('fs').readFileSync(0,'utf8'));"
    )
    return subprocess.run(["node", "-e", prelude + script], input=json.dumps(payload).encode(),
                          stdout=subprocess.PIPE, check=True).stdout


def check_all_five_card_hands(evaluator, deck):
    scores = array("i")
    scores.frombytes(node("""
        const c=E.DECK.map(E.encode), out=new Int32Array(2598960); let n=0;
        for(let i=0;i<48;i++)for(let j=i+1;j<49;j++)for(let k=j+1;k<50;k++)
        for(let l=k+1;l<51;l++)for(let m=l+1;m<52;m++)out[n++]=E.score5(c[i],c[j],c[k],c[l],c[m]);
        require('fs').writeFileSync(1,Buffer.from(out.buffer));"""))
    cards = [Card.new(c) for c in deck]
    evaluate = evaluator.evaluator.evaluate
    rank_to_score = {}
    count = 0
    for score, combo in zip(scores, combinations(cards, 5)):
        rank = evaluate([], list(combo))
        assert rank_to_score.setdefault(rank, score) == score, (combo, rank, score)
        count += 1
    assert count == len(scores) == 2598960
    ordered = [rank_to_score[r] for r in sorted(rank_to_score)]
    assert len(ordered) == 7462
    assert all(a > b for a, b in zip(ordered, ordered[1:])), "ranking order differs"
    print(f"OK  all {count:,} five-card hands rank in the same order as treys")


def check_deals(evaluator, deck):
    rng = random.Random(1)
    deals, expected = [], []
    for i in range(DEALS):
        n = 2 + i % 2
        cards = rng.sample(deck, n * 5 + 3)
        hands, board = [cards[p * 5:p * 5 + 5] for p in range(n)], cards[n * 5:]
        compare = evaluator.compare_hands if n == 2 else lambda *a: compare_three_hands(evaluator, *a)
        result = compare(*hands, board)
        parts = [result[f"hand{p + 1}"] for p in range(n)]
        deals.append({"hands": hands, "board": board})
        expected.append([result["winner"], [r["rank_name"] for r in parts],
                         [evaluator._is_aces_or_better(r) for r in parts]])
    actual = json.loads(node("""
        process.stdout.write(JSON.stringify(input().map(({hands,board})=>{
          const r=hands.map(h=>E.evaluateHand(h,board));
          return [E.compareHands(hands,board),r.map(x=>x.type),r.map(x=>x.qualifies)];})));""", deals))
    for deal, want, got in zip(deals, expected, actual):
        assert want == got, (deal, want, got)
    assert len(actual) == DEALS
    print(f"OK  {DEALS:,} random 2- and 3-player deals have the same outcome")


if __name__ == "__main__":
    evaluator, deck = HandEvaluatorTreys(), create_deck()
    check_deals(evaluator, deck)
    check_all_five_card_hands(evaluator, deck)
