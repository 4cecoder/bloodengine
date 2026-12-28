#!/usr/bin/env python3
"""Lays out the hospital's north tower, storey by storey, and writes assets/world/hospital.txt.

The size and shape are those of a real one, Mission Hospital's north tower in Asheville: a 114 x 78 m podium (OpenStreetMap's
outline), 12 storeys, eight emergency pods of twelve rooms, ten operating rooms, six catheter labs and 216 patient rooms (figures its
architects and builders give). The plan of the rooms inside is our own. Metres; x runs along the front, y towards it (the front is
y = 78), the format is that of engine/mind/place.blood.

    python3 tools/world/hospital.py [--draw DIR]
"""
import collections, os, sys

W, D = 114.0, 78.0                      # podium
TX0, TX1, TY0, TY1 = 4.0, 106.0, 34.0, 60.0   # the tower standing on it
BACK, CORE0, CORE1, FRONT = 40.4, 43.2, 50.8, 53.4  # main corridors are BACK..CORE0 and CORE1..FRONT on every storey
OPEN = {'corridor', 'station', 'lobby', 'waiting', 'cafe', 'lounge', 'ambulance_hall', 'reception'}  # no walls between these
OUTSIDE = {'street', 'terrace', 'ambulance_bay'}
WIDE = {'theatre': 1.8, 'trauma': 1.8, 'lift': 1.3, 'patient': 1.3, 'icu': 1.6, 'treatment': 1.3, 'recovery': 1.3, 'ct': 1.4, 'mri': 1.4,
        'xray': 1.4, 'cath': 1.8, 'prep': 1.3, 'toilet': 0.95, 'closet': 0.9}
EPS = 1e-6


class Level:
    def __init__(s, name, floor, h):
        s.name, s.floor, s.h, s.rooms, s.things, s.own = name, floor, h, {}, [], {}

    def room(s, name, kind, x0, y0, x1, y1, own=None):
        name = f'{s.name}.{name}'
        assert name not in s.rooms, name
        assert x1 > x0 + .5 and y1 > y0 + .5, (name, x0, y0, x1, y1)
        s.rooms[name] = (kind, round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3))
        if own: s.own[name] = f'{s.name}.{own}'
        return name

    def row(s, name, kind, x0, x1, y0, y1, n):
        w = (x1 - x0) / n
        return [s.room(f'{name}{i + 1}', kind, x0 + i * w, y0, x0 + (i + 1) * w, y1) for i in range(n)]

    def thing(s, kind, x, y, heading=0):
        s.things.append((kind, round(x, 2), round(y, 2), heading))


def core(l, x0, x1, fill):
    """The band every storey shares: stairs at both ends, eight lifts in the middle, two cross corridors, and what `fill` names."""
    l.room('hall_back', 'corridor', x0, BACK, x1, CORE0)
    l.room('hall_front', 'corridor', x0, CORE1, x1, FRONT)
    l.room('stairs_west', 'stairs', 4, CORE0, 10, CORE1)
    l.room('stairs_east', 'stairs', 100, CORE0, 106, CORE1)
    for i in range(4):
        l.room(f'bed_lift{i + 1}', 'lift', 50 + 2.7 * i, CORE0, 52.7 + 2.7 * i, CORE0 + 3.2)
        l.room(f'lift{i + 1}', 'lift', 50 + 2.7 * i, CORE1 - 2.6, 52.7 + 2.7 * i, CORE1)
    l.room('shaft', 'shaft', 50, CORE0 + 3.2, 60.8, CORE1 - 2.6)
    l.room('cross_west', 'corridor', 30, CORE0, 32.6, CORE1)
    l.room('cross_east', 'corridor', 80, CORE0, 82.6, CORE1)
    for (a, b), names in zip([(10, 30), (32.6, 50), (60.8, 80), (82.6, 100)], fill):
        w = (b - a) / len(names)
        for i, n in enumerate(names):
            l.room(n, n.split('_')[0].rstrip('0123456789'), a + i * w, CORE0, a + (i + 1) * w, CORE1)
    if x0 < 4: l.room('riser_west', 'plant', x0, CORE0, 4, CORE1)
    if x1 > 106: l.room('riser_east', 'plant', 106, CORE0, x1, CORE1)


def support(l, spans):
    """The band between the front corridor and the front rooms: (name, kind, x0, x1)."""
    for n, k, a, b in spans: l.room(n, k, a, FRONT, b, TY1)


def emergency():
    l = Level('1', 0, 4.8)
    core(l, 0, W, [['ct1', 'control1', 'xray1'], ['xray2', 'lab'], ['pharmacy', 'ultrasound'], ['staff', 'store']])
    l.room('ambulance_hall', 'ambulance_hall', 0, 14, 11.4, 26)
    l.room('trauma1', 'trauma', 0, 0, 11.4, 7); l.room('trauma2', 'trauma', 0, 7, 11.4, 14)
    l.room('trauma3', 'trauma', 0, 26, 11.4, 33); l.room('trauma4', 'trauma', 0, 33, 11.4, BACK)
    x = 11.4
    for i in range(4):
        l.room(f'way{i + 1}', 'corridor', x, 0, x + 2.7, BACK); l.room(f'spine{i + 1}', 'corridor', x + 2.7, 18.8, W if i == 3 else x + 24.9, 21.6)
        for r, y in enumerate((0, 21.6)):
            p, a, b = f'pod{i + 1 + 4 * r}', x + 2.7, x + 24.9
            if i == 3: b = W
            l.row(p + '_a', 'treatment', a, b, y, y + 4.5, 6)
            l.room(p + '_hall_a', 'corridor', a, y + 4.5, b, y + 6.9)
            l.room(p + '_station', 'station', a, y + 6.9, b, y + 11.9)
            l.room(p + '_hall_b', 'corridor', a, y + 11.9, b, y + 14.3)
            l.row(p + '_b', 'treatment', a, b, y + 14.3, y + 18.8, 6)
        x += 24.9
    support(l, [(f'triage{i + 1}', 'triage', 4.4 * i, 4.4 * i + 4.4) for i in range(6)] + [('registration', 'office', 26.4, 38), ('toilet_a', 'toilet', 38, 44),
            ('pass_west', 'corridor', 44, 48), ('reception', 'reception', 48, 66), ('pass_east', 'corridor', 66, 70), ('toilet_b', 'toilet', 70, 76),
            ('security', 'office', 76, 84), ('chapel', 'chapel', 84, 96), ('shop', 'shop', 96, W)])
    l.room('waiting', 'waiting', 0, TY1, 24, D); l.room('lobby', 'lobby', 24, TY1, 90, D); l.room('cafe', 'cafe', 90, TY1, W, D)
    l.room('forecourt', 'street', 10, D, 104, D + 18); l.room('ambulance_bay', 'ambulance_bay', -22, 8, 0, 32)
    l.thing('canopy', 57, D + 5, 0); l.thing('ambulance', -6, 14, 180); l.thing('ambulance', -6, 26, 180)
    return l


def imaging():
    l = Level('2', 4.8, 4.8)
    core(l, 0, W, [['lab', 'pharmacy'], ['staff', 'office1'], ['office2', 'store1'], ['store2', 'office3']])
    l.row('mri', 'mri', 0, 27, 0, 8, 3); l.row('ct', 'ct', 27, 51, 0, 8, 3); l.row('xray', 'xray', 51, 81, 0, 8, 5); l.row('scan', 'ultrasound', 81, W, 0, 8, 8)
    l.room('hall_a', 'corridor', 0, 8, W, 10.6)
    l.row('reading', 'office', 0, 40, 10.6, 16, 5); l.room('imaging_wait', 'waiting', 40, 10.6, 70, 16); l.row('change', 'closet', 70, 94, 10.6, 16, 8)
    l.room('imaging_desk', 'station', 94, 10.6, W, 16)
    l.room('hall_b', 'corridor', 0, 16, W, 18.6)
    for k in range(4):
        a, b = 1 + 28 * k + 2.4, 1 + 28 * (k + 1)
        l.row(f'clinic{k + 1}_a', 'exam', a, b, 18.6, 23, 7)
        l.room(f'clinic{k + 1}_hall', 'corridor', a, 23, b, 25.4)
        l.room(f'clinic{k + 1}_station', 'station', a, 25.4, b, 31); l.room(f'clinic{k + 1}_hall_b', 'corridor', a, 31, b, 33.4)
        l.row(f'clinic{k + 1}_b', 'exam', a, b, 33.4, BACK, 6)
        l.room(f'clinic{k + 1}_way', 'corridor', a - 2.4 - (1 if k == 0 else 0), 18.6, a, BACK)
    l.room('files', 'store', 113, 18.6, W, BACK)
    support(l, [('booking', 'office', 0, 12), ('blood', 'exam', 12, 20), ('pass_west', 'corridor', 20, 24), ('toilet_a', 'toilet', 24, 30), ('gallery', 'corridor', 30, 84), ('toilet_b', 'toilet', 84, 90),
                ('pass_east', 'corridor', 90, 94), ('meeting', 'office', 94, W)])
    l.row('office_w', 'office', 0, 24, TY1, D, 1); l.room('lobby_void', 'void', 24, TY1, 90, D); l.room('library', 'office', 90, TY1, W, D)
    return l


def surgery():
    l = Level('3', 9.6, 4.8)
    core(l, 0, W, [['staff', 'lab'], ['office1', 'store1'], ['store2', 'pharmacy'], ['changing1', 'changing2']])
    for r, y in enumerate((0, 24.4)): l.row('theatre_' + 'ab'[r], 'theatre', 0, 45, y, y + 8, 5)
    l.room('scrub_a', 'corridor', 0, 8, 45, 11.2); l.room('sterile', 'store', 0, 11.2, 45, 21.2); l.room('scrub_b', 'corridor', 0, 21.2, 45, 24.4)
    l.row('scope', 'exam', 0, 45, 32.4, BACK, 5)
    l.room('surgery_way', 'corridor', 45, 0, 48.2, BACK)
    y = 0
    for r in range(2):
        a, b = 48.2, W
        l.row(f'prep_{"ab"[r]}', 'prep', a, b - 3, y, y + 4.6, 16); l.room(f'prep_hall_{"ab"[r]}', 'corridor', a, y + 4.6, b - 3, y + 7.2)
        l.room(f'prep_station_{"ab"[r]}', 'station', a, y + 7.2, b - 3, y + 11.6); l.room(f'prep_hall_{"cd"[r]}', 'corridor', a, y + 11.6, b - 3, y + 14.2)
        l.row(f'prep_{"cd"[r]}', 'prep', a, b - 3, y + 14.2, y + 18.8, 16); y += 21.6
    l.room('prep_mid', 'corridor', 48.2, 18.8, W - 3, 21.6); l.room('prep_way', 'corridor', W - 3, 0, W, BACK)
    support(l, [('family1', 'consult', 0, 8), ('family2', 'consult', 8, 16), ('toilet_a', 'toilet', 16, 22), ('pass_west', 'corridor', 22, 26), ('desk', 'reception', 26, 44),
                ('office2', 'office', 44, 62), ('office3', 'office', 62, 80), ('pass_east', 'corridor', 80, 84), ('toilet_b', 'toilet', 84, 90), ('pass_far', 'corridor', 90, 94), ('office4', 'office', 94, W)])
    l.room('surgery_wait', 'waiting', 0, TY1, 60, D); l.room('surgeons', 'staff', 60, TY1, 90, D); l.room('conference', 'office', 90, TY1, W, D)
    return l


def heart():
    l = Level('4', 14.4, 4.8)
    core(l, 0, W, [['staff', 'lab'], ['office1', 'store1'], ['store2', 'pharmacy'], ['changing1', 'changing2']])
    l.row('cath', 'cath', 0, 54, 0, 9, 6); l.row('angio', 'cath', 54, 90, 0, 9, 4); l.row('control', 'control', 90, W, 0, 9, 4)
    l.room('hall_a', 'corridor', 0, 9, W, 12)
    l.row('recovery_a', 'recovery', 3, W - 3, 12, 16.6, 20); l.room('gap_w', 'corridor', 0, 12, 3, 16.6); l.room('gap_e', 'corridor', W - 3, 12, W, 16.6); l.room('hall_b', 'corridor', 0, 16.6, W, 19.2)
    l.room('station_a', 'station', 0, 19.2, W, 23); l.room('hall_c', 'corridor', 0, 23, W, 25.6)
    l.row('recovery_b', 'recovery', 3, W - 3, 25.6, 30.2, 20); l.room('side_w', 'corridor', 0, 25.6, 3, BACK); l.room('side_e', 'corridor', W - 3, 25.6, W, BACK)
    l.room('link_hall', 'corridor', 3, 30.2, W - 3, 32.8)
    l.row('consult', 'consult', 3, 57, 32.8, BACK, 9); l.row('office_b', 'office', 57, W - 3, 32.8, BACK, 9)
    support(l, [('toilet_a', 'toilet', 0, 6), ('pass_west', 'corridor', 6, 10), ('desk', 'reception', 10, 28), ('office2', 'office', 28, 56), ('office3', 'office', 56, 84),
                ('pass_east', 'corridor', 84, 93), ('toilet_b', 'toilet', 93, 99), ('office4', 'office', 99, W)])
    l.room('heart_wait', 'waiting', 0, TY1, 40, D); l.room('rehab', 'gym', 40, TY1, 90, D); l.room('teaching', 'office', 90, TY1, W, D)
    return l


def garden():
    l = Level('5', 19.2, 4.4)
    core(l, TX0, TX1, [['store1', 'store2'], ['staff'], ['office1', 'office2'], ['store3', 'laundry']])
    l.room('kitchen', 'kitchen', TX0, TY0, 40, BACK); l.row('office_b', 'office', 40, 88, TY0, BACK, 10); l.row('oncall', 'oncall', 88, TX1, TY0, BACK, 5)
    l.room('canteen', 'cafe', TX0, FRONT, 52, TY1); l.room('garden_hall', 'lounge', 52, FRONT, 58.6, TY1); l.row('teaching', 'office', 58.6, TX1, FRONT, TY1, 4)
    l.room('garden', 'terrace', 0, TY1, W, D)
    return l


def ward(n, floor):
    intensive = n == 6
    l = Level(str(n), floor, 4.2)
    core(l, TX0, TX1, [['medicines', 'station_a', 'supplies'], ['clean', 'station_b'], ['station_c', 'dirty'], ['staff', 'station_d', 'consult']])
    kind, w, i = 'icu' if intensive else 'patient', 95.4 / 18, 0
    for y0, y1, inner in ((TY0, BACK, True), (FRONT, TY1, False)):
        x = TX0
        for k in range(18):
            if k == 9:
                l.room('lounge_' + 'fb'[inner], 'lounge', x, y0, x + 6.6, y1); x += 6.6
            i += 1
            r, flip = f'room{i:02}', k % 2      # bathrooms back to back, on the corridor side
            b0, b1 = (y1 - 2.5, y1) if inner else (y0, y0 + 2.5)
            bx0, bx1 = (x, x + 2.2) if flip else (x + w - 2.2, x + w)
            l.room(r, kind, x, y0, x + w, y1); l.room(r + '_bath', 'bath', bx0, b0, bx1, b1, own=r)
            head = x + w - .1 if flip else x + .1   # the bed's head is on the wall away from the bathroom
            s, out = (-1 if flip else 1), (y0 if inner else y1)
            cy, near = (y0 + 2.0 if inner else y1 - 2.0), (1 if inner else -1)
            l.thing('bed', head + s * 1.1, cy, 0 if s > 0 else 180); l.thing('monitor', head + s * .25, cy + near * .85, 0 if s > 0 else 180)
            l.thing('drip', head + s * .4, cy - near * .8); l.thing('chair', x + (w - .8 if s > 0 else .8), out + near * .8, 180 if s > 0 else 0)
            l.thing('toilet', (bx0 + bx1) / 2, (b0 + .45 if inner else b1 - .45), 90 if inner else 270); l.thing('sink', bx0 + .35 if flip else bx1 - .35, (b0 + b1) / 2, 0 if flip else 180)
            x += w
    return l


def plant():
    l = Level('12', 48.8, 4.8)
    core(l, TX0, TX1, [['plant1'], ['plant2'], ['plant3'], ['plant4']])
    l.room('air_a', 'plant', TX0, TY0, 52, BACK); l.room('air_b', 'plant', 52, TY0, TX1, BACK)
    l.room('air_c', 'plant', TX0, FRONT, 52, TY1); l.room('air_d', 'plant', 52, FRONT, TX1, TY1)
    r = Level('roof', 53.6, 3.0)
    for n, k, a, b, c, d in (('stairs_west', 'stairs', 4, CORE0, 10, CORE1), ('helipad', 'terrace', 62, 35, 88, 59), ('roof_way', 'corridor', 57, BACK, 62, CORE0)): r.room(n, k, a, b, c, d)
    for i in range(4): r.room(f'bed_lift{i + 1}', 'lift', 50 + 2.7 * i, CORE0, 52.7 + 2.7 * i, CORE0 + 3.2)
    r.room('roof_walk', 'terrace', 4, BACK, 57, CORE0)
    return [l, r]


def furnish(l):
    """Things that a kind of room always has. Headings: 0 looks along +x, 90 along +y."""
    for n, (k, x0, y0, x1, y1) in list(l.rooms.items()):
        w, d, cx, cy = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2
        if k in ('treatment', 'recovery', 'prep'):
            pass            # `settle` puts the bed in, once the doors are known
        elif k in ('theatre', 'trauma', 'cath'):
            l.thing('operating_table', cx, cy); l.thing('surgical_light', cx, cy); l.thing('monitor', cx - 1.6, cy - 1, 0); l.thing('trolley', cx + 1.9, cy + .9, 90); l.thing('cabinet', x0 + .5, cy, 0)
        elif k in ('exam', 'triage', 'ultrasound'):
            l.thing('couch', x0 + .6, cy, 90); l.thing('desk', x1 - .5, y0 + 1.2, 180); l.thing('chair', x1 - 1.3, y0 + 1.2, 0); l.thing('sink', x1 - .35, y1 - .6, 180)
        elif k in ('ct', 'mri', 'xray'): l.thing('scanner', cx, cy, 90)
        elif k in ('station', 'reception'):
            for i in range(int(w // 2.4)): l.thing('desk', x0 + 1.2 + 2.4 * i, cy - .5, 90); l.thing('chair', x0 + 1.2 + 2.4 * i, cy + .4, 270)
        elif k in ('waiting', 'lobby', 'lounge', 'cafe', 'canteen'):
            for i in range(1, int(w // 3)):
                for j in range(1, int(d // 3.4)):
                    if k == 'lobby' and (j < 2 or 10 < 3 * i < 56): continue
                    l.thing('table' if k == 'cafe' else 'seat', x0 + 3 * i, y0 + 3.4 * j, 90 if j % 2 else 270)
            l.thing('plant', x0 + .7, y1 - .7)
        elif k in ('office', 'staff', 'consult', 'control'):
            for i in range(max(1, int(w // 4))): l.thing('desk', x0 + 1.4 + 4 * i, cy, 90); l.thing('chair', x0 + 1.4 + 4 * i, cy + .9, 270)
        elif k in ('store', 'pharmacy', 'supplies', 'clean', 'medicines', 'shop', 'lab', 'laundry', 'dirty'):
            for i in range(int(w // 1.6)): l.thing('shelf', x0 + .8 + 1.6 * i, y0 + .3 if k != 'store' or i % 2 else y1 - .3, 90)
        elif k == 'toilet':
            for i in range(int((w - 1) // 1.2)): [l.thing(t, x0 + 1 + 1.2 * i, y1 - .55, 270) for t in ('toilet', 'stall')]; l.thing('basins', x0 + 1 + 1.2 * i, y0 + .36, 90)


SIZE = dict(bed=(2.1, .95), couch=(1.9, .7), monitor=(.4, .5), drip=(.3, .3), chair=(.5, .5), desk=(.7, 1.4), shelf=(.4, 1.5), seat=(.7, 1.9), table=(.8, .8), plant=(.5, .5), sink=(.45, .55),
            trolley=(.9, .5), cabinet=(.5, 1.0), operating_table=(2.0, .7), scanner=(2.4, 2.2), toilet=(.7, .45))


def spread(thing):
    """The floor that a thing takes, along the axes."""
    k, x, y, h = thing
    a, b = SIZE.get(k, (0, 0))
    if h % 180: a, b = b, a
    return x - a / 2, y - b / 2, x + a / 2, y + b / 2


def meet(a, b): return min(a[2], b[2]) - max(a[0], b[0]) > EPS and min(a[3], b[3]) - max(a[1], b[1]) > EPS


def ways_in(l, doors):
    """By room, the floor to keep clear inside its doors (a trolley's turn deep), and the wall each is in."""
    out = collections.defaultdict(list)
    for s, t, ax, q, a, w in doors:
        for n in (s, t):
            k, x0, y0, x1, y1 = l.rooms[n]
            deep = min(1.2, (x1 - x0 if ax == 'x' else y1 - y0) * .4)
            low = abs(q - (x0 if ax == 'x' else y0)) < EPS
            u, v = (q, q + deep) if low else (q - deep, q)
            out[n].append(((u, a - .15, v, a + w + .15) if ax == "x" else (a - .15, u, a + w + .15, v), ax + '-+'[not low]))
    return out


def settle(l, doors):
    """Beds with their heads to a wall that has no door, facing the way in if they can; and nothing left standing in a doorway."""
    ways = ways_in(l, doors)
    for n, (k, x0, y0, x1, y1) in l.rooms.items():
        if k not in ('treatment', 'recovery', 'prep', 'oncall'): continue
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        walls = {'x-': (x0, cy, 1, 0, 0), 'x+': (x1, cy, -1, 0, 180), 'y-': (cx, y0, 0, 1, 90), 'y+': (cx, y1, 0, -1, 270)}   # a point on it, the way off it
        doored = {side for _, side in ways[n]}
        facing = {side[0] + ('+' if side[1] == '-' else '-') for side in doored}
        best = None
        for side in sorted(walls, key=lambda v: (v in doored, v not in facing, v)):
            wx, wy, dx, dy, h = walls[side]
            half = (y1 - y0 if dx else x1 - x0) / 2
            for off in (0, half - .75, .75 - half):
                put = lambda kind, out, along, turn: (kind, wx + dx * out - dy * along + dy * off * -1, wy + dy * out + dx * along + dx * off, turn % 360)
                bed = put('bed', 1.17, 0, h)
                rest = [put('monitor', .3, a * .82, h) for a in (1, -1)], [put('drip', .4, a * .75, 0) for a in (-1, 1)], [put('chair', 1.8, a * 1.0, h + 90 * -a) for a in (1, -1)]
                inside = lambda t: (lambda b: b[0] > x0 + .04 and b[1] > y0 + .04 and b[2] < x1 - .04 and b[3] < y1 - .04)(spread(t))
                free = lambda t: inside(t) and not any(meet(spread(t), w) for w, _ in ways[n])
                if side in doored or not free(bed): continue
                got = [bed]
                for options in rest if k != 'oncall' else ():
                    got += [t for t in options if free(t) and not any(meet(spread(t), spread(o)) for o in got)][:1]
                if best is None or len(got) > len(best): best = got
            if best and len(best) == 4: break
        assert best, ('no place for a bed', n, x1 - x0, y1 - y0, ways[n])
        l.things += [(k, round(x, 2), round(y, 2), h) for k, x, y, h in best]
    def clear(t):
        return not any(meet(spread(t), w) for n in ways for w, _ in ways[n])
    def within(t):
        """The rooms it stands in: a bathroom is a room in a room."""
        return [n for n, r in l.rooms.items() if r[1] < t[1] < r[3] and r[2] < t[2] < r[4]]
    stuck, l.things = [t for t in l.things if not clear(t)], [t for t in l.things if clear(t)]
    lost = collections.Counter()
    for t in stuck:
        # Along its wall to the nearest free place, or it isn't there.
        k, x, y, h = t
        home = within(t)
        for step in sorted((i * .1 for i in range(-30, 31)), key=abs):
            u = (k, x, round(y + step, 2), h) if h % 180 == 0 else (k, round(x + step, 2), y, h)
            b = spread(u)
            inside = all(b[0] > l.rooms[n][1] and b[1] > l.rooms[n][2] and b[2] < l.rooms[n][3] and b[3] < l.rooms[n][4] for n in home)
            if home and inside and within(u) == home and clear(u) and not any(meet(b, spread(o)) for o in l.things): l.things.append(u); break
        else: lost[k] += 1
    assert not lost.keys() & {'bed', 'operating_table', 'scanner', 'toilet', 'sink', 'couch'}, ('no place for', lost)
    return dict(lost)


def join(l):
    """Walls along every edge between two rooms that aren't open to each other, with gaps for doors; windows on the outside."""
    R = {n: r for n, r in l.rooms.items() if r[0] != 'bath'}
    baths = {n: r for n, r in l.rooms.items() if r[0] == 'bath'}
    edges = collections.defaultdict(list)       # (axis, position) -> cuts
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
        # a T junction can end on this line from a neighbour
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
    best, extra = {}, []
    for (ax, p, s, t), spans in shared.items():
        for a, b in spans:
            for me, other in ((s, t), (t, s)):
                if not me or not other: continue
                k = kind(me)
                if k in OPEN or k in OUTSIDE or k in ('shaft', 'void'): continue
                if me in l.own: ok = other == l.own[me]
                else: ok = kind(other) in OPEN
                if not ok: continue
                # wide halls first, then the longest edge; the front lifts open to the front hall, stairs to the back
                score = (b - a) + (100 if other.endswith(('hall_back', 'hall_front')) and k in ('stairs', 'lift') else 0)
                if me not in best or score > best[me][0]: best[me] = (score, ax, p, a, b, me, other)
            if (kind(s) in OUTSIDE) != (kind(t) in OUTSIDE) and s and t and {kind(s), kind(t)} & OPEN: extra.append((ax, p, a, b, s, t))
    made = collections.defaultdict(list)
    for _, ax, p, a, b, me, other in best.values():
        w = min(WIDE.get(kind(me), 1.0), b - a - .3)
        assert w > .7, ('no space for a door', me, a, b)
        c = (a + b) / 2
        if kind(me) in ('patient', 'icu'):            # beside the bathroom, not behind it
            bx = l.rooms[me + '_bath']; r = l.rooms[me]; c = (r[1] + bx[1]) / 2 if bx[1] > r[1] + EPS else (bx[3] + r[3]) / 2
        made[ax, p].append((c - w / 2, c + w / 2)); doors.append((me, other, ax, p, c - w / 2, w))
    for ax, p, a, b, s, t in extra:
        w = 3.0 if b - a > 6 else 1.8
        for c in ([a + (b - a) * f for f in (.42, .58)] if b - a > 40 else [(a + b) / 2]):
            made[ax, p].append((c - w / 2, c + w / 2)); doors.append((s, t, ax, p, c - w / 2, w))
    for (ax, p, s, t), spans in shared.items():
        ks, kt = kind(s), kind(t)
        for a, b in spans:
            if ks in OPEN and kt in OPEN:
                links.append((s, t, ax, p, (a + b) / 2)); continue
            if {ks, kt} <= OUTSIDE | {'outside'}:
                if {ks, kt} == {'terrace', 'outside'} and l.name != 'roof': walls.append((ax, p, a, b, 1.1, .2))
                continue
            outer = ks in OUTSIDE | {'outside'} or kt in OUTSIDE | {'outside'}
            cut = sorted(g for g in made[ax, p] if g[0] > a - EPS and g[1] < b + EPS)
            u = a
            for g0, g1 in cut + [(b, b)]:
                if g0 > u + EPS:
                    inner = kt if ks == 'void' else ks
                    if 'void' in (ks, kt) and inner in OPEN: walls.append((ax, p, u, g0, 1.1, .08))   # a balustrade
                    else: walls.append((ax, p, u, g0, l.h - .3, .3 if outer else .14))
                    ins = ks if kt in OUTSIDE | {'outside'} else kt
                    if 'void' in (ks, kt) and inner == 'office':       # they look down into the hall
                        n = int((g0 - u) // 3.0)
                        for i in range(n): windows.append((ax, p, u + (g0 - u) / n * (i + .5), 2.2, .9, 1.8))
                    if outer and ins not in ('stairs', 'lift', 'shaft', 'plant', 'theatre', 'mri', 'ct', 'xray', 'toilet', 'cath', 'closet', 'store', 'trauma'):
                        glass = ins in OPEN | {'gym', 'void'}
                        n = int((g0 - u) // (3.0 if glass else 3.4)) or (1 if g0 - u > 2.2 else 0)
                        for i in range(n):
                            step = (g0 - u) / n
                            windows.append((ax, p, u + step * (i + .5), 2.7 if glass and step > 2.9 else min(2.0, step - .5), .1 if glass else .9, l.h - .9 if glass else 1.8))
                u = g1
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
    lost = [n for l in levels for n, r in l.rooms.items() if n not in seen and r[0] not in ('shaft', 'void')]
    assert not lost, ('nobody can reach', lost[:20], len(lost))


def look(l, ax, q, a, b, t):
    """What the outside is faced with: brick below, then terracotta and pale panels either side of a glass bay."""
    if t < .2: return ''
    if not l.name.isdigit(): return ' look=panel'
    n, m = int(l.name), (a + b) / 2 if ax == 'y' else q
    if n <= 4: return ' look=stone' if n == 1 and ax == 'y' and q > 70 else ' look=brick'
    if n == 12: return ' look=panel'
    return ' look=terracotta' if m < 51 or 58 < m < 74 else ' look=panel'


def write(path, levels, joined):
    with open(path, 'w') as f:
        p = lambda *a: print(*a, file=f)
        p('# Made by tools/world/hospital.py. The outline is from OpenStreetMap, (c) OpenStreetMap contributors, ODbL 1.0.')
        p('place Hospital')
        g = lambda v: f'{round(v, 2):g}'
        xy = lambda ax, q, v: f'{g(q)},{g(v)}' if ax == 'x' else f'{g(v)},{g(q)}'
        for i, (l, (walls, doors, windows, links)) in enumerate(zip(levels, joined)):
            p(f'level {l.name} floor={g(l.floor)} h={g(l.h)}')
            for n, (k, x0, y0, x1, y1) in l.rooms.items(): p(f'room {n} {g(x0)},{g(y0)} {g(x1)},{g(y0)} {g(x1)},{g(y1)} {g(x0)},{g(y1)} kind={k} group=hospital')
            for ax, q, a, b, h, t in walls: p(f'wall {xy(ax, q, a)} {xy(ax, q, b)} h={g(h)} t={g(t)}' + look(l, ax, q, a, b, t))
            for j, (s, t, ax, q, a, w) in enumerate(doors): p(f'door {l.name}.door{j + 1} rooms={s},{t} hinge={xy(ax, q, a)} width={g(w)} heading={90 if ax == "x" else 0}')
            for ax, q, c, w, sill, h in windows: p(f'window {xy(ax, q, c)} width={g(w)} heading={90 if ax == "x" else 0} sill={g(sill)} h={g(h)}')
            for s, t, ax, q, c in links: p(f'link rooms={s},{t} at={xy(ax, q, c)}')
            for j, (k, x, y, h) in enumerate(l.things): p(f'thing {l.name}.{k}{j + 1} kind={k} at={g(x)},{g(y)} heading={h}')
            if i + 1 < len(levels):
                for n, r in l.rooms.items():
                    m = f'{levels[i + 1].name}.{n.split(".", 1)[1]}'
                    if r[0] in ('stairs', 'lift') and m in levels[i + 1].rooms: p(f'link rooms={n},{m} at={g((r[1] + r[3]) / 2)},{g((r[2] + r[4]) / 2)} kind={r[0]}')


def draw(folder, levels, joined):
    from PIL import Image, ImageDraw
    col = dict(corridor=(238, 234, 222), station=(250, 214, 150), lobby=(236, 205, 160), waiting=(214, 226, 190), cafe=(230, 190, 170), lift=(120, 130, 220), stairs=(170, 120, 200),
               treatment=(180, 215, 235), patient=(180, 215, 235), icu=(150, 200, 235), trauma=(240, 150, 140), theatre=(130, 210, 190), cath=(130, 210, 190), terrace=(170, 205, 140), void=(60, 60, 70))
    for l, (walls, doors, windows, links) in zip(levels, joined):
        s = 11; im = Image.new('RGB', (int(140 * s), int(100 * s)), 'white'); d = ImageDraw.Draw(im); X = lambda x: (x + 24) * s; Y = lambda y: (y + 2) * s
        for n, (k, x0, y0, x1, y1) in l.rooms.items(): d.rectangle([X(x0), Y(y0), X(x1), Y(y1)], fill=col.get(k, (225, 225, 228)))
        P = lambda ax, q, v: (X(q), Y(v)) if ax == 'x' else (X(v), Y(q))
        for ax, q, a, b, h, t in walls: d.line([P(ax, q, a), P(ax, q, b)], fill=(40, 40, 45), width=3 if t > .2 else 2)
        for ax, q, c, w, sill, h in windows: d.line([P(ax, q, c - w / 2), P(ax, q, c + w / 2)], fill=(60, 150, 255), width=3)
        for k, x, y, h in l.things: d.ellipse([X(x) - 3, Y(y) - 3, X(x) + 3, Y(y) + 3], fill=(200, 60, 40) if k in ('bed', 'operating_table') else (90, 90, 100))
        for n, (k, x0, y0, x1, y1) in l.rooms.items():
            if x1 - x0 > 5: d.text((X(x0) + 4, Y((y0 + y1) / 2) - 5), n.split('.', 1)[1], fill=(0, 0, 0))
        im.save(os.path.join(folder, f'level_{l.name}.png'))


if __name__ == '__main__':
    levels = [emergency(), imaging(), surgery(), heart(), garden()] + [ward(n, 23.6 + 4.2 * (n - 6)) for n in range(6, 12)] + plant()
    for l in levels: furnish(l)
    joined = [join(l) for l in levels]
    print('taken out of doorways:', [settle(l, j[1]) for l, j in zip(levels, joined)])
    check(levels, joined)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../assets/world/hospital.txt')
    write(out, levels, joined)
    count = collections.Counter(r[0] for l in levels for r in l.rooms.values())
    area = sum((r[3] - r[1]) * (r[4] - r[2]) for l in levels for r in l.rooms.values() if r[0] not in OUTSIDE | {'void', 'bath'})
    print(sum(count.values()), 'rooms', sum(len(j[1]) for j in joined), 'doors', sum(len(j[0]) for j in joined), 'walls', sum(len(l.things) for l in levels), 'things', round(area), 'm2')
    print({k: count[k] for k in ('treatment', 'trauma', 'theatre', 'cath', 'patient', 'icu', 'recovery', 'exam')})
    if '--draw' in sys.argv: draw(sys.argv[sys.argv.index('--draw') + 1], levels, joined)
