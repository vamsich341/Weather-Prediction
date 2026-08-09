# Weather Agent Demonstrations

This document shows examples of how the Databricks Agent Bricks agent interacts with the Weather MCP Server to answer natural-language weather questions.

## Agent System Prompt

The agent is configured with the following system prompt:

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

---

## Demonstration 1: Current Weather Query

### User Question
**"What's the weather like in San Francisco right now?"**

### Agent Reasoning
User is asking about current conditions. I should call `get_current_weather` tool.

### Tool Call
```json
{
  "tool": "get_current_weather",
  "parameters": {
    "location": "San Francisco, CA"
  }
}
```

### Tool Response
```json
{
  "location": "San Francisco, CA",
  "latitude": 37.7792588,
  "longitude": -122.4193286,
  "temperature": 63.2,
  "temperature_c": 17.4,
  "conditions": "Partly Cloudy",
  "humidity": 76.3,
  "wind_speed": 8.5,
  "wind_direction": 285,
  "timestamp": "2026-08-09T18:00:00+00:00"
}
```

### Agent Response
**"In San Francisco, it's currently 63°F (17°C) and partly cloudy. Humidity is at 76%, with light winds from the west-northwest at about 8 mph. Perfect weather for a walk! 

(Data from the National Weather Service)"**

---

## Demonstration 2: Multi-Day Forecast

### User Question
**"I'm traveling to Austin this weekend. What will the weather be like?"**

### Agent Reasoning
User wants a forecast for the next few days. I'll call `get_weather_forecast` with 3 days to cover the weekend.

### Tool Call
```json
{
  "tool": "get_weather_forecast",
  "parameters": {
    "location": "Austin, TX",
    "days": 3
  }
}
```

### Tool Response
```json
[
  {
    "name": "This Afternoon",
    "temperature": 98,
    "temperature_unit": "F",
    "wind_speed": "5 to 10 mph",
    "wind_direction": "S",
    "short_forecast": "Slight Chance Showers And Thunderstorms",
    "detailed_forecast": "A slight chance of showers and thunderstorms. Mostly sunny, with a high near 98.",
    "precipitation_probability": 20
  },
  {
    "name": "Tonight",
    "temperature": 77,
    "temperature_unit": "F",
    "wind_speed": "5 mph",
    "wind_direction": "SE",
    "short_forecast": "Partly Cloudy",
    "detailed_forecast": "Partly cloudy, with a low around 77.",
    "precipitation_probability": 20
  },
  {
    "name": "Monday",
    "temperature": 97,
    "temperature_unit": "F",
    "wind_speed": "5 mph",
    "wind_direction": "SE",
    "short_forecast": "Mostly Sunny then Slight Chance Showers And Thunderstorms",
    "detailed_forecast": "A slight chance of showers and thunderstorms after 1pm. Mostly sunny, with a high near 97.",
    "precipitation_probability": 16
  },
  {
    "name": "Monday Night",
    "temperature": 78,
    "temperature_unit": "F",
    "wind_speed": "5 mph",
    "wind_direction": "SE",
    "short_forecast": "Partly Cloudy",
    "detailed_forecast": "Partly cloudy, with a low around 78.",
    "precipitation_probability": 16
  }
]
```

### Agent Response
**"Here's the forecast for Austin through the weekend:

**This Weekend:**
- **Today (Afternoon)**: Hot and mostly sunny, reaching 98°F. There's a slight chance (20%) of afternoon showers and thunderstorms. Light winds from the south.

- **Tonight**: Warm evening at 77°F, partly cloudy. Good evening for outdoor activities.

- **Monday**: Another hot day at 97°F, mostly sunny with a slight chance (16%) of afternoon storms. Similar conditions to Saturday.

- **Monday Night**: Comfortable overnight at 78°F, partly cloudy.

**Summary**: Expect hot Texas summer weather with temperatures in the upper 90s. Low chance of rain, but afternoon thunderstorms are possible. Stay hydrated and consider indoor activities during the hottest part of the day!

(Data from the National Weather Service)"**

---

## Demonstration 3: Smart Umbrella Recommendation

### User Question
**"Should I bring an umbrella to Chicago tomorrow?"**

### Agent Reasoning
User wants a recommendation, not just raw data. I should call `should_i_bring_umbrella` which applies threshold logic.

### Tool Call
```json
{
  "tool": "should_i_bring_umbrella",
  "parameters": {
    "location": "Chicago"
  }
}
```

### Tool Response
```json
{
  "location": "Chicago",
  "date": "Sunday",
  "recommendation": "maybe",
  "confidence": "medium",
  "precipitation_chance": 40,
  "reasoning": "Moderate precipitation chance (40%). Consider bringing umbrella.",
  "forecast_summary": "Chance Showers And Thunderstorms",
  "temperature": 82,
  "detailed_forecast": "A chance of showers and thunderstorms. Partly sunny, with a high near 82."
}
```

### Agent Response
**"I'd suggest bringing an umbrella just to be safe. 

Here's why: Tomorrow in Chicago has a 40% chance of showers and thunderstorms, with temperatures around 82°F. While it's not guaranteed to rain, that's a moderate probability - enough that you'd want an umbrella handy if storms develop.

The forecast calls for partly sunny conditions with a chance of showers and thunderstorms throughout the day. It's the kind of day where you might not need it, but you'll be glad you have it if the weather turns.

**Recommendation**: **MAYBE** - Pack a compact umbrella in your bag.

(Data from the National Weather Service)"**

---

## Demonstration 4: Location Not Found Error

### User Question
**"What's the weather in Paris?"**

### Agent Reasoning
User asked for Paris. The geocoding service will search for Paris in the US (e.g., Paris, Texas), but if they meant Paris, France, the NWS API won't work (US only).

### Tool Call
```json
{
  "tool": "get_current_weather",
  "parameters": {
    "location": "Paris"
  }
}
```

### Tool Response
```json
{
  "error": "Weather data unavailable",
  "message": "Location outside NWS coverage area (US only). Please provide a US location.",
  "help": "The weather service may be temporarily unavailable. Please try again."
}
```

### Agent Response
**"I found that location, but unfortunately, I can only provide weather information for United States locations. The National Weather Service (my data source) only covers the US and its territories.

If you meant **Paris, Texas**, I'd be happy to get that weather for you! Just let me know.

If you're looking for weather in Paris, France or other international locations, you would need to use a different weather service."**

---

## Demonstration 5: High Precipitation - Definite Yes

### User Question
**"Do I need an umbrella in Seattle this weekend?"**

### Agent Reasoning
Seattle in winter often has high precipitation. Let me check the forecast.

### Tool Call
```json
{
  "tool": "should_i_bring_umbrella",
  "parameters": {
    "location": "Seattle, WA"
  }
}
```

### Tool Response (Hypothetical for rainy day)
```json
{
  "location": "Seattle, WA",
  "date": "Saturday",
  "recommendation": "yes",
  "confidence": "high",
  "precipitation_chance": 75,
  "reasoning": "High precipitation chance (75%). Umbrella strongly recommended.",
  "forecast_summary": "Rain",
  "temperature": 52,
  "detailed_forecast": "Rain. Cloudy, with a high near 52. Chance of precipitation is 75%."
}
```

### Agent Response
**"**Yes, definitely bring an umbrella!** 

Seattle has a 75% chance of rain this weekend, with steady rainfall expected and temperatures around 52°F. This is a high probability of precipitation, so an umbrella is strongly recommended.

The forecast calls for rain throughout the day with cloudy conditions. You might also want to consider a rain jacket or waterproof layer.

**Recommendation**: **YES** - Umbrella essential.

(Data from the National Weather Service)"**

---

## Key Demonstration Points

### Tool Selection Intelligence
The agent correctly chooses:
- `get_current_weather` for "right now" questions
- `get_weather_forecast` for multi-day planning
- `should_i_bring_umbrella` for recommendation questions

### Natural Language Understanding
The agent:
- Summarizes technical data into conversational responses
- Explains reasoning behind recommendations
- Provides context and actionable advice
- Always cites the data source

### Error Handling
When errors occur:
- Clean error messages (no stack traces)
- Helpful suggestions for users
- Clarification requests when needed
- No hallucinated data - only real API results

### Threshold Logic (Umbrella Prediction)
- **75% precipitation** → "YES" (high confidence) - Definitely bring umbrella
- **40% precipitation** → "MAYBE" (medium confidence) - Consider bringing umbrella  
- **20% precipitation** → "NO" (medium confidence) - Umbrella likely not needed
- **0% precipitation** → "NO" (high confidence) - No umbrella needed

This derived logic is what makes `should_i_bring_umbrella` more than just a passthrough of raw API data.

---

## Deployment Instructions

### 1. Deploy MCP Server as Databricks App

```bash
cd /Workspace/Users/your-username/mcp_server/

# Create the app
databricks apps create weather-mcp-server

# Deploy the code
databricks apps deploy weather-mcp-server --source-code-path .

# Get the app URL
databricks apps get weather-mcp-server
# Note the URL: https://<workspace>.cloud.databricks.com/apps/weather-mcp-server
```

### 2. Register as External MCP Tool

In Databricks UI:
1. Navigate to **Agent Builder**
2. Go to **External Tools** → **Add MCP Server**
3. Configure:
   - Name: `Weather Forecast MCP`
   - URL: `https://<workspace>.cloud.databricks.com/apps/weather-mcp-server`
   - Transport: HTTP/SSE

### 3. Create Agent Bricks Agent

1. Create new agent in Agent Builder
2. Add the Weather Forecast MCP as an external tool
3. Paste the system prompt from above
4. Set model parameters:
   - Model: Latest foundation model
   - Temperature: 0.7 (conversational but accurate)
5. Enable streaming responses

### 4. Test the Agent

Try these questions:
- "What's the weather in your city right now?"
- "Will it rain this weekend in Seattle?"
- "Should I bring a jacket to Boston tomorrow?"
- "What's the 5-day forecast for Miami?"

---

## Success Criteria

✅ All tool calls return real data (no hallucinations)  
✅ Error handling is clean and helpful  
✅ Umbrella recommendation applies threshold logic  
✅ Agent cites data source (National Weather Service)  
✅ Responses are conversational and actionable  
✅ Tools are thin wrappers (logic in broker module)  
✅ No secrets required (free API)  

---

**Next Steps**: Deploy the MCP server as a Databricks App and test the agent with your own weather questions!
