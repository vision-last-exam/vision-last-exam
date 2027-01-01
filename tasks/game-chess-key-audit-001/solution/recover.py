#!/usr/bin/env python3
"""Decode the archived first moves and audit the complete reply trees."""
from pathlib import Path
import json
import sys
import chess

FILES = {'QR': 'a', 'QS': 'b', 'QB': 'c', 'Q': 'd', 'K': 'e',
         'KB': 'f', 'KS': 'g', 'KR': 'h', 'B': 'cf', 'S': 'bg'}


def first(board, notation):
    piece = notation[0].replace('S', 'N')
    dest = notation[1:].rstrip('+')
    targets = {file + dest[-1] for file in FILES[dest[:-1]]}
    choices = [m for m in board.legal_moves
               if board.piece_at(m.from_square).symbol() == piece
               and chess.square_name(m.to_square) in targets
               and not board.is_capture(m)]
    assert len(choices) == 1
    key = choices[0]
    assert board.gives_check(key) == notation.endswith('+')
    return key


def mate_in_one(board):
    for move in board.legal_moves:
        board.push(move)
        mates = board.is_checkmate()
        board.pop()
        if mates:
            return True
    return False


def wins(board):
    # Black is to move after White's second turn.
    if board.is_checkmate():
        return True
    if board.is_stalemate():
        return False
    for response in board.legal_moves:
        board.push(response)
        mate = mate_in_one(board)
        board.pop()
        if not mate:
            return False
    return True


def show(board, caption):
    assert board.is_valid()
    move = first(board, caption)
    board.push(move)
    replies = {}
    for reply in board.legal_moves:
        board.push(reply)
        moves = {}
        for second in board.legal_moves:
            board.push(second)
            moves[second.uci()] = [board.is_check(), board.is_checkmate(), wins(board)]
            board.pop()
        board.pop()
        assert any(v[2] for v in moves.values())
        replies[reply.uci()] = moves
    board.pop()
    branches = [v for row in replies.values() for v in row.values()]
    counts = [sum(v[i] for v in branches) for i in range(3)]
    multiple = sum(sum(v[2] for v in row.values()) >= 2 for row in replies.values())
    return [move.uci(), len(replies), len(branches), *counts, multiple], replies


def game(fen):
    return chess.Board(fen + ' w - - 0 1')


if __name__ == '__main__':
    games = json.loads(Path(__file__).with_name('positions.json').read_text())
    answer = {n: show(game(fen), tag)[0] for n, (fen, tag) in games.items()}
    (Path(sys.argv[1])/'answer.json').write_text(json.dumps(answer) + '\n')
