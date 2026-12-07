"""Batch Sudoku solver for The 64-Grid Sudoku Sprint."""

from os import environ, listdir
from os.path import join


ALL = 511
ROWS = tuple(i // 9 for i in range(81))
COLS = tuple(i % 9 + 9 for i in range(81))
BOXES = tuple(i // 27 * 3 + i % 9 // 3 + 18 for i in range(81))
CELL_UNITS = tuple(zip(ROWS, COLS, BOXES))
UNITS = tuple(
    tuple(i for i, units in enumerate(CELL_UNITS) if unit in units)
    for unit in range(27)
)
PEERS = tuple(
    tuple(sorted(set(UNITS[r] + UNITS[c] + UNITS[b]) - {i}))
    for i, (r, c, b) in enumerate(CELL_UNITS)
)
DIGIT_BITS = (0, 1, 2, 4, 8, 16, 32, 64, 128, 256)
MASK_TO_BYTE = bytes(48 + mask.bit_length() for mask in range(512))
BIT_COUNT = int.bit_count


def solve(data: bytes) -> str:
    grids = data.splitlines()
    return (b"\n".join(solve_grid(grid) for grid in grids[1:]) + b"\n").decode("ascii")


def solve_grid(grid):
    values = bytearray(grid)
    used = [0] * 27
    empty = []
    for i, digit in enumerate(grid):
        if digit == 48:
            empty.append(i)
        else:
            bit = DIGIT_BITS[digit - 48]
            r, c, b = CELL_UNITS[i]
            used[r] |= bit
            used[c] |= bit
            used[b] |= bit

    candidates = [0] * 81
    singles = []
    for i in empty:
        r, c, b = CELL_UNITS[i]
        mask = ALL ^ (used[r] | used[c] | used[b])
        candidates[i] = mask
        if mask & (mask - 1) == 0:
            singles.append(i)
    return search(values, used, candidates, empty, singles)


def search(values, used, candidates, empty, singles):
    peers = PEERS
    cell_units = CELL_UNITS
    to_byte = MASK_TO_BYTE
    bit_count = BIT_COUNT
    while True:
        if singles:
            for i in singles:
                bit = candidates[i]
                candidates[i] = 0
                values[i] = to_byte[bit]
                r, c, b = cell_units[i]
                used[r] |= bit
                used[c] |= bit
                used[b] |= bit
                for peer in peers[i]:
                    mask = candidates[peer]
                    if mask & bit:
                        mask ^= bit
                        if not mask:
                            return None
                        candidates[peer] = mask
                        if mask & (mask - 1) == 0:
                            singles.append(peer)
            empty = [i for i in empty if candidates[i]]
            if not empty:
                return bytes(values)
            singles = []
        elif not empty:
            return bytes(values)

        # A bit seen exactly once in a unit identifies a hidden single.
        for unit, cells in enumerate(UNITS):
            missing = ALL ^ used[unit]
            if not missing:
                continue
            seen = repeated = 0
            for i in cells:
                mask = candidates[i]
                repeated |= seen & mask
                seen |= mask
            if seen != missing:
                return None
            unique = seen ^ repeated
            if unique:
                for i in cells:
                    mask = candidates[i]
                    forced = mask & unique
                    if forced:
                        if forced & (forced - 1):
                            return None
                        if mask != forced:
                            candidates[i] = forced
                            singles.append(i)
        if not singles:
            break

    best_size = 10
    for i in empty:
        mask = candidates[i]
        size = bit_count(mask)
        if size < best_size:
            best = i
            best_size = size
            if size == 2:
                break

    choices = candidates[best]
    while choices:
        bit = choices & -choices
        choices ^= bit
        branch = candidates.copy()
        branch[best] = bit
        answer = search(values[:], used[:], branch, empty, [best])
        if answer is not None:
            return answer
    return None


def main():
    input_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    filename, = listdir(input_dir)
    with open(join(input_dir, filename), "rb") as source:
        answer = solve(source.read())
    with open(join(output_dir, filename[:-3] + ".out"), "wb") as output:
        output.write(answer.encode("ascii"))


if __name__ == "__main__":
    main()
