"""
Hand Evaluator using Treys Library

This module uses the treys library to evaluate poker hands in a custom variant:
- Player has 5 cards
- Board has 3 cards
- Can use 0 or 1 card from board to form best 5-card hand
"""

from treys import Card, Evaluator
from itertools import combinations


class HandEvaluatorTreys:
    """
    Hand evaluator using the treys library.
    
    Treys uses binary operations and lookup tables for efficient hand evaluation.
    It's designed for Texas Hold'em but can be adapted for custom variants.
    """
    
    def __init__(self):
        """Initialize the treys evaluator."""
        self.evaluator = Evaluator()
    
    def _is_aces_or_better(self, result):
        """
        Check if a hand is a pair of Aces or better.
        
        A hand qualifies if:
        - It's better than a pair (straight, flush, full house, etc.)
        - OR it's a pair of Aces
        
        Args:
            result: Result dict from evaluate_hand
        
        Returns:
            bool: True if hand is Aces or better
        """
        rank_class = self.evaluator.get_rank_class(result['rank'])
        
        # Hand types better than a pair (Royal Flush=0, Straight Flush, Four of a Kind,
        # Full House, Flush, Straight, Three of a Kind, Two Pair) all qualify
        # In treys: rank_class 0-7 are better than a pair
        if rank_class < 8:  # Better than One Pair
            return True
        
        # For One Pair (rank_class 8), check if it's a pair of Aces
        if rank_class == 8:  # One Pair
            # Count Aces in the best hand
            ace_count = sum(1 for card in result['best_hand'] if card[0] == 'A')
            return ace_count >= 2  # Pair of Aces
        
        # High Card (rank_class 9) doesn't qualify
        return False
    
    def evaluate_hand(self, hand_cards, board_cards):
        """
        Evaluate the best 5-card hand from a 5-card hand and 3-card board.
        Can use 0 or 1 card from the board.
        
        Args:
            hand_cards: List of 5 card strings (e.g., ['As', 'Kh', 'Qd', 'Jc', 'Th'])
            board_cards: List of 3 card strings (e.g., ['9s', '8h', '7d'])
        
        Returns:
            dict with:
                - 'rank': Integer rank (lower is better, 1 = Royal Flush)
                - 'rank_name': String name of hand (e.g., 'Straight Flush')
                - 'best_hand': List of 5 cards used
        """
        # Convert card strings to treys Card objects
        hand_treys = [Card.new(card) for card in hand_cards]
        board_treys = [Card.new(card) for card in board_cards]
        
        # Generate all valid combinations
        # Option 1: Use all 5 cards from hand (0 from board)
        # Treys API: evaluate([], five_card_hand) for 5-card evaluation
        best_rank = self.evaluator.evaluate([], hand_treys)
        best_hand = hand_treys.copy()
        
        # Option 2: Use 4 cards from hand + 1 from board
        # Generate all combinations of 4 cards from hand
        for hand_combo in combinations(hand_treys, 4):
            # Try each board card
            for board_card in board_treys:
                # Create 5-card hand: 4 from hand + 1 from board
                five_card_hand = list(hand_combo) + [board_card]
                # Evaluate this combination
                rank = self.evaluator.evaluate([], five_card_hand)
                
                # Lower rank is better in treys
                if rank < best_rank:
                    best_rank = rank
                    best_hand = five_card_hand
        
        # Convert back to card strings for readability
        best_hand_strings = [Card.int_to_str(card) for card in best_hand]
        
        return {
            'rank': best_rank,
            'rank_name': self.evaluator.class_to_string(self.evaluator.get_rank_class(best_rank)),
            'best_hand': best_hand_strings
        }
    
    def compare_hands(self, hand1_cards, hand2_cards, board_cards):
        """
        Compare two hands and determine the winner.
        
        Custom rule: To win, a hand must have a pair of Aces or better.
        If both hands are worse than a pair of Aces, it's a tie.
        
        Args:
            hand1_cards: List of 5 card strings for player 1
            hand2_cards: List of 5 card strings for player 2
            board_cards: List of 3 card strings on the board
        
        Returns:
            dict with winner information
        """
        result1 = self.evaluate_hand(hand1_cards, board_cards)
        result2 = self.evaluate_hand(hand2_cards, board_cards)
        
        # Check if hands qualify (Aces or better)
        hand1_qualifies = self._is_aces_or_better(result1)
        hand2_qualifies = self._is_aces_or_better(result2)
        
        # If neither hand qualifies, it's a tie
        if not hand1_qualifies and not hand2_qualifies:
            return {
                'winner': 0,  # Tie
                'hand1': result1,
                'hand2': result2
            }
        
        # If only one hand qualifies, that hand wins
        if hand1_qualifies and not hand2_qualifies:
            return {
                'winner': 1,
                'hand1': result1,
                'hand2': result2
            }
        
        if hand2_qualifies and not hand1_qualifies:
            return {
                'winner': 2,
                'hand1': result1,
                'hand2': result2
            }
        
        # Both hands qualify, compare normally
        # Lower rank is better
        if result1['rank'] < result2['rank']:
            winner = 1
        elif result2['rank'] < result1['rank']:
            winner = 2
        else:
            winner = 0  # Tie
        
        return {
            'winner': winner,
            'hand1': result1,
            'hand2': result2
        }

