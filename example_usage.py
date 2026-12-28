"""
Example Usage of Hand Evaluator

This script demonstrates how to use the treys-based hand evaluator
for the custom poker variant, focusing on hand comparisons.
"""

from hand_evaluator_treys import HandEvaluatorTreys


def print_comparison(comparison, evaluator):
    """Pretty print comparison results."""
    print(f"\nComparison:")
    if comparison['winner'] == 0:
        print(f"  Winner: Tie")
    else:
        print(f"  Winner: Player {comparison['winner']}")
    print(f"  Player 1: {comparison['hand1']['rank_name']} (rank: {comparison['hand1']['rank']})")
    print(f"    Best Hand: {comparison['hand1']['best_hand']}")
    print(f"  Player 2: {comparison['hand2']['rank_name']} (rank: {comparison['hand2']['rank']})")
    print(f"    Best Hand: {comparison['hand2']['best_hand']}")


def example_1_straights_tie():
    """Example 1: Both hands make straights (better than pair), same straight = tie."""
    print("=" * 60)
    print("Example 1: Straights Tie (Both Better Than Aces)")
    print("=" * 60)
    
    # Player 1: Pair of kings
    hand1 = ['Ks', 'Kh', 'Qd', 'Jc', 'Th']
    # Player 2: Pair of queens
    hand2 = ['Qs', 'Qh', 'Kd', 'Jc', 'Th']
    # Board: 9, 8, 7
    board = ['9s', '8h', '7d']
    
    print(f"\nPlayer 1 Hand: {hand1}")
    print(f"Player 2 Hand: {hand2}")
    print(f"Board: {board}")
    print("\nNote: Both hands make straights (better than pair), so they both qualify.")
    print("Since they're the same straight, it's a tie.")
    
    evaluator = HandEvaluatorTreys()
    comparison = evaluator.compare_hands(hand1, hand2, board)
    print_comparison(comparison, evaluator)


def example_2_pairs_worse_than_aces_tie():
    """Example 2: Pairs worse than Aces should tie."""
    print("\n" + "=" * 60)
    print("Example 2: Pairs Worse Than Aces Tie")
    print("=" * 60)
    
    hand1_pair = ['Ks', 'Kh', '2d', '3c', '4h']  # Pair of Kings
    hand2_pair = ['Ts', 'Th', '2d', '3c', '4h']  # Pair of Tens
    board_pair = ['5s', '6h', '7d']
    
    print(f"\nPlayer 1 Hand: {hand1_pair}")
    print(f"Player 2 Hand: {hand2_pair}")
    print(f"Board: {board_pair}")
    print("\nNote: Both are pairs worse than Aces, so they tie (custom rule).")
    
    evaluator = HandEvaluatorTreys()
    comparison = evaluator.compare_hands(hand1_pair, hand2_pair, board_pair)
    print_comparison(comparison, evaluator)


def example_3_two_pairs_no_aces():
    """Example 3: Two pairs without Aces in the pairs."""
    print("\n" + "=" * 60)
    print("Example 3: Two Pairs Without Aces in Pairs")
    print("=" * 60)
    
    # Player 1: Two pair (Tens and Eights)
    hand1 = ['Ts', 'Th', '8s', '8h', '9c']
    # Player 2: Two pair (Kings and Twos)
    hand2 = ['Kh', 'Ks', '2h', '2c', '3d']
    # Board: Cards that don't help either
    board = ['4s', '5h', '6d']
    
    print(f"\nPlayer 1 Hand: {hand1} (Two Pair: Tens and Eights)")
    print(f"Player 2 Hand: {hand2} (Two Pair: Kings and Twos)")
    print(f"Board: {board}")
    print("\nNote: Both have two pair, which qualifies as 'better than a pair'.")
    print("Even though neither pair is Aces, two pair automatically qualifies.")
    print("The better two pair wins: Kings and Twos beats Tens and Eights.")
    
    evaluator = HandEvaluatorTreys()
    comparison = evaluator.compare_hands(hand1, hand2, board)
    print_comparison(comparison, evaluator)


def example_4_full_house_vs_flush_with_board():
    """Example 4: Full house with 5 cards vs flush using board card."""
    print("\n" + "=" * 60)
    print("Example 4: Full House (5 Cards) vs Flush (4 Cards + Board)")
    print("=" * 60)
    
    # Player 1: Full house with all 5 cards (Kings full of Queens)
    hand1 = ['Ks', 'Kh', 'Kd', 'Qc', 'Qh']
    # Player 2: 4 diamonds that can make flush with board (not straight flush)
    hand2 = ['Ad', 'Kd', '9d', '6d', '2s']
    # Board: Has 3 of diamonds to complete flush for hand2
    board = ['3d', '8s', '7h']
    
    print(f"\nPlayer 1 Hand: {hand1} (Full House: Kings full of Queens)")
    print(f"Player 2 Hand: {hand2} (4 diamonds, can use 3d from board)")
    print(f"Board: {board}")
    print("\nNote: Both hands are better than a pair of Aces.")
    print("Player 1 uses all 5 cards for full house.")
    print("Player 2 uses 4 cards from hand + 3d from board for flush.")
    print("Full house beats flush, so Player 1 wins.")
    
    evaluator = HandEvaluatorTreys()
    comparison = evaluator.compare_hands(hand1, hand2, board)
    print_comparison(comparison, evaluator)


def example_5_aces_with_kicker_difference():
    """Example 5: Board has Ace, both hands have Ace + same pair, kicker decides."""
    print("\n" + "=" * 60)
    print("Example 5: Aces with Kicker Difference")
    print("=" * 60)
    
    # Player 1: Ace, King, King, Queen, Jack (can use Ac from board for pair of Aces)
    hand1 = ['Ah', 'Ks', 'Kh', 'Qc', 'Jd']
    # Player 2: Ace, King, King, Jack, Ten (can use Ac from board for pair of Aces)
    hand2 = ['Ah', 'Ks', 'Kh', 'Jc', 'Td']
    # Board: Has an Ace
    board = ['Ac', '2s', '3h']
    
    print(f"\nPlayer 1 Hand: {hand1} (Ace, Kings, Queen, Jack)")
    print(f"Player 2 Hand: {hand2} (Ace, Kings, Jack, Ten)")
    print(f"Board: {board} (Has Ac)")
    print("\nNote: Both hands use Ac from board to make pair of Aces (qualifies).")
    print("Both have pair of Aces + pair of Kings.")
    print("The difference is the kicker: Queen vs Jack.")
    print("Player 1 wins with higher kicker (Q vs J).")
    
    evaluator = HandEvaluatorTreys()
    comparison = evaluator.compare_hands(hand1, hand2, board)
    print_comparison(comparison, evaluator)


if __name__ == "__main__":
    example_1_straights_tie()
    example_2_pairs_worse_than_aces_tie()
    example_3_two_pairs_no_aces()
    example_4_full_house_vs_flush_with_board()
    example_5_aces_with_kicker_difference()
