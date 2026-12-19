import chess

# Se mantiene por compatibilidad con tests/test_engine.py y engine/search.py (MVV-LVA)
VALORES_PIEZAS = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}

# Valores materiales diferenciados para Medio Juego (MG) y Final (EG)
MATERIAL_MG = {
    chess.PAWN: 82,
    chess.KNIGHT: 337,
    chess.BISHOP: 365,
    chess.ROOK: 477,
    chess.QUEEN: 1025,
    chess.KING: 0,
}

MATERIAL_EG = {
    chess.PAWN: 94,
    chess.KNIGHT: 281,
    chess.BISHOP: 297,
    chess.ROOK: 512,
    chess.QUEEN: 936,
    chess.KING: 0,
}

# Peso de cada pieza para calcular la fase de la partida (0 = final puro, 24 = apertura/MG)
GAME_PHASE_INC = {
    chess.PAWN: 0,
    chess.KNIGHT: 1,
    chess.BISHOP: 1,
    chess.ROOK: 2,
    chess.QUEEN: 4,
    chess.KING: 0,
}

# Tablas PST - Medio Juego (perspectiva blancas: fila 8 arriba, fila 1 abajo)
MG_PAWN = [
     0,   0,   0,   0,   0,   0,   0,   0,
    98, 134,  61,  95,  68, 126,  34, -11,
    -6,   7,  26,  31,  65,  56,  25, -20,
   -14,  13,   6,  21,  23,  12,  17, -23,
   -27,  -2,  -5,  12,  17,   6,  10, -25,
   -26,  -4,  -4, -10,   3,   3,  33, -12,
   -35,  -1, -20, -23, -15,  24,  38, -22,
     0,   0,   0,   0,   0,   0,   0,   0,
]

MG_KNIGHT = [
  -167, -89, -34, -49,  61, -97, -15,-107,
   -73, -41,  72,  36,  23,  62,   7, -17,
   -47,  60,  37,  65,  84, 129,  73,  44,
    -9,  17,  19,  53,  37,  69,  18,  22,
   -13,   4,  16,  13,  28,  19,  21,  -8,
   -23,  -9,  12,  10,  19,  17,  25, -16,
   -29, -53, -12,  -3,  -1,  18, -14, -19,
  -105, -21, -58, -33, -17, -28, -19, -23,
]

MG_BISHOP = [
   -29,   4, -82, -37, -25, -42,   7,  -8,
   -26,  16, -18, -13,  30,  59,  18, -47,
   -16,  37,  43,  40,  35,  50,  37,  -2,
    -4,   5,  19,  50,  37,  37,   7,  -2,
    -6,  13,  13,  26,  34,  12,  10,   4,
     0,  15,  15,  15,  14,  27,  18,  10,
     4,  15,  16,   0,   7,  21,  33,   1,
   -33,  -3, -14, -21, -13, -12, -39, -21,
]

MG_ROOK = [
    32,  42,  32,  51,  63,   9,  31,  43,
    27,  32,  58,  62,  80,  67,  26,  44,
    -5,  19,  26,  36,  17,  45,  61,  16,
   -24, -11,   7,  26,  24,  35,  -8, -20,
   -36, -26, -12,  -1,   9,  -7,   6, -23,
   -45, -25, -16, -17,   3,   0,  -5, -33,
   -44, -16, -20,  -9,  -1,  11,  -6, -71,
   -19, -13,   1,  17,  16,   7, -37, -26,
]

MG_QUEEN = [
   -28,   0,  29,  12,  59,  44,  43,  45,
   -24, -39,  -5,   1, -16,  57,  28,  54,
   -13, -17,   7,   8,  29,  56,  47,  57,
   -27, -27, -16, -16,  -1,  17,  -2,   1,
    -9, -26,  -9, -10,  -2,  -4,   3,  -3,
   -14,   2, -11,  -2,  -5,   2,  14,   5,
   -35,  -8,  11,   2,   8,  15,  -3,   1,
    -1, -18,  -9,  10, -15, -25, -31, -50,
]

MG_KING = [
   -65,  23,  16, -15, -56, -34,   2,  13,
    29,  -1, -20,  -7,  -8,  -4, -38, -29,
    -9,  24,   2, -16, -20,   6,  22, -22,
   -17, -20, -12, -27, -30, -25, -14, -36,
   -49,  -1, -27, -39, -46, -44, -33, -51,
   -14, -14, -22, -46, -44, -30, -15, -27,
     1,   7,  -8, -64, -43, -16,   9,   8,
   -15,  36,  12, -54,   8, -28,  24,  14,
]

# Tablas PST - Final (EG)
EG_PAWN = [
     0,   0,   0,   0,   0,   0,   0,   0,
   178, 173, 158, 134, 147, 132, 165, 187,
    94, 100,  85,  67,  56,  53,  82,  84,
    32,  24,  13,   5,  -2,   4,  17,  17,
    13,   9,  -3,  -7,  -7,  -8,   3,  -1,
     4,   7,  -6,   1,   0,  -5,  -1,  -8,
    13,   8,   8,  10,  13,   0,   2,  -7,
     0,   0,   0,   0,   0,   0,   0,   0,
]

EG_KNIGHT = [
   -58, -38, -13, -28, -31, -27, -63, -99,
   -25,  -8, -25,  -2,  -9, -25, -24, -52,
   -24, -20,  10,   9,  -1,  -9, -19, -41,
   -17,   3,  22,  22,  22,  11,   8, -18,
   -18,  -6,  16,  25,  16,  17,   4, -18,
   -23,  -3,  -1,  15,  10,  -3, -20, -22,
   -42, -20, -10,  -5,  -2, -20, -23, -44,
   -29, -51, -23, -15, -22, -18, -50, -64,
]

EG_BISHOP = [
   -14, -21, -11,  -8,  -7,  -9, -17, -24,
    -8,  -4,   7, -12,  -3, -13,  -4, -14,
     2,  -8,   0,  -1,  -2,   6,   0,   4,
    -3,   9,  12,   9,  14,  10,   3,   2,
    -6,   3,  13,  19,   7,  10,  -3,  -9,
   -12,  -3,   8,  10,  13,   3,  -7, -15,
   -14, -18,  -7,  -1,   4,  -9, -15, -27,
   -23,  -9, -23,  -5,  -9, -16,  -5, -17,
]

EG_ROOK = [
    13,  10,  18,  15,  12,  12,   8,   5,
    11,  13,  13,  11,  -3,   3,   8,   3,
     7,   7,   7,   5,   4,  -3,  -5,  -3,
     4,   3,  13,   1,   2,   1,  -1,   2,
     3,   5,   8,   4,  -5,  -6,  -8, -11,
    -4,   0,  -5,  -1,  -7, -12,  -8, -16,
    -6,  -6,   0,   2,  -9,  -9, -11,  -3,
    -9,   2,   3,  -1,  -5, -13,   4, -20,
]

EG_QUEEN = [
    -9,  22,  22,  27,  27,  19,  10,  20,
   -17,  20,  32,  41,  58,  25,  30,   0,
   -20,   6,   9,  49,  47,  35,  19,   9,
     3,  22,  24,  45,  57,  40,  57,  36,
   -18,  28,  19,  47,  31,  34,  39,  23,
   -16, -27,  15,   6,   9,  17,  10,   5,
   -22, -23, -30, -16, -16, -23, -36, -32,
   -33, -28, -22, -43,  -5, -32, -20, -41,
]

EG_KING = [
   -74, -35, -18, -18, -11,  15,   4, -17,
   -12,  17,  14,  17,  17,  38,  23,  11,
    10,  17,  23,  15,  20,  45,  44,  13,
    -8,  22,  24,  27,  26,  33,  26,   3,
   -18,  -4,  21,  24,  27,  23,   9, -11,
   -19,  -3,  11,  21,  23,  16,   7,  -9,
   -27, -11,   4,  13,  14,   4,  -5, -17,
   -53, -34, -21, -11, -28, -14, -24, -43,
]

PST_MG = {
    chess.PAWN: MG_PAWN,
    chess.KNIGHT: MG_KNIGHT,
    chess.BISHOP: MG_BISHOP,
    chess.ROOK: MG_ROOK,
    chess.QUEEN: MG_QUEEN,
    chess.KING: MG_KING,
}

PST_EG = {
    chess.PAWN: EG_PAWN,
    chess.KNIGHT: EG_KNIGHT,
    chess.BISHOP: EG_BISHOP,
    chess.ROOK: EG_ROOK,
    chess.QUEEN: EG_QUEEN,
    chess.KING: EG_KING,
}

PASSED_PAWN_BONUS = [0, 10, 15, 25, 45, 75, 110, 0]


def _evaluar_estructura_y_piezas(board, color):
    """Evalúa peones doblados, aislados, pasados, pareja de alfiles y torres en columnas abiertas."""
    score = 0
    peones = list(board.pieces(chess.PAWN, color))
    peones_rival = list(board.pieces(chess.PAWN, not color))

    columnas_peones = [0] * 8
    for sq in peones:
        columnas_peones[chess.square_file(sq)] += 1

    # 1. Estructura de peones
    for sq in peones:
        col = chess.square_file(sq)
        fila = chess.square_rank(sq)

        # Peón doblado
        if columnas_peones[col] > 1:
            score -= 15

        # Peón aislado
        tiene_vecino = (col > 0 and columnas_peones[col - 1] > 0) or (
            col < 7 and columnas_peones[col + 1] > 0
        )
        if not tiene_vecino:
            score -= 18

        # Peón pasado
        es_pasado = True
        for r_sq in peones_rival:
            r_col = chess.square_file(r_sq)
            r_fila = chess.square_rank(r_sq)
            if abs(r_col - col) <= 1:
                if (color == chess.WHITE and r_fila > fila) or (
                    color == chess.BLACK and r_fila < fila
                ):
                    es_pasado = False
                    break
        if es_pasado:
            avance = fila if color == chess.WHITE else (7 - fila)
            score += PASSED_PAWN_BONUS[avance]

    # 2. Pareja de alfiles
    if len(board.pieces(chess.BISHOP, color)) >= 2:
        score += 30

    # 3. Torres en columnas abiertas o semiabiertas
    columnas_rival = [0] * 8
    for sq in peones_rival:
        columnas_rival[chess.square_file(sq)] += 1

    for rook_sq in board.pieces(chess.ROOK, color):
        r_col = chess.square_file(rook_sq)
        if columnas_peones[r_col] == 0:
            if columnas_rival[r_col] == 0:
                score += 22  # Columna abierta
            else:
                score += 12  # Columna semiabierta

    return score


def evaluar_tablero(board):
    """
    Evaluación estática v2 usando Tapered Evaluation (Medio Juego / Final)
    más términos posicionales de estructura de peones y actividad de piezas.
    Positivo = ventaja Blancas, Negativo = ventaja Negras.
    """
    if board.is_checkmate():
        return -99999 if board.turn == chess.WHITE else 99999
    if (
        board.is_stalemate()
        or board.is_insufficient_material()
        or board.can_claim_threefold_repetition()
    ):
        return 0

    mg_score = 0
    eg_score = 0
    fase_juego = 0

    for casilla, pieza in board.piece_map().items():
        tipo = pieza.piece_type
        fase_juego += GAME_PHASE_INC[tipo]

        if pieza.color == chess.WHITE:
            idx = chess.square_mirror(casilla)
            mg_score += MATERIAL_MG[tipo] + PST_MG[tipo][idx]
            eg_score += MATERIAL_EG[tipo] + PST_EG[tipo][idx]
        else:
            idx = casilla
            mg_score -= MATERIAL_MG[tipo] + PST_MG[tipo][idx]
            eg_score -= MATERIAL_EG[tipo] + PST_EG[tipo][idx]

    # Interpolación Tapered Evaluation
    mg_fase = min(fase_juego, 24)
    eg_fase = 24 - mg_fase
    puntuacion = (mg_score * mg_fase + eg_score * eg_fase) // 24

    # Términos posicionales adicionales
    puntuacion += _evaluar_estructura_y_piezas(board, chess.WHITE)
    puntuacion -= _evaluar_estructura_y_piezas(board, chess.BLACK)

    return puntuacion