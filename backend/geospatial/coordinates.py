import math

from pyproj import CRS, Geod, Transformer

_GEOD = Geod(ellps="WGS84")


def geodesic_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute WGS84 geodesic distance in metres between two EPSG:4326 points."""
    _, _, dist_m = _GEOD.inv(lon1, lat1, lon2, lat2)
    return float(dist_m)


def utm_epsg_for_lat_lon(lat: float, lon: float) -> int:
    """Determine the appropriate WGS84 UTM EPSG code for a given lat/lon."""
    zone = int(math.floor((lon + 180.0) / 6.0) + 1)
    return (32600 + zone) if lat >= 0 else (32700 + zone)


class LocalUTMProjector:
    """Projects EPSG:4326 coordinates to/from a local metric UTM CRS."""

    def __init__(self, origin_lat: float, origin_lon: float) -> None:
        self.epsg = utm_epsg_for_lat_lon(origin_lat, origin_lon)
        self._utm_crs = CRS.from_epsg(self.epsg)
        self._wgs84 = CRS.from_epsg(4326)
        self._to_utm = Transformer.from_crs(self._wgs84, self._utm_crs, always_xy=True)
        self._to_wgs = Transformer.from_crs(self._utm_crs, self._wgs84, always_xy=True)

    def to_xy(self, lat: float, lon: float) -> tuple[float, float]:
        x, y = self._to_utm.transform(lon, lat)
        return float(x), float(y)

    def to_lat_lon(self, x: float, y: float) -> tuple[float, float]:
        lon, lat = self._to_wgs.transform(x, y)
        return float(lat), float(lon)
