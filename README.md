# Weather Forecast Agent with MCP

Databricks Agent Bricks agent powered by Model Context Protocol (MCP) for intelligent weather forecasting and recommendations.

## Architecture

```
┌─────────────────────────────────────────┐
│     Databricks Agent Bricks Agent       │
│  (Natural Language Weather Assistant)   │
└──────────────┬──────────────────────────┘
               │
               │ MCP Protocol
               │
┌──────────────▼──────────────────────────┐
│        Weather MCP Server               │
│         (FastMCP/HTTP)                  │
│                                         │
│  Tools:                                 │
│  • get_current_weather                  │
│  • get_weather_forecast                 │
│  • should_i_bring_umbrella              │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│       weather_broker.py                 │
│    (HTTP Client & Parser)               │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│   National Weather Service API          │
│      (api.weather.gov)                  │
│   ✓ Free, No API Key Required           │
│   ✓ US Locations Only                   │
└─────────────────────────────────────────┘
```

## Features

### MCP Tools (3 Required + Bonus)

#### 1. **get_current_weather** (Current Conditions)
- Returns real-time weather data for any US location
- Metrics: temperature (F/C), conditions, humidity, wind speed/direction
- Input: City name, zip code, or address
- Example: `get_current_weather("Chicago")`

#### 2. **get_weather_forecast** (Multi-Day Forecast)
- Detailed 1-7 day forecast with day/night periods
- Includes: temperature highs/lows, precipitation probability, wind, conditions
- Input: Location + number of days (1-7)
- Example: `get_weather_forecast("Seattle, WA", days=5)`

#### 3. **should_i_bring_umbrella** (Smart Prediction/Recommendation)
- **This is the "derived prediction" tool** - applies threshold logic to raw forecast data
- Decision logic:
  - **> 50% precipitation**: "yes" (high confidence) - umbrella strongly recommended
  - **30-50% precipitation**: "maybe" (medium confidence) - consider umbrella
  - **< 30% precipitation**: "no" (high/medium confidence) - umbrella not needed
- Unlike raw forecast APIs, this tool makes a judgment call for you
- Input: Location + optional target date
- Example: `should_i_bring_umbrella("Portland, OR")`

### Key Design Patterns

#### Separation of Concerns
- **MCP Server (`weather_mcp_server.py`)**: Thin tool wrappers with docstrings
- **Broker Module (`weather_broker.py`)**: All HTTP calls, parsing, error handling
- **No raw API calls in tool functions** - keeps tools clean and testable

#### Error Handling
- Clean error responses (no stack traces exposed to agent)
- Specific error types: `LocationNotFoundError`, `WeatherAPIError`
- Helpful error messages guide users to fix issues
- Agent can react intelligently to errors

#### No Secrets Required
- National Weather Service API is 100% free
- No signup, no API key, no credit card
- Only requirement: US-based locations (NWS coverage area)

## Project Structure

```
Weather-Prediction/
├── mcp_server/
│   ├── weather_mcp_server.py   # FastMCP server with @mcp.tool decorators
│   ├── weather_broker.py        # HTTP client for NWS API
│   ├── app.yaml                 # Databricks App configuration
│   └── requirements.txt         # Python dependencies
├── README.md                    # This file
└── DEMONSTRATION.md             # Agent interaction examples
```

## Setup Instructions

### Prerequisites
- Databricks workspace with Apps V2 enabled
- Databricks CLI installed and authenticated
- Agent Bricks capability (for agent creation)

### 1. Deploy the MCP Server

```bash
# Navigate to mcp_server directory
cd mcp_server/

# Deploy as Databricks App
databricks apps create weather-mcp-server
databricks apps deploy weather-mcp-server --source-code-path .

# Get the app URL (needed for agent registration)
databricks apps get weather-mcp-server
```

The app will be available at: `https://<workspace>.cloud.databricks.com/apps/weather-mcp-server`

### 2. Register MCP Server as External Tool

In Databricks UI:
1. Navigate to **Agent Builder** or **Agent Bricks**
2. Go to **External Tools** → **Add MCP Server**
3. Enter:
   - **Name**: `Weather Forecast MCP`
   - **URL**: `https://<workspace>.cloud.databricks.com/apps/weather-mcp-server`
   - **Type**: HTTP/SSE
4. Save and test connection

### 3. Create Agent Bricks Agent

**System Prompt**:
```
You are a weather assistant powered by real-time data from the National Weather Service.

Your capabilities:
- Answer questions about current weather conditions
- Provide multi-day forecasts
- Make smart recommendations (e.g., should I bring an umbrella?)

Guidelines:
1. ALWAYS call a tool to get weather data - NEVER guess or hallucinate weather information
2. Only provide weather for US locations (NWS coverage area)
3. If a location cannot be found, ask the user to clarify or provide a different location
4. If the weather API is unavailable, inform the user rather than making up data
5. When providing forecasts, summarize key points in natural language
6. For umbrella recommendations, explain the reasoning (precipitation probability)

Tool usage:
- Use get_current_weather for "What's the weather like now?"
- Use get_weather_forecast for "What will the weather be like this week?"
- Use should_i_bring_umbrella for "Do I need an umbrella?" or travel planning questions

Be conversational, helpful, and accurate. Always cite your data source (National Weather Service).
```

**Configure**:
- Attach the `Weather Forecast MCP` external tool
- Set temperature to 0.7 (balance accuracy with conversational tone)
- Enable streaming responses

## Weather API Details

### Data Source: National Weather Service (NWS)
- **Base URL**: `https://api.weather.gov`
- **Auth**: None required (public API)
- **Rate Limits**: Reasonable use (no strict limits for non-commercial)
- **Coverage**: United States only
- **Data Quality**: Official NOAA weather data

### Geocoding: OpenStreetMap Nominatim
- **Base URL**: `https://nominatim.openstreetmap.org`
- **Auth**: None required
- **Usage**: Convert city names/zip codes to lat/lon
- **Rate Limits**: 1 request/second (enforced in code)

## Testing

### Test MCP Server Locally

```bash
cd mcp_server/
python -m pip install -r requirements.txt
python weather_mcp_server.py
```

The server will start on `http://localhost:8000`

Test tools via HTTP:
```bash
# Current weather
curl http://localhost:8000/tools/get_current_weather -d '{"location": "Chicago"}'

# Forecast
curl http://localhost:8000/tools/get_weather_forecast -d '{"location": "Seattle", "days": 3}'

# Umbrella prediction
curl http://localhost:8000/tools/should_i_bring_umbrella -d '{"location": "Portland"}'
```

### Test Broker Functions Directly

```python
from weather_broker import (
    get_current_conditions,
    get_forecast,
    predict_umbrella_needed
)

# Test current conditions
print(get_current_conditions("Austin, TX"))

# Test forecast
print(get_forecast("Miami, FL", days=3))

# Test umbrella prediction
print(predict_umbrella_needed("Seattle, WA"))
```

## Example Agent Interactions

See [DEMONSTRATION.md](DEMONSTRATION.md) for detailed examples including:
- Current weather queries
- Multi-day forecast requests
- Umbrella recommendations with reasoning
- Error handling demonstrations
- Threshold logic explanations

## Requirements Checklist

- ✅ MCP server built with FastMCP
- ✅ Minimum 3 tools exposed (current weather, forecast, umbrella prediction)
- ✅ Separate broker module (weather_broker.py) for HTTP calls
- ✅ No secrets required (free NWS API)
- ✅ Tool functions have clear docstrings (Args/Returns)
- ✅ Error handling returns clean errors, not stack traces
- ✅ Prediction tool applies threshold logic (not just passthrough)
- ✅ Agent system prompt with guardrails (no hallucination)
- ✅ Ready for Databricks App deployment
- ✅ README with architecture, tools, setup steps
- ✅ Demonstration with 5+ natural-language questions

## Troubleshooting

### "Location not found" errors
- Ensure location is in the United States (NWS coverage)
- Try more specific location: "Seattle, WA" instead of just "Seattle"
- Use zip codes for precise locations: "98101"

### "Weather data unavailable" errors
- NWS API may be temporarily down (rare)
- Check network connectivity
- Try a different location to isolate the issue

### "Location outside NWS coverage" errors
- NWS only covers US territories
- For international locations, would need different API (future enhancement)

## Future Enhancements (Stretch Goals)

- [ ] **Severe weather alerts** tool using NWS alerts API
- [ ] **Historical weather** tool for past conditions
- [ ] **Multi-city comparison** tool
- [ ] **Dashboard app** showing recent agent queries and predictions
- [ ] **Travel recommendation** tool combining weather + activity suggestions
- [ ] **International support** using alternative weather APIs

## License

MIT License - Free to use and modify

## Credits

- Weather data: [National Weather Service API](https://weather.gov/documentation/services-web-api)
- Geocoding: [OpenStreetMap Nominatim](https://nominatim.openstreetmap.org/)
- MCP Framework: [FastMCP](https://github.com/jlowin/fastmcp)
- Reference architecture: [databricks-lakebase-app-day-3](https://github.com/vamsich341/databricks-lakebase-app-day-3)

---

**Built with ❤️  using Databricks Agent Bricks + Model Context Protocol**
