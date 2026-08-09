"""Weather MCP Server

FastMCP server exposing weather forecast tools backed by the National Weather Service API.
Follows the streamable-HTTP pattern for Databricks Agent Bricks integration.

Tools exposed:
1. get_current_weather - Current conditions for a location
2. get_forecast - Multi-day weather forecast
3. predict_umbrella_needed - Smart recommendation based on precipitation forecast
"""

from fastmcp import FastMCP
from typing import Optional
import json

# Import broker functions
from weather_broker import (
    get_current_conditions,
    get_forecast,
    predict_umbrella_needed,
    WeatherAPIError,
    LocationNotFoundError
)

# Initialize FastMCP server
mcp = FastMCP("Weather Forecast Agent")


@mcp.tool()
def get_current_weather(location: str) -> str:
    """Get current weather conditions for a location.
    
    Returns temperature, conditions, humidity, wind speed, and wind direction
    for the specified location. Works for any US city, zip code, or address.
    
    Args:
        location: City name (e.g., "Chicago"), zip code (e.g., "60601"),
                 or address (e.g., "Austin, TX")
    
    Returns:
        JSON string with current weather data including:
        - temperature (Fahrenheit)
        - conditions (e.g., "Partly Cloudy")
        - humidity (percent)
        - wind_speed (mph)
        - wind_direction (degrees)
        - timestamp
    
    Example:
        get_current_weather("Seattle, WA")
        get_current_weather("10001")
    """
    try:
        result = get_current_conditions(location)
        return json.dumps(result, indent=2)
    except LocationNotFoundError as e:
        return json.dumps({
            "error": "Location not found",
            "message": str(e),
            "help": "Please provide a valid US city name, zip code, or address."
        }, indent=2)
    except WeatherAPIError as e:
        return json.dumps({
            "error": "Weather data unavailable",
            "message": str(e),
            "help": "The weather service may be temporarily unavailable. Please try again."
        }, indent=2)
    except Exception as e:
        return json.dumps({
            "error": "Unexpected error",
            "message": str(e)
        }, indent=2)


@mcp.tool()
def get_weather_forecast(location: str, days: int = 3) -> str:
    """Get multi-day weather forecast for a location.
    
    Returns detailed forecast including temperature, precipitation probability,
    wind, and conditions for the next several days. Each day includes both
    daytime and nighttime periods.
    
    Args:
        location: City name (e.g., "Chicago"), zip code (e.g., "60601"),
                 or address (e.g., "Austin, TX")
        days: Number of days to forecast (1-7, default 3)
    
    Returns:
        JSON string with list of forecast periods, each containing:
        - name (e.g., "Tonight", "Thursday", "Thursday Night")
        - temperature (degrees F)
        - precipitation_probability (percent)
        - wind_speed and wind_direction
        - short_forecast (brief description)
        - detailed_forecast (full description)
    
    Example:
        get_weather_forecast("Boston, MA", days=5)
        get_weather_forecast("90210", days=2)
    """
    try:
        # Validate days parameter
        if not 1 <= days <= 7:
            return json.dumps({
                "error": "Invalid parameter",
                "message": "Days must be between 1 and 7",
                "provided": days
            }, indent=2)
        
        result = get_forecast(location, days=days)
        return json.dumps(result, indent=2)
    except LocationNotFoundError as e:
        return json.dumps({
            "error": "Location not found",
            "message": str(e),
            "help": "Please provide a valid US city name, zip code, or address."
        }, indent=2)
    except WeatherAPIError as e:
        return json.dumps({
            "error": "Weather data unavailable",
            "message": str(e),
            "help": "The weather service may be temporarily unavailable. Please try again."
        }, indent=2)
    except Exception as e:
        return json.dumps({
            "error": "Unexpected error",
            "message": str(e)
        }, indent=2)


@mcp.tool()
def should_i_bring_umbrella(location: str, date: Optional[str] = None) -> str:
    """Smart recommendation on whether to bring an umbrella.
    
    This tool analyzes the precipitation forecast and applies threshold logic
    to provide a clear recommendation:
    - > 50% precipitation chance: "yes" (high confidence)
    - 30-50% precipitation chance: "maybe" (medium confidence)
    - < 30% precipitation chance: "no" (high/medium confidence)
    
    Unlike raw forecast data, this tool makes a decision for you based on
    weather patterns, saving you from interpreting probabilities.
    
    Args:
        location: City name (e.g., "Chicago"), zip code (e.g., "60601"),
                 or address (e.g., "Austin, TX")
        date: Target date (YYYY-MM-DD) or None for next daytime period
    
    Returns:
        JSON string with recommendation including:
        - recommendation: "yes", "maybe", or "no"
        - confidence: "high" or "medium"
        - precipitation_chance: percent probability
        - reasoning: explanation of the recommendation
        - forecast_summary: weather conditions
        - temperature: expected temperature
    
    Example:
        should_i_bring_umbrella("Portland, OR")
        should_i_bring_umbrella("Miami, FL", date="2026-08-15")
    """
    try:
        result = predict_umbrella_needed(location, target_date=date)
        return json.dumps(result, indent=2)
    except LocationNotFoundError as e:
        return json.dumps({
            "error": "Location not found",
            "message": str(e),
            "help": "Please provide a valid US city name, zip code, or address."
        }, indent=2)
    except WeatherAPIError as e:
        return json.dumps({
            "error": "Weather data unavailable",
            "message": str(e),
            "help": "The weather service may be temporarily unavailable. Please try again."
        }, indent=2)
    except Exception as e:
        return json.dumps({
            "error": "Unexpected error",
            "message": str(e)
        }, indent=2)


if __name__ == "__main__":
    import os
    
    # Read host and port from environment variables (set by Databricks Apps)
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    
    print(f"Starting Weather MCP Server on {host}:{port}")
    
    # Run the MCP server with HTTP streaming support
    # Bind to 0.0.0.0 to be accessible from outside the container
    mcp.run(
        transport="streamable-http",
        host=host,
        port=port
    )
