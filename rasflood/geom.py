"""Small geometry helpers that need only pyshp and rasterio (no GDAL command-line tools)."""
import shapefile
from rasterio.features import geometry_mask


def read_polygons(shp_path):
    """Geometries of a polygon shapefile as GeoJSON-like dicts. Works with the .shp file alone."""
    with open(shp_path, "rb") as f:
        return [s.__geo_interface__ for s in shapefile.Reader(shp=f).shapes()]


def polygon_mask(shp_path, shape, transform):
    """Boolean array, True for cells whose centre lies inside any polygon of the shapefile."""
    return ~geometry_mask(read_polygons(shp_path), out_shape=shape, transform=transform)
