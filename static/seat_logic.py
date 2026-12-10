# seat_logic.py
from typing import List, Dict, Tuple
from models import get_all_seats, get_seat_by_no
import math

# Define adjacency: seats adjacent horizontally (left/right) and across aisle (front/back neighbors)
# We'll use row_num, col_num stored in the seats table.

def neighbors_of(seat: Dict) -> List[Tuple[int,int]]:
    """Return neighbor positions (row, col) to consider 'near' a seat.
       We consider left, right, front, back (4-neighborhood).
    """
    r = seat['row_num']
    c = seat['col_num']
    return [
        (r, c-1),   # left
        (r, c+1),   # right
        (r-1, c),   # front
        (r+1, c),   # back
    ]

def build_seat_matrix():
    seats = get_all_seats()
    mat = {}
    for s in seats:
        mat[(s['row_num'], s['col_num'])] = s
    return mat

def seat_safety_map_for_female() -> Dict[str, Dict]:
    """Return per-seat info: whether it's free/booked and if free, whether it's 'safe' for a Female passenger.
       Safe = seat is free AND none of its neighbors is booked by a Male.
    """
    mat = build_seat_matrix()
    result = {}
    for pos, s in mat.items():
        seat_no = s['seat_no']
        info = {
            'seat_no': seat_no,
            'status': s['status'],
            'gender': s['gender'],
            'row': s['row_num'],
            'col': s['col_num'],
            'safe_for_female': None
        }
        if s['status'] == 'booked':
            info['safe_for_female'] = False
        else:
            # For free seat -> check neighbors
            neighbor_positions = neighbors_of(s)
            unsafe = False
            for nr, nc in neighbor_positions:
                neigh = mat.get((nr,nc))
                if neigh and neigh['status'] == 'booked' and neigh['gender'] == 'Male':
                    unsafe = True
                    break
            info['safe_for_female'] = not unsafe
        result[seat_no] = info
    return result

def suggest_seats_for_female(limit=5):
    smap = seat_safety_map_for_female()
    # prefer free seats that are safe and also next to booked female seats (so women can sit near other women)
    preferred = []
    secondary = []
    for seatno, info in smap.items():
        if info['status'] != 'free':
            continue
        # check if adjacent to female
        is_near_female = False
        mat = build_seat_matrix()
        s = mat[(info['row'], info['col'])]
        for nr, nc in neighbors_of(s):
            neigh = mat.get((nr,nc))
            if neigh and neigh['status'] == 'booked' and neigh['gender'] == 'Female':
                is_near_female = True
                break
        if info['safe_for_female'] and is_near_female:
            preferred.append(info)
        elif info['safe_for_female']:
            secondary.append(info)
    # return preferred first then secondary up to limit
    suggestions = preferred[:limit]
    if len(suggestions) < limit:
        suggestions += secondary[:limit - len(suggestions)]
    return suggestions
