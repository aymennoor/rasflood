"""Split modelled water into patches connected to the river channel and isolated patches."""
import numpy as np
import rasterio
from scipy import ndimage


def connectivity(depth_path, channel_path, threshold=0.3, touch=False):
    """Connected and isolated water in a depth raster.

    channel_path: raster on the same grid, channel == 1 (e.g. the JRC mask used for the channel cut).
    Patches are 4-connected, as in GDAL Polygonize. With touch=True a patch that only borders the
    channel counts as connected (as QGIS 'intersects' would); with touch=False it must overlap it.
    """
    with rasterio.open(depth_path) as d, rasterio.open(channel_path) as c:
        if d.transform != c.transform or d.shape != c.shape:
            raise ValueError("Depth and channel rasters must share the same grid.")
        wet = d.read(1) > threshold
        channel = c.read(1) == 1
        cell_km2 = abs(d.res[0] * d.res[1]) / 1e6
    if touch:
        channel = ndimage.binary_dilation(channel)
    labels, n = ndimage.label(wet)
    touching = np.unique(labels[channel & wet])
    touching = touching[touching > 0]
    connected = np.isin(labels, touching) & wet
    return {"wet_km2": round(wet.sum() * cell_km2, 1),
            "connected_km2": round(connected.sum() * cell_km2, 1),
            "isolated_km2": round((wet & ~connected).sum() * cell_km2, 1),
            "isolated_patches": int(n - len(touching))}
