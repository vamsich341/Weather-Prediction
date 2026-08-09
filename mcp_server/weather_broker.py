"""Weather API Broker Module

Handles all HTTP interactions with the National Weather Service (NWS) API.
No API key required - weather.gov is a free public service.

Architecture:
- All HTTP calls and parsing logic lives here
- MCP tool functions stay thin and just call these broker functions
- Returns clean dicts, not raw API responses
"""

import requests
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import json


class WeatherAPIError(Exception):
    """Raised when the weather API returns an error or invalid response."""
    pass


class LocationNotFoundError(Exception):
    """Raised when a location cannot be geocoded or resolved."""
    pass


# NWS API requires a User-Agent header
HEADERS = {
    "User-Agent": "(Databricks Weather Agent, vamsi.341@gmail.com)",
    "Accept": "application/json"
}

BASE_URL = "https://api.weather.gov"
GEOCODE_URL = "https://nominatim.openstreetmap.org/search"


def geocode_location(location: str) -> Tuple[float, float]:
    """Convert a location string (city, zip, address) to lat/lon coordinates.
    
    Uses OpenStreetMap Nominatim for geocoding (free, no API key).
    
    Args:
        location: City name, zip code, or address string
        
    Returns:
        Tuple of (latitude, longitude)
        
    Raises:
        LocationNotFoundError: If location cannot be resolved
    """
    try:
        # For US zip codes, add country hint
        if location.strip().isdigit() and len(location.strip()) == 5:
            query = f"{location}, USA"
        else:
            query = location
            
        params = {
            "q": query,
            "format": "json",
            "limit": 1,
            "countrycodes": "us"  # NWS only works for US locations
        }
        
        response = requests.get(
            GEOCODE_URL,
            params=params,
            headers={"User-Agent": "Databricks Weather Agent"},
            timeout=10
        )
        response.raise_for_status()
        
        results = response.json()
        if not results:
            raise LocationNotFoundError(f"Could not find location: {location}")
            
        lat = float(results[0]["lat"])
        lon = float(results[0]["lon"])
        
        return lat, lon
        
    except requests.RequestException as e:
        raise LocationNotFoundError(f"Geocoding service error: {str(e)}")
    except (KeyError, ValueError, IndexError) as e:
        raise LocationNotFoundError(f"Invalid geocoding response: {str(e)}")


def get_forecast_urls(lat: float, lon: float) -> Dict[str, str]:
    """Get forecast URLs for a lat/lon point from NWS.
    
    Args:
        lat: Latitude
        lon: Longitude
        
    Returns:
        Dict with 'forecast' and 'forecastHourly' URLs
        
    Raises:
        WeatherAPIError: If NWS API call fails
    """
    try:
        # NWS points endpoint gives us the forecast URLs
        url = f"{BASE_URL}/points/{lat:.4f},{lon:.4f}"
        response = requests.get(url, headers=HEADERS, timeout=10)
        
        if response.status_code == 404:
            raise WeatherAPIError(
                "Location outside NWS coverage area (US only). "
                "Please provide a US location."
            )
            
        response.raise_for_status()
        data = response.json()
        
        properties = data.get("properties", {})
        return {
            "forecast": properties.get("forecast"),
            "forecastHourly": properties.get("forecastHourly"),
            "observationStations": properties.get("observationStations")
        }
        
    except requests.RequestException as e:
        raise WeatherAPIError(f"NWS API error: {str(e)}")
    except (KeyError, ValueError) as e:
        raise WeatherAPIError(f"Invalid NWS response: {str(e)}")


def get_current_conditions(location: str) -> Dict:
    """Get current weather conditions for a location.
    
    Args:
        location: City name, zip code, or address
        
    Returns:
        Dict with current weather data
        
    Raises:
        LocationNotFoundError: If location cannot be resolved
        WeatherAPIError: If weather data cannot be retrieved
    """
    # Geocode location
    lat, lon = geocode_location(location)
    
    # Get forecast URLs (which includes observation stations)
    urls = get_forecast_urls(lat, lon)
    stations_url = urls.get("observationStations")
    
    if not stations_url:
        raise WeatherAPIError("No observation stations available for this location")
    
    try:
        # Get nearest station
        response = requests.get(stations_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        stations = response.json()
        
        station_ids = stations.get("features", [])
        if not station_ids:
            raise WeatherAPIError("No weather stations found nearby")
            
        # Get latest observation from first station
        station_id = station_ids[0]["properties"]["stationIdentifier"]
        obs_url = f"{BASE_URL}/stations/{station_id}/observations/latest"
        
        response = requests.get(obs_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        obs_data = response.json()
        
        props = obs_data.get("properties", {})
        
        # Extract and convert data
        temp_c = props.get("temperature", {}).get("value")
        temp_f = (temp_c * 9/5) + 32 if temp_c is not None else None
        
        humidity = props.get("relativeHumidity", {}).get("value")
        
        wind_speed_ms = props.get("windSpeed", {}).get("value")
        wind_speed_mph = wind_speed_ms * 2.237 if wind_speed_ms is not None else None
        
        return {
            "location": location,
            "latitude": lat,
            "longitude": lon,
            "temperature": round(temp_f, 1) if temp_f else None,
            "temperature_c": round(temp_c, 1) if temp_c else None,
            "conditions": props.get("textDescription", "Unknown"),
            "humidity": round(humidity, 1) if humidity else None,
            "wind_speed": round(wind_speed_mph, 1) if wind_speed_mph else None,
            "wind_direction": props.get("windDirection", {}).get("value"),
            "timestamp": props.get("timestamp", "")
        }
        
    except requests.RequestException as e:
        raise WeatherAPIError(f"Error fetching current conditions: {str(e)}")
    except (KeyError, ValueError, IndexError) as e:
        raise WeatherAPIError(f"Error parsing weather data: {str(e)}")


def get_forecast(location: str, days: int = 7) -> List[Dict]:
    """Get weather forecast for a location.
    
    Args:
        location: City name, zip code, or address
        days: Number of days to forecast (1-7)
        
    Returns:
        List of forecast periods
        
    Raises:
        LocationNotFoundError: If location cannot be resolved
        WeatherAPIError: If forecast cannot be retrieved
    """
    # Geocode location
    lat, lon = geocode_location(location)
    
    # Get forecast URL
    urls = get_forecast_urls(lat, lon)
    forecast_url = urls.get("forecast")
    
    if not forecast_url:
        raise WeatherAPIError("Forecast not available for this location")
    
    try:
        response = requests.get(forecast_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        forecast_data = response.json()
        
        periods = forecast_data.get("properties", {}).get("periods", [])
        
        # Limit to requested number of days (each day has 2 periods: day + night)
        max_periods = days * 2
        periods = periods[:max_periods]
        
        forecast_list = []
        for period in periods:
            forecast_list.append({
                "name": period.get("name", ""),
                "temperature": period.get("temperature"),
                "temperature_unit": period.get("temperatureUnit", "F"),
                "wind_speed": period.get("windSpeed", ""),
                "wind_direction": period.get("windDirection", ""),
                "short_forecast": period.get("shortForecast", ""),
                "detailed_forecast": period.get("detailedForecast", ""),
                "precipitation_probability": period.get("probabilityOfPrecipitation", {}).get("value", 0) or 0
            })
            
        return forecast_list
        
    except requests.RequestException as e:
        raise WeatherAPIError(f"Error fetching forecast: {str(e)}")
    except (KeyError, ValueError) as e:
        raise WeatherAPIError(f"Error parsing forecast data: {str(e)}")


def predict_umbrella_needed(location: str, target_date: Optional[str] = None) -> Dict:
    """Predict if an umbrella is needed based on precipitation forecast.
    
    This is a derived prediction that applies threshold logic:
    - Precipitation chance > 50%: Definitely bring umbrella
    - Precipitation chance 30-50%: Consider bringing umbrella
    - Precipitation chance < 30%: Umbrella not needed
    
    Args:
        location: City name, zip code, or address
        target_date: Date string (YYYY-MM-DD) or None for "today/tomorrow"
        
    Returns:
        Dict with prediction
        
    Raises:
        LocationNotFoundError: If location cannot be resolved
        WeatherAPIError: If forecast cannot be retrieved
    """
    # Get forecast
    forecast = get_forecast(location, days=7)
    
    if not forecast:
        raise WeatherAPIError("No forecast data available")
    
    # If no target date, use the first daytime period (not "Tonight")
    if target_date is None:
        for period in forecast:
            if "Tonight" not in period["name"] and "Night" not in period["name"]:
                target_period = period
                break
        else:
            target_period = forecast[0]  # Fallback to first period
    else:
        # Try to match date (simplified - just take first period for now)
        target_period = forecast[0]
        # In production, you'd parse target_date and match to forecast period
    
    precip_chance = target_period["precipitation_probability"]
    
    # Apply threshold logic
    if precip_chance > 50:
        recommendation = "yes"
        confidence = "high"
        reasoning = f"High precipitation chance ({precip_chance}%). Umbrella strongly recommended."
    elif precip_chance >= 30:
        recommendation = "maybe"
        confidence = "medium"
        reasoning = f"Moderate precipitation chance ({precip_chance}%). Consider bringing umbrella."
    else:
        recommendation = "no"
        confidence = "high" if precip_chance < 10 else "medium"
        reasoning = f"Low precipitation chance ({precip_chance}%). Umbrella likely not needed."
    
    return {
        "location": location,
        "date": target_period["name"],
        "recommendation": recommendation,
        "confidence": confidence,
        "precipitation_chance": precip_chance,
        "reasoning": reasoning,
        "forecast_summary": target_period["short_forecast"],
        "temperature": target_period["temperature"],
        "detailed_forecast": target_period["detailed_forecast"]
    }
