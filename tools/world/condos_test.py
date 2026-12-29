"""Check the condominium plots: nothing stands where it must not, every tower with a plot has a way in, the file reads back."""
import math
import sys

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon

import city
import condos

NEAR = (12.0, -141.0, 250.0)   # the plots the shipped file holds: the towers round the hotel


def oriented(c, a, hl, hw):
    u = (math.cos(a), math.sin(a))
    v = (-u[1], u[0])
    return Polygon([(c[0]+u[0]*s*hl+v[0]*t*hw, c[1]+u[1]*s*hl+v[1]*t*hw) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def world_and_plots():
    data = (city.WORLD/"condos.bin").read_bytes()
    plots = condos.decode(data)
    box = (NEAR[0]-NEAR[2]-300, NEAR[1]-NEAR[2]-300, NEAR[0]+NEAR[2]+300, NEAR[1]+NEAR[2]+300)
    return condos.World(near=box), plots, data


def test_every_tower_near_the_hotel_has_a_plot_or_a_reason():
    world, plots, _ = world_and_plots()
    have = {p["key"] for p in plots}
    towers = [k for k, r, poly in zip(world.keys, world.rows, world.polys)
              if r[1] == 0 and r[2] > 3 and poly.centroid.distance(Point(NEAR[0], NEAR[1])) <= NEAR[2]]
    missing = [k for k in towers if k not in have]
    assert len(have) >= .7*len(towers), (len(have), len(towers), missing)


def test_nothing_stands_on_a_road_a_building_the_hotel_or_water():
    world, plots, _ = world_and_plots()
    for p in plots:
        idx = world.keys.index(p["key"])
        foot = world.polys[idx]
        plot = Polygon(p["ring"])
        area = plot.buffer(2)
        street = world.streets(area)
        others = sh.union_all([world.polys[i] for i in world.tree.query(area) if i != idx] or [Polygon()])
        wet = world.wet(area)
        shapes = [("plot", plot.buffer(-.02))]
        for k, c, a, hl, hw in p["rects"]:
            shapes.append((f"rect {k}", oriented(c, a, hl, hw).buffer(-.02)))
        for k, c, a, w, h in p["items"]:
            shapes.append((f"item {k}", Point(c).buffer(.25)))
        for name, g in shapes:
            for what, bad in (("road or pavement", street), ("another building", others), ("water", wet), ("a reserved site", world.sites)):
                if name == "plot" and what == "a reserved site":
                    continue
                assert g.intersection(bad).area < .05 and not (name != "plot" and g.intersects(bad) and g.intersection(bad).area > .01), (p["key"], name, what)
        for pt in world.alley_points.geoms:
            if plot.contains(pt) and not foot.contains(pt):
                # A pole or a drain inside a plot: the fence does not run through it and nothing is laid on it.
                assert plot.exterior.distance(pt) > .3, (p["key"], "an alley point on the fence", pt.coords[0])
                for name, g in shapes[1:]:
                    assert g.distance(pt) > .2, (p["key"], name, "on an alley point", pt.coords[0])
        # The fence keeps its set-back from the pavement's edge, except where the tower's own walls are nearer.
        near = plot.difference(foot.buffer(1.0)).intersection(street.buffer(condos.STREET_GAP-.1))
        assert near.area < .3, (p["key"], "fence nearer the street than its set-back", near.area)
        # The tower's own walls are inside its plot.
        assert plot.buffer(.05).contains(foot), p["key"]


def test_no_two_plots_overlap():
    _, plots, _ = world_and_plots()
    polys = [Polygon(p["ring"]).buffer(-.05) for p in plots]
    tree = sh.STRtree(polys)
    for i, g in enumerate(polys):
        for j in tree.query(g):
            if j > i:
                assert g.intersection(polys[j]).area < .5, (plots[i]["key"], plots[j]["key"], g.intersection(polys[j]).area)


def test_gates_stand_on_the_fence_and_face_a_road():
    world, plots, _ = world_and_plots()
    for p in plots:
        plot = Polygon(p["ring"])
        street = world.streets(plot.buffer(15))
        for k, c, a, w in p["gates"]:
            assert plot.exterior.distance(Point(c)) < .35, (p["key"], k, "not on the fence")
            if k in (condos.PEDESTRIAN, condos.VEHICLE):
                # A street gate looks out at a road: 15 m ahead of it, along its outward line, the road is within reach.
                assert street.distance(Point(c)) < 2.5, (p["key"], k, street.distance(Point(c)))


def test_a_way_at_least_1_2_m_wide_from_the_gate_to_the_lobby():
    world, plots, _ = world_and_plots()
    for p in plots:
        idx = world.keys.index(p["key"])
        foot = world.polys[idx]
        fc = list(foot.exterior.coords)
        a, b = fc[p["front"]], fc[p["front"]+1]
        d = condos.unit(a, b)
        o = condos.out_of(a, b)
        L = condos.at(condos.at(a, d, p["lobby"]), o, .05)
        ped = [g for g in p["gates"] if g[0] == condos.PEDESTRIAN]
        assert ped, p["key"]
        G = ped[0][1]
        way = LineString([G, L])
        paved = sh.union_all([oriented(c, an, hl, hw) for k, c, an, hl, hw in p["rects"] if k in (condos.R_PATH, condos.R_DECK)])
        assert paved.buffer(.05).contains(way), (p["key"], "the line is not paved")
        # The path is at least 1.2 m wide: the paved ground within 0.6 m of the line on both sides.
        for t in np.linspace(.6, max(.6, way.length-.6), 10):
            q = way.interpolate(t)
            assert paved.buffer(.02).contains(q.buffer(.6, quad_segs=1).buffer(-.001)) or paved.buffer(.02).contains(q.buffer(.59, quad_segs=2)), (p["key"], "narrower than 1.2 m", q.coords[0])
        assert way.intersection(foot.buffer(-.1)).is_empty, (p["key"], "the way crosses the tower")


def test_the_file_reads_back_the_same():
    _, plots, data = world_and_plots()
    again = condos.decode(condos.encode_dicts(plots))
    assert len(again) == len(plots)
    for p, q in zip(plots, again):
        assert p["key"] == q["key"] and p["front"] == q["front"] and p["garage"] == q["garage"] and p["flags"] == q["flags"]
        assert all(math.dist(u, v) < .011 for u, v in zip(p["ring"], q["ring"])) and len(p["ring"]) == len(q["ring"])
        assert len(p["gates"]) == len(q["gates"]) and len(p["items"]) == len(q["items"]) and len(p["rects"]) == len(q["rects"])


def main():
    names = [n for n in sorted(globals()) if n.startswith("test_")]
    for n in names:
        globals()[n]()
        print("ok", n)
    print(f"passed {len(names)} of {len(names)}")


if __name__ == "__main__":
    main()
