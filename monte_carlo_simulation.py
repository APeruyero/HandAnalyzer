"""
Monte Carlo Simulation: Comparing Two Starting Hands

This script simulates multiple poker hands comparing:
- Player 1 starting hand: Qs5c (Queen of spades, 5 of clubs)
- Player 2 starting hand: 8h8d (Pair of eights)

For each iteration:
- Each player receives 3 additional cards (total 5 cards)
- 3 cards are dealt to the board
- No cards are repeated
- Hands are compared using the custom rules
"""

import os
import random
from collections import defaultdict
from datetime import datetime
from hand_evaluator_treys import HandEvaluatorTreys


def create_deck():
    """Create a standard 52-card deck."""
    suits = ['s', 'h', 'd', 'c']
    ranks = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
    return [f"{rank}{suit}" for rank in ranks for suit in suits]


def deal_cards(deck, num_cards, exclude_cards=None):
    """
    Deal cards from deck, excluding specified cards.
    
    Args:
        deck: List of all available cards
        num_cards: Number of cards to deal
        exclude_cards: List of cards to exclude from dealing
    
    Returns:
        List of dealt cards
    """
    available = [card for card in deck if card not in (exclude_cards or [])]
    return random.sample(available, num_cards)


def compare_three_hands(evaluator, hand1_cards, hand2_cards, hand3_cards, board_cards):
    """
    Compare three hands and determine the winner.
    
    Args:
        evaluator: HandEvaluatorTreys instance
        hand1_cards: List of 5 card strings for player 1
        hand2_cards: List of 5 card strings for player 2
        hand3_cards: List of 5 card strings for player 3
        board_cards: List of 3 card strings on the board
    
    Returns:
        dict with winner information (winner: 0=tie, 1=player1, 2=player2, 3=player3)
    """
    result1 = evaluator.evaluate_hand(hand1_cards, board_cards)
    result2 = evaluator.evaluate_hand(hand2_cards, board_cards)
    result3 = evaluator.evaluate_hand(hand3_cards, board_cards)
    
    # Check which hands qualify (Aces or better)
    hand1_qualifies = evaluator._is_aces_or_better(result1)
    hand2_qualifies = evaluator._is_aces_or_better(result2)
    hand3_qualifies = evaluator._is_aces_or_better(result3)
    
    qualifying_hands = []
    if hand1_qualifies:
        qualifying_hands.append((1, result1))
    if hand2_qualifies:
        qualifying_hands.append((2, result2))
    if hand3_qualifies:
        qualifying_hands.append((3, result3))
    
    # If no hands qualify, it's a tie
    if len(qualifying_hands) == 0:
        return {
            'winner': 0,  # Tie
            'hand1': result1,
            'hand2': result2,
            'hand3': result3
        }
    
    # If only one hand qualifies, that hand wins
    if len(qualifying_hands) == 1:
        winner_num = qualifying_hands[0][0]
        return {
            'winner': winner_num,
            'hand1': result1,
            'hand2': result2,
            'hand3': result3
        }
    
    # Multiple hands qualify, find the best one
    # Compare all qualifying hands
    best_rank = min(result['rank'] for _, result in qualifying_hands)
    best_hands = [player_num for player_num, result in qualifying_hands if result['rank'] == best_rank]
    
    # If only one hand has the best rank, that player wins
    # If multiple hands tie for best rank, it's a tie (winner = 0)
    if len(best_hands) == 1:
        winner = best_hands[0]
    else:
        winner = 0  # Tie
    
    return {
        'winner': winner,
        'hand1': result1,
        'hand2': result2,
        'hand3': result3
    }


def run_monte_carlo(player1_start, player2_start, num_iterations=10000, excluded_cards=None, board_preselected=None, player3_start=None):
    """
    Run Monte Carlo simulation comparing starting hands.
    
    Args:
        player1_start: List of starting cards for player 1 (2-5 cards, e.g., ['Qs', '5c'] or ['Qs', '5c', 'Kh', 'Jh'])
        player2_start: List of starting cards for player 2 (2-5 cards, e.g., ['8h', '8d'])
        num_iterations: Number of simulations to run
        excluded_cards: List of cards to exclude from the deck (e.g., ['As', 'Kh'])
        board_preselected: List of preselected board cards (0-3 cards, e.g., ['As', 'Kh'] or None)
        player3_start: List of starting cards for player 3 (2-5 cards, e.g., ['Kh', 'Jh'] or None for 2-player game)
    
    Returns:
        dict with statistics
    """
    evaluator = HandEvaluatorTreys()
    deck = create_deck()
    
    # Check if it's a 3-player game
    is_three_player = player3_start is not None
    
    # # Validate starting hands (must be 2-5 cards each)
    # if len(player1_start) < 2 or len(player1_start) > 5:
    #     raise ValueError(f"Player 1 starting hand must have 2-5 cards, got {len(player1_start)}")
    # if len(player2_start) < 2 or len(player2_start) > 5:
    #     raise ValueError(f"Player 2 starting hand must have 2-5 cards, got {len(player2_start)}")
    # if is_three_player:
    #     if len(player3_start) < 2 or len(player3_start) > 5:
    #         raise ValueError(f"Player 3 starting hand must have 2-5 cards, got {len(player3_start)}")
    
    # Validate board preselected (must be 0-3 cards)
    if board_preselected is None:
        board_preselected = []
    if len(board_preselected) > 3:
        raise ValueError(f"Board preselected must have 0-3 cards, got {len(board_preselected)}")
    
    # Remove excluded cards from deck if specified
    if excluded_cards:
        deck = [card for card in deck if card not in excluded_cards]
    
    # Calculate how many cards need to be dealt
    player1_needed = 5 - len(player1_start)
    player2_needed = 5 - len(player2_start)
    if is_three_player:
        player3_needed = 5 - len(player3_start)
    board_needed = 3 - len(board_preselected)
    
    # Statistics
    stats = {
        'player1_wins': 0,
        'player2_wins': 0,
        'player3_wins': 0,
        'ties': 0,
        'player1_qualifies': 0,
        'player2_qualifies': 0,
        'player3_qualifies': 0,
        'all_qualify': 0,
        'none_qualify': 0,
        'player1_hand_types': defaultdict(int),
        'player2_hand_types': defaultdict(int),
        'player3_hand_types': defaultdict(int),
    }
    
    print(f"Running Monte Carlo simulation: {num_iterations} iterations")
    print(f"Player 1 starting hand ({len(player1_start)} cards): {player1_start}")
    print(f"Player 2 starting hand ({len(player2_start)} cards): {player2_start}")
    if is_three_player:
        print(f"Player 3 starting hand ({len(player3_start)} cards): {player3_start}")
    if board_preselected:
        print(f"Preselected board cards ({len(board_preselected)} cards): {board_preselected}")
    print(f"Excluded cards from deck: {excluded_cards}")
    print("\nSimulating...")
    
    for i in range(num_iterations):
        # Create set of all used cards (starting hands + preselected board)
        used_cards_list = player1_start + player2_start + board_preselected
        if is_three_player:
            used_cards_list += player3_start
        used_cards = set(used_cards_list)
        
        # Deal remaining cards to player 1
        player1_additional = deal_cards(deck, player1_needed, used_cards)
        used_cards.update(player1_additional)
        
        # Deal remaining cards to player 2
        player2_additional = deal_cards(deck, player2_needed, used_cards)
        used_cards.update(player2_additional)
        
        # Deal remaining cards to player 3 (if 3-player game)
        if is_three_player:
            player3_additional = deal_cards(deck, player3_needed, used_cards)
            used_cards.update(player3_additional)
        
        # Deal remaining cards to board
        board_additional = deal_cards(deck, board_needed, used_cards)
        board = board_preselected + board_additional
        
        # Create full hands (5 cards each)
        player1_hand = player1_start + player1_additional
        player2_hand = player2_start + player2_additional
        if is_three_player:
            player3_hand = player3_start + player3_additional
        
        # Compare hands
        if is_three_player:
            comparison = compare_three_hands(evaluator, player1_hand, player2_hand, player3_hand, board)
        else:
            comparison = evaluator.compare_hands(player1_hand, player2_hand, board)
        
        # Update statistics
        winner = comparison['winner']
        if winner == 1:
            stats['player1_wins'] += 1
        elif winner == 2:
            stats['player2_wins'] += 1
        elif winner == 3:
            stats['player3_wins'] += 1
        else:
            stats['ties'] += 1
        
        # Track qualification
        hand1_qualifies = evaluator._is_aces_or_better(comparison['hand1'])
        hand2_qualifies = evaluator._is_aces_or_better(comparison['hand2'])
        if is_three_player:
            hand3_qualifies = evaluator._is_aces_or_better(comparison['hand3'])
        
        if hand1_qualifies:
            stats['player1_qualifies'] += 1
        if hand2_qualifies:
            stats['player2_qualifies'] += 1
        if is_three_player:
            if hand3_qualifies:
                stats['player3_qualifies'] += 1
            if hand1_qualifies and hand2_qualifies and hand3_qualifies:
                stats['all_qualify'] += 1
            if not hand1_qualifies and not hand2_qualifies and not hand3_qualifies:
                stats['none_qualify'] += 1
        else:
            if hand1_qualifies and hand2_qualifies:
                stats['all_qualify'] += 1
            if not hand1_qualifies and not hand2_qualifies:
                stats['none_qualify'] += 1
        
        # Track hand types
        stats['player1_hand_types'][comparison['hand1']['rank_name']] += 1
        stats['player2_hand_types'][comparison['hand2']['rank_name']] += 1
        if is_three_player:
            stats['player3_hand_types'][comparison['hand3']['rank_name']] += 1
        
    return stats


def format_results(stats, num_iterations, player1_start, player2_start, excluded_cards=None, board_preselected=None, player3_start=None):
    """Format simulation results as a string."""
    is_three_player = player3_start is not None
    lines = []
    lines.append("=" * 70)
    lines.append("MONTE CARLO SIMULATION RESULTS")
    lines.append("=" * 70)
    lines.append("")
    lines.append(f"Total Iterations: {num_iterations:,}")
    lines.append("")
    lines.append("Starting Hands:")
    lines.append(f"  Player 1 ({len(player1_start)} cards): {player1_start}")
    lines.append(f"  Player 2 ({len(player2_start)} cards): {player2_start}")
    if is_three_player:
        lines.append(f"  Player 3 ({len(player3_start)} cards): {player3_start}")
    if board_preselected:
        lines.append(f"Preselected board cards ({len(board_preselected)} cards): {board_preselected}")
    if excluded_cards:
        lines.append(f"Excluded cards from deck: {excluded_cards}")
    else:
        lines.append("Excluded cards from deck: None")
    lines.append("")
    lines.append("-" * 70)
    lines.append("WIN/LOSS/TIE STATISTICS")
    lines.append("-" * 70)
    p1_win_pct = (stats['player1_wins'] / num_iterations) * 100
    p2_win_pct = (stats['player2_wins'] / num_iterations) * 100
    tie_pct = (stats['ties'] / num_iterations) * 100
    
    lines.append(f"Player 1 ({player1_start}) Wins: {stats['player1_wins']:,} ({p1_win_pct:.2f}%)")
    lines.append(f"Player 2 ({player2_start}) Wins: {stats['player2_wins']:,} ({p2_win_pct:.2f}%)")
    if is_three_player:
        p3_win_pct = (stats['player3_wins'] / num_iterations) * 100
        lines.append(f"Player 3 ({player3_start}) Wins: {stats['player3_wins']:,} ({p3_win_pct:.2f}%)")
    lines.append(f"Ties:                            {stats['ties']:,} ({tie_pct:.2f}%)")
    
    lines.append("")
    lines.append("-" * 70)
    lines.append("QUALIFICATION STATISTICS (Aces or Better)")
    lines.append("-" * 70)
    p1_qual_pct = (stats['player1_qualifies'] / num_iterations) * 100
    p2_qual_pct = (stats['player2_qualifies'] / num_iterations) * 100
    all_qual_pct = (stats['all_qualify'] / num_iterations) * 100
    none_qual_pct = (stats['none_qualify'] / num_iterations) * 100
    
    lines.append(f"Player 1 ({player1_start}) Qualifies: {stats['player1_qualifies']:,} ({p1_qual_pct:.2f}%)")
    lines.append(f"Player 2 ({player2_start}) Qualifies: {stats['player2_qualifies']:,} ({p2_qual_pct:.2f}%)")
    if is_three_player:
        p3_qual_pct = (stats['player3_qualifies'] / num_iterations) * 100
        lines.append(f"Player 3 ({player3_start}) Qualifies: {stats['player3_qualifies']:,} ({p3_qual_pct:.2f}%)")
        lines.append(f"All Qualify:                          {stats['all_qualify']:,} ({all_qual_pct:.2f}%)")
        lines.append(f"None Qualify:                         {stats['none_qualify']:,} ({none_qual_pct:.2f}%)")
    else:
        lines.append(f"Both Qualify:                         {stats['all_qualify']:,} ({all_qual_pct:.2f}%)")
        lines.append(f"Neither Qualifies:                    {stats['none_qualify']:,} ({none_qual_pct:.2f}%)")
    
    lines.append("")
    lines.append("-" * 70)
    lines.append(f"PLAYER 1 ({player1_start}) HAND TYPE DISTRIBUTION")
    lines.append("-" * 70)
    for hand_type, count in sorted(stats['player1_hand_types'].items(), 
                                   key=lambda x: x[1], reverse=True):
        pct = (count / num_iterations) * 100
        lines.append(f"  {hand_type:20s}: {count:6,} ({pct:5.2f}%)")
    
    lines.append("")
    lines.append("-" * 70)
    lines.append(f"PLAYER 2 ({player2_start}) HAND TYPE DISTRIBUTION")
    lines.append("-" * 70)
    for hand_type, count in sorted(stats['player2_hand_types'].items(), 
                                   key=lambda x: x[1], reverse=True):
        pct = (count / num_iterations) * 100
        lines.append(f"  {hand_type:20s}: {count:6,} ({pct:5.2f}%)")
    
    if is_three_player:
        lines.append("")
        lines.append("-" * 70)
        lines.append(f"PLAYER 3 ({player3_start}) HAND TYPE DISTRIBUTION")
        lines.append("-" * 70)
        for hand_type, count in sorted(stats['player3_hand_types'].items(), 
                                       key=lambda x: x[1], reverse=True):
            pct = (count / num_iterations) * 100
            lines.append(f"  {hand_type:20s}: {count:6,} ({pct:5.2f}%)")
    
    lines.append("")
    lines.append("=" * 70)
    
    return "\n".join(lines)


def format_hand_string(hand):
    """Format a hand list as a string (e.g., ['Ac', 'Ks'] -> 'AcKs')."""
    return ''.join(hand)


def print_results(stats, num_iterations, player1_start, player2_start, excluded_cards=None, board_preselected=None, player3_start=None):
    """Print simulation results to console and save to file."""
    # Format results
    results_text = format_results(stats, num_iterations, player1_start, player2_start, excluded_cards, board_preselected, player3_start)
    
    # Print to console
    print("\n" + results_text)
    
    # Save to file
    hand1_str = format_hand_string(player1_start)
    hand2_str = format_hand_string(player2_start)
    if player3_start:
        hand3_str = format_hand_string(player3_start)
        filename_base = f"results_{hand1_str}_{hand2_str}_{hand3_str}"
    else:
        filename_base = f"results_{hand1_str}_{hand2_str}"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    filename = f"results/{filename_base}_{timestamp}.txt"
    
    os.makedirs("results", exist_ok=True)
    with open(filename, 'w') as f:
        f.write(results_text)
        f.write("\n\n")
        f.write(f"Results saved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    print(f"\nResults saved to: {filename}")


def main():
    """Main function to run the Monte Carlo simulation."""
    player1_start = ['8h','5d','6s']
    player2_start = ['Jc','5c','2c']
    player3_start = None
    
    # Number of iterations
    num_iterations = 1000000
    
    # Excluded cards from deck (cards that are known to be out of play)
    excluded_cards = []
    
    # Preselected board caards (0-3 cards)
    board_preselected = ['7s','3c','Tc']
    
    # Run simulation
    stats = run_monte_carlo(player1_start, player2_start, num_iterations, excluded_cards, board_preselected, player3_start)
    
    # Print results
    print_results(stats, num_iterations, player1_start, player2_start, excluded_cards, board_preselected, player3_start)


if __name__ == "__main__":
    main()

