import pygame
import chess
import chess.engine
import logging
import time
from collections import OrderedDict
from engine import get_best_move_tt as get_best_move
from engine import get_top_moves_tt as get_top_move

pygame.init()
pygame.display.set_caption("Chess Game")

BOARD_WIDTH, BOARD_HEIGHT = 600, 600
CAPTURED_AREA_HEIGHT = 50 
SIDEBAR_WIDTH = 400

WIDTH = BOARD_WIDTH + SIDEBAR_WIDTH
HEIGHT = BOARD_HEIGHT + 2 * CAPTURED_AREA_HEIGHT

SQUARE_SIZE = BOARD_WIDTH // 8
screen = pygame.display.set_mode((WIDTH, HEIGHT))

LIGHT_COLOR = (239, 210, 186)
DARK_COLOR = (158, 110, 91)

CAPTURED_AREA_COLOR = (100, 100, 100)
SIDEBAR_COLOR = (50, 50, 50)


logging.basicConfig(level=logging.DEBUG)


piece_images = {}
piece_names = ['P', 'R', 'N', 'B', 'Q', 'K']
for color in ['w', 'b']:
    for piece in piece_names:
        piece_images[color + piece] = pygame.image.load(f'images/{color}{piece}.png')
        piece_images[color + piece] = pygame.transform.scale(piece_images[color + piece], (SQUARE_SIZE, SQUARE_SIZE))

# Initialize chess board
board = chess.Board()
selected_square = None
dragging_piece = None
dragging_pos = (0, 0)
is_dragging = False

last_move = None
game_message = ""
NEW_GAME_BUTTON_RECT = pygame.Rect(BOARD_WIDTH + 20, 50, 360, 40)

game_mode = None 

captured_pieces = {
    chess.WHITE: OrderedDict([(piece, 0) for piece in ['P', 'N', 'B', 'R', 'Q']]),
    chess.BLACK: OrderedDict([(piece, 0) for piece in ['P', 'N', 'B', 'R', 'Q']])
}


def check_game_status():
    global game_message
    if board.is_checkmate():
        game_message = "Checkmate! Game over."
    elif board.is_stalemate():
        game_message = "Stalemate! Game over."
    elif board.is_insufficient_material():
        game_message = "Draw! Insufficient material."
    elif board.can_claim_threefold_repetition():
        game_message = "Draw by threefold repetition!"
    elif board.can_claim_fifty_moves():
        game_message = "Draw by 50-move rule!"


def show_start_menu():
    font = pygame.font.Font(None, 60)
    pvp_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 - 80, 300, 60)
    pvai_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT // 2 + 20, 300, 60)

    while True:
        screen.fill((30, 30, 30))
        title = font.render("Select Game Mode", True, (255, 255, 255))
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 160))

        pygame.draw.rect(screen, (70, 70, 200), pvp_button, border_radius=10)
        pygame.draw.rect(screen, (70, 200, 70), pvai_button, border_radius=10)

        label_font = pygame.font.Font(None, 40)
        pvp_text = label_font.render("Player vs Player", True, (255, 255, 255))
        pvai_text = label_font.render("Player vs AI", True, (255, 255, 255))

        screen.blit(pvp_text, (pvp_button.x + 30, pvp_button.y + 10))
        screen.blit(pvai_text, (pvai_button.x + 50, pvai_button.y + 10))

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if pvp_button.collidepoint(event.pos):
                    return "pvp"
                elif pvai_button.collidepoint(event.pos):
                    return "pvai"


def draw_board():

    pygame.draw.rect(screen, CAPTURED_AREA_COLOR, (0, 0, BOARD_WIDTH, CAPTURED_AREA_HEIGHT))  # Top area
    pygame.draw.rect(screen, CAPTURED_AREA_COLOR, (0, HEIGHT - CAPTURED_AREA_HEIGHT, BOARD_WIDTH, CAPTURED_AREA_HEIGHT))  # Bottom area

 
    pygame.draw.rect(screen, SIDEBAR_COLOR, (BOARD_WIDTH, 0, SIDEBAR_WIDTH, HEIGHT))

 
    for row in range(8):
        for col in range(8):
            square = chess.square(col, 7 - row)
            color = LIGHT_COLOR if (row + col) % 2 == 0 else DARK_COLOR


            if last_move and (square == last_move.from_square or square == last_move.to_square):
                color = (200, 200, 0)  


            if selected_square == square:
                color = (255, 255, 0)  
            

            if selected_square:
                piece = board.piece_at(selected_square)
                if piece:
                    for legal_move in board.legal_moves:
                        if legal_move.from_square == selected_square and legal_move.to_square == square:
                            color = (0, 255, 0)  

            
            if board.is_check():
                king_square = board.king(board.turn)
                if square == king_square:
                    color = (255, 0, 0)  

            pygame.draw.rect(screen, color, (col * SQUARE_SIZE, row * SQUARE_SIZE + CAPTURED_AREA_HEIGHT, SQUARE_SIZE, SQUARE_SIZE))

 
    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece:
            col = chess.square_file(square)
            row = 7 - chess.square_rank(square)

            if is_dragging and square == selected_square:
                continue  

            image = piece_images[f"{'w' if piece.color else 'b'}{piece.symbol().upper()}"]
            screen.blit(image, (col * SQUARE_SIZE, row * SQUARE_SIZE + CAPTURED_AREA_HEIGHT))  

    
    if is_dragging and dragging_piece:
        screen.blit(piece_images[dragging_piece], 
                    (dragging_pos[0] - SQUARE_SIZE // 2, dragging_pos[1] - SQUARE_SIZE // 2))  

    
    if game_message:
        font = pygame.font.Font(None, 50)
        text = font.render(game_message, True, (255, 255, 255))
        text_rect = text.get_rect(center=(BOARD_WIDTH // 2, HEIGHT // 2))
        message_bg = pygame.Surface((text_rect.width + 20, text_rect.height + 10), pygame.SRCALPHA)
        message_bg.fill((0, 0, 0, 180))
        screen.blit(message_bg, (text_rect.x - 10, text_rect.y - 5))
        screen.blit(text, text_rect)

        
        pygame.draw.rect(screen, (100, 100, 100), NEW_GAME_BUTTON_RECT, border_radius=5)  # Button background
        font = pygame.font.Font(None, 30)
        text = font.render("New Game", True, (255, 255, 255))
        text_rect = text.get_rect(center=NEW_GAME_BUTTON_RECT.center)
        screen.blit(text, text_rect)



def store_captured_piece(piece):
    color = chess.WHITE if piece.color == chess.WHITE else chess.BLACK  
    symbol = piece.symbol().upper()  

    if symbol in captured_pieces[color]:
        captured_pieces[color][symbol] += 1
    else:
        captured_pieces[color][symbol] = 1

    print("Captured Pieces:", captured_pieces)  

def draw_captured_pieces():
    y_white = 5  
    y_black = HEIGHT - CAPTURED_AREA_HEIGHT + 5  
    x_start = 10  
    piece_size = SQUARE_SIZE // 3  
    group_spacing = 15  

    
    def draw_grouped_pieces(captured_dict, y_pos, color_prefix):
        x_pos = x_start
        for piece, count in captured_dict.items():
            piece_key = f"{color_prefix}{piece}"
            if piece_key in piece_images:
                piece_img = pygame.transform.scale(piece_images[piece_key], (piece_size, piece_size))
                for _ in range(count):
                    screen.blit(piece_img, (x_pos, y_pos))
                    x_pos += piece_size - 13
                x_pos += group_spacing  

    
    draw_grouped_pieces(captured_pieces.get(chess.WHITE, {}), y_white, "w")
    draw_grouped_pieces(captured_pieces.get(chess.BLACK, {}), y_black, "b")

def handle_pawn_promotion(selected_square, target_square):
    piece = board.piece_at(selected_square)
    

    if piece and piece.piece_type == chess.PAWN:
        if (piece.color == chess.WHITE and chess.square_rank(selected_square) == 6 and chess.square_rank(target_square) == 7) or \
           (piece.color == chess.BLACK and chess.square_rank(selected_square) == 1 and chess.square_rank(target_square) == 0):
            for legal_move in board.legal_moves:
                if legal_move.from_square == selected_square and legal_move.to_square == target_square:
                    promotion_choice = show_promotion_menu(piece.color, target_square)
                    if promotion_choice is None:
                        return None
                    return chess.Move(selected_square, target_square, promotion=chess.Piece.from_symbol(promotion_choice).piece_type)
    return chess.Move(selected_square, target_square)

def handle_mouse_down(pos):
    global selected_square, dragging_piece, dragging_pos, is_dragging, game_message
    
    if game_message and pos[0] < BOARD_WIDTH:
        print("Game is over, no more moves allowed.")
        return  
    

    if pos[0] >= BOARD_WIDTH:
        if NEW_GAME_BUTTON_RECT.collidepoint(pos):
            restart_game()
        print("Clicked on sidebar.")
        return

    if not (0 <= pos[0] < WIDTH and CAPTURED_AREA_HEIGHT <= pos[1] < HEIGHT - CAPTURED_AREA_HEIGHT):    
        selected_square = None
        dragging_piece = None
        is_dragging = False
        return


    col = pos[0] // SQUARE_SIZE
    row = (pos[1] - CAPTURED_AREA_HEIGHT) // SQUARE_SIZE
    square = chess.square(col, 7 - row)

    if selected_square is None:
        if board.piece_at(square) and board.piece_at(square).color == board.turn:
            selected_square = square  
            piece = board.piece_at(square)
            dragging_piece = f"{'w' if piece.color else 'b'}{piece.symbol().upper()}"
            dragging_pos = pos
            is_dragging = True
    else:
        move = handle_pawn_promotion(selected_square, square)
        if move is None:
            return 
        
        
        if move in board.legal_moves:
            if board.piece_at(square):  
                captured_piece = board.piece_at(square)
                store_captured_piece(captured_piece)
            
            board.push(move)
            global last_move
            last_move = move


            check_game_status()

        selected_square = None

    dragging_pos = pos

def handle_mouse_motion(pos):
    global dragging_pos
    if is_dragging:
        dragging_pos = pos

def handle_mouse_up(pos):
    global selected_square, dragging_piece, is_dragging, last_move, game_message

    if selected_square is None:
        dragging_piece = None
        is_dragging = False
        return

    if not (0 <= pos[0] < WIDTH and CAPTURED_AREA_HEIGHT <= pos[1] < HEIGHT - CAPTURED_AREA_HEIGHT):
        print("Dropped piece outside window, cancelling move.")
        selected_square = None
        dragging_piece = None
        is_dragging = False
        return

    col = pos[0] // SQUARE_SIZE
    row = (pos[1] - CAPTURED_AREA_HEIGHT) // SQUARE_SIZE
    square = chess.square(col, 7 - row)

    move = handle_pawn_promotion(selected_square, square)
    if move is None:
        return
    

    if move in board.legal_moves:
        if board.piece_at(square):  
            captured_piece = board.piece_at(square)
            store_captured_piece(captured_piece)

        board.push(move)
        last_move = move
        selected_square = None

        check_game_status()
        

    dragging_piece = None
    is_dragging = False


def show_promotion_menu(color, square):
    menu_width, menu_height = SQUARE_SIZE, int(SQUARE_SIZE * 4)
    x = chess.square_file(square) * SQUARE_SIZE
    offset = CAPTURED_AREA_HEIGHT
    y = offset if color == chess.WHITE else HEIGHT - menu_height - offset


    menu_rect = pygame.Rect(x, y, menu_width, menu_height)
    pygame.draw.rect(screen, (255, 255, 255), menu_rect)

    pieces = ['Q', 'R', 'B', 'N']
    piece_rects = []
    
    
    for i, piece in enumerate(pieces):
        piece_image = piece_images[f"{'w' if color else 'b'}{piece}"]
        rect = pygame.Rect(x, y + i * SQUARE_SIZE, menu_width, SQUARE_SIZE)
        screen.blit(piece_image, (rect.x + (SQUARE_SIZE - piece_image.get_width()) // 2, 
                                  rect.y + (SQUARE_SIZE - piece_image.get_height()) // 2))
        piece_rects.append((rect, piece))


    cancel_height = SQUARE_SIZE // 2
    if color == chess.WHITE:
        cancel_y = y + 4 * SQUARE_SIZE
    else:
        cancel_y = y - (SQUARE_SIZE // 2)
    cancel_rect = pygame.Rect(x, cancel_y, menu_width, cancel_height)
    
    pygame.draw.rect(screen, (241, 241, 241), cancel_rect)


    cross_size = cancel_height // 2
    cross_x = x + (SQUARE_SIZE - cross_size) // 2
    cross_y = cancel_y + (cancel_height - cross_size) // 2

    line_color = (139, 137, 135)
    line_thickness = 2
    pygame.draw.line(screen, line_color, (cross_x, cross_y), 
                     (cross_x + cross_size, cross_y + cross_size), line_thickness)
    pygame.draw.line(screen, line_color, (cross_x + cross_size, cross_y), 
                     (cross_x, cross_y + cross_size), line_thickness)

    pygame.display.flip()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return 'Q'
            elif event.type == pygame.MOUSEBUTTONDOWN:
                for rect, piece in piece_rects:
                    if rect.collidepoint(event.pos):
                        return piece
                if cancel_rect.collidepoint(event.pos):
                    return None


def display_message(text):
    font = pygame.font.Font(None, 50)
    text_surface = font.render(text, True, (255, 0, 0))
    screen.blit(text_surface, (WIDTH // 4, HEIGHT // 2))


def restart_game():
    global board, game_message, selected_square, dragging_piece, is_dragging, last_move, captured_pieces

    board = chess.Board()
    game_message = ""
    selected_square = None
    dragging_piece = None
    is_dragging = False
    last_move = None
    captured_pieces = {chess.WHITE: {}, chess.BLACK: {}}

def setup_position(fen):
    global board, last_move, selected_square, dragging_piece, is_dragging, captured_pieces, game_message
    board = chess.Board(fen)
    last_move = None
    selected_square = None
    dragging_piece = None
    is_dragging = False
    captured_pieces = {chess.WHITE: {}, chess.BLACK: {}}
    game_message = ""

game_mode = show_start_menu()
ai_thinking = False
last_ai_move_time = 0
ai_move_delay = 0.5
fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
setup_position(fen)

# Main game loop
running = True
while running:
    screen.fill((255, 255, 255))
    draw_board()
    draw_captured_pieces()
    
    if (game_mode == "pvai" and 
        not board.is_game_over() and 
        board.turn == chess.BLACK and
        not ai_thinking):
        
        current_time = time.time()
        if current_time - last_ai_move_time > ai_move_delay:
            ai_thinking = True

            print("\n=== AI Top Moves ===")
            top = get_top_move(board, depth=4, top_n=5)
            for move, val in top:
                print(f"{move.uci():6}  eval={val}")
            print("====================\n")


            ai_move, nodes = get_best_move(board, depth=4)
            if ai_move:
                if board.piece_at(ai_move.to_square):
                    captured_piece = board.piece_at(ai_move.to_square)
                    store_captured_piece(captured_piece)
                
                board.push(ai_move)
                last_move = ai_move
                check_game_status()
            
            ai_thinking = False
            last_ai_move_time = current_time

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if game_mode == "pvp" or (game_mode == "pvai" and board.turn == chess.WHITE):
                handle_mouse_down(event.pos)
        elif event.type == pygame.MOUSEMOTION:
            handle_mouse_motion(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP:
            if game_mode == "pvp" or (game_mode == "pvai" and board.turn == chess.WHITE):
                handle_mouse_up(event.pos)

    pygame.display.flip()

pygame.quit()