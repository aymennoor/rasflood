"""People living on flooded land, from a WorldPop (geographic) grid and a projected depth raster."""
import numpy as np
import rasterio
from pyproj import CRS, Transformer
from rasterio.transform import from_origin

from .geom import read_polygons
from rasterio.features import geometry_mask

EARTH_R = 6371008.8


def _subgrid(polygons, step):
    xs = [p[0] for g in polygons for ring in _rings(g) for p in ring]
    ys = [p[1] for g in polygons for ring in _rings(g) for p in ring]
    x0, y1 = np.floor(min(xs)) - step, np.ceil(max(ys)) + step
    w, h = int((max(xs) - x0) / step) + 2, int((y1 - min(ys)) / step) + 2
    inside = ~geometry_mask(polygons, out_shape=(h, w), transform=from_origin(x0, y1, step, step))
    cx = x0 + (np.arange(w) + 0.5) * step
    cy = y1 - (np.arange(h) + 0.5) * step
    X, Y = np.meshgrid(cx, cy)
    return X[inside], Y[inside]


def _rings(g):
    if g["type"] == "Polygon":
        return g["coordinates"]
    return [r for poly in g["coordinates"] for r in poly]


def people_exposed(zone_shp, pop_path, depth_paths, zone_crs, threshold=0.3, step=3.0):
    """Population of a zone and of the wet part of the zone for each depth raster.

    zone_shp: polygon .shp in a projected CRS (zone_crs, e.g. 'EPSG:32643').
    pop_path: WorldPop count raster in geographic coordinates; each count is divided by the true
    area of its cell to give a density, so the cell size never has to be assumed.
    The zone is sampled on a `step`-metre grid. Returns zone totals and, per depth raster,
    the wet area, the people on it and their mean density.
    """
    X, Y = _subgrid(read_polygons(zone_shp), step)
    cell = step * step
    with rasterio.open(pop_path) as p:
        pop = p.read(1).astype(float)
        pop[(pop < 0) | (pop == p.nodata)] = 0
        lon, lat = Transformer.from_crs(CRS(zone_crs), p.crs, always_xy=True).transform(X, Y)
        rows, cols = rasterio.transform.rowcol(p.transform, lon, lat)
        rows, cols = np.asarray(rows), np.asarray(cols)
        dlon, dlat = abs(p.res[0]), abs(p.res[1])
        lat_c = p.transform.f - (rows + 0.5) * dlat
        pix_area = np.radians(dlon) * EARTH_R * np.cos(np.radians(lat_c)) * np.radians(dlat) * EARTH_R
        density = pop[rows, cols] / pix_area
    out = {"zone_km2": round(X.size * cell / 1e6, 4), "zone_people": round(density.sum() * cell)}
    for path in depth_paths:
        with rasterio.open(path) as d:
            r, c = rasterio.transform.rowcol(d.transform, X, Y)
            wet = d.read(1)[np.asarray(r), np.asarray(c)] > threshold
        area = wet.sum() * cell
        out[path] = {"wet_km2": round(area / 1e6, 4), "people": round(density[wet].sum() * cell),
                     "density_per_km2": round(density[wet].mean() * 1e6) if wet.any() else 0}
    return out
