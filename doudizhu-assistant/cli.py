import argparse
from ai import DouDizhuAI, parse_cards, cards_to_str


def main():
    parser = argparse.ArgumentParser(description='斗地主AI助手命令行')
    parser.add_argument('--role', default='landlord', choices=['landlord', 'landlord_up', 'landlord_down'])
    parser.add_argument('--hand', required=True, help='手牌，例如 "3 4 5 6 7 10 10 J Q K A 2 X D"')
    parser.add_argument('--last', default='', help='上家出的牌')
    parser.add_argument('--bomb', type=int, default=0, help='已出现炸弹数')
    parser.add_argument('--left', default='', help='各玩家剩余牌数，格式 地主,上家,下家 例如 15,12,10')
    args = parser.parse_args()

    hand = parse_cards(args.hand)
    last_move = parse_cards(args.last) if args.last else []
    cards_left = None
    if args.left:
        parts = [int(x) for x in args.left.split(',')]
        cards_left = {'landlord': parts[0], 'landlord_up': parts[1], 'landlord_down': parts[2]}

    ai = DouDizhuAI()
    result = ai.advise(args.role, hand, last_move=last_move, cards_left=cards_left, bomb_num=args.bomb)
    print('手牌:', cards_to_str(hand))
    print('上家:', cards_to_str(last_move) if last_move else '无')
    print('最佳出牌:', cards_to_str(result['best_action']))
    print('AI评分:', result['best_value'])
    print('Top 5:')
    for i, (action, value) in enumerate(result['top_actions'][:5], 1):
        print(f"  {i}. {cards_to_str(action)}  {value:.4f}")


if __name__ == '__main__':
    main()
