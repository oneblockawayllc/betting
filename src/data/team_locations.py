from math import radians, cos, sin, asin, sqrt
from typing import Dict, Tuple, Optional


# NBA team locations (lat, lon, timezone, altitude in feet)
TEAM_LOCATIONS = {
    "ATL": {"lat": 33.7573, "lon": -84.3963, "timezone": "US/Eastern", "altitude": 1050},
    "BOS": {"lat": 42.3662, "lon": -71.0621, "timezone": "US/Eastern", "altitude": 20},
    "BKN": {"lat": 40.6826, "lon": -73.9754, "timezone": "US/Eastern", "altitude": 20},
    "CHA": {"lat": 35.2251, "lon": -80.8392, "timezone": "US/Eastern", "altitude": 750},
    "CHI": {"lat": 41.8807, "lon": -87.6742, "timezone": "US/Central", "altitude": 600},
    "CLE": {"lat": 41.4965, "lon": -81.6882, "timezone": "US/Eastern", "altitude": 650},
    "DAL": {"lat": 32.7905, "lon": -96.8103, "timezone": "US/Central", "altitude": 430},
    "DEN": {"lat": 39.7487, "lon": -105.0077, "timezone": "US/Mountain", "altitude": 5280},
    "DET": {"lat": 42.3410, "lon": -83.0550, "timezone": "US/Eastern", "altitude": 600},
    "GSW": {"lat": 37.7680, "lon": -122.3878, "timezone": "US/Pacific", "altitude": 10},
    "HOU": {"lat": 29.7508, "lon": -95.3621, "timezone": "US/Central", "altitude": 50},
    "IND": {"lat": 39.7640, "lon": -86.1555, "timezone": "US/Eastern", "altitude": 720},
    "LAC": {"lat": 34.0430, "lon": -118.2673, "timezone": "US/Pacific", "altitude": 300},
    "LAL": {"lat": 34.0430, "lon": -118.2673, "timezone": "US/Pacific", "altitude": 300},
    "MEM": {"lat": 35.1382, "lon": -90.0505, "timezone": "US/Central", "altitude": 330},
    "MIA": {"lat": 25.7814, "lon": -80.1870, "timezone": "US/Eastern", "altitude": 10},
    "MIL": {"lat": 43.0436, "lon": -87.9170, "timezone": "US/Central", "altitude": 620},
    "MIN": {"lat": 44.9795, "lon": -93.2760, "timezone": "US/Central", "altitude": 830},
    "NOP": {"lat": 29.9490, "lon": -90.0821, "timezone": "US/Central", "altitude": 10},
    "NYK": {"lat": 40.7505, "lon": -73.9934, "timezone": "US/Eastern", "altitude": 35},
    "OKC": {"lat": 35.4634, "lon": -97.5151, "timezone": "US/Central", "altitude": 1210},
    "ORL": {"lat": 28.5392, "lon": -81.3839, "timezone": "US/Eastern", "altitude": 80},
    "PHI": {"lat": 39.9012, "lon": -75.1720, "timezone": "US/Eastern", "altitude": 40},
    "PHX": {"lat": 33.4457, "lon": -112.0712, "timezone": "US/Arizona", "altitude": 1110},
    "POR": {"lat": 45.5316, "lon": -122.6668, "timezone": "US/Pacific", "altitude": 50},
    "SAC": {"lat": 38.5802, "lon": -121.4997, "timezone": "US/Pacific", "altitude": 25},
    "SAS": {"lat": 29.4270, "lon": -98.4375, "timezone": "US/Central", "altitude": 650},
    "TOR": {"lat": 43.6435, "lon": -79.3791, "timezone": "America/Toronto", "altitude": 250},
    "UTA": {"lat": 40.7683, "lon": -111.9011, "timezone": "US/Mountain", "altitude": 4226},
    "WAS": {"lat": 38.8981, "lon": -77.0209, "timezone": "US/Eastern", "altitude": 10},
}


class TeamLocations:
    """Provides team location data and travel calculations"""

    def __init__(self):
        self.locations = TEAM_LOCATIONS

    def get_location(self, team: str) -> Optional[Dict]:
        """Get location data for a team"""
        return self.locations.get(team)

    def get_travel_direction(self, from_team: str, to_team: str) -> str:
        """
        Determine travel direction (EAST or WEST)
        Used for jet lag calculations
        """
        from_loc = self.locations.get(from_team)
        to_loc = self.locations.get(to_team)

        if not from_loc or not to_loc:
            return "UNKNOWN"

        if to_loc["lon"] > from_loc["lon"]:
            return "EAST"
        else:
            return "WEST"


def calculate_travel_distance(from_team: str, to_team: str) -> float:
    """
    Calculate great circle distance between two teams in miles
    Uses Haversine formula
    """
    from_loc = TEAM_LOCATIONS.get(from_team)
    to_loc = TEAM_LOCATIONS.get(to_team)

    if not from_loc or not to_loc:
        return 0.0

    # Convert to radians
    lon1, lat1 = radians(from_loc["lon"]), radians(from_loc["lat"])
    lon2, lat2 = radians(to_loc["lon"]), radians(to_loc["lat"])

    # Haversine formula
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))

    # Radius of earth in miles
    r = 3956

    return c * r
