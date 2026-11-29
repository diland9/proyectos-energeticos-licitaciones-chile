"""Convierte TopoJSON (BCN, vía paquete react-chile-map, licencia MIT) a GeoDataFrame."""
import json
import geopandas as gpd
from shapely.geometry import shape


def decode(topo):
    sx, sy = topo["transform"]["scale"]; tx, ty = topo["transform"]["translate"]
    arcs = []
    for a in topo["arcs"]:
        x = y = 0; pts = []
        for dx, dy in a:
            x += dx; y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def arc(i):
        return arcs[i] if i >= 0 else arcs[~i][::-1]

    def ring(idx):
        pts = []
        for i in idx:
            a = arc(i)
            pts.extend(a if not pts else a[1:])
        return pts

    feats = []
    for name, obj in topo["objects"].items():
        for g in obj["geometries"]:
            t = g["type"]
            if t == "Polygon":
                coords = [ring(r) for r in g["arcs"]]
            elif t == "MultiPolygon":
                coords = [[ring(r) for r in p] for p in g["arcs"]]
            else:
                continue
            feats.append(dict(type="Feature", properties=g.get("properties", {}) | {"_id": g.get("id")},
                              geometry=dict(type=t, coordinates=coords)))
    return gpd.GeoDataFrame.from_features(feats, crs="EPSG:4326")


if __name__ == "__main__":
    import sys, glob, pandas as pd
    src = sys.argv[1]; out = sys.argv[2]
    reg = decode(json.load(open(f"{src}/regiones.json")))
    reg.to_file(f"{out}/regiones.geojson", driver="GeoJSON")
    com = pd.concat([decode(json.load(open(f))) for f in sorted(glob.glob(f"{src}/comunas-*.json"))])
    com = gpd.GeoDataFrame(com, crs="EPSG:4326")
    com.to_file(f"{out}/comunas.geojson", driver="GeoJSON")
    print(reg.head(3).drop(columns="geometry")); print(com.head(3).drop(columns="geometry")); print(len(reg), len(com))
