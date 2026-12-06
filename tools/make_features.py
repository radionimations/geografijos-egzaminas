"""Pull the exam's seas, gulfs, straits, islands and peninsulas out of Natural Earth.

  python make_features.py <natural earth dir> <out.js>

Seas, gulfs and straits come from ne_10m_geography_marine_polys. Islands and
peninsulas are real coastline from ne_10m_land and ne_10m_minor_islands, cut
by the outlines in ne_10m_geography_regions_polys, or by a box for the islands.
The Apennine peninsula has no outline in Natural Earth, so it is Italy south of
a line from Genoa to Rimini, and the Strait of Gibraltar is drawn by hand
because the data only has slivers of it. Everything is clipped to the map frame in
make_map.py and simplified so the page stays small.
"""

import json
import sys
from pathlib import Path

import shapefile
from shapely.geometry import Polygon, MultiPolygon, box, shape as to_shape
from shapely.ops import polylabel, transform, unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_map import XMIN, XMAX, YMIN, YMAX, forward, inverse

# ##### the exam list #####

SEAS = [
    ("Barents Sea", "Barenco", "Barenco jūra", ["Barents Sea"]),
    ("White Sea", "Baltoji", "Baltoji jūra", ["White Sea"]),
    ("Baltic Sea", "Baltijos", "Baltijos jūra", ["Baltic Sea", "Gulf of Riga", "Mecklenburger Bucht", "Øresund", ""]),
    ("Norwegian Sea", "Norvegų", "Norvegų jūra", ["Norwegian Sea", "Vestfjorden", "Trondheimsfjorden"]),
    ("North Sea", "Šiaurės", "Šiaurės jūra", ["North Sea", "Waddenzee"]),
    ("Mediterranean Sea", "Viduržemio", "Viduržemio jūra",
     ["Mediterranean Sea", "Balearic Sea", "Alboran Sea", "Ligurian Sea", "Golfe du Lion", "Gulf of Sidra", "Gulf of Gabès"]),
    ("Tyrrhenian Sea", "Tirėnų", "Tirėnų jūra", ["Tyrrhenian Sea"]),
    ("Adriatic Sea", "Adrijos", "Adrijos jūra", ["Adriatic Sea"]),
    ("Ionian Sea", "Jonijos", "Jonijos jūra", ["Ionian Sea"]),
    ("Aegean Sea", "Egėjo", "Egėjo jūra", ["Aegean Sea", "Sea of Crete"]),
    ("Black Sea", "Juodoji", "Juodoji jūra", ["Black Sea"]),
]

STRAITS = [
    ("Gulf of Bothnia", "Botnijos įl.", "Botnijos įlanka", ["Gulf of Bothnia"]),
    ("Gulf of Finland", "Suomių įl.", "Suomių įlanka", ["Gulf of Finland"]),
    ("Kattegat", "Kategato sąs.", "Kategato sąsiauris", ["Kattegat"]),
    ("Skagerrak", "Skagerako sąs.", "Skagerako sąsiauris", ["Skagerrak"]),
    ("English Channel", "La Manšo sąs.", "La Manšo sąsiauris", ["English Channel"]),
    ("Bay of Biscay", "Biskajos įl.", "Biskajos įlanka", ["Bay of Biscay"]),
    ("Strait of Gibraltar", "Gibraltaro sąs.", "Gibraltaro sąsiauris", []),
    ("Dardanelles", "Dardanelų sąs.", "Dardanelų sąsiauris", ["Dardanelles"]),
    ("Bosporus", "Bosforo sąs.", "Bosforo sąsiauris", ["Bosporus"]),
]

HAND_DRAWN = {
    "Strait of Gibraltar": [(-6.03, 36.18), (-5.75, 36.05), (-5.60, 36.01), (-5.44, 36.06), (-5.35, 36.11),
                            (-5.28, 35.90), (-5.37, 35.89), (-5.52, 35.86), (-5.81, 35.79), (-5.93, 35.78)],
}

APENNINE_CUT = [(7.6, 43.6), (8.7, 44.45), (10.2, 44.55), (11.6, 44.35), (12.5, 44.1), (13.5, 44.2),
                (19.0, 41.5), (19.0, 36.6), (7.6, 36.6)]

LANDS = [
    ("Kola Peninsula", "Kolos", "Kolos pusiasalis", ("region", "KOLA PENINSULA")),
    ("Scandinavian Peninsula", "Skandinavijos", "Skandinavijos pusiasalis", ("region", "SCANDINAVIA")),
    ("Iceland", "Islandija", "Islandija", ("box", (-25, 63, -13, 67))),
    ("Faroe Islands", "Farerai", "Farerai", ("box", (-7.8, 61.3, -6.2, 62.5))),
    ("Shetland", "Šetlandas", "Šetlandas", ("box", (-2.2, 59.8, -0.6, 61.0))),
    ("Jutland", "Jutlandijos", "Jutlandijos pusiasalis", ("region", "JUTLAND")),
    ("Great Britain", "Britanija", "Britanija", ("largest", (-6.5, 49.8, 2.0, 58.8))),
    ("Ireland", "Airija", "Airija", ("largest", (-10.7, 51.3, -5.3, 55.5))),
    ("Brittany", "Bretanės", "Bretanės pusiasalis", ("region", "Bretagne")),
    ("Iberian Peninsula", "Pirėnų", "Pirėnų pusiasalis", ("region", "PENÍNSULA IBÉRICA")),
    ("Corsica", "Korsika", "Korsika", ("largest", (8.4, 41.3, 9.7, 43.1))),
    ("Sardinia", "Sardinija", "Sardinija", ("largest", (8.0, 38.8, 9.9, 41.4))),
    ("Apennine Peninsula", "Apeninų", "Apeninų pusiasalis", ("cut", APENNINE_CUT)),
    ("Sicily", "Sicilija", "Sicilija", ("largest", (12.3, 36.6, 15.7, 38.4))),
    ("Malta", "Malta", "Malta", ("box", (14.1, 35.7, 14.7, 36.15))),
    ("Balkan Peninsula", "Balkanų", "Balkanų pusiasalis", ("region", "BALKAN PEN.")),
    ("Peloponnese", "Pelonopeso", "Pelonopeso pusiasalis", ("region", "Pelopónnisos")),
    ("Crete", "Kreta", "Kreta", ("largest", (23.4, 34.8, 26.4, 35.8))),
    ("Crimea", "Krymo", "Krymo pusiasalis", ("region", "CRIMEA")),
]

# ##### geometry #####

FRAME = box(XMIN, YMIN, XMAX, YMAX)


def to_km(geom):
    return transform(lambda lon, lat, z=None: tuple(map(float, forward(lat, lon))), geom)


def records(ne, name):
    sf = shapefile.Reader(str(ne / name / name))
    fields = [f[0].lower() for f in sf.fields[1:]]
    for sr in sf.iterShapeRecords():
        yield dict(zip(fields, sr.record)), to_shape(sr.shape.__geo_interface__).buffer(0)


def polys(geom):
    if geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    return [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]


def finish(name, name_lt, prompt_lt, geom_ll, tol_km, min_area_km2):
    km = to_km(geom_ll).intersection(FRAME)
    km = km.simplify(tol_km, preserve_topology=True)
    parts = [p for p in polys(km) if p.area >= min_area_km2]
    if not parts:
        print(f"  !! {name}: nothing left")
        return None
    parts.sort(key=lambda p: p.area, reverse=True)
    label = polylabel(parts[0], tolerance=2)

    def ll(ring):
        out = []
        for x, y in ring.coords[:-1]:
            lat, lon = inverse(x, y)
            out.append([round(float(lat), 3), round(float(lon), 3)])
        return out

    shapes = [[ll(p.exterior)] + [ll(h) for h in p.interiors if Polygon(h).area >= min_area_km2] for p in parts]
    lat, lon = inverse(label.x, label.y)
    n = sum(len(r) for s in shapes for r in s)
    area = sum(p.area for p in parts)
    print(f"  {name:24s} {len(shapes):3d} parts {n:5d} pts  {area:12,.0f} km2")
    return {"name": name, "nameLt": name_lt, "promptLt": prompt_lt,
            "label": [round(float(lat), 3), round(float(lon), 3)], "polys": shapes}


def marine(ne, items):
    found = {}
    for d, g in records(ne, "ne_10m_geography_marine_polys"):
        nm = d.get("name") or ""
        if nm == "" and not (9 < g.centroid.x < 12 and 54 < g.centroid.y < 57):
            continue
        found.setdefault(nm, []).append(g)
    out = []
    for name, lt, prompt, names in items:
        geoms = [g for n in names for g in found.get(n, [])]
        if name in HAND_DRAWN:
            geoms.append(Polygon(HAND_DRAWN[name]))
        missing = [n for n in names if n not in found]
        if missing:
            print(f"  .. {name}: not in the data: {missing}")
        f = finish(name, lt, prompt, unary_union(geoms), 3.0, 30.0)
        if f:
            out.append(f)
    return out


def lands(ne):
    land = [g for _, g in records(ne, "ne_10m_land")] + [g for _, g in records(ne, "ne_10m_minor_islands")]
    europe = box(-30, 33, 70, 82)
    land = unary_union([g.intersection(europe) for g in land if g.intersects(europe)])
    land_parts = polys(land)
    regions = {}
    for d, g in records(ne, "ne_10m_geography_regions_polys"):
        regions.setdefault(d.get("name"), g)
    out = []
    for name, lt, prompt, (how, arg) in LANDS:
        min_area = 8.0
        if how == "region":
            geom = land.intersection(regions[arg])
            min_area = 150.0
        elif how == "box":
            geom = land.intersection(box(*arg))
            min_area = 2.0
        elif how == "largest":
            inside = [p for p in land_parts if box(*arg).contains(p.representative_point())]
            geom = max(inside, key=lambda p: p.area)
        elif how == "cut":
            cut = Polygon(arg)
            rome = Polygon([(12.4, 41.8), (12.6, 41.8), (12.6, 42.0), (12.4, 42.0)])
            mainland = max((p for p in land_parts if p.intersects(rome)), key=lambda p: p.area)
            geom = mainland.intersection(cut)
            min_area = 150.0
        f = finish(name, lt, prompt, geom, 1.5, min_area)
        if f:
            out.append(f)
    return out


def main():
    ne = Path(sys.argv[1])
    out = Path(sys.argv[2])
    print("seas")
    seas = marine(ne, SEAS)
    print("gulfs and straits")
    straits = marine(ne, STRAITS)
    print("islands and peninsulas")
    land = lands(ne)
    js = "// Generated by tools/make_features.py from Natural Earth 10m (public domain).\n"
    js += "const SEAS = " + json.dumps(seas, ensure_ascii=False, separators=(",", ":")) + ";\n"
    js += "const STRAITS = " + json.dumps(straits, ensure_ascii=False, separators=(",", ":")) + ";\n"
    js += "const LANDS = " + json.dumps(land, ensure_ascii=False, separators=(",", ":")) + ";\n"
    out.write_text(js, encoding="utf-8")
    print(f"wrote {out}: {len(seas)} seas, {len(straits)} gulfs/straits, {len(land)} islands/peninsulas, {out.stat().st_size} bytes")


if __name__ == "__main__":
    main()
