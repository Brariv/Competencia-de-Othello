from __future__ import annotations

import time

FILES = "abcdefgh"
DIRECTIONS = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
CORNERS = {(0,0),(0,7),(7,0),(7,7)}
X_SQUARES = {(1,1),(1,6),(6,1),(6,6)}
C_SQUARES = {(0,1),(1,0),(0,6),(1,7),(6,0),(7,1),(6,7),(7,6)}

_X_CORNER = {(1,1):(0,0),(1,6):(0,7),(6,1):(7,0),(6,6):(7,7)}
_C_CORNERS = {
    (0,1):[(0,0)], (1,0):[(0,0)],
    (0,6):[(0,7)], (1,7):[(0,7)],
    (6,0):[(7,0)], (7,1):[(7,0)],
    (6,7):[(7,7)], (7,6):[(7,7)],
}

# fmt: off
_POS = [
    [500,-5500, 500, 10, 10, 500,-5500, 500],
    [-5500,-2000,  20,  0,  0,  20,-2000,-5500],
    [  500,   20, 100,  5,  5, 100,   20,  500],
    [  10,   0,  5,  3,  3,  5,   0,  10],
    [  10,   0,  5,  3,  3,  5,   0,  10],
    [  500,   20, 100,  5,  5, 100,   20,  500],
    [-5500,-2000,  20,  0,  0,  20,-2000,-5500],
    [500,-5500, 500, 10, 10, 500,-5500, 1500],
]
# fmt: on


class OthelloEngine:
    def _parse_move(self, move: str) -> tuple[int, int]:
        col = FILES.index(move[0].lower())
        row = int(move[1]) - 1
        return row, col

    def _move_to_string(self, row: int, col: int) -> str:
        return f"{FILES[col]}{row + 1}"

    def _opponent(self, color: str) -> str:
        return "W" if color == "B" else "B"

    def _apply(self, board: list[list[str]], move: str, color: str) -> list[list[str]]:
        row, col = self._parse_move(move)
        opp = self._opponent(color)
        b = [r[:] for r in board]
        b[row][col] = color
        for dr, dc in DIRECTIONS:
            r, c = row + dr, col + dc
            line = []
            while 0 <= r < 8 and 0 <= c < 8 and b[r][c] == opp:
                line.append((r, c))
                r += dr; c += dc
            if line and 0 <= r < 8 and 0 <= c < 8 and b[r][c] == color:
                for fr, fc in line:
                    b[fr][fc] = color
        return b

    def _legal_moves(self, board: list[list[str]], color: str) -> list[str]:
        opp = self._opponent(color)
        moves = []
        for row in range(8):
            for col in range(8):
                if board[row][col] != ".":
                    continue
                for dr, dc in DIRECTIONS:
                    r, c = row + dr, col + dc
                    found = False
                    while 0 <= r < 8 and 0 <= c < 8 and board[r][c] == opp:
                        found = True
                        r += dr; c += dc
                    if found and 0 <= r < 8 and 0 <= c < 8 and board[r][c] == color:
                        moves.append(self._move_to_string(row, col))
                        break
        return moves

    def _corner_owned(self, board: list[list[str]], color: str, cr: int, cc: int) -> bool:
        return board[cr][cc] == color

    def _corners_given(self, board: list[list[str]], move: str, color: str) -> int:
        """Count how many corners the opponent can immediately take after this move."""
        opp = self._opponent(color)
        nb = self._apply(board, move, color)
        opp_legal = set(self._legal_moves(nb, opp))
        return sum(
            1 for cr, cc in CORNERS
            if nb[cr][cc] == "." and self._move_to_string(cr, cc) in opp_legal
        )

    def _evaluate(self, board: list[list[str]], color: str) -> int:
        opp = self._opponent(color)
        my_count  = sum(cell == color for row in board for cell in row)
        opp_count = sum(cell == opp   for row in board for cell in row)
        empty     = 64 - my_count - opp_count

        pos = 0
        for r in range(8):
            for c in range(8):
                if board[r][c] == color:
                    pos += _POS[r][c]
                elif board[r][c] == opp:
                    pos -= _POS[r][c]

        my_moves  = len(self._legal_moves(board, color))
        opp_moves = len(self._legal_moves(board, opp))
        mob = 100 * (my_moves - opp_moves) // (my_moves + opp_moves) if my_moves + opp_moves else 0

        my_corners  = sum(1 for cr, cc in CORNERS if board[cr][cc] == color)
        opp_corners = sum(1 for cr, cc in CORNERS if board[cr][cc] == opp)
        corner_score = 2000 * (my_corners - opp_corners)

        # Heavily penalise any empty corner reachable by the opponent
        corner_access_pen = 0
        for cr, cc in CORNERS:
            if board[cr][cc] == ".":
                if self._move_to_string(cr, cc) in self._legal_moves(board, opp):
                    corner_access_pen -= 4000
                elif self._move_to_string(cr, cc) in self._legal_moves(board, color):
                    corner_access_pen += 1200

        x_pen = 0
        for (xr, xc), (cr, cc) in _X_CORNER.items():
            if not self._corner_owned(board, color, cr, cc):
                if board[xr][xc] == color:
                    x_pen -= 700
                elif board[xr][xc] == opp:
                    x_pen += 700

        c_pen = 0
        for (sqr, sqc), corners in _C_CORNERS.items():
            safe = any(self._corner_owned(board, color, cr, cc) for cr, cc in corners)
            if not safe:
                if board[sqr][sqc] == color:
                    c_pen -= 350
                elif board[sqr][sqc] == opp:
                    c_pen += 350

        if empty > 44:
            return 4*pos + 2*mob + corner_score + x_pen + c_pen + corner_access_pen
        elif empty > 16:
            return 4*pos + mob + corner_score + x_pen + c_pen + corner_access_pen
        else:
            return 3*pos + 3*(my_count - opp_count) + corner_score + x_pen + c_pen + mob + corner_access_pen

    def _order_moves(self, board: list[list[str]], moves: list[str], color: str) -> list[str]:
        """Sort moves for better alpha-beta pruning."""
        def priority(mv: str) -> int:
            r, c = self._parse_move(mv)
            if (r, c) in CORNERS:
                return 10_000
            if (r, c) in X_SQUARES:
                cr, cc = _X_CORNER[(r, c)]
                if not self._corner_owned(board, color, cr, cc):
                    return -8_000
            if (r, c) in C_SQUARES:
                safe = any(self._corner_owned(board, color, cr, cc) for cr, cc in _C_CORNERS[(r, c)])
                if not safe:
                    return -4_000
            return _POS[r][c]

        return sorted(moves, key=priority, reverse=True)

    def _alphabeta(self, board: list[list[str]], color: str, depth: int,
                   alpha: int, beta: int, maximizing: bool, deadline: float) -> int:
        if time.monotonic() > deadline:
            raise TimeoutError()

        if depth == 0:
            return self._evaluate(board, color)

        current = color if maximizing else self._opponent(color)
        moves = self._legal_moves(board, current)

        if not moves:
            other = self._opponent(current)
            if not self._legal_moves(board, other):
                my = sum(cell == color for row in board for cell in row)
                op = sum(cell == self._opponent(color) for row in board for cell in row)
                diff = my - op
                return 100_000 if diff > 0 else (-100_000 if diff < 0 else 0)
            return self._alphabeta(board, color, depth - 1, alpha, beta, not maximizing, deadline)

        moves = self._order_moves(board, moves, current)

        if maximizing:
            best = -10_000_000
            for mv in moves:
                nb = self._apply(board, mv, current)
                val = self._alphabeta(nb, color, depth - 1, alpha, beta, False, deadline)
                if val > best:
                    best = val
                alpha = max(alpha, best)
                if alpha >= beta:
                    break
            return best
        else:
            best = 10_000_000
            for mv in moves:
                nb = self._apply(board, mv, current)
                val = self._alphabeta(nb, color, depth - 1, alpha, beta, True, deadline)
                if val < best:
                    best = val
                beta = min(beta, best)
                if alpha >= beta:
                    break
            return best

    def choose_move(self, board: list[list[str]], color: str, legal_moves: list[str]) -> str:
        if not legal_moves:
            return ""
        if len(legal_moves) == 1:
            return legal_moves[0]

        # Always grab a corner immediately
        for mv in legal_moves:
            if self._parse_move(mv) in CORNERS:
                return mv

        # Never give away corners; if forced, lose as few as possible
        corner_costs = {mv: self._corners_given(board, mv, color) for mv in legal_moves}
        min_cost = min(corner_costs.values())
        candidates = [mv for mv in legal_moves if corner_costs[mv] == min_cost]

        # Avoid all squares adjacent to an unclaimed corner (X- and C-squares)
        def is_dangerous_adjacent(mv: str) -> bool:
            r, c = self._parse_move(mv)
            if (r, c) in X_SQUARES:
                cr, cc = _X_CORNER[(r, c)]
                return not self._corner_owned(board, color, cr, cc)
            if (r, c) in C_SQUARES:
                return not any(self._corner_owned(board, color, cr, cc)
                               for cr, cc in _C_CORNERS[(r, c)])
            return False

        safe_candidates = [mv for mv in candidates if not is_dangerous_adjacent(mv)]
        candidates = safe_candidates if safe_candidates else candidates

        TIME_LIMIT = 0.8
        deadline = time.monotonic() + TIME_LIMIT

        best_move = self._order_moves(board, list(candidates), color)[0]

        for depth in range(2, 14):
            try:
                scored = []
                for mv in candidates:
                    nb = self._apply(board, mv, color)
                    val = self._alphabeta(nb, color, depth - 1,
                                         -10_000_000, 10_000_000, False, deadline)
                    scored.append((val, mv))
                scored.sort(reverse=True)
                best_move = scored[0][1]
            except TimeoutError:
                break

        return best_move
