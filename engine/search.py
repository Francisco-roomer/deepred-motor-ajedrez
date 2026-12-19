import os
import time
import chess
import chess.polyglot
from engine.evaluation import evaluar_tablero, VALORES_PIEZAS

# Constantes para la búsqueda y la Tabla de Transposición
INF = 100_000
EXACTO = 0
COTA_INFERIOR = 1  # Beta cutoff (fail-high)
COTA_SUPERIOR = 2  # Alpha cutoff (fail-low)

# Rutas candidatas para el libro de aperturas Polyglot (.bin)
RUTAS_LIBRO = [
    os.path.join("book", "book.bin"),
    os.path.join("engine", "book.bin"),
    "book.bin",
]

# Memoria persistente entre jugadas (limitada para proteger RAM en nube)
MAX_TT_ENTRIES = 250_000
tabla_transposicion = {}
aciertos_tt = 0
nodos_evaluados = 0
ultima_evaluacion = 0
profundidad_alcanzada = 0
en_libro = False

# Heurística Killer Moves: 2 jugadas tranquilas por ply
MAX_PLY = 64
killer_moves = [[None, None] for _ in range(MAX_PLY)]


def _encontrar_libro(ruta_personalizada=None):
    if ruta_personalizada and os.path.isfile(ruta_personalizada):
        return ruta_personalizada
    for ruta in RUTAS_LIBRO:
        if os.path.isfile(ruta):
            return ruta
    return None


def consultar_libro_aperturas(board, ruta_libro=None):
    """Consulta un libro Polyglot (.bin) y devuelve una jugada teórica ponderada o None."""
    ruta = _encontrar_libro(ruta_libro)
    if not ruta:
        return None
    try:
        with chess.polyglot.open_reader(ruta) as reader:
            entrada = reader.weighted_choice(board)
            return entrada.move
    except (IndexError, ValueError, OSError):
        return None


def puntuar_jugada(board, jugada, pv_move=None, tt_move=None, ply=0):
    """Ordenamiento de jugadas: TT/PV Move -> Capturas (MVV-LVA) -> Promociones -> Killer Moves."""
    if tt_move is not None and jugada == tt_move:
        return 1_000_000
    if pv_move is not None and jugada == pv_move:
        return 900_000

    puntuacion = 0
    if board.is_capture(jugada):
        pieza_atacante = board.piece_at(jugada.from_square)
        pieza_victima = board.piece_at(jugada.to_square)
        valor_atacante = VALORES_PIEZAS[pieza_atacante.piece_type] if pieza_atacante else 0
        valor_victima = (
            VALORES_PIEZAS[pieza_victima.piece_type]
            if pieza_victima
            else VALORES_PIEZAS[chess.PAWN]
        )
        puntuacion += 100_000 + (10 * valor_victima - valor_atacante)

    if jugada.promotion:
        puntuacion += 80_000 + VALORES_PIEZAS[jugada.promotion]

    if puntuacion == 0 and ply < MAX_PLY:
        if jugada == killer_moves[ply][0]:
            puntuacion += 50_000
        elif jugada == killer_moves[ply][1]:
            puntuacion += 40_000

    return puntuacion


def obtener_jugadas_ordenadas(board, pv_move=None, tt_move=None, ply=0):
    return sorted(
        board.legal_moves,
        key=lambda j: puntuar_jugada(board, j, pv_move=pv_move, tt_move=tt_move, ply=ply),
        reverse=True,
    )


def obtener_capturas_ordenadas(board):
    capturas = [j for j in board.legal_moves if board.is_capture(j)]
    return sorted(
        capturas,
        key=lambda j: puntuar_jugada(board, j),
        reverse=True,
    )


def _es_final_de_peones(board):
    """Evita Null-Move Pruning en finales puros donde puede haber zugzwang."""
    return (
        not board.pieces(chess.QUEEN, board.turn)
        and not board.pieces(chess.ROOK, board.turn)
        and not board.pieces(chess.BISHOP, board.turn)
        and not board.pieces(chess.KNIGHT, board.turn)
    )


def _registrar_killer(jugada, ply):
    if ply < MAX_PLY and killer_moves[ply][0] != jugada:
        killer_moves[ply][1] = killer_moves[ply][0]
        killer_moves[ply][0] = jugada


def quiescence_search(board, alfa, beta, es_maximizador, max_depth=8):
    """Búsqueda de quietud para neutralizar el efecto horizonte en capturas encadenadas."""
    global nodos_evaluados
    nodos_evaluados += 1

    if board.is_game_over():
        return evaluar_tablero(board)

    stand_pat = evaluar_tablero(board)

    if max_depth == 0:
        return stand_pat

    if es_maximizador:
        if stand_pat >= beta:
            return beta
        if alfa < stand_pat:
            alfa = stand_pat

        for jugada in obtener_capturas_ordenadas(board):
            board.push(jugada)
            valor = quiescence_search(board, alfa, beta, False, max_depth - 1)
            board.pop()

            if valor >= beta:
                return beta
            if valor > alfa:
                alfa = valor
        return alfa
    else:
        if stand_pat <= alfa:
            return alfa
        if beta > stand_pat:
            beta = stand_pat

        for jugada in obtener_capturas_ordenadas(board):
            board.push(jugada)
            valor = quiescence_search(board, alfa, beta, True, max_depth - 1)
            board.pop()

            if valor <= alfa:
                return alfa
            if valor < beta:
                beta = valor
        return beta


def minimax_tt(
    board,
    profundidad,
    alfa,
    beta,
    es_maximizador,
    ply=0,
    permitir_null=True,
    tiempo_limite=None,
):
    """
    Minimax Alfa-Beta con:
    - Tabla de Transposición (Zobrist Hashing)
    - Null-Move Pruning (protegido contra ventanas infinitas y finales de peones)
    - Late Move Reductions (LMR)
    - Killer Moves Heuristic
    - Quiescence Search
    """
    global nodos_evaluados, aciertos_tt

    if tiempo_limite is not None and (nodos_evaluados & 1023) == 0:
        if time.time() > tiempo_limite:
            raise TimeoutError

    alfa_original = alfa
    beta_original = beta
    hash_pos = chess.polyglot.zobrist_hash(board)
    tt_move = None

    # 1. Consultar Tabla de Transposición
    entrada = tabla_transposicion.get(hash_pos)
    if entrada is not None:
        tt_move = entrada.get("mejor_jugada")
        if entrada["profundidad"] >= profundidad:
            aciertos_tt += 1
            valor_guardado = entrada["valor"]
            bandera = entrada["bandera"]

            if bandera == EXACTO:
                return valor_guardado
            elif bandera == COTA_INFERIOR:
                alfa = max(alfa, valor_guardado)
            elif bandera == COTA_SUPERIOR:
                beta = min(beta, valor_guardado)

            if alfa >= beta:
                return valor_guardado

    if board.is_game_over():
        nodos_evaluados += 1
        return evaluar_tablero(board)

    en_jaque = board.is_check()
    if en_jaque and profundidad == 0 and ply < MAX_PLY - 1:
        profundidad += 1

    if profundidad <= 0:
        return quiescence_search(board, alfa, beta, es_maximizador)

    nodos_evaluados += 1

    # 2. Null-Move Pruning
    if (
        permitir_null
        and not en_jaque
        and profundidad >= 3
        and not _es_final_de_peones(board)
        and abs(beta) < 50_000
        and abs(alfa) < 50_000
    ):
        R = 2
        board.push(chess.Move.null())
        try:
            if es_maximizador:
                valor_null = minimax_tt(
                    board,
                    profundidad - 1 - R,
                    beta - 1,
                    beta,
                    False,
                    ply + 1,
                    False,
                    tiempo_limite,
                )
            else:
                valor_null = minimax_tt(
                    board,
                    profundidad - 1 - R,
                    alfa,
                    alfa + 1,
                    True,
                    ply + 1,
                    False,
                    tiempo_limite,
                )
        finally:
            board.pop()

        if es_maximizador and valor_null >= beta:
            return beta
        if not es_maximizador and valor_null <= alfa:
            return alfa

    # 3. Exploración ordenada de jugadas con LMR
    jugadas = obtener_jugadas_ordenadas(board, tt_move=tt_move, ply=ply)
    mejor_jugada_local = None

    if es_maximizador:
        mejor_valor = -INF
        for idx, jugada in enumerate(jugadas):
            es_captura = board.is_capture(jugada)
            es_promo = jugada.promotion is not None

            board.push(jugada)
            da_jaque = board.is_check()

            reducir = (
                idx >= 3
                and profundidad >= 3
                and not es_captura
                and not es_promo
                and not en_jaque
                and not da_jaque
            )
            if reducir:
                valor = minimax_tt(
                    board,
                    profundidad - 2,
                    alfa,
                    beta,
                    False,
                    ply + 1,
                    True,
                    tiempo_limite,
                )
                if valor > alfa:
                    valor = minimax_tt(
                        board,
                        profundidad - 1,
                        alfa,
                        beta,
                        False,
                        ply + 1,
                        True,
                        tiempo_limite,
                    )
            else:
                valor = minimax_tt(
                    board,
                    profundidad - 1,
                    alfa,
                    beta,
                    False,
                    ply + 1,
                    True,
                    tiempo_limite,
                )
            board.pop()

            if valor > mejor_valor:
                mejor_valor = valor
                mejor_jugada_local = jugada
            alfa = max(alfa, mejor_valor)
            if beta <= alfa:
                if not es_captura and not es_promo:
                    _registrar_killer(jugada, ply)
                break
    else:
        mejor_valor = INF
        for idx, jugada in enumerate(jugadas):
            es_captura = board.is_capture(jugada)
            es_promo = jugada.promotion is not None

            board.push(jugada)
            da_jaque = board.is_check()

            reducir = (
                idx >= 3
                and profundidad >= 3
                and not es_captura
                and not es_promo
                and not en_jaque
                and not da_jaque
            )
            if reducir:
                valor = minimax_tt(
                    board,
                    profundidad - 2,
                    alfa,
                    beta,
                    True,
                    ply + 1,
                    True,
                    tiempo_limite,
                )
                if valor < beta:
                    valor = minimax_tt(
                        board,
                        profundidad - 1,
                        alfa,
                        beta,
                        True,
                        ply + 1,
                        True,
                        tiempo_limite,
                    )
            else:
                valor = minimax_tt(
                    board,
                    profundidad - 1,
                    alfa,
                    beta,
                    True,
                    ply + 1,
                    True,
                    tiempo_limite,
                )
            board.pop()

            if valor < mejor_valor:
                mejor_valor = valor
                mejor_jugada_local = jugada
            beta = min(beta, mejor_valor)
            if beta <= alfa:
                if not es_captura and not es_promo:
                    _registrar_killer(jugada, ply)
                break

    # 4. Guardar en Tabla de Transposición
    if mejor_valor <= alfa_original:
        bandera = COTA_SUPERIOR
    elif mejor_valor >= beta_original:
        bandera = COTA_INFERIOR
    else:
        bandera = EXACTO

    if len(tabla_transposicion) < MAX_TT_ENTRIES or hash_pos in tabla_transposicion:
        tabla_transposicion[hash_pos] = {
            "profundidad": profundidad,
            "valor": mejor_valor,
            "bandera": bandera,
            "mejor_jugada": mejor_jugada_local,
        }

    return mejor_valor


def buscar_con_tiempo(
    board,
    tiempo_maximo=3.0,
    profundidad_max=10,
    callback_visual=None,
    usar_libro=True,
    ruta_libro=None,
):
    """
    Iterative Deepening con:
    - Libro de aperturas Polyglot (.bin) opcional
    - Tabla de Transposición persistente
    - Null-Move Pruning, LMR y Killer Moves
    """
    global nodos_evaluados, aciertos_tt, tabla_transposicion, killer_moves
    global ultima_evaluacion, profundidad_alcanzada, en_libro

    nodos_evaluados = 0
    aciertos_tt = 0
    ultima_evaluacion = 0
    profundidad_alcanzada = 0
    en_libro = False
    killer_moves = [[None, None] for _ in range(MAX_PLY)]

    jugadas_base = list(board.legal_moves)
    if not jugadas_base:
        return None
    if len(jugadas_base) == 1:
        return jugadas_base[0]

    # 0. Consultar libro de aperturas antes de buscar
    if usar_libro:
        jugada_libro = consultar_libro_aperturas(board, ruta_libro=ruta_libro)
        if jugada_libro is not None and jugada_libro in jugadas_base:
            en_libro = True
            return jugada_libro

    if len(tabla_transposicion) > MAX_TT_ENTRIES:
        tabla_transposicion.clear()

    inicio = time.time()
    tiempo_limite = inicio + tiempo_maximo
    es_blancas = board.turn == chess.WHITE
    mejor_jugada_global = None

    for prof in range(1, profundidad_max + 1):
        if (time.time() - inicio) > tiempo_maximo * 0.70 and mejor_jugada_global is not None:
            break

        mejor_jugada_actual = None
        mejor_valor_actual = -INF if es_blancas else INF
        alfa = -INF
        beta = INF

        jugadas = obtener_jugadas_ordenadas(board, pv_move=mejor_jugada_global, ply=0)

        try:
            for jugada in jugadas:
                if time.time() > tiempo_limite and mejor_jugada_global is not None:
                    raise TimeoutError

                if callback_visual is not None:
                    callback_visual(jugada, prof, nodos_evaluados)

                board.push(jugada)
                valor = minimax_tt(
                    board,
                    prof - 1,
                    alfa,
                    beta,
                    not es_blancas,
                    ply=1,
                    permitir_null=True,
                    tiempo_limite=tiempo_limite if mejor_jugada_global is not None else None,
                )
                board.pop()

                if es_blancas:
                    if valor > mejor_valor_actual:
                        mejor_valor_actual = valor
                        mejor_jugada_actual = jugada
                    alfa = max(alfa, mejor_valor_actual)
                else:
                    if valor < mejor_valor_actual:
                        mejor_valor_actual = valor
                        mejor_jugada_actual = jugada
                    beta = min(beta, mejor_valor_actual)

            if mejor_jugada_actual is not None:
                mejor_jugada_global = mejor_jugada_actual
                ultima_evaluacion = mejor_valor_actual
                profundidad_alcanzada = prof

        except TimeoutError:
            break

    return mejor_jugada_global


class DeepRedSearch:
    """Wrapper de compatibilidad con la interfaz original (v1) usando el motor v2."""

    def __init__(self, tiempo_maximo=3.0, profundidad_max=10, usar_libro=True, ruta_libro=None):
        self.tiempo_maximo = tiempo_maximo
        self.profundidad_max = profundidad_max
        self.usar_libro = usar_libro
        self.ruta_libro = ruta_libro
        self.nodos_evaluados = 0
        self.aciertos_tt = 0
        self.ultima_evaluacion = 0
        self.profundidad_alcanzada = 0
        self.en_libro = False

    def buscar_con_tiempo(self, board, tiempo_maximo=None, profundidad_max=None, callback_visual=None):
        tiempo = tiempo_maximo if tiempo_maximo is not None else self.tiempo_maximo
        prof = profundidad_max if profundidad_max is not None else self.profundidad_max
        jugada = buscar_con_tiempo(
            board,
            tiempo_maximo=tiempo,
            profundidad_max=prof,
            callback_visual=callback_visual,
            usar_libro=self.usar_libro,
            ruta_libro=self.ruta_libro,
        )
        self.nodos_evaluados = nodos_evaluados
        self.aciertos_tt = aciertos_tt
        self.ultima_evaluacion = ultima_evaluacion
        self.profundidad_alcanzada = profundidad_alcanzada
        self.en_libro = en_libro
        return jugada

    def buscar_mejor_jugada(
        self,
        board,
        profundidad=None,
        tiempo_maximo=None,
        visualizar_en_vivo=False,
        callback_visual=None,
        **kwargs,
    ):
        return self.buscar_con_tiempo(
            board,
            tiempo_maximo=tiempo_maximo,
            profundidad_max=profundidad,
            callback_visual=callback_visual,
        )