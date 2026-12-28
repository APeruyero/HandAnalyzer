# Hand Analyzer - Custom Poker Variant

This project analyzes poker hands for a custom variant where:
- Each player has a **5-card hand**
- The board has **3 cards**
- Players can use **0 or 1 card** from the board to form the best 5-card combination
- Standard poker hand rankings apply (flush, straight, pairs, etc.)
- **Custom rule**: To win, a hand must have a pair of Aces or better. If both hands are worse than a pair of Aces, it's a tie.

## Implementation

This project uses the **Treys** library, which leverages binary operations and lookup tables for efficient hand evaluation. Treys is optimized for performance and is well-suited for Monte Carlo simulations.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```python
from hand_evaluator_treys import HandEvaluatorTreys

# Initialize evaluator
evaluator = HandEvaluatorTreys()

# Evaluate a single hand
hand = ['As', 'Ks', 'Qs', 'Js', 'Ts']
board = ['9s', '8h', '7d']
result = evaluator.evaluate_hand(hand, board)
print(result['rank_name'])  # "Royal Flush"

# Compare two hands
hand1 = ['As', 'Ah', 'Kd', 'Qc', 'Jh']
hand2 = ['Ks', 'Kh', '2d', '3c', '4h']
comparison = evaluator.compare_hands(hand1, hand2, board)
print(comparison['winner'])  # 1 (hand1 wins), 2 (hand2 wins), or 0 (tie)
```

See `example_usage.py` for detailed examples.

## Web Version

Play it at https://aperuyero.github.io/HandAnalyzer/, or open `web/index.html` in a browser.
There is nothing to install and no server to start. Pushing changes in `web/` to `main` updates the site.

1. Choose 2 or 3 players.
2. Click a row (a player, the board, or excluded cards), then click cards in the deck to fill it.
   Click a card again to take it back. Empty slots are dealt at random in every game.
3. Choose the number of games and run the simulation. The results appear below the cards.
4. Each run is added to the history at the bottom of the page. Click one to bring back its cards
   and results. The history is kept until you close the browser tab; nothing is saved to disk.

The browser version uses its own copy of the rules in `web/engine.js`, so a rule change must be
made in both places. This checks that they still agree (needs `treys` and Node.js):

```bash
python3 web/tests/verify_against_python.py
```

## Project Structure

- `hand_evaluator_treys.py` - Hand evaluator using treys library
- `monte_carlo_simulation.py` - Command-line simulation
- `web/` - Browser version of the simulation
- `example_usage.py` - Example usage and demonstrations
- `requirements.txt` - Python dependencies

## Custom Rules

1. **Hand Formation**: Players can use 0 or 1 card from the 3-card board to form their best 5-card hand.

2. **Winning Requirement**: To win, a hand must have at least a pair of Aces or better. This means:
   - Any hand better than a pair (straight, flush, full house, etc.) qualifies
   - A pair of Aces qualifies
   - Two pair qualifies (automatically better than a pair)
   - If both hands are worse than a pair of Aces, the result is a tie
