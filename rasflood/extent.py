"""Flood-extent scoring: F-index, hit rate and false-alarm ratio of a depth raster against a water mask."""
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling

from .geom import polygon_mask


def depth_on_grid(depth_path, ref):
    """Depth raster resampled (nearest) onto the grid of an open rasterio dataset `ref`. NoData -> -9999."""
    out = np.full((ref.height, ref.width), -9999, "float32")
    with rasterio.open(depth_path) as d:
        reproject(d.read(1), out, src_transform=d.transform, src_crs=d.crs, src_nodata=d.nodata,
                  dst_transform=ref.transform, dst_crs=ref.crs, dst_nodata=-9999,
                  resampling=Resampling.nearest)
    return out


def f_index(depth_path, water_path, domain_shp=None, threshold=0.3, water_band=1, clear_band=None):
    """Score a modelled depth map against an observed water mask.

    water_path: raster where water == 1 (band `water_band`). If `clear_band` is given, only pixels
    where that band == 1 are scored (cloud-free). If the mask has no clear band, all pixels count.
    domain_shp: optional polygon .shp in the mask's CRS; only pixels inside are scored.
    Returns F = A/(A+B+C), hit rate H = A/(A+C), false-alarm ratio FAR = B/(A+B) and areas in km².
    """
    with rasterio.open(water_path) as w:
        water = w.read(water_band) == 1
        valid = w.read(clear_band) == 1 if clear_band else np.ones_like(water)
        if domain_shp:
            valid &= polygon_mask(domain_shp, w.shape, w.transform)
        wet = depth_on_grid(depth_path, w) > threshold
        cell_km2 = abs(w.res[0] * w.res[1]) / 1e6
    a = int((wet & water & valid).sum())
    b = int((wet & ~water & valid).sum())
    c = int((~wet & water & valid).sum())
    return {"F": round(a / (a + b + c), 3), "H": round(a / (a + c), 3), "FAR": round(b / (a + b), 3),
            "model_wet_km2": round((wet & valid).sum() * cell_km2, 1),
            "observed_km2": round((water & valid).sum() * cell_km2, 1)}
