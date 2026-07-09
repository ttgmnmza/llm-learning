import os
import sys
import torch
import numpy as np
from dataclasses import dataclass, field

from douzero.evaluation.deep_agent import DeepAgent
from douzero.env.env import get_obs
from rules import get_legal_actions
from paths import resource_path


# Mapping between display ranks and DouZero integer card values
CHAR_TO_VALUE = {
    '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
    'T': 10, 't': 10, '0': 10, '10': 10,
    'J': 11, 'j': 11, 'Q': 12, 'q': 12, 'K': 13, 'k': 13,
    'A': 14, 'a': 14,
    '2': 17,
    'X': 20, 'x': 20, 'S': 20, 's': 20,  # small joker
    'D': 30, 'd': 30,  # big joker
}

VALUE_TO_CHAR = {
    3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8', 9: '9',
    10: '10', 11: 'J', 12: 'Q', 13: 'K', 14: 'A', 17: '2',
    20: 'X', 30: 'D',
}


def _to_float(v):
    if isinstance(v, (int, float)):
        return float(v)
    return float(np.asarray(v).item())


def parse_cards(text):
    """Parse a string like '3 4 5 6 7 10 10 J Q K A 2 X D' into card values."""
    tokens = text.strip().split()
    cards = []
    for t in tokens:
        t = t.strip().upper()
        if not t:
            continue
        if t == '10':
            t = 'T'
        if t not in CHAR_TO_VALUE:
            raise ValueError(f'Unknown card token: {t}')
        cards.append(CHAR_TO_VALUE[t])
    return cards


def cards_to_str(values):
    if not values:
        return "不出"
    return ' '.join(VALUE_TO_CHAR[v] for v in sorted(values))


@dataclass
class InfoSet:
    player_position: str = 'landlord'
    player_hand_cards: list = field(default_factory=list)
    other_hand_cards: list = field(default_factory=list)
    legal_actions: list = field(default_factory=list)
    last_move: list = field(default_factory=list)
    num_cards_left_dict: dict = field(default_factory=dict)
    played_cards: dict = field(default_factory=dict)
    bomb_num: int = 0
    card_play_action_seq: list = field(default_factory=list)
    bid_info: list = field(default_factory=list)
    multiply_info: list = field(default_factory=lambda: [1, 1, 1])
    three_landlord_cards: list = field(default_factory=list)
    all_handcards: dict = field(default_factory=dict)
    last_move_dict: dict = field(default_factory=dict)
    last_two_moves: list = field(default_factory=list)
    last_pid: str = ''


class DouDizhuAI:
    def __init__(self, models_dir=None):
        if models_dir is None:
            models_dir = resource_path('assets/models')
        self.models_dir = models_dir
        self.agents = {}

    def _get_agent(self, position):
        if position not in self.agents:
            model_path = os.path.join(self.models_dir, f'resnet_{position}.ckpt')
            if not os.path.exists(model_path):
                raise FileNotFoundError(f'Model not found: {model_path}')
            self.agents[position] = DeepAgent(position, model_path)
        return self.agents[position]

    def advise(self, position, hand_cards, last_move=None,
               history=None, played_cards=None,
               cards_left=None, bomb_num=0,
               three_landlord_cards=None):
        """Return AI advice for the current player.

        position: 'landlord', 'landlord_up', or 'landlord_down'
        hand_cards: list of card values
        last_move: list of card values last played by opponent (the move to beat)
        history: list of (position, move) tuples
        played_cards: dict {position: list of played card values}
        cards_left: dict {position: int}
        bomb_num: int
        three_landlord_cards: list of card values (optional)
        """
        if last_move is None:
            last_move = []
        if history is None:
            history = []
        if played_cards is None:
            played_cards = {'landlord': [], 'landlord_up': [], 'landlord_down': []}
        if cards_left is None:
            cards_left = {'landlord': 20, 'landlord_up': 17, 'landlord_down': 17}
        if three_landlord_cards is None:
            three_landlord_cards = []

        # If last_move was not explicitly provided, derive from history
        # (must happen BEFORE get_legal_actions)
        if not last_move and history:
            last_move = _derive_last_move(history, position)

        legal_actions = get_legal_actions(hand_cards, last_move)
        if not legal_actions:
            return {'best_action': [], 'best_value': 0.0, 'top_actions': [], 'legal_actions': []}

        # Approximate other_hand_cards as all unknown cards
        all_known = set(hand_cards)
        for pos, cards in played_cards.items():
            all_known.update(cards)
        all_unknown = [v for v in _full_deck() if v not in all_known]
        # If we know three landlord cards and we are not landlord, remove them from unknown
        if position != 'landlord' and three_landlord_cards:
            for c in three_landlord_cards:
                if c in all_unknown:
                    all_unknown.remove(c)

        # Derive last_move_dict, last_pid, last_two_moves from history
        last_move_dict = {p: [] for p in ['landlord', 'landlord_up', 'landlord_down']}
        last_pid = ''
        for pos, move in history:
            last_move_dict[pos] = sorted(move) if move else []
            if move:
                last_pid = pos
        last_two_moves = [list(m) for _, m in history[-2:]] if len(history) >= 1 else []

        infoset = InfoSet(
            player_position=position,
            player_hand_cards=sorted(hand_cards),
            other_hand_cards=sorted(all_unknown),
            legal_actions=legal_actions,
            last_move=sorted(last_move),
            num_cards_left_dict=cards_left,
            played_cards={p: sorted(c) for p, c in played_cards.items()},
            bomb_num=bomb_num,
            card_play_action_seq=history,
            bid_info=_default_bid_info(position),
            multiply_info=_default_multiply_info(position),
            three_landlord_cards=sorted(three_landlord_cards),
            all_handcards={p: [] for p in ['landlord', 'landlord_up', 'landlord_down']},
            last_move_dict=last_move_dict,
            last_two_moves=last_two_moves,
            last_pid=last_pid,
        )

        agent = self._get_agent(position)
        with torch.no_grad():
            best_action, best_value, action_list = agent.act(infoset)

        action_list = sorted(action_list, key=lambda x: _to_float(x[1]), reverse=True)
        return {
            'best_action': best_action,
            'best_value': _to_float(best_value),
            'top_actions': [(a, _to_float(v)) for a, v in action_list[:10]],
            'legal_actions': legal_actions,
        }


def _full_deck():
    deck = []
    for i in range(3, 15):
        deck.extend([i] * 4)
    deck.extend([17] * 4)
    deck.extend([20, 30])
    return deck


def _derive_last_move(history, position):
    """Scan history backwards to find the last non-pass move by an opponent."""
    for pos, move in reversed(history):
        if not move:
            continue
        if pos == position:
            # My own play was the last non-pass → I'm free to lead
            return []
        return list(move)
    return []


def _default_bid_info(position):
    # Defaults from douzero/env/game.py
    info = [[1, 0.5, 1], [1, 1, 1], [1, 5, -4], [1, 1, 1]]
    if position != 'landlord':
        info = [[1, 0.2, 1], [1, 3.5, 1], [1, 5, 4], [1.035, 1, 0.15]]
    return info


def _default_multiply_info(position):
    if position == 'landlord':
        return [1, 0.8, 1.3]
    return [1, 2.5, 1.3]


if __name__ == '__main__':
    ai = DouDizhuAI()
    hand = [3, 4, 5, 6, 7, 10, 10, 11, 12, 13, 14, 17, 17, 20, 30]
    result = ai.advise('landlord', hand, last_move=[10, 10])
    print('Best:', result['best_action'], 'value:', result['best_value'])
    for a, v in result['top_actions'][:5]:
        print(a, v)
