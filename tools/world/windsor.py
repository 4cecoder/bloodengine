#!/usr/bin/env python3
"""Lays out the hotel on Windsor Tower's site in Barra da Tijuca, storey by storey, and writes assets/world/windsor.txt.

What is real and what is guessed is in docs/WINDSOR.md. In short: 378 rooms on 16 guest and event storeys, a rooftop pool, sauna and
gym, an Italian restaurant, paid parking and event rooms (all public); the footprint, the plan of every storey and the heights
are our own and a guess. The place is invented in the game: "Torre Alvorada Hotel".

Metres, in the format of engine/mind/place.blood. x runs along the front (towards where the street is, x = 0 is the west wall),
y runs south-ish, towards the sea. The plan is turned 12.7 degrees from the compass: the file's (x, y) are the world's by

    east  = EAST0  + x cos(T) - y sin(T)
    north = NORTH0 - x sin(T) - y cos(T)         (the world's x is east, its z is -north)

so that the map's origin (0, 0) lies in the lobby bar. Storeys: B1 (garage), 1 (lobby, restaurant), 2 (events), 3 to 16 (guests),
roof.

    python3 tools/world/windsor.py [--draw DIR]
"""
import collections, math, os, sys

T = math.radians(12.7)
EAST0, NORTH0 = 2.75, 48.58                 # where the file's origin is on the map, in metres from the map's origin
SLOT, SLOTS = 3.6, 18                       # one guest room's width; slots along the guest slab
LEN = SLOT * SLOTS                          # 64.8 m
SX, CX0, CX1, DEEP = 16.6, 7.2, 9.4, 7.2    # slab width; its corridor from CX0 to CX1; guest rooms' depth
W = 40.0                                    # podium width
EPS = 1e-6
MULLION = .36                                # a white post in the glass wall, a little proud of it
BAY = 3 * SLOT                              # posts stand every three rooms, as in the photographs
OPEN = {'corridor', 'lobby', 'lift_lobby', 'foyer', 'restaurant', 'bar', 'cafe', 'lounge', 'garage'}   # no walls between these
OUTSIDE = {'street', 'terrace'}
NOWINDOW = {'stairs', 'lift', 'shaft', 'plant', 'toilet', 'closet', 'store', 'garage', 'laundry', 'kitchen', 'sauna', 'changing', 'staff', 'office'}
WIDE = {'ballroom': 2.4, 'meeting': 1.6, 'lift': 1.3, 'toilet': 0.95, 'kitchen': 1.4, 'guest_room': 1.0, 'suite': 1.0, 'bath': 0.9, 'store': 1.0}


class Level:
    def __init__(s, name, floor, h, windows=True):
        s.name, s.floor, s.h, s.windows = name, floor, h, windows
        s.rooms, s.things, s.own, s.pairs = {}, [], {}, []

    def room(s, name, kind, x0, y0, x1, y1, own=None):
        name = f'{s.name}.{name}'
        assert name not in s.rooms, name
        assert x1 > x0 + .5 and y1 > y0 + .5, (name, x0, y0, x1, y1)
        s.rooms[name] = (kind, round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3))
        if own: s.own[name] = f'{s.name}.{own}'
        return name

    def thing(s, kind, x, y, heading=0):
        s.things.append((kind, round(x, 2), round(y, 2), round(heading) % 360))

    def door(s, a, b, w=1.0, at=None):
        """A door between two rooms that share a wall, though neither is open to the other; `at` is where along it, if not the middle."""
        s.pairs.append((f'{s.name}.{a}', f'{s.name}.{b}', w, at))

    def size(s, name):
        k, x0, y0, x1, y1 = s.rooms[f'{s.name}.{name}']
        return x0, y0, x1, y1


def y_of(i): return SLOT * i


def core(l, rooms_east=True):
    """The slab's spine on every storey: the corridor, stairs at both ends, four lifts, a service lift and a riser."""
    l.room('stairs_north', 'stairs', CX1, 0, SX, 2 * SLOT)
    l.room('stairs_south', 'stairs', CX1, y_of(16), SX, LEN)
    l.room('lift_lobby', 'lift_lobby', CX1, y_of(7), SX, y_of(10))
    for i in range(4): l.room(f'lift{i + 1}', 'lift', SX, y_of(7) + 2.7 * i, SX + 2.6, y_of(7) + 2.7 * (i + 1))
    l.room('service_lift', 'lift', CX1, y_of(6), CX1 + 2.6, y_of(7))
    l.room('riser', 'shaft', CX1 + 2.6, y_of(6), SX, y_of(7))


def corridor(l, y0=0, y1=LEN, name='hall'):
    l.room(name, 'corridor', CX0, y0, CX1, y1)


# ---- guest rooms ---------------------------------------------------------------------------------------------------------

def guest_room(l, name, x0, x1, y0, y1, west, flip, kind='guest_room', twin=False, tub=False):
    """One room with its bath on the corridor side. `west`: the window is on the x0 side. `flip`: the bath is at y1 (else y0)."""
    s = 1 if west else -1
    wx, cx = (x0, x1) if west else (x1, x0)
    u = lambda d: wx + s * d                      # x at distance d from the window
    bx = sorted((u(4.8), cx))
    by0, by1 = (y1 - 1.9, y1) if flip else (y0, y0 + 1.9)
    l.room(name, kind, x0, y0, x1, y1)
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
        l.thing('shower', u(5.15), q(0.5), 0 if s > 0 else 180)
        l.thing('toilet', u(6.2), q(0.45), dirs[-b])
        l.thing('basin', u(6.95), q(1.4), 180 if s > 0 else 0)


def guest_floor(n):
    """Storeys 3 to 16: 27 rooms. Storey 3 has the podium's roof garden beside it, and no suite."""
    l = Level(str(n), 10.0 + 3.0 * (n - 3), 3.0)
    core(l)
    corridor(l)
    room_no = lambda k: f'r{n}{k:02}'
    k = 0
    for i in range(SLOTS if n == 3 else 16):
        k += 1
        # Mountain side (west): superior plus.
        guest_room(l, room_no(k), 0, CX0, y_of(i), y_of(i + 1), True, i % 2 == 1, twin=(i % 3 == 2))
    east = [2, 3, 4, 5] + ([11, 12, 13, 14, 15] if n == 3 else [10, 11, 12, 13, 14, 15])
    for i in east:
        k += 1
        # City side: standard on the north half.
        guest_room(l, room_no(k), CX1, SX, y_of(i), y_of(i + 1), False, i % 2 == 0, twin=(i % 4 == 1))
    if n == 3:
        l.room('bridge', 'corridor', CX1, y_of(10), SX, y_of(11))
        l.room('terrace_north', 'terrace', SX, 0, W, y_of(7))
        l.room('terrace_middle', 'terrace', SX + 2.6, y_of(7), W, y_of(10))
        l.room('terrace_lounge', 'lounge', SX, y_of(10), 34, y_of(10) + 7.2)
        l.room('stairs_events', 'stairs', 34, y_of(10), W, y_of(10) + 7.2)
        l.room('terrace_south', 'terrace', SX, y_of(10) + 7.2, W, LEN)
        garden(l)
    else:
        # The sea-end suite: a bedroom and a sitting room that open into each other, with a terrace on the south side.
        a, b2 = y_of(16), y_of(17)
        guest_room(l, f'suite{n}', 0, CX0, a, b2, True, False, kind='guest_room', tub=True)
        l.room(f'suite{n}_living', 'suite', 0, b2, CX0, LEN)
        l.door(f'suite{n}', f'suite{n}_living', 1.0, at=6.0)
        l.thing('sofa', 2.0, b2 + 1.1, 0); l.thing('coffee_table', 3.4, b2 + 1.1, 0); l.thing('armchair', 5.5, b2 + 2.7, 180)
        l.thing('desk', 1.0, LEN - 0.5, 270); l.thing('chair', 1.0, LEN - 1.3, 90); l.thing('floor_lamp', 0.4, b2 + 0.4)
    if n % 4 == 0: l.thing('service_cart', 8.3, y_of(12) + 1, 90)
    if n % 4 == 1: l.thing('planter', 8.3, y_of(15) + 0.5, 90)
    return l


def garden(l):
    """The podium's roof, as a garden by the guest rooms on storey 3."""
    for y in (4, 12, 20):
        for x in (20, 26, 32, 38): l.thing('palm' if (x + y) % 3 == 0 else 'planter', x, y, 90)
    for i in range(3): l.thing('sofa', 20 + 6 * i, 31, 90); l.thing('coffee_table', 20 + 6 * i, 29.4, 90)
    for i in range(4): l.thing('palm', 21 + 5 * i, y_of(10) + 8.5, 0)
    for y in (50, 58): l.thing('sunbed', 30, y, 90); l.thing('sunbed', 33, y, 90)
    l.thing('parasol', 31.5, 54)
    for x in (20, 24, 28, 32, 36): l.thing('planter', x, LEN - 0.5, 90)


# ---- the storeys of the podium ---------------------------------------------------------------------------------------------

def slab_west(l, spans):
    """Rooms down the west side of the slab: (name, kind, y0, y1)."""
    for n, k, a, b in spans: l.room(n, k, 0, a, CX0, b)


def garage():
    l = Level('B1', -3.6, 3.6, windows=False)
    core(l)
    corridor(l, name='back_hall')
    slab_west(l, [('laundry', 'laundry', 0, y_of(3)), ('linen_store', 'store', y_of(3), y_of(5)), ('staff_changing', 'changing', y_of(5), y_of(7)),
                  ('staff_canteen', 'staff', y_of(7), y_of(9)), ('housekeeping', 'store', y_of(9), y_of(11)), ('cold_store', 'store', y_of(11), y_of(13)),
                  ('water_plant', 'plant', y_of(13), y_of(16)), ('generator', 'plant', y_of(16), LEN)])
    for n, k, a, b in [('electrical', 'plant', 2, 4), ('it_room', 'plant', 4, 6), ('engineering', 'office', 10, 12), ('waste_store', 'store', 12, 14), ('loading_store', 'store', 14, 16)]:
        l.room(n, k, CX1, y_of(a), SX, y_of(b))
    l.room('garage_north', 'garage', SX, 0, W, y_of(7))
    l.room('garage_middle', 'garage', SX + 2.6, y_of(7), W, y_of(10))
    l.room('garage_centre', 'garage', SX, y_of(10), 34, y_of(10) + 7.2)
    l.room('stairs_events', 'stairs', 34, y_of(10), W, y_of(10) + 7.2)
    l.room('garage_south', 'garage', SX, y_of(10) + 7.2, W, LEN)
    for n, (k, x0, y0, x1, y1) in list(l.rooms.items()):
        if k != 'garage': continue
        # Two rows of bays at right angles to the aisle, and a column between each pair.
        for r, y in enumerate((y0 + 2.6, y1 - 2.6)):
            if y1 - y0 < 8: continue
            for i in range(int((x1 - x0 - 1) // 2.6)):
                x = x0 + 1.6 + 2.6 * i
                if (i * 7 + r * 3 + int(y0)) % 5 == 4: continue
                l.thing(('car', 'car_blue', 'car_red')[(i + r + int(y0)) % 3] if (i + r) % 2 else 'car', x, y, 90)
    l.thing('service_cart', 8.3, y_of(15), 90)
    return l


def lobby_floor():
    l = Level('1', 0.0, 5.4)
    core(l)
    corridor(l, 0, y_of(7), 'back_hall_north')
    l.rooms.pop('1.lift_lobby'); l.room('lift_lobby', 'foyer', 0, y_of(7), SX, y_of(12))
    slab_west(l, [('security', 'office', 0, 2 * SLOT), ('luggage_room', 'store', 2 * SLOT, 4 * SLOT), ('back_office', 'office', 4 * SLOT, y_of(7))])
    l.room('accounts', 'office', CX1, y_of(2), SX, y_of(4)); l.room('passage', 'corridor', CX1, y_of(4), SX, y_of(5)); l.room('housekeeping_office', 'office', CX1, y_of(5), SX, y_of(6))
    l.room('forecourt', 'street', -14, y_of(7), 0, y_of(12))
    l.room('bar', 'bar', 0, y_of(12), SX, y_of(16))
    l.room('wc_lobby', 'toilet', 0, y_of(16), CX0, LEN)
    corridor(l, y_of(16), LEN, 'back_hall_south')
    # The wing: kitchen at the back of the restaurant, the breakfast room and the events foyer beyond the lifts.
    l.room('kitchen', 'kitchen', SX, 0, 28, y_of(5)); l.room('pastry', 'kitchen', 28, 0, W, 2 * SLOT); l.room('dry_store', 'store', 28, 2 * SLOT, W, y_of(5))
    l.room('restaurant', 'restaurant', SX, y_of(5), W, y_of(7))
    l.room('foyer_a', 'foyer', SX + 2.6, y_of(7), 28, y_of(10)); l.room('breakfast_room', 'restaurant', 28, y_of(7), W, y_of(10))
    l.room('foyer_b', 'foyer', SX, y_of(10), 34, y_of(10) + 7.2); l.room('stairs_events', 'stairs', 34, y_of(10), W, y_of(10) + 7.2)
    l.room('cafe', 'cafe', SX, y_of(10) + 7.2, 30, LEN); l.room('wc_events', 'toilet', 30, y_of(10) + 7.2, W, y_of(10) + 14.4); l.room('gift_shop', 'store', 30, y_of(10) + 14.4, W, LEN)
    l.door('kitchen', 'restaurant', 1.6); l.door('kitchen', 'passage', 1.4); l.door('kitchen', 'pastry', 1.2); l.door('kitchen', 'dry_store', 1.2)
    furnish_lobby(l)
    return l


def furnish_lobby(l):
    y0 = y_of(7)
    # Reception along the south of the lobby, facing the doors from the street; the lifts are to the north-east of it.
    l.thing('reception_desk', 12.6, y_of(11) + 0.6, 180)
    for x, y in ((9.6, y_of(10) + 1.0), (2.2, y_of(11) + 1.0), (14.4, y_of(11) + 1.0)): l.thing('column', x, y, 0)
    for i in range(3): l.thing('luggage_trolley', 1.4, 33.0 + 1.35 * i, 90)
    l.thing('lounge_sofa', 3.4, y0 + 2.0, 0); l.thing('coffee_table', 5.6, y0 + 2.0, 90); l.thing('lounge_chair', 7.6, y0 + 2.0, 180)
    l.thing('lounge_sofa', 6.0, 33.2, 90); l.thing('lounge_chair', 9.0, 34.0, 180)
    for x, y in ((1.0, y0 + 0.9), (1.0, y_of(12) - 0.9), (6.0, y_of(12) - 0.9), (15.4, y_of(12) - 0.9)): l.thing('palm', x, y, 0)
    # Lobby bar.
    l.thing('bar', 15.2, y_of(14) + 0.4, 180)
    for i in range(4): l.thing('bar_stool', 13.6, y_of(14) - 1.4 + 0.9 * i, 0)
    for i in range(3): l.thing('lounge_sofa', 3.0, y_of(12) + 1.5 + 3.2 * i, 0)
    for i in range(3): l.thing('coffee_table', 5.0, y_of(12) + 1.5 + 3.2 * i, 90)
    for i in range(3): l.thing('lounge_chair', 7.2, y_of(12) + 1.5 + 3.2 * i, 180)
    # Restaurant: tables laid in rows; breakfast room with the buffet along one wall.
    x0, y1, x1, y2 = l.size('restaurant')
    for i in range(int((x1 - x0 - 1.4) // 2.6)):
        for j in range(int((y2 - y1 - 0.6) // 2.5)): l.thing('dining_table', x0 + 1.9 + 2.6 * i, y1 + 1.6 + 2.5 * j, 0)
    x0, y1, x1, y2 = l.size('breakfast_room')
    l.thing('buffet', x1 - 0.6, (y1 + y2) / 2, 180)
    for i in range(3):
        for j in range(3): l.thing('dining_table_small' if j == 2 else 'dining_table', x0 + 1.9 + 2.9 * i, y1 + 1.5 + 2.7 * j, 0)
    x0, y1, x1, y2 = l.size('cafe')
    for i in range(2):
        for j in range(6): l.thing('dining_table_small', x0 + 2.2 + 4.8 * i, y1 + 1.6 + 3.4 * j, 0)
    l.thing('palm', x0 + 0.8, y1 + 0.8)
    # Kitchen
    x0, y1, x1, y2 = l.size('kitchen')
    for i in range(4): l.thing('range', x0 + 0.8, y1 + 1.3 + 2.1 * i, 0)
    for i in range(2): l.thing('prep_table', x0 + 5.4, y1 + 1.8 + 3.0 * i, 90); l.thing('prep_table', x0 + 8.0, y1 + 1.8 + 3.0 * i, 90)
    for i in range(3): l.thing('fridge', x1 - 0.5, y1 + 1.0 + 1.0 * i, 180)
    x0, y1, x1, y2 = l.size('pastry')
    l.thing('prep_table', x0 + 2, y1 + 3.6, 0); l.thing('fridge', x1 - 0.5, y1 + 1, 180)
    x0, y1, x1, y2 = l.size('dry_store')
    for i in range(int((x1 - x0) // 1.6)): l.thing('shelf', x0 + 0.8 + 1.6 * i, y1 + 0.3, 90)
    x0, y1, x1, y2 = l.size('gift_shop')
    for i in range(3): l.thing('shelf', x0 + 1.5, y1 + 2.5 + 4 * i, 0)
    for r in ('security', 'back_office'):
        x0, y1, x1, y2 = l.size(r); l.thing('desk', x0 + 1.4, (y1 + y2) / 2, 90); l.thing('chair', x0 + 1.4, (y1 + y2) / 2 + 0.9, 270)
    for r in ('accounts', 'housekeeping_office'):
        x0, y1, x1, y2 = l.size(r); l.thing('desk', x0 + 2.2, (y1 + y2) / 2, 90); l.thing('chair', x0 + 2.2, (y1 + y2) / 2 + 0.9, 270)
    x0, y1, x1, y2 = l.size('luggage_room')
    for i in range(3): l.thing('shelf', x0 + 0.5, y1 + 1 + 2 * i, 0)
    for r in ('wc_lobby', 'wc_events'):
        x0, y1, x1, y2 = l.size(r)
        for i in range(int((x1 - x0 - 1) // 1.2)): l.thing('toilet', x0 + 1 + 1.2 * i, y2 - 0.5, 270); l.thing('sink', x0 + 1 + 1.2 * i, y1 + 0.3, 90)


def events_floor():
    l = Level('2', 5.4, 4.6)
    core(l)
    corridor(l)
    slab_west(l, [('meeting1', 'meeting', 0, y_of(3)), ('meeting2', 'meeting', y_of(3), y_of(6)), ('meeting3', 'meeting', y_of(6), y_of(8)), ('business_centre', 'office', y_of(8), y_of(11)),
                  ('meeting4', 'meeting', y_of(11), y_of(14)), ('executive_lounge', 'lounge', y_of(14), LEN)])
    for n, k, a, b in [('cloakroom', 'store', 2, 3), ('wc_men', 'toilet', 3, 4), ('wc_women', 'toilet', 4, 5), ('av_store', 'store', 5, 6), ('av_store2', 'store', 11, 12), ('meeting5', 'meeting', 12, 16)]:
        l.room(n, k, CX1, y_of(a), SX, y_of(b))
    l.room('bridge', 'corridor', CX1, y_of(10), SX, y_of(11))
    l.room('ballroom', 'ballroom', SX, 0, W, y_of(7))
    l.room('prefunction_a', 'foyer', SX + 2.6, y_of(7), W, y_of(10)); l.room('prefunction_b', 'foyer', SX, y_of(10), 34, y_of(10) + 7.2)
    l.room('stairs_events', 'stairs', 34, y_of(10), W, y_of(10) + 7.2)
    l.room('meeting_south1', 'meeting', SX, y_of(10) + 7.2, 28, LEN); l.room('meeting_south2', 'meeting', 28, y_of(10) + 7.2, W, LEN)
    furnish_events(l)
    return l


def furnish_events(l):
    x0, y1, x1, y2 = l.size('ballroom')
    l.thing('stage', x0 + 1.4, (y1 + y2) / 2, 0)
    for i in range(4):
        for j in range(5):
            if i == 0 and 1 < j < 3: pass
            l.thing('banquet_table', x0 + 6.2 + 4.2 * i, y1 + 3.0 + 4.6 * j, 0)
    for n in ('meeting1', 'meeting2', 'meeting4', 'meeting5', 'meeting3'):
        x0, y1, x1, y2 = l.size(n)
        cx, cy = (x0 + x1) / 2, (y1 + y2) / 2
        l.thing('conference_table', cx, cy, 90)
    for n in ('meeting_south1', 'meeting_south2'):
        x0, y1, x1, y2 = l.size(n)
        l.thing('lectern', (x0 + x1) / 2, y2 - 1.2, 270)
        for j in range(8):
            for i in range(2): l.thing('chair_row', x0 + 3.4 + 5.2 * i, y1 + 2.0 + 1.5 * j, 90)
    x0, y1, x1, y2 = l.size('business_centre')
    for i in range(2): l.thing('desk', x0 + 1.6 + 3.2 * i, y1 + 1.5, 90); l.thing('chair', x0 + 1.6 + 3.2 * i, y1 + 2.4, 270); l.thing('desk', x0 + 1.6 + 3.2 * i, y2 - 1.5, 270); l.thing('chair', x0 + 1.6 + 3.2 * i, y2 - 2.4, 90)
    x0, y1, x1, y2 = l.size('executive_lounge')
    for i in range(3): l.thing('lounge_sofa', 1.4, y1 + 2.0 + 4.2 * i, 0); l.thing('coffee_table', 3.2, y1 + 2.0 + 4.2 * i, 0); l.thing('lounge_chair', 5.2, y1 + 2.0 + 4.2 * i, 180)
    for r in ('wc_men', 'wc_women'):
        x0, y1, x1, y2 = l.size(r)
        for i in range(2): l.thing('toilet', x0 + 1.6 + 3 * i, y2 - 0.5, 270); l.thing('sink', x0 + 1.6 + 3 * i, y1 + 0.3, 90)
    for r in ('cloakroom', 'av_store', 'av_store2'):
        x0, y1, x1, y2 = l.size(r); l.thing('shelf', (x0 + x1) / 2, y1 + 0.3, 90)
    for x in (22, 28, 34): l.thing('palm', x, y_of(10) + 5.5, 0)
    l.thing('lounge_sofa', 24, y_of(7) + 1.2, 90); l.thing('lounge_sofa', 34, y_of(7) + 1.2, 90)


def roof():
    l = Level('roof', 52.0, 3.2)
    core(l)
    l.rooms.pop('roof.lift_lobby')
    l.rooms.pop('roof.stairs_north'); l.rooms.pop('roof.stairs_south')
    l.room('stairs_north', 'stairs', CX1, 0, SX, 2 * SLOT); l.room('stairs_south', 'stairs', CX1, y_of(16), SX, LEN)
    l.room('sundeck_north', 'terrace', 0, 0, CX1, 2 * SLOT)
    l.room('gym', 'fitness', 0, 2 * SLOT, SX, y_of(6))
    l.room('roof_lobby_back', 'foyer', 0, y_of(6), CX1, y_of(7))
    l.room('roof_lobby', 'foyer', 0, y_of(7), SX, y_of(10))
    l.room('sauna', 'sauna', 0, y_of(10), 4.8, y_of(12)); l.room('steam_room', 'sauna', 4.8, y_of(10), 9.6, y_of(12)); l.room('changing', 'changing', 9.6, y_of(10), SX, y_of(12))
    l.room('pool_deck', 'terrace', 0, y_of(12), SX, y_of(16))
    l.room('sundeck_south', 'terrace', 0, y_of(16), CX1, LEN)
    l.door('gym', 'sundeck_north', 1.8); l.door('gym', 'stairs_north', 1.0); l.door('stairs_south', 'pool_deck', 1.0)
    l.door('sauna', 'pool_deck', 0.9); l.door('changing', 'pool_deck', 0.9); l.door('steam_room', 'pool_deck', 0.9)
    l.thing('pool', 9.2, y_of(12) + 7.4, 90)
    l.thing('jacuzzi', 2.4, y_of(12) + 6.0, 0)
    for i in range(5): l.thing('sunbed', 14.9, y_of(12) + 2.0 + 2.4 * i, 180)
    for i in range(3): l.thing('sunbed', 1.2, y_of(13) + 1.4 + 2.2 * i, 0)
    for y in (y_of(12) + 3.2, y_of(12) + 7.6, y_of(12) + 11.0): l.thing('parasol', 13.0, y, 0)
    for y in (y_of(13) + 2.8, y_of(13) + 6.0): l.thing('parasol', 4.0, y, 0)
    l.thing('bar', 5.2, y_of(16) - 0.8, 270)
    for i in range(4): l.thing('bar_stool', 5.2 - 1.2 + 0.9 * i, y_of(16) - 1.8, 90)
    for i in range(3): l.thing('palm', 1.0 + 6.5 * i, y_of(12) + 0.8, 90)
    for i in range(3): l.thing('palm', 1.0 + 6.5 * i, y_of(16) - 0.8, 90)
    for i in range(2): l.thing('dining_table_small', 2.0 + 3 * i, y_of(17) + 1.8, 0)
    x0, y1, x1, y2 = l.size('gym')
    for i in range(4): l.thing('treadmill', x0 + 2.2 + 2.6 * i, y1 + 1.0, 270)
    for i in range(3): l.thing('weight_bench', x0 + 2.5 + 4.0 * i, y2 - 3.0, 90)
    l.thing('palm', x1 - 0.9, y2 - 0.9)
    x0, y1, x1, y2 = l.size('sauna'); l.thing('sauna_bench', x0 + 0.7, (y1 + y2) / 2, 0)
    x0, y1, x1, y2 = l.size('steam_room'); l.thing('sauna_bench', x0 + 0.7, (y1 + y2) / 2, 0)
    x0, y1, x1, y2 = l.size('changing'); l.thing('locker', x1 - 0.4, (y1 + y2) / 2, 180)
    for y in (y_of(7) + 1.5, y_of(9) + 1.5): l.thing('lounge_sofa', 1.4, y, 0)
    return l


# ---- keeping doorways clear ------------------------------------------------------------------------------------------------

# What each kind takes of the floor: back, front, left and right in its own frame (+x is the way it faces). Read off hotel.blood;
# the test "nothing stands in the way of a door" is what it has to agree with.
# begin extents
EXT = {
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
    'twin_beds': (-1.08, 1.04, -1.71, 1.71),
    'wardrobe': (-0.3, 0.33, -0.7, 0.7),
    'washer': (-0.43, 0.44, -0.46, 0.46),
    'weight_bench': (-0.65, 0.65, -1.08, 1.08),
}
# end extents
ESSENTIAL = {'double_bed', 'twin_beds', 'toilet', 'shower', 'bathtub', 'basin', 'reception_desk', 'pool', 'pool_small', 'jacuzzi', 'wardrobe', 'tv_desk', 'bar', 'buffet', 'range', 'stage'}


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
                score = (b - a) + prefer(me, other) + (50 if kind(other) in ('corridor', 'lift_lobby') else 0)
                # Stairs also open on to a garage or foyer: a second door, by the other's class.
                cls = (me, k == 'stairs' and kind(other) in ('garage', 'foyer', 'lounge', 'restaurant', 'bar', 'cafe'))
                if cls not in best or score > best[cls][0]: best[cls] = (score, ax, p, a, b, me, other)
            if (kind(s) in OUTSIDE) != (kind(t) in OUTSIDE) and s and t and {kind(s), kind(t)} & OPEN: extra.append((ax, p, a, b, s, t))
    for _, ax, p, a, b, me, other in best.values():
        w = min(WIDE.get(kind(me), 1.0), b - a - .3)
        assert w > .7, ('no space for a door', me, a, b)
        c = (a + b) / 2
        if me in l.own.values():                      # beside the bath, not behind it
            bx = l.rooms[me + '_bath']; r = l.rooms[me]
            lo, hi = (bx[2], bx[4]) if ax == 'y' else (bx[1], bx[3])
            # the free part of the edge a..b once the bath's stretch lo..hi is taken out
            parts = [(a, min(b, lo)), (max(a, hi), b)] if ax == 'x' else [(a, min(b, bx[1])), (max(a, bx[3]), b)]
            parts = [q for q in parts if q[1] - q[0] > .85]
            if not parts: continue
            q = max(parts, key=lambda q: q[1] - q[0]); c = (q[0] + q[1]) / 2; w = min(w, q[1] - q[0] - .1)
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
                if {ks, kt} == {'terrace', 'outside'}: walls.append((ax, p, a, b, 1.1, .2))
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
                            if glass: w, sill, h = (2.7 if step > 2.9 else step - .4), .1, l.h - .9
                            elif ins in ('guest_room', 'suite'): w, sill, h = min(1.9, step - 1.2), .8, 1.25
                            else: w, sill, h = min(2.0, step - .5), .9, 1.5
                            windows.append((ax, p, u + step * (i + .5), w, sill, h))
                u = g1
    if l.name not in ('B1', '1', '2'):
        posts = set()
        for ax, p, a, b, h, t in list(walls):
            if t < .25 or abs(t - MULLION) < EPS: continue
            step = BAY if ax == 'x' else 5.4
            k = math.ceil((a - EPS) / step)
            while k * step <= b + EPS:
                posts.add((ax, p, round(k * step, 2), h)); k += 1
        for ax, p, c, h in sorted(posts): walls.append((ax, p, c - .25, c + .25, h, MULLION))
    return walls, doors, windows, links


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
    seen, todo = {'1.forecourt'}, ['1.forecourt']
    while todo:
        for m in near[todo.pop()] - seen: seen.add(m); todo.append(m)
    lost = [n for l in levels for n, r in l.rooms.items() if n not in seen and r[0] not in ('shaft',)]
    assert not lost, ('nobody can reach', lost[:20], len(lost))


def look(l, ax, q, a, b, t):
    """What the outside is faced with: pale granite on the podium, a dark glass wall with white posts on the tower. Inside walls get panels."""
    if t < .25: return ' look=panel' if l.name != 'B1' else ''
    if l.name == 'B1': return ''
    if abs(t - MULLION) < EPS: return ' look=panel'
    return ' look=granite' if l.name in ('1', '2') else ' look=glass'


def world(x, y): return EAST0 + x * math.cos(T) - y * math.sin(T), NORTH0 - x * math.sin(T) - y * math.cos(T)


def write(path, levels, joined):
    with open(path, 'w') as f:
        p = lambda *a: print(*a, file=f)
        e, n = world(0, 0)
        p('# Made by tools/world/windsor.py: the hotel "Torre Alvorada" on the site of Windsor Tower, Barra da Tijuca. A plan of our own;')
        p('# the shape of the plot and its neighbours are from OpenStreetMap, (c) OpenStreetMap contributors, ODbL 1.0. See docs/WINDSOR.md.')
        p(f'# Metres. This file\'s (x, y) are the map\'s: east = {EAST0} + x cos(T) - y sin(T), north = {NORTH0} - x sin(T) - y cos(T), T = 12.7 degrees;')
        p('# the world\'s x is east and its z is minus north. The map\'s origin (0, 0) is in the lobby bar. +y is towards the sea.')
        p('place Torre Alvorada Hotel')
        g = lambda v: f'{round(v, 2):g}'
        xy = lambda ax, q, v: f'{g(q)},{g(v)}' if ax == 'x' else f'{g(v)},{g(q)}'
        for i, (l, (walls, doors, windows, links)) in enumerate(zip(levels, joined)):
            p(f'level {l.name} floor={g(l.floor)} h={g(l.h)}')
            for n, (k, x0, y0, x1, y1) in l.rooms.items(): p(f'room {n} {g(x0)},{g(y0)} {g(x1)},{g(y0)} {g(x1)},{g(y1)} {g(x0)},{g(y1)} kind={k} group=windsor')
            for ax, q, a, b, h, t in walls: p(f'wall {xy(ax, q, a)} {xy(ax, q, b)} h={g(h)} t={g(t)}' + look(l, ax, q, a, b, t))
            for j, (s, t, ax, q, a, w) in enumerate(doors): p(f'door {l.name}.door{j + 1} rooms={s},{t} hinge={xy(ax, q, a)} width={g(w)} heading={90 if ax == "x" else 0}')
            for ax, q, c, w, sill, h in windows: p(f'window {xy(ax, q, c)} width={g(w)} heading={90 if ax == "x" else 0} sill={g(sill)} h={g(h)}')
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
        s = 12; im = Image.new('RGB', (int(66 * s), int(78 * s)), 'white'); d = ImageDraw.Draw(im); X = lambda x: (x + 18) * s; Y = lambda y: (y + 4) * s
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
        d.text((6, 6), f'storey {l.name}: floor {l.floor} m, height {l.h} m', fill=(0, 0, 0))
        im.save(os.path.join(folder, f'level_{l.name}.png'))


def main():
    levels = [garage(), lobby_floor(), events_floor()] + [guest_floor(n) for n in range(3, 17)] + [roof()]
    joined = [join(l) for l in levels]
    moved = [settle(l, j[1]) for l, j in zip(levels, joined)]
    print(sum(m[0] for m in moved), 'things moved off doorways; lost', sum((collections.Counter(m[1]) for m in moved), collections.Counter()))
    check(levels, joined)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/world/windsor.txt')
    write(out, levels, joined)
    count = collections.Counter(r[0] for l in levels for r in l.rooms.values())
    area = sum((r[3] - r[1]) * (r[4] - r[2]) for l in levels for r in l.rooms.values() if r[0] not in OUTSIDE | {'bath', 'shaft'})
    units = sum(1 for l in levels for n, r in l.rooms.items() if r[0] == 'guest_room' and not n.endswith('_balcony') and n.split('.')[1].startswith('r')) \
        + sum(1 for l in levels for n, r in l.rooms.items() if n.split('.')[1].startswith('suite') and r[0] == 'guest_room')
    top = levels[-1].floor + levels[-1].h
    print(sum(count.values()), 'rooms', sum(len(j[1]) for j in joined), 'doors', sum(len(j[0]) for j in joined), 'walls', sum(len(l.things) for l in levels), 'things', round(area), 'm2')
    print(len(levels), 'storeys,', units, 'guest rooms (a suite is one), top', round(top, 1), 'm')
    print({k: count[k] for k in ('guest_room', 'suite', 'meeting', 'restaurant', 'lift', 'stairs')})
    for corner in ((0, 0), (SX, 0), (0, LEN), (W, 0), (W, LEN), (-14, y_of(7))): print('local', corner, 'map east/north', tuple(round(v, 1) for v in world(*corner)))
    if '--draw' in sys.argv: draw(sys.argv[sys.argv.index('--draw') + 1], levels, joined)


if __name__ == '__main__':
    main()
