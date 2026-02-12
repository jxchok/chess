import chess
import math
import random
import time

MATE_SCORE = 100000
CAPTURE_MULTIPLIER = 10
PAWN_ATTACK_PENALTY = 350
PROMOTION_BONUS = {chess.QUEEN: 900, chess.ROOK: 500, chess.BISHOP: 300, chess.KNIGHT: 300}
PIECE_VALUE = {chess.PAWN: 100, chess.KNIGHT: 300, chess.BISHOP: 300, chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}

def get_piece_value(t): 
    return PIECE_VALUE.get(t, 0)

def endgame_phase_weight(board):
    total_material = (
        len(board.pieces(chess.ROOK, chess.WHITE)) * 500 +
        len(board.pieces(chess.BISHOP, chess.WHITE)) * 320 +
        len(board.pieces(chess.KNIGHT, chess.WHITE)) * 300 +
        len(board.pieces(chess.QUEEN, chess.WHITE)) * 900 +
        len(board.pieces(chess.ROOK, chess.BLACK)) * 500 +
        len(board.pieces(chess.BISHOP, chess.BLACK)) * 320 +
        len(board.pieces(chess.KNIGHT, chess.BLACK)) * 300 +
        len(board.pieces(chess.QUEEN, chess.BLACK)) * 900
    )


    endgame_start = 2*500 + 320 + 300
    phase = max(0, 1 - min(1, total_material / endgame_start))
    return phase



ZOBRIST = [[random.getrandbits(64) for _ in range(12)] for _ in range(64)]
ZOBRIST_SIDE = random.getrandbits(64)

def compute_hash(board):
    h = 0
    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece:
            idx = (piece.piece_type - 1) + (6 if piece.color == chess.BLACK else 0)
            h ^= ZOBRIST[sq][idx]
    if board.turn == chess.BLACK:
        h ^= ZOBRIST_SIDE
    return h

TT = {}
nodes_evaluated = 0

def compute_opponent_pawn_attack_map(board, side_to_move):
    opponent = not side_to_move
    attack_squares = set()
    for sq in board.pieces(chess.PAWN, opponent):
        attack_squares.update(board.attacks(sq))
    return attack_squares

def order_moves_for_node(board, moves):
    pawn_attack_map = compute_opponent_pawn_attack_map(board, board.turn)
    scored_moves = []
    for move in moves:
        from_piece = board.piece_at(move.from_square)
        to_piece = board.piece_at(move.to_square)
        score = 0
        if to_piece:
            score += CAPTURE_MULTIPLIER * get_piece_value(to_piece.piece_type) - get_piece_value(from_piece.piece_type)
        if move.promotion:
            score += PROMOTION_BONUS.get(move.promotion, 0)
        if from_piece and from_piece.piece_type != chess.PAWN and move.to_square in pawn_attack_map:
            score -= PAWN_ATTACK_PENALTY * (get_piece_value(from_piece.piece_type) // 100)
        scored_moves.append((score, move))
    scored_moves.sort(key=lambda x: x[0], reverse=True)
    return [m for _, m in scored_moves]

def force_king_to_corner_eval(board, endgame_weight):
    if endgame_weight <= 0:
        return 0
    
    white_king = board.king(chess.WHITE)
    black_king = board.king(chess.BLACK)
    if white_king is None or black_king is None:
        return 0
    
    def king_distance(a, b):
        return abs(chess.square_file(a) - chess.square_file(b)) + abs(chess.square_rank(a) - chess.square_rank(b))
    

    def dist_from_center(sq):
        file_dist = max(3 - chess.square_file(sq), chess.square_file(sq) - 4, 0)
        rank_dist = max(3 - chess.square_rank(sq), chess.square_rank(sq) - 4, 0)
        return file_dist + rank_dist

    eval_score = 0
    if board.turn == chess.WHITE:
        eval_score += dist_from_center(black_king)
        eval_score += 14 - king_distance(white_king, black_king)
    else:
        eval_score -= dist_from_center(white_king)
        eval_score -= 14 - king_distance(black_king, white_king)

    return int(eval_score * endgame_weight)


def evaluate_board(board):
    if board.is_checkmate():
        print("Checkmate detected at depth position:")
        print(board)
        print("Turn:", "White" if board.turn else "Black")
        print()
    
    if board.is_checkmate():
        return -99999 if board.turn else 99999
    if board.is_stalemate() or board.is_insufficient_material():
        return 0
    value = sum(len(board.pieces(p, chess.WHITE)) * v - len(board.pieces(p, chess.BLACK)) * v for p, v in PIECE_VALUE.items())
    for sq in [chess.D4, chess.E4, chess.D5, chess.E5]:
        piece = board.piece_at(sq)
        if piece:
            value += 10 if piece.color == chess.WHITE else -10
            
    endgame_weight = endgame_phase_weight(board)
    value += force_king_to_corner_eval(board, endgame_weight)
    
    return value

def minimax_with_tt(board, depth, alpha, beta, maximizing_player, zobrist_hash, ply=0):
    global nodes_evaluated
    nodes_evaluated += 1

    if board.is_checkmate():
        return -(MATE_SCORE - ply) if board.turn == chess.WHITE else (MATE_SCORE - ply)
    

    if board.is_stalemate() or board.is_insufficient_material() or board.is_repetition(3):
        print("repeat")
        return 0
    

    entry = TT.get(zobrist_hash)
    if entry and entry["depth"] >= depth:
        return entry["value"]
    

    if depth == 0 or board.is_game_over():
        val = evaluate_board(board)
        TT[zobrist_hash] = {"value": val, "depth": depth}
        return val
    
    moves = order_moves_for_node(board, board.legal_moves)

    if maximizing_player:
        max_eval = -math.inf
        for move in moves:
            board.push(move)

            if board.is_stalemate() or board.is_insufficient_material() or board.is_repetition(3):
                print("re")
                eval = 0

            else:
                new_hash = zobrist_hash ^ ZOBRIST[move.from_square][(board.piece_type_at(move.to_square) - 1) + (6 if not board.turn else 0)]
                eval = minimax_with_tt(board, depth-1, alpha, beta, False, new_hash, ply+1)

            board.pop()

            if eval > max_eval:
                max_eval = eval
            alpha = max(alpha, eval)
            if beta <= alpha:
                break

        TT[zobrist_hash] = {"value": max_eval, "depth": depth}
        return max_eval
    else:
        min_eval = math.inf
        for move in moves:
            board.push(move)

            if board.is_stalemate() or board.is_insufficient_material() or board.is_repetition(3):
                print("re")
                eval = 0

            else:
                new_hash = zobrist_hash ^ ZOBRIST[move.from_square][(board.piece_type_at(move.to_square) - 1) + (6 if board.turn else 0)]
                eval = minimax_with_tt(board, depth-1, alpha, beta, True, new_hash, ply+1)

            board.pop()

            if eval < min_eval:
                min_eval = eval
            beta = min(beta, eval)
            if beta <= alpha:
                break

        TT[zobrist_hash] = {"value": min_eval, "depth": depth}
        return min_eval

def get_best_move_tt(board, depth):
    global nodes_evaluated
    nodes_evaluated = 0
    best_move = None
    is_white = board.turn == chess.WHITE
    best_value = -math.inf if is_white else math.inf
    for move in order_moves_for_node(board, board.legal_moves):
        board.push(move)
        new_hash = compute_hash(board)
        value = minimax_with_tt(board, depth-1, -math.inf, math.inf, not is_white, new_hash, ply=1)
        board.pop()
        if is_white and value > best_value:
            best_value, best_move = value, move
        elif not is_white and value < best_value:
            best_value, best_move = value, move
    return best_move, nodes_evaluated


def get_top_moves_tt(board, depth, top_n=5):
    is_white = board.turn == chess.WHITE
    moves = order_moves_for_node(board, board.legal_moves)
    move_evals = []

    for move in moves:
        board.push(move)
        eval = minimax_with_tt(board, depth-1, -math.inf, math.inf, not is_white, compute_hash(board), ply=1)
        board.pop()
        move_evals.append((move, eval))


    move_evals.sort(key=lambda x: x[1], reverse=is_white)
    
    return move_evals[:top_n]

if __name__ == "__main__":
    board = chess.Board("r3k2r/p1ppqpb1/Bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPB1PPP/R3K2R b KQkq - 0 1")
    print(board)
    print("Game over:", board.is_game_over())
    start = time.time()
    move, nodes = get_best_move_tt(board, depth=4)
    end = time.time()
    print("Best move:", move)
    print("Move UCI:", move.uci() if move else "None")
    board.push(move)
    print("\nBoard after move:")
    print(board)
    print("Game over:", board.is_game_over())
    print("Nodes evaluated:", nodes)
    print("Time:", round(end - start, 2), "seconds")

    board = chess.Board("K6k/4r3/8/8/3r4/8/8/8 b - - 0 1")

    top_moves = get_top_moves_tt(board, depth=4, top_n=5)
    for move, eval in top_moves:
        print(f"Move: {move}, Eval: {eval}")