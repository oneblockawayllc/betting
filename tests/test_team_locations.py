from src.data.team_locations import TeamLocations, calculate_travel_distance


def test_get_team_location():
    """Test getting team coordinates"""
    locations = TeamLocations()

    boston = locations.get_location("BOS")
    assert boston is not None
    assert "lat" in boston
    assert "lon" in boston
    assert "timezone" in boston
    assert "altitude" in boston


def test_calculate_travel_distance():
    """Test calculating distance between teams"""
    distance = calculate_travel_distance("BOS", "LAL")

    assert distance > 2500  # Coast to coast
    assert distance < 3500


def test_travel_direction():
    """Test determining travel direction (east/west)"""
    locations = TeamLocations()

    direction = locations.get_travel_direction("LAL", "BOS")
    assert direction == "EAST"

    direction = locations.get_travel_direction("BOS", "LAL")
    assert direction == "WEST"
