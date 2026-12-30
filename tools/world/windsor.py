#!/usr/bin/env python3
"""Lays out the hotel on Windsor Tower's site in Barra da Tijuca, level by level, and writes assets/world/windsor.txt.

What is known and what is guessed is in docs/game/WINDSOR.md. From someone who has been there: it stands in the second row, behind the hotel
on the avenue, and is entered from the side; its levels are -3 to 18, with a 0; the three below are for maintenance; two lift systems
stand in the centre, and only the back one goes down there; 18 is the rooftop, with a bar, a gym and a pool, part of it indoors and the
rest a deck all the way round. Public: 378 rooms on 16 floors, which are 2 to 17 here. The place is invented in the game: "Torre
Alvorada Hotel".

Metres, in the format of engine/mind/place.blood. x runs from the street at the side (x = 0 is the west wall, with the doors) and
y towards the sea. The plan is turned 11.1 degrees from the compass, as the footprint is: the file's (x, y) are the world's by

    east  = EAST0  + x cos(T) - y sin(T)
    north = NORTH0 - x sin(T) - y cos(T)         (the world's x is east, its z is -north)

    python3 tools/world/windsor.py [--draw DIR]
"""
import collections, math, os, sys

T = math.radians(11.1)
EAST0, NORTH0 = 12.16, 140.75                # where the file's origin is on the map, in metres from the map's origin
W, D = 38.6, 35.6                            # the building, wall to wall
SLOTS = 9                                    # rooms along the front and the back
SLOT = W / SLOTS
DEEP, HALL = 7.2, 2.0                        # a guest room's depth and a corridor's width
CX0, CX1, CY0, CY1 = DEEP + HALL, W - DEEP - HALL, DEEP + HALL, D - DEEP - HALL     # the centre, inside the corridors
SIDE = (CY1 - CY0) / 3                       # the rooms at the sides are wider
BANK, SHAFT = 2.7, 2.6                       # a lift's shaft
LX0, LX1 = W / 2 - 1.5 * BANK, W / 2 + 1.5 * BANK
BACKS = (CY0 + CY1) / 2                      # where the two banks stand back to back
WALK, DECK_Y = 2.4, 30.6                     # level 18: the walk along the west edge, and where the bar ends and the deck begins
BELOW, PODIUM = {'-3', '-2', '-1'}, {'0', '1'}
EPS = 1e-6
RAIL = .19                                   # how the glass rail of a terrace is told from other walls: its thickness
MULLION = .36                                # a white post in the glass wall, a little proud of it
BAY = 3 * SLOT                              # posts stand every three rooms, as in the photographs
OPEN = {'corridor', 'lobby', 'lift_lobby', 'foyer', 'restaurant', 'bar', 'cafe', 'lounge', 'garage'}   # no walls between these
OUTSIDE = {'street', 'terrace'}
NOWINDOW = {'stairs', 'lift', 'shaft', 'plant', 'toilet', 'closet', 'store', 'garage', 'laundry', 'kitchen', 'sauna', 'changing', 'staff', 'office'}
WIDE = {'ballroom': 2.4, 'meeting': 1.6, 'lift': 1.3, 'toilet': 0.95, 'kitchen': 1.4, 'guest_room': 1.0, 'suite': 1.0, 'bath': 0.9, 'store': 1.0}


class Level:
    def __init__(s, name, floor, h, windows=True):
        s.name, s.floor, s.h, s.windows = name, floor, h, windows
        s.rooms, s.things, s.own, s.pairs, s.fronts, s.doorat = {}, [], {}, [], {}, {}

    def room(s, name, kind, x0, y0, x1, y1, own=None):
        name = f'{s.name}.{name}'
        assert name not in s.rooms, name
        assert x1 > x0 + .5 and y1 > y0 + .5, (name, x0, y0, x1, y1)
        s.rooms[name] = (kind, round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3))
        if own: s.own[name] = f'{s.name}.{own}'
        return name

    def front(s, name, ax, p):
        """Which wall of a room its door belongs in."""
        s.fronts[f'{s.name}.{name}'] = (ax, round(p, 3))

    def at(s, name, v):
        """Where along its wall a bath's door goes."""
        s.doorat[f'{s.name}.{name}'] = v

    def thing(s, kind, x, y, heading=0):
        s.things.append((kind, round(x, 2), round(y, 2), round(heading) % 360))

    def door(s, a, b, w=1.0, at=None):
        """A door between two rooms that share a wall, though neither is open to the other; `at` is where along it, if not the middle."""
        s.pairs.append((f'{s.name}.{a}', f'{s.name}.{b}', w, at))

    def size(s, name):
        k, x0, y0, x1, y1 = s.rooms[f'{s.name}.{name}']
        return x0, y0, x1, y1


def middle(l, front=True):
    """The centre columns, the same on every storey: two banks of three lifts back to back. The front bank opens towards the sea and serves
    0 to 18. The back bank opens on to the back hall and is the only one that goes down to the maintenance levels. A stair and a store lie
    on either side."""
    for i in range(3):
        a, b = LX0 + BANK * i, LX0 + BANK * (i + 1)
        l.room(f'back_lift{i + 1}', 'lift', a, BACKS - SHAFT, b, BACKS)
        l.room(f'lift{i + 1}' if front else f'pit{i + 1}', 'lift' if front else 'shaft', a, BACKS, b, BACKS + SHAFT)
    l.room('back_lobby', 'lift_lobby', LX0, CY0, LX1, BACKS - SHAFT)
    l.room('stairs_back', 'stairs', CX0, CY0, LX0, BACKS)
    l.room('stairs_side', 'stairs', LX1, BACKS, CX1, CY1)
    l.room('riser', 'shaft', LX1, 14, CX1, BACKS)


def halls(l, sides='nswe'):
    """The corridor round the centre."""
    if 'n' in sides: l.room('hall_north', 'corridor', 0, DEEP, W, CY0)
    if 's' in sides: l.room('hall_south', 'corridor', 0, CY1, W, D - DEEP)
    if 'w' in sides: l.room('hall_west', 'corridor', DEEP, CY0, CX0, CY1)
    if 'e' in sides: l.room('hall_east', 'corridor', CX1, CY0, W - DEEP, CY1)


def row(l, y0, y1, parts):
    """Rooms from west to east: (name, kind, x1). None leaves a place for something else."""
    x = 0
    for name, kind, x1 in parts:
        if name: l.room(name, kind, x, y0, x1, y1)
        x = x1


class Turned:
    """A storey with x and y changed about, so that a room drawn with its window to the side can have it at the front or back."""
    def __init__(s, l): s.l = l
    def room(s, name, kind, x0, y0, x1, y1, own=None): return s.l.room(name, kind, y0, x0, y1, x1, own)
    def front(s, name, ax, p): s.l.front(name, 'y' if ax == 'x' else 'x', p)
    def at(s, name, v): s.l.at(name, v)
    def thing(s, kind, x, y, heading=0): s.l.thing(kind, y, x, 90 - heading)


# ---- guest rooms ---------------------------------------------------------------------------------------------------------

def guest_room(l, name, x0, x1, y0, y1, west, flip, kind='guest_room', twin=False, tub=False):
    """One room with its bath on the corridor side. `west`: the window is on the x0 side. `flip`: the bath is at y1 (else y0)."""
    s = 1 if west else -1
    wx, cx = (x0, x1) if west else (x1, x0)
    u = lambda d: wx + s * d                      # x at distance d from the window
    bx = sorted((u(4.5), cx))
    by0, by1 = (y1 - 1.9, y1) if flip else (y0, y0 + 1.9)
    l.room(name, kind, x0, y0, x1, y1)
    l.front(name, 'x', cx)
    l.at(name + '_bath', u(6.0))
    l.room(name + '_bath', 'bath', bx[0], by0, bx[1], by1, own=name)
    b = 1 if flip else -1                         # which way the bath lies along y
    head, foot = (y0, y1) if flip else (y1, y0)   # the bed's head wall and the other
    dirs = {1: 90, -1: 270}                       # heading when the thing faces +y / -y
    face_x = 0 if s > 0 else 180                  # heading when facing the corridor? (+x for west rooms)
    bed_y = head + b * 1.08
    l.thing('twin_beds' if twin else 'double_bed', u(2.35), bed_y, dirs[b])
    l.thing('tv_desk', u(2.35), foot - b * 0.27, dirs[-b])
    l.thing('armchair', u(0.65), foot - b * 0.7, dirs[-b])
    l.thing('wardrobe', u(5.7), head + b * 0.31, dirs[b])
    l.thing('floor_lamp', u(0.3), foot - b * 0.3)
    pw = by1 if flip else by0                     # the bath's far (party) wall
    q = lambda d: pw - b * d                      # y at d from it, into the bath
    toward = lambda sign: face_x if sign > 0 else (180 - face_x)
    if tub:
        l.thing('bathtub', u(6.8), q(0.9), dirs[-b])
        l.thing('basin', u(5.25), q(0.5), dirs[-b])
        l.thing('toilet', u(6.0), q(0.5), dirs[-b])
    else:
        l.thing('shower', u(4.85), q(0.5), 0 if s > 0 else 180)
        l.thing('toilet', u(6.75), q(0.45), dirs[-b])
        l.thing('basin', u(6.95), q(1.4), 180 if s > 0 else 0)


def guest_floor(n):
    """Levels 2 to 17: nine rooms along each front and three on each side; from 12 up the south-east corner is a suite of two."""
    l = Level(str(n), 10.0 + 3.0 * (n - 2), 3.0)
    middle(l); halls(l)
    l.room('lift_lobby', 'lift_lobby', LX0, BACKS + SHAFT, LX1, CY1)
    l.room('linen', 'store', CX0, BACKS, LX0, CY1)
    l.room('pantry', 'store', LX1, CY0, CX1, 14)
    t, k = Turned(l), 0
    for i in range(SLOTS):
        k += 1
        guest_room(t, f'r{n}{k:02}', 0, DEEP, SLOT * i, SLOT * (i + 1), True, i % 2 == 1, twin=(i % 3 == 2))
    for i in range(3):
        k += 1
        guest_room(l, f'r{n}{k:02}', W - DEEP, W, CY0 + SIDE * i, CY0 + SIDE * (i + 1), False, i % 2 == 0, twin=(i == 1))
    suite = n >= 12
    for i in range(SLOTS):                         # the sea side
        x0, x1 = SLOT * i, SLOT * (i + 1)
        if suite and i == SLOTS - 1:
            l.room(f'suite{n}_living', 'suite', x0, D - DEEP, x1, D)
            l.door(f'suite{n}', f'suite{n}_living', 1.0, at=D - 1.6)
            l.thing('sofa', x0 + 0.7, D - 4.6, 0); l.thing('coffee_table', x0 + 2.0, D - 4.6, 0); l.thing('armchair', x0 + 2.0, D - 6.2, 90)
            l.thing('tv_desk', x1 - 0.33, D - 4.6, 180); l.thing('picture', x0 + 0.09, D - 2.2, 0)
            l.thing('desk', x1 - 0.6, D - 1.6, 180); l.thing('chair', x1 - 1.4, D - 1.6, 0); l.thing('floor_lamp', x1 - 0.4, D - 6.4)
            continue
        k += 1
        corner = suite and i == SLOTS - 2
        guest_room(t, f'suite{n}' if corner else f'r{n}{k:02}', D - DEEP, D, x0, x1, False, i % 2 == 1, twin=(not corner and i % 4 == 1))
    for i in range(3):
        k += 1
        guest_room(l, f'r{n}{k:02}', 0, DEEP, CY0 + SIDE * i, CY0 + SIDE * (i + 1), True, i % 2 == 0)
    for x in (1.3, W - 1.3): l.thing('planter', x, D - DEEP - 0.4, 90)
    l.thing('coffee_table', LX0 + 0.5, BACKS + SHAFT + 3, 0)
    for i in range(3): l.thing('shelf', CX0 + 0.35, BACKS + 3.4 + 1.7 * i, 0)
    for i in range(3): l.thing('shelf', LX0 - 0.35, BACKS + 1.2 + 1.7 * i, 180)
    l.thing('laundry_cart', CX0 + 1.6, BACKS + 1.0, 0)
    l.thing('laundry_cart', LX0 - 1.2, CY1 - 1.6, 90); l.thing('service_cart', LX1 + 1.2, CY0 + 2.6, 90)
    return l


def washroom(l, name):
    """Stalls down one wall, basins under their mirrors down the other, a dryer and a bin by the door."""
    x0, y0, x1, y1 = l.size(name)
    for i in range(int(min(3, (y1 - y0 - 1.6) // 1.25))):
        for kind in ('stall', 'toilet'): l.thing(kind, x0 + .5, y0 + .9 + 1.45 * i, 0)
    for i in range(2 if y1 - y0 > 5 else 1): l.thing('basins', x1 - .33, y0 + .9 + 1.3 * i, 180)
    l.thing('hand_dryer', x1 - .12, y0 + (3.5 if y1 - y0 > 5 else 1.9), 180)
    l.thing('ash_bin', x1 - .25, y0 + (4.1 if y1 - y0 > 5 else 2.4), 180)


# ---- the maintenance levels, which only the back lifts and the stairs reach --------------------------------------------------

def below(n, floor, west, north, east, south, things):
    l = Level(str(n), floor, 3.4, windows=False)
    middle(l, front=False); halls(l)
    l.room('lift_pit', 'plant', LX0, BACKS + SHAFT, LX1, CY1)
    l.room('spares', 'store', CX0, BACKS, LX0, CY1)
    l.room('cleaners', 'store', LX1, CY0, CX1, 14)
    row(l, 0, DEEP, north); row(l, D - DEEP, D, south)
    y = CY0
    for name, kind, y1 in west: l.room(name, kind, 0, y, DEEP, y1); y = y1
    y = CY0
    for name, kind, y1 in east: l.room(name, kind, W - DEEP, y, W, y1); y = y1
    for i in range(3): l.thing('shelf', CX0 + 0.35, BACKS + 3.4 + 1.7 * i, 0)
    for r in things: fill(l, *r)
    return l


def fill(l, name, kind, step, heading, inset, sides=1):
    """Things of a kind along one wall of a room, or along two that face each other. `heading` is where they look: 90 is down the plan."""
    x0, y0, x1, y1 = l.size(name)
    for s in range(sides):
        h = (heading + 180 * s) % 360
        along = (x1 - x0) if h in (90, 270) else (y1 - y0)
        n = int((along - 1.2) // step)
        for i in range(n):
            p = (along - step * (n - 1)) / 2 + step * i
            if h == 90: l.thing(kind, x0 + p, y0 + inset, h)
            elif h == 270: l.thing(kind, x0 + p, y1 - inset, h)
            elif h == 0: l.thing(kind, x0 + inset, y0 + p, h)
            else: l.thing(kind, x1 - inset, y0 + p, h)


def maintenance():
    """-3 machines and water, -2 workshops and stores, -1 the staff's own level: laundry, linen, canteen and changing."""
    return [
        below(-3, -10.2, [('fire_pumps', 'plant', 17.8), ('fire_tank', 'plant', CY1)], [('water_tanks', 'plant', 13), ('water_pumps', 'plant', 22), ('water_heating', 'plant', W)],
              [('switch_room', 'plant', 17.8), ('transformers', 'plant', CY1)], [('chillers', 'plant', 15), ('generator', 'plant', 26), ('fuel_store', 'store', 32), ('sump', 'plant', W)],
              [('water_tanks', 'water_tank', 2.0, 90, .9), ('water_pumps', 'pump_set', 2.4, 90, .6), ('water_heating', 'boiler', 2.2, 90, .7), ('chillers', 'chiller_set', 3.0, 270, .8), ('generator', 'genset', 3.6, 270, .9),
               ('switch_room', 'switchboard', 2.4, 0, .4), ('transformers', 'transformer', 2.2, 180, .7), ('fire_pumps', 'pump_set', 2.4, 0, .6), ('fire_tank', 'water_tank', 2.0, 0, .9),
               ('sump', 'pump_set', 2.6, 270, .7), ('lift_pit', 'pump_set', 3.5, 270, .7)]),
        below(-2, -6.8, [('carpentry', 'staff', 17.8), ('paint_store', 'store', CY1)], [('cold_store', 'store', 12), ('dry_goods', 'store', 24), ('wine_store', 'store', 31), ('bottle_store', 'store', W)],
              [('electrical_shop', 'staff', 17.8), ('plumbing_shop', 'staff', CY1)], [('furniture_store', 'store', 16), ('event_store', 'store', 28), ('archive', 'store', W)],
              [('cold_store', 'fridge', 1.1, 90, .55), ('lift_pit', 'switchboard', 2.6, 270, .4), ('dry_goods', 'shelf', 1.7, 90, .35, 2), ('wine_store', 'shelf', 1.7, 90, .35, 2), ('bottle_store', 'shelf', 1.7, 90, .35, 2), ('carpentry', 'prep_table', 2.4, 0, .6), ('paint_store', 'shelf', 1.7, 0, .35),
               ('electrical_shop', 'prep_table', 2.4, 180, .6), ('plumbing_shop', 'prep_table', 2.4, 180, .6), ('furniture_store', 'lounge_chair', 1.3, 270, .7), ('event_store', 'banquet_table', 3.7, 270, 2.0), ('archive', 'shelf', 1.7, 270, .35)]),
        below(-1, -3.4, [('housekeeping', 'store', 17.8), ('engineering', 'office', CY1)], [('laundry', 'laundry', 17), ('linen_store', 'store', 27), ('uniforms', 'store', W)],
              [('it_room', 'plant', 15), ('security_store', 'store', 20), ('waste_store', 'store', CY1)], [('staff_changing_men', 'changing', 9), ('staff_changing_women', 'changing', 18), ('staff_canteen', 'staff', 31), ('receiving', 'store', W)],
              [('laundry', 'washer', 1.1, 90, .55), ('laundry', 'dryer', 1.1, 270, .6), ('linen_store', 'shelf', 1.7, 90, .35, 2), ('uniforms', 'shelf', 1.7, 90, .35), ('housekeeping', 'service_cart', 1.5, 0, .7), ('engineering', 'desk', 2.2, 0, .6),
               ('it_room', 'switchboard', 2.4, 180, .4), ('lift_pit', 'switchboard', 2.6, 270, .4), ('security_store', 'shelf', 1.7, 180, .35), ('waste_store', 'laundry_cart', 1.5, 180, .7), ('staff_changing_men', 'locker', 2.6, 270, .4), ('staff_changing_women', 'locker', 2.6, 270, .4),
               ('staff_canteen', 'dining_table', 2.6, 270, 2.0), ('receiving', 'shelf', 1.7, 270, .35)]),
    ]


# ---- the lobby and the floor above it ----------------------------------------------------------------------------------------

def lobby_floor():
    """Level 0. The doors are at the side, on Rua Martinho de Mesquita: whoever comes from the beach walks round the hotel in front."""
    l = Level('0', 0.0, 5.4)
    middle(l)
    l.room('forecourt', 'street', -6, 12, 0, 23)
    row(l, 0, DEEP, [('security', 'office', 4.6), ('luggage_room', 'store', CX0), ('back_office', 'office', 14), ('housekeeping_office', 'office', 18.5), ('wc_lobby', 'toilet', 24), ('kitchen', 'kitchen', W)])
    l.room('back_hall', 'corridor', CX0, DEEP, CX1, CY0)
    l.room('lobby', 'foyer', 0, DEEP, CX0, CY1)
    l.room('bar', 'bar', 0, CY1, CX0, D)
    l.room('lift_lobby', 'lift_lobby', LX0, BACKS + SHAFT, LX1, CY1)
    l.room('lounge', 'lounge', CX0, CY1, CX1, D)
    l.room('concierge_store', 'store', CX0, BACKS, LX0, CY1)
    l.room('pantry', 'store', LX1, CY0, CX1, 14)
    l.room('restaurant', 'restaurant', CX1, DEEP, W, D)
    l.door('kitchen', 'restaurant', 1.6)
    # Reception faces the doors across the lobby, with its back to the stair.
    l.thing('reception_desk', 7.0, 17.0, 180)
    for y in (8.6, 25.0): l.thing('column', 4.6, y, 0)
    for x in (11.6, 19.3, 27.0): l.thing('column', x, 31.0, 0)
    for i in range(2): l.thing('luggage_trolley', 1.2, 8.4 + 1.2 * i, 90)
    for y in (11.4, 23.6): l.thing('palm', 0.8, y, 0)
    l.thing('lounge_sofa', 2.4, 24.9, 270); l.thing('planter', 8.7, 24.4, 0)
    for i in range(4):
        x = 11.4 + 4.6 * i
        l.thing('lounge_sofa', x + 1.2, D - 1.4, 270); l.thing('coffee_table', x + 1.2, D - 2.7, 0); l.thing('lounge_chair', x + .5, D - 3.8, 90); l.thing('lounge_chair', x + 1.9, D - 3.8, 90)
    for x in (10.0, 28.6): l.thing('palm', x, D - 0.9, 0)
    l.thing('bar', 7.9, 31.6, 180)
    for i in range(4): l.thing('bar_stool', 6.4, 30.3 + 0.9 * i, 0)
    for i in range(2): l.thing('lounge_sofa', 1.2, 29.6 + 3.2 * i, 0); l.thing('coffee_table', 2.6, 29.6 + 3.2 * i, 90); l.thing('lounge_chair', 4.0, 29.6 + 3.2 * i, 180)
    for i in range(3):
        for j in range(8): l.thing('dining_table', CX1 + 2.0 + 2.7 * i, 11.0 + 2.9 * j, 0)
    l.thing('buffet', CX1 + 0.55, 24.2, 0)
    x0, y0, x1, y1 = l.size('kitchen')
    for i in range(5): l.thing('range', x0 + 1.6 + 2.1 * i, 0.8, 90)
    for i in range(3): l.thing('prep_table', x0 + 3.0 + 3.0 * i, 3.4, 0)
    for i in range(2): l.thing('fridge', x1 - 0.6, 2.0 + 1.0 * i, 180)
    for r in ('security', 'back_office', 'housekeeping_office'):
        x0, y0, x1, y1 = l.size(r); l.thing('desk', (x0 + x1) / 2, 2.4, 90); l.thing('chair', (x0 + x1) / 2, 3.3, 270)
        fill(l, r, 'shelf', 1.6, 0, .28)
        l.thing('picture', x1 - .09, 3.0, 180); l.thing('planter', x1 - .4, 5.4, 0); l.thing('ash_bin', x1 - .35, 1.6, 0)
    fill(l, 'luggage_room', 'shelf', 1.7, 90, .35); fill(l, 'concierge_store', 'shelf', 1.7, 0, .35); fill(l, 'pantry', 'shelf', 1.7, 180, .35)
    washroom(l, 'wc_lobby')
    l.thing('sink', W - 3.0, 0.4, 90)
    return l


def events_floor():
    """Level 1: breakfast, the hall for events and the meeting rooms."""
    l = Level('1', 5.4, 4.6)
    middle(l); halls(l)
    l.room('lift_lobby', 'lift_lobby', LX0, BACKS + SHAFT, LX1, CY1)
    l.room('av_store', 'store', CX0, BACKS, LX0, CY1)
    l.room('cloakroom', 'store', LX1, CY0, CX1, 14)
    row(l, 0, DEEP, [('meeting1', 'meeting', 8), ('meeting2', 'meeting', 16), ('wc_men', 'toilet', 19.3), ('wc_women', 'toilet', 22.6), ('meeting3', 'meeting', 30.6), ('meeting4', 'meeting', W)])
    row(l, D - DEEP, D, [('breakfast_room', 'restaurant', 15.2), ('ballroom', 'ballroom', W)])
    l.room('business_centre', 'office', 0, CY0, DEEP, 17.8); l.room('executive_lounge', 'lounge', 0, 17.8, DEEP, CY1)
    l.room('meeting5', 'meeting', W - DEEP, CY0, W, 17.8); l.room('meeting6', 'meeting', W - DEEP, 17.8, W, CY1)
    l.thing('stage', W - 1.8, D - DEEP / 2, 180)
    for i in range(4): l.thing('banquet_table', 18.0 + 4.1 * i, D - 2.4, 0)
    for i in range(5): l.thing('dining_table', 2.0 + 2.8 * i, D - 1.7, 0)
    for i in range(3): l.thing('dining_table_small', 3.4 + 2.8 * i, D - 4.2, 0)
    l.thing('buffet', 0.8, D - 4.4, 0)
    for n in range(1, 7):
        x0, y0, x1, y1 = l.size(f'meeting{n}'); l.thing('conference_table', (x0 + x1) / 2, (y0 + y1) / 2, 0 if x1 - x0 < y1 - y0 else 90)
    for i in range(2):
        l.thing('desk', 1.6, 11.4 + 3.2 * i, 0); l.thing('chair', 2.6, 11.4 + 3.2 * i, 180)
        l.thing('lounge_sofa', 1.2, 20.0 + 3.6 * i, 0); l.thing('coffee_table', 2.6, 20.0 + 3.6 * i, 90); l.thing('lounge_chair', 4.0, 20.0 + 3.6 * i, 180)
    for r in ('wc_men', 'wc_women'): washroom(l, r)
    for r in ('cloakroom', 'av_store'): fill(l, r, 'shelf', 1.7, 180 if r == 'cloakroom' else 0, .35)
    for x in (1.3, W - 1.3): l.thing('planter', x, D - DEEP - 0.4, 90)
    return l


def rooftop():
    """Level 18, the top of the building: the bar, the gym and the baths indoors, and a deck all the way round them. The pool lies along
    the east edge, towards the Gavea rock; the other three sides are for looking. The front lifts open towards the sea, with nothing but
    the bar's glass between."""
    l = Level('18', 58.0, 4.2)
    middle(l)
    l.room('hall', 'corridor', CX0, DEEP, CX1, CY0)
    l.room('lift_lobby', 'foyer', LX0, BACKS + SHAFT, LX1, CY1)
    l.room('bar_store', 'store', CX0, BACKS, LX0, CY1)
    l.room('towels', 'store', LX1, CY0, CX1, 14)
    l.room('sky_bar', 'bar', WALK, CY1, CX1, DECK_Y)
    l.room('gym', 'fitness', WALK, DEEP, CX0, CY1)
    x = CX0
    for name, kind, x1 in (('changing_men', 'changing', 13.4), ('changing_women', 'changing', 17.6), ('sauna', 'sauna', 21.4), ('steam_room', 'sauna', 25.2), ('wc', 'toilet', CX1)):
        l.room(name, kind, x, 3.6, x1, DEEP); x = x1
    l.room('pool_deck', 'terrace', CX1, 0, W, D)
    l.room('sea_deck', 'terrace', 0, DECK_Y, CX1, D)
    l.room('west_walk', 'terrace', 0, 0, WALK, DECK_Y)
    l.room('north_deck', 'terrace', WALK, 0, CX1, 3.6)
    l.room('north_corner', 'terrace', WALK, 3.6, CX0, DEEP)
    l.door('gym', 'west_walk', 1.8); l.door('gym', 'sky_bar', 1.2, at=3.4); l.door('stairs_side', 'pool_deck', 1.0, at=BACKS + .8); l.door('gym', 'north_corner', 1.4)
    l.thing('pool', W - 3.0, 16.4, 90)
    l.thing('jacuzzi', W - 1.9, 25.6, 0)
    for i in range(6): l.thing('sunbed', CX1 + 1.5, 1.6 + 2.5 * i, 0)
    for i in range(3): l.thing('parasol', CX1 + 1.5, 2.85 + 5.0 * i, 0)
    for i in range(3): l.thing('sunbed', W - 1.6, 2.0 + 2.6 * i, 180)
    for i in range(3): l.thing('lounge_sofa', CX1 + 1.0, 28.6 + 2.8 * i, 0); l.thing('coffee_table', CX1 + 2.4, 28.6 + 2.8 * i, 90)
    for i in range(6):
        if i in (2, 3): continue                    # nothing stands between the lifts and the sea
        l.thing('dining_table_small', 3.4 + 4.3 * i, D - 1.6, 0); l.thing('parasol', 5.2 + 4.3 * i, D - 1.6, 0)
    for x in (1.0, 13.8, 25.2, 28.6): l.thing('palm', x, D - 0.8, 0)
    for i in range(4): l.thing('planter', 5.0 + 6.4 * i, 0.6, 90)
    for i in range(3): l.thing('lounge_sofa', 8.4 + 6.4 * i, 2.7, 270)
    l.thing('bar', 7.0, CY1 + 2.4, 90)
    for i in range(4): l.thing('bar_stool', 5.7 + 0.9 * i, CY1 + 3.7, 270)
    for x in (10.6, 13.4, 25.4, 27.6): l.thing('lounge_chair', x, DECK_Y - 1.0, 90); l.thing('coffee_table', x, DECK_Y - 2.0, 0)
    for i in range(5): l.thing('treadmill', WALK + 1.6, 9.0 + 1.5 * i, 180)
    for i in range(3): l.thing('weight_bench', CX0 - 1.6, 12.0 + 3.6 * i, 0)
    for r in ('changing_men', 'changing_women'): fill(l, r, 'locker', 2.6, 90, .4)
    for r in ('sauna', 'steam_room'):
        x0, y0, x1, y1 = l.size(r); l.thing('sauna_bench', (x0 + x1) / 2, 4.7, 90)
    washroom(l, 'wc'); fill(l, 'bar_store', 'shelf', 1.7, 0, .35); fill(l, 'towels', 'shelf', 1.7, 180, .35)
    return l


# ---- keeping doorways clear ------------------------------------------------------------------------------------------------

# What each kind takes of the floor: back, front, left and right in its own frame (+x is the way it faces). Read off hotel.blood;
# the test "nothing stands in the way of a door" is what it has to agree with.
# begin extents
EXT = {
    'ash_bin': (-0.16, 0.16, -0.16, 0.16),
    'basins': (-0.26, 0.29, -0.6, 0.6),
    'boiler': (-0.5, 0.5, -0.5, 0.5),
    'chiller_set': (-0.55, 0.55, -1.25, 1.25),
    'console': (-0.12, 0.22, -0.63, 0.63),
    'exit_sign': (-0.03, 0.04, -0.21, 0.21),
    'extinguisher': (-0.03, 0.15, -0.15, 0.15),
    'genset': (-0.6, 0.6, -1.4, 1.4),
    'hand_dryer': (-0.05, 0.09, -0.13, 0.13),
    'picture': (-0.012, 0.02, -0.4, 0.4),
    'pump_set': (-0.45, 0.45, -0.95, 0.95),
    'sconce': (-0.025, 0.13, -0.065, 0.065),
    'stall': (-0.4, 1.2, -0.72, 0.72),
    'switchboard': (-0.25, 0.27, -1.0, 1.0),
    'transformer': (-0.5, 0.5, -0.85, 0.85),
    'water_tank': (-0.75, 0.76, -0.75, 0.75),
    'armchair': (-0.23, 0.23, -0.23, 0.23),
    'balcony_set': (-0.28, 0.28, -0.84, 0.84),
    'banquet_table': (-1.7, 1.7, -1.7, 1.7),
    'bar': (-2.25, 0.49, -2.05, 2.05),
    'bar_stool': (-0.19, 0.19, -0.19, 0.19),
    'basin': (-0.27, 0.27, -0.48, 0.48),
    'bathtub': (-0.85, 0.85, -0.38, 0.38),
    'buffet': (-0.45, 0.47, -1.85, 1.85),
    'car': (-2.2, 2.22, -0.92, 0.92),
    'car_blue': (-2.2, 2.22, -0.92, 0.92),
    'car_red': (-2.2, 2.22, -0.92, 0.92),
    'chair': (-0.25, 0.25, -0.25, 0.25),
    'chair_row': (-0.22, 0.22, -1.5, 1.5),
    'coffee_table': (-0.29, 0.29, -0.54, 0.54),
    'column': (-0.31, 0.33, -0.31, 0.31),
    'conference_table': (-1.17, 1.17, -2.0, 2.0),
    'desk': (-0.35, 0.35, -0.7, 0.7),
    'dining_table': (-0.9, 0.9, -0.9, 0.9),
    'dining_table_small': (-0.9, 0.9, -0.35, 0.35),
    'double_bed': (-1.08, 1.04, -1.35, 1.35),
    'dryer': (-0.43, 0.45, -0.46, 0.46),
    'floor_lamp': (-0.18, 0.18, -0.18, 0.18),
    'fridge': (-0.4, 0.43, -0.4, 0.4),
    'jacuzzi': (-1.15, 1.15, -1.15, 1.15),
    'laundry_cart': (-0.41, 0.41, -0.56, 0.56),
    'lectern': (-0.3, 0.3, -0.35, 0.35),
    'locker': (-0.25, 0.26, -1.19, 1.19),
    'lounge_chair': (-0.43, 0.42, -0.42, 0.42),
    'lounge_sofa': (-0.43, 0.42, -1.3, 1.3),
    'loveseat': (-0.43, 0.42, -0.7, 0.7),
    'luggage_trolley': (-0.5, 0.5, -0.31, 0.31),
    'palm': (-0.4, 0.4, -0.4, 0.4),
    'parasol': (-0.25, 0.25, -0.25, 0.25),
    'planter': (-0.3, 0.3, -1.0, 1.0),
    'pool': (-5.8, 5.8, -2.55, 2.55),
    'pool_edge': (-0.02, 0.72, 1.1, 1.9),
    'pool_small': (-3.3, 3.3, -1.8, 1.8),
    'prep_table': (-0.38, 0.38, -0.93, 0.93),
    'railing': (-0.03, 0.03, -1.52, 1.52),
    'range': (-0.46, 0.47, -0.96, 0.96),
    'reception_desk': (-1.77, 0.52, -2.7, 2.7),
    'sauna_bench': (-0.92, 0.7, -1.2, 1.25),
    'service_cart': (-0.35, 0.3, -0.55, 0.55),
    'shelf': (-0.2, 0.2, -0.75, 0.75),
    'shower': (-0.46, 0.45, -0.45, 0.45),
    'sink': (-0.25, 0.25, -0.3, 0.3),
    'sofa': (-0.43, 0.42, -1.0, 1.0),
    'stage': (-1.3, 1.3, -3.0, 3.0),
    'sunbed': (-0.95, 0.9, -0.32, 0.32),
    'table': (-0.4, 0.4, -0.4, 0.4),
    'toilet': (-0.4, 0.3, -0.25, 0.25),
    'treadmill': (-0.9, 0.96, -0.38, 0.38),
    'tv_desk': (-0.25, 0.25, -0.8, 0.8),
    'tv_desk_stand': (-0.25, 0.25, -0.8, 0.8),
    'twin_beds': (-1.08, 1.04, -1.71, 1.71),
    'wardrobe': (-0.3, 0.33, -0.7, 0.7),
    'washer': (-0.43, 0.44, -0.46, 0.46),
    'weight_bench': (-0.65, 0.65, -1.08, 1.08),
}
# end extents
ESSENTIAL = {'double_bed', 'twin_beds', 'toilet', 'shower', 'bathtub', 'basin', 'reception_desk', 'pool', 'pool_small', 'jacuzzi', 'wardrobe', 'tv_desk', 'tv_desk_stand', 'bar', 'buffet', 'range', 'stage'}


def spread(t):
    """The floor that a thing takes, along the axes: x0, y0, x1, y1."""
    k, x, y, h = t
    bx, fx, lz, rz = EXT.get(k, (-.3, .3, -.3, .3))
    a = math.radians(h)
    pts = [(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)) for u in (bx, fx) for v in (lz, rz)]
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


def meet(a, b): return min(a[2], b[2]) - max(a[0], b[0]) > EPS and min(a[3], b[3]) - max(a[1], b[1]) > EPS


def doorways(l, doors):
    """The floor to keep clear at each door: the middle of its width, and a step and a bit to both sides."""
    out = []
    for s, t, ax, q, a, w in doors:
        c, half = a + w / 2, min(w / 2, .3)
        out.append((q - 1.1, c - half, q + 1.1, c + half) if ax == 'x' else (c - half, q - 1.1, c + half, q + 1.1))
    return out


def settle(l, doors):
    """Beds' heads go to walls with no door (the plan puts them on party walls); then whatever stands in a doorway moves along to the
    nearest free floor in its own room, or, if it's not something the room needs, goes. Returns what was moved and what was lost."""
    ways = doorways(l, doors)
    rooms = [(n, r) for n, r in l.rooms.items()]

    def home(t):
        return [r for n, r in rooms if r[1] < t[1] < r[3] and r[2] < t[2] < r[4] and r[0] not in OUTSIDE]

    def inside(t):
        b = spread(t)
        hs = home(t)
        if not hs: return True                      # in the open
        return all(b[0] > r[1] + .04 and b[1] > r[2] + .04 and b[2] < r[3] - .04 and b[3] < r[4] - .04 for r in hs)
    clear = lambda t: not any(meet(spread(t), z) for z in ways)
    stuck, kept = [], []
    for t in l.things: (kept if clear(t) else stuck).append(t)
    moved, lost = 0, collections.Counter()
    l.things = kept
    grid = sorted(((i * .1, j * .1) for i in range(-40, 41) for j in range(-40, 41)), key=lambda v: v[0] ** 2 + v[1] ** 2)
    for t in stuck:
        k, x, y, h = t
        start = home(t)
        for dx, dy in grid:
            if k not in ESSENTIAL and abs(dy if h % 180 == 90 else dx) > EPS: continue
            u = (k, round(x + dx, 2), round(y + dy, 2), h)
            if home(u) != start or not inside(u) or not clear(u): continue
            b = spread(u)
            if any(meet(b, spread(o)) for o in l.things): continue
            l.things.append(u); moved += 1
            break
        else:
            lost[k] += 1
    assert not lost.keys() & ESSENTIAL, ('no place for', l.name, dict(lost))
    return moved, dict(lost)


def off_walls(l, walls):
    """The plan is drawn to the walls' middles: whatever reaches into a wall's thickness comes out to its face."""
    for i, (k, x, y, h) in enumerate(l.things):
        for _ in range(2):
            for ax, q, a, b, hh, t in walls:
                x0, y0, x1, y1 = spread((k, x, y, h))
                lo, hi, u0, u1 = (x0, x1, y0, y1) if ax == 'x' else (y0, y1, x0, x1)
                if min(u1, b) - max(u0, a) < .03 or min(hi, q + t / 2) - max(lo, q - t / 2) < .005: continue
                mid = x if ax == 'x' else y
                d = (q + t / 2 + .005) - lo if mid > q else (q - t / 2 - .005) - hi
                if ax == 'x': x = round(x + d, 3)
                else: y = round(y + d, 3)
        l.things[i] = (k, x, y, h)


# What hangs along the halls, in turn.
ALONG = ('sconce', 'picture', 'sconce', 'extinguisher', 'sconce', 'picture')


def hang(l, walls, doors):
    """Lamps, prints and extinguishers along the corridors so that no stretch is bare, a table and a bin by the lifts, and the way out
    marked by the stairs."""
    halls = [r for r in l.rooms.values() if r[0] in ('corridor', 'lift_lobby')]
    ways = doorways(l, doors)
    k = 0

    def put(kind, ax, q, v, side, t):
        h = (0 if side > 0 else 180) if ax == 'x' else (90 if side > 0 else 270)
        d = q + side * (t / 2 + .006 - EXT[kind][0])
        x, y = (d, v) if ax == 'x' else (v, d)
        u = (kind, round(x, 3), round(y, 3), h)
        x0, y0, x1, y1 = spread(u)
        for a2, q2, a0, b0, _, t2 in walls:
            r = (q2 - t2 / 2, a0, q2 + t2 / 2, b0) if a2 == 'x' else (a0, q2 - t2 / 2, b0, q2 + t2 / 2)
            if meet((x0 + .003, y0 + .003, x1 - .003, y1 - .003), r): return False
        if any(meet((x0, y0, x1, y1), z) for z in ways) or any(meet((x0, y0, x1, y1), spread(o)) for o in l.things): return False
        l.things.append(u)
        return True
    lobby = set()
    for ax, q, a, b, hh, t in walls:
        for side in (-1, 1):
            m = (a + b) / 2
            px, py = (q + side * .4, m) if ax == 'x' else (m, q + side * .4)
            room = next((r for r in halls if r[1] < px < r[3] and r[2] < py < r[4]), None)
            if not room or b - a < 1.0: continue
            if room[0] == 'lift_lobby' and b - a > 2.2:
                for kind, at in (('console', .5), ('ash_bin', .15)):
                    if (kind, room) not in lobby and put(kind, ax, q, a + (b - a) * at, side, t): lobby.add((kind, room))
            n = max(1, round((b - a) / 3.2))
            for i in range(n):
                if put(ALONG[k % len(ALONG)], ax, q, a + (b - a) * (i + .5) / n, side, t): k += 1
    for s, other, ax, q, a, w in doors:
        if s.split('.')[1].startswith('stairs'):
            x, y = (q, a + w + .35) if ax == 'x' else (a + w + .35, q)
            for side in (-1, 1):
                px, py = (x + side * .4, y) if ax == 'x' else (x, y + side * .4)
                if any(r[1] < px < r[3] and r[2] < py < r[4] for r in halls):
                    h = (0 if side > 0 else 180) if ax == 'x' else (90 if side > 0 else 270)
                    l.things.append(('exit_sign', round(x + (side * .105 if ax == 'x' else 0), 3), round(y + (0 if ax == 'x' else side * .105), 2), h))


# ---- walls, doors and windows ----------------------------------------------------------------------------------------------

def join(l):
    """Walls along every edge between two rooms that aren't open to each other, with gaps for doors; windows on the outside."""
    R = {n: r for n, r in l.rooms.items() if r[0] != 'bath'}
    baths = {n: r for n, r in l.rooms.items() if r[0] == 'bath'}
    edges = collections.defaultdict(list)
    for n, (k, x0, y0, x1, y1) in l.rooms.items():
        edges['x', x0] += [y0, y1]; edges['x', x1] += [y0, y1]; edges['y', y0] += [x0, x1]; edges['y', y1] += [x0, x1]

    def at(x, y):
        for n, (k, x0, y0, x1, y1) in baths.items():
            if x0 < x < x1 and y0 < y < y1: return n
        for n, (k, x0, y0, x1, y1) in R.items():
            if x0 < x < x1 and y0 < y < y1: return n
    shared = collections.defaultdict(list)
    for (ax, p), cuts in edges.items():
        cuts = sorted(set(cuts))
        more = [v for (a2, q), c2 in edges.items() if a2 != ax for v in [q] if cuts[0] < q < cuts[-1] and min(c2) <= p <= max(c2)]
        cuts = sorted(set(cuts + more))
        for a, b in zip(cuts, cuts[1:]):
            m = (a + b) / 2
            s, t = (at(p - .01, m), at(p + .01, m)) if ax == 'x' else (at(m, p - .01), at(m, p + .01))
            if s == t: continue
            key = (ax, p) + tuple(sorted((s or '', t or '')))
            if shared[key] and abs(shared[key][-1][1] - a) < EPS: shared[key][-1][1] = b
            else: shared[key].append([a, b])
    kind = lambda n: l.rooms[n][0] if n else 'outside'
    walls, doors, windows, links = [], [], [], []
    best, extra, made = {}, [], collections.defaultdict(list)

    def prefer(me, other):
        # Core rooms open on to a corridor or lobby before anything else; everyone else on the longest edge.
        return 100 if kind(other) in ('corridor', 'lift_lobby', 'foyer') and kind(me) in ('stairs', 'lift') else 200 if kind(me) in ('guest_room', 'suite') and kind(other) == 'corridor' else 0

    for (ax, p, s, t), spans in shared.items():
        for a, b in spans:
            for me, other in ((s, t), (t, s)):
                if not me or not other: continue
                k = kind(me)
                if k in OPEN or k in OUTSIDE or k == 'shaft': continue
                if me in l.own: ok = other == l.own[me]
                else: ok = kind(other) in OPEN
                if not ok: continue
                score = (b - a) + prefer(me, other) + (300 if l.fronts.get(me) == (ax, round(p, 3)) and kind(other) == 'corridor' else 0) + (50 if kind(other) in ('corridor', 'lift_lobby') else 0)
                # Stairs also open on to a garage or foyer: a second door, by the other's class.
                cls = (me, k == 'stairs' and kind(other) in ('garage', 'foyer', 'lounge', 'restaurant', 'bar', 'cafe'))
                if cls not in best or score > best[cls][0]: best[cls] = (score, ax, p, a, b, me, other)
            if (kind(s) in OUTSIDE) != (kind(t) in OUTSIDE) and s and t and {kind(s), kind(t)} & OPEN: extra.append((ax, p, a, b, s, t))
    for _, ax, p, a, b, me, other in best.values():
        w = min(WIDE.get(kind(me), 1.0), b - a - .3)
        assert w > .7, ('no space for a door', me, a, b)
        c = (a + b) / 2
        if kind(me) == 'stairs' and ax == 'x': c = l.rooms[me][2] + .8      # on the landing, not half-way up a flight
        if me in l.own.values():                      # beside the bath, not behind it
            bx = l.rooms[me + '_bath']; r = l.rooms[me]
            lo, hi = (bx[1], bx[3]) if ax == 'y' else (bx[2], bx[4])
            # the free part of the edge a..b once the bath's stretch lo..hi is taken out
            parts = [(a, min(b, lo)), (max(a, hi), b)]
            parts = [q for q in parts if q[1] - q[0] > .85]
            if not parts: continue
            q = max(parts, key=lambda q: q[1] - q[0]); c = (q[0] + q[1]) / 2; w = min(w, q[1] - q[0] - .1)
        c = l.doorat.get(me, c)
        made[ax, p].append((c - w / 2, c + w / 2)); doors.append((me, other, ax, p, c - w / 2, w))
    for ax, p, a, b, s, t in extra:
        w = 3.0 if b - a > 6 else 1.8
        for c in ([a + (b - a) * f for f in (.3, .7)] if b - a > 12 else [(a + b) / 2]):
            made[ax, p].append((c - w / 2, c + w / 2)); doors.append((s, t, ax, p, c - w / 2, w))
    for x, y, w, at in l.pairs:
        found = False
        for (ax, p, s, t), spans in shared.items():
            if {s, t} != {x, y}: continue
            a, b = max(spans, key=lambda q: q[1] - q[0])
            c = (a + b) / 2 if at is None else min(max(at, a + w / 2 + .15), b - w / 2 - .15); w2 = min(w, b - a - .3)
            made[ax, p].append((c - w2 / 2, c + w2 / 2)); doors.append((x, y, ax, p, c - w2 / 2, w2)); found = True
            break
        assert found, ('rooms share no wall', x, y)
    for (ax, p, s, t), spans in shared.items():
        ks, kt = kind(s), kind(t)
        for a, b in spans:
            if ks in OPEN and kt in OPEN:
                links.append((s, t, ax, p, (a + b) / 2)); continue
            if ks in OUTSIDE and kt in OUTSIDE: links.append((s, t, ax, p, (a + b) / 2))
            if {ks, kt} <= OUTSIDE | {'outside'}:
                if {ks, kt} == {'terrace', 'outside'}: walls.append((ax, p, a, b, 1.1, RAIL))
                continue
            outer = ks in OUTSIDE | {'outside'} or kt in OUTSIDE | {'outside'}
            cut = sorted(g for g in made[ax, p] if g[0] > a - EPS and g[1] < b + EPS)
            u = a
            for g0, g1 in cut + [(b, b)]:
                if g0 > u + EPS:
                    walls.append((ax, p, u, g0, l.h - .3, .3 if outer else .14))
                    ins = ks if kt in OUTSIDE | {'outside'} else kt
                    if outer and l.windows and ins not in NOWINDOW and ins != 'bath':
                        glass = ins in OPEN | {'fitness', 'ballroom'}
                        n = int((g0 - u) // (3.0 if glass else 3.4)) or (1 if g0 - u > 2.2 else 0)
                        for i in range(n):
                            step = (g0 - u) / n
                            if glass and l.name in ('0', '18'): w, sill, h = step - .16, .1, l.h - .7      # glass from pier to pier
                            elif glass: w, sill, h = (2.7 if step > 2.9 else step - .4), .1, l.h - .9
                            elif ins in ('guest_room', 'suite'): w, sill, h = min(1.9, step - 1.2), .8, 1.25
                            else: w, sill, h = min(2.0, step - .5), .9, 1.5
                            windows.append((ax, p, u + step * (i + .5), w, sill, h))
                u = g1
    if l.name not in BELOW | PODIUM | {'18'}:
        posts = set()
        for ax, p, a, b, h, t in list(walls):
            if t < .25 or abs(t - MULLION) < EPS: continue
            # Between rooms, never across a window: every three rooms along the fronts, each room at the sides.
            for q in ([BAY * k for k in range(4)] if ax == 'y' else [0, CY0, CY0 + SIDE, CY0 + 2 * SIDE, CY1, D]):
                if a - EPS <= q <= b + EPS: posts.add((ax, p, round(q, 2), h))
        for ax, p, c, h in sorted(posts): walls.append((ax, p, c - .25, c + .25, h, MULLION))
    return walls, doors, windows, links


def clear_of_windows(l, windows):
    """A hotel TV panel is 1.6 m wide and hangs on the wall behind its desk; where a window is on that wall, slide the desk along the wall to the nearest
    stretch with none, inside its room, out of the bath and 1 m from the other things."""
    for i, (k, x, y, h) in enumerate(l.things):
        if k != 'tv_desk': continue
        import math
        c, sn = math.cos(math.radians(h)), math.sin(math.radians(h))
        along_y = abs(c) > .5                   # faces +-x, so its wall runs along y
        wall = (x - .27 * (1 if c > 0 else -1)) if along_y else (y - .27 * (1 if sn > 0 else -1))
        here = x if not along_y else y
        spans = [(cc - w / 2 - .1, cc + w / 2 + .1) for ax, q, cc, w, sill, hh in windows if (ax == 'x') == along_y and abs(q - wall) < .35]
        def free(v): return all(v + .8 < a or v - .8 > b for a, b in spans)
        if free(here): continue
        room = next((r for n, r in l.rooms.items() if r[0] in ('guest_room', 'suite') and r[1] <= x <= r[3] and r[2] <= y <= r[4]), None)
        if not room: continue
        lo, hi = (room[2], room[4]) if along_y else (room[1], room[3])
        baths = [r for r in l.rooms.values() if r[0] == 'bath']
        others = [(ox, oy) for kk, ox, oy, hh in l.things if kk not in ('tv_desk', 'floor_lamp', 'armchair')]
        for step in range(1, 200):
            for v in (here + .05 * step, here - .05 * step):
                if v - .85 < lo or v + .85 > hi or not free(v): continue
                px, py = (x, v) if along_y else (v, y)
                if any(r[1] - .85 < px < r[3] + .85 and r[2] - .85 < py < r[4] + .85 for r in baths): continue
                if any((ox - px) ** 2 + (oy - py) ** 2 < 1.0 for ox, oy in others): continue
                l.things[i] = (k, round(px, 2), round(py, 2), h)
                break
            else: continue
            break
        else:
            # No clear stretch is long enough: the TV stands on the desk, in front of the window, and no panel is hung.
            l.things[i] = ('tv_desk_stand', x, y, h)


def check(levels, joined):
    """No rooms overlap, and every room can be reached from the street."""
    near = collections.defaultdict(set)
    for l, (walls, doors, windows, links) in zip(levels, joined):
        rs = [(n, r) for n, r in l.rooms.items() if r[0] != 'bath']
        for i, (n, a) in enumerate(rs):
            for m, b in rs[:i]:
                assert min(a[3], b[3]) - max(a[1], b[1]) < EPS or min(a[4], b[4]) - max(a[2], b[2]) < EPS, ('overlap', n, m)
        for d in doors + links: near[d[0]].add(d[1]); near[d[1]].add(d[0])
    for lo, hi in zip(levels, levels[1:]):
        for n in lo.rooms:
            m = f'{hi.name}.{n.split(".", 1)[1]}'
            if lo.rooms[n][0] in ('stairs', 'lift') and m in hi.rooms: near[n].add(m); near[m].add(n)
    seen, todo = {'0.forecourt'}, ['0.forecourt']
    while todo:
        for m in near[todo.pop()] - seen: seen.add(m); todo.append(m)
    lost = [n for l in levels for n, r in l.rooms.items() if n not in seen and r[0] not in ('shaft',)]
    assert not lost, ('nobody can reach', lost[:20], len(lost))


def look(l, ax, q, a, b, t):
    """What the outside is faced with: pale granite on the podium, a dark glass wall with white posts on the tower. Inside walls get panels."""
    if abs(t - RAIL) < EPS: return ' look=rail'
    if t < .25: return ' look=panel' if l.name not in BELOW else ''
    if l.name in BELOW: return ''
    if abs(t - MULLION) < EPS: return ' look=panel'
    return ' look=granite' if l.name in PODIUM else ' look=glass'


def world(x, y): return EAST0 + x * math.cos(T) - y * math.sin(T), NORTH0 - x * math.sin(T) - y * math.cos(T)


# One look for each kind of room: what faces its walls (`wall`), how high a panel runs and of what (`dado`, `dado_h`), the rail or
# painted band on top of that, the floor, and the doors. `below` is every room of the three lowest levels. Names are assets/materials.txt's.
LOOKS = {
    'guest_room': 'wall=Outside',
    'suite': 'wall=Outside',
    'bath': 'wall=Ceramic floor=Granite',
    'toilet': 'wall=Ceramic',
    'kitchen': 'wall=Ceramic door=Metal',
    'corridor': 'wall=Outside dado=Walnut dado_h=0.95 rail=Wood',
    'lift_lobby': 'wall=Walnut floor=Granite',
    'foyer': 'wall=Outside dado=Walnut dado_h=1.1 rail=Wood',
    'lounge': 'wall=Outside dado=Walnut dado_h=1.1 rail=Wood',
    'bar': 'dado=Walnut dado_h=1.1 rail=Wood',
    'restaurant': 'dado=Brick dado_h=1.2 rail=Walnut',
    'ballroom': 'wall=Outside dado=Walnut dado_h=1.4 rail=Wood',
    'meeting': 'wall=Outside dado=Walnut dado_h=0.9',
    'below': 'wall=Plaster dado=Drape dado_h=1.2 rail=Yellow door=Metal',
}


def write(path, levels, joined):
    with open(path, 'w') as f:
        p = lambda *a: print(*a, file=f)
        e, n = world(0, 0)
        p('# Made by tools/world/windsor.py: the hotel "Torre Alvorada" on the site of Windsor Tower, Barra da Tijuca. A plan of our own;')
        p('# the shape of the plot and its neighbours are from OpenStreetMap, (c) OpenStreetMap contributors, ODbL 1.0. See docs/game/WINDSOR.md.')
        p(f'# Metres. This file\'s (x, y) are the map\'s: east = {EAST0} + x cos(T) - y sin(T), north = {NORTH0} - x sin(T) - y cos(T), T = 11.1 degrees;')
        p('# the world\'s x is east and its z is minus north. +x is from the side street, +y towards the sea.')
        p('place Torre Alvorada Hotel')
        for kind, how in LOOKS.items(): p(f'finish {kind} {how}')
        g = lambda v: f'{round(v, 2):g}'
        xy = lambda ax, q, v: f'{g(q)},{g(v)}' if ax == 'x' else f'{g(v)},{g(q)}'
        for i, (l, (walls, doors, windows, links)) in enumerate(zip(levels, joined)):
            clear_of_windows(l, windows)
            p(f'level {l.name} floor={g(l.floor)} h={g(l.h)}')
            for n, (k, x0, y0, x1, y1) in l.rooms.items(): p(f'room {n} {g(x0)},{g(y0)} {g(x1)},{g(y0)} {g(x1)},{g(y1)} {g(x0)},{g(y1)} kind={k} group=windsor')
            for ax, q, a, b, h, t in walls: p(f'wall {xy(ax, q, a)} {xy(ax, q, b)} h={g(h)} t={g(t)}' + look(l, ax, q, a, b, t))
            for j, (s, t, ax, q, a, w) in enumerate(doors): p(f'door {l.name}.door{j + 1} rooms={s},{t} hinge={xy(ax, q, a)} width={g(w)} heading={90 if ax == "x" else 0}')
            def hung(ax, q, c):
                # The rooms for events have curtains, whatever their windows would get by chance.
                for side in (-.3, .3):
                    x, y = (q + side, c) if ax == 'x' else (c, q + side)
                    if any(r[0] in ('ballroom', 'meeting') and r[1] < x < r[3] and r[2] < y < r[4] for r in l.rooms.values()): return ' dress=curtains'
                return ''
            for ax, q, c, w, sill, h in windows: p(f'window {xy(ax, q, c)} width={g(w)} heading={90 if ax == "x" else 0} sill={g(sill)} h={g(h)}' + hung(ax, q, c))
            for s, t, ax, q, c in links: p(f'link rooms={s},{t} at={xy(ax, q, c)}')
            for j, (k, x, y, h) in enumerate(l.things): p(f'thing {l.name}.{k}{j + 1} kind={k} at={g(x)},{g(y)} heading={h}')
            if i + 1 < len(levels):
                for n, r in l.rooms.items():
                    m = f'{levels[i + 1].name}.{n.split(".", 1)[1]}'
                    if r[0] in ('stairs', 'lift') and m in levels[i + 1].rooms: p(f'link rooms={n},{m} at={g((r[1] + r[3]) / 2)},{g((r[2] + r[4]) / 2)} kind={r[0]}')


COLOURS = dict(corridor=(238, 234, 222), lobby=(236, 205, 160), lift_lobby=(236, 205, 160), foyer=(236, 205, 160), restaurant=(230, 190, 170), bar=(230, 170, 150), cafe=(230, 190, 170),
               lounge=(214, 226, 190), lift=(120, 130, 220), stairs=(170, 120, 200), guest_room=(190, 215, 235), suite=(160, 200, 235), bath=(170, 235, 235), terrace=(170, 205, 140),
               street=(190, 190, 195), garage=(200, 200, 205), kitchen=(250, 214, 150), ballroom=(240, 180, 200), meeting=(220, 200, 235), fitness=(150, 220, 190), sauna=(240, 200, 150),
               shaft=(60, 60, 70), plant=(200, 160, 160), store=(225, 215, 195), toilet=(190, 230, 235))


def draw(folder, levels, joined):
    from PIL import Image, ImageDraw
    for l, (walls, doors, windows, links) in zip(levels, joined):
        s = 12; im = Image.new('RGB', (int(52 * s), int(42 * s)), 'white'); d = ImageDraw.Draw(im); X = lambda x: (x + 11) * s; Y = lambda y: (y + 4) * s
        for n, (k, x0, y0, x1, y1) in l.rooms.items(): d.rectangle([X(x0), Y(y0), X(x1), Y(y1)], fill=COLOURS.get(k, (225, 225, 228)))
        P = lambda ax, q, v: (X(q), Y(v)) if ax == 'x' else (X(v), Y(q))
        for ax, q, a, b, h, t in walls: d.line([P(ax, q, a), P(ax, q, b)], fill=(40, 40, 45), width=4 if t > .2 else 2)
        for ax, q, c, w, sill, h in windows: d.line([P(ax, q, c - w / 2), P(ax, q, c + w / 2)], fill=(60, 150, 255), width=4)
        for s_, t_, ax, q, a, w in doors: d.line([P(ax, q, a), P(ax, q, a + w)], fill=(250, 250, 250), width=3)
        for k, x, y, h in l.things:
            c = (200, 60, 40) if 'bed' in k else (30, 120, 50) if k in ('palm', 'planter') else (90, 90, 100)
            d.rectangle([X(x) - 2, Y(y) - 2, X(x) + 2, Y(y) + 2], fill=c)
        for n, (k, x0, y0, x1, y1) in l.rooms.items():
            if x1 - x0 > 5 and k != 'bath': d.text((X(x0) + 3, Y((y0 + y1) / 2) - 5), n.split('.', 1)[1], fill=(0, 0, 0))
        d.text((6, 6), f'level {l.name}: floor {l.floor} m, height {l.h} m', fill=(0, 0, 0))
        im.save(os.path.join(folder, f'level_{l.name}.png'))


def main():
    levels = maintenance() + [lobby_floor(), events_floor()] + [guest_floor(n) for n in range(2, 18)] + [rooftop()]
    joined = [join(l) for l in levels]
    for l, j in zip(levels, joined): off_walls(l, j[0])
    moved = [settle(l, j[1]) for l, j in zip(levels, joined)]
    print(sum(m[0] for m in moved), 'things moved off doorways; lost', sum((collections.Counter(m[1]) for m in moved), collections.Counter()))
    for l, j in zip(levels, joined):
        off_walls(l, j[0])
        if l.name not in BELOW: hang(l, j[0], j[1])
    check(levels, joined)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/world/windsor.txt')
    write(out, levels, joined)
    count = collections.Counter(r[0] for l in levels for r in l.rooms.values())
    area = sum((r[3] - r[1]) * (r[4] - r[2]) for l in levels for r in l.rooms.values() if r[0] not in OUTSIDE | {'bath', 'shaft'})
    units = sum(1 for l in levels for n, r in l.rooms.items() if r[0] == 'guest_room' and not n.endswith('_balcony') and n.split('.')[1].startswith('r')) \
        + sum(1 for l in levels for n, r in l.rooms.items() if n.split('.')[1].startswith('suite') and r[0] == 'guest_room')
    top = levels[-1].floor + levels[-1].h
    print(sum(count.values()), 'rooms', sum(len(j[1]) for j in joined), 'doors', sum(len(j[0]) for j in joined), 'walls', sum(len(l.things) for l in levels), 'things', round(area), 'm2')
    print(len(levels), 'levels,', units, 'guest rooms (a suite is one), top', round(top, 1), 'm')
    print({k: count[k] for k in ('guest_room', 'suite', 'meeting', 'restaurant', 'lift', 'stairs')})
    for corner in ((0, 0), (W, 0), (0, D), (W, D), (-6, 17.5)): print('local', corner, 'map east/north', tuple(round(v, 1) for v in world(*corner)))
    if '--draw' in sys.argv: draw(sys.argv[sys.argv.index('--draw') + 1], levels, joined)


if __name__ == '__main__':
    main()
