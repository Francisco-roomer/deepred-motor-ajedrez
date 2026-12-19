import os
import struct
import chess
import chess.polyglot

# Líneas teóricas: (secuencia UCI, peso)
LINEAS = [
    # --- Aperturas con 1. e4 ---
    # Italiana / Giuoco Piano
    ("e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 c2c3 g8f6 d2d3", 100),
    ("e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 d2d3 f8c5", 90),
    # Ruy López (Española)
    ("e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5a4 g8f6 e1g1", 100),
    ("e2e4 e7e5 g1f3 b8c6 f1b5 g8f6 e1g1 f8e7", 85),
    # Defensa Siciliana
    ("e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3", 100),
    ("e2e4 c7c5 g1f3 b8c6 d2d4 c5d4 f3d4 g8f6 b1c3", 90),
    ("e2e4 c7c5 g1f3 e7e6 d2d4 c5d4 f3d4 a7a6", 80),
    # Defensa Francesa
    ("e2e4 e7e6 d2d4 d7d5 b1c3 g8f6", 85),
    ("e2e4 e7e6 d2d4 d7d5 e4e5 c7c5 c2c3 b8c6", 80),
    # Defensa Caro-Kann
    ("e2e4 c7c6 d2d4 d7d5 b1c3 d5e4 c3e4", 85),
    # --- Aperturas con 1. d4 ---
    # Gambito de Dama Declinado
    ("d2d4 d7d5 c2c4 e7e6 b1c3 g8f6 g1f3", 100),
    # Defensa Eslava
    ("d2d4 d7d5 c2c4 c7c6 g1f3 g8f6 b1c3", 90),
    # India de Rey
    ("d2d4 g8f6 c2c4 g7g6 b1c3 f8g7 e2e4 d7d6", 90),
    # Nimzoindia
    ("d2d4 g8f6 c2c4 e7e6 b1c3 f8b4", 85),
    # --- Aperturas de flanco ---
    # Reti / Apertura Inglesa
    ("g1f3 d7d5 c2c4 e7e6 g2g3 g8f6 f1g2", 80),
    ("c2c4 e7e5 b1c3 g8f6 g1f3 b8c6", 80),
]

pesos_por_posicion = {}

for linea, peso in LINEAS:
    board = chess.Board()
    for uci in linea.split():
        move = chess.Move.from_uci(uci)
        if move not in board.legal_moves:
            raise ValueError(f"Jugada ilegal {uci} en línea: {linea}")
        key = chess.polyglot.zobrist_hash(board)
        move_bin = move.to_square | (move.from_square << 6)
        if move.promotion:
            move_bin |= (move.promotion - 1) << 12
        par = (key, move_bin)
        pesos_por_posicion[par] = max(pesos_por_posicion.get(par, 0), peso)
        board.push(move)

entries = [(key, move_bin, peso, 0) for (key, move_bin), peso in pesos_por_posicion.items()]
entries.sort(key=lambda x: x[0])

os.makedirs("book", exist_ok=True)
with open("book/book.bin", "wb") as f:
    for e in entries:
        f.write(struct.pack(">QHHI", *e))

print(f"book/book.bin actualizado con {len(entries)} entradas teóricas.")