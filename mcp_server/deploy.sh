#!/bin/bash
# Weather MCP Server Deployment Script
# This script deploys the Weather MCP Server as a Databricks App

set -e  # Exit on error

APP_NAME="weather-mcp-server"
SOURCE_PATH="."

echo "========================================================================"
echo "Deploying Weather MCP Server"
echo "========================================================================"
echo ""

echo "Step 1: Verifying files..."
if [ ! -f "weather_mcp_server.py" ]; then
    echo "❌ Error: weather_mcp_server.py not found"
    exit 1
fi

if [ ! -f "weather_broker.py" ]; then
    echo "❌ Error: weather_broker.py not found"
    exit 1
fi

if [ ! -f "app.yaml" ]; then
    echo "❌ Error: app.yaml not found"
    exit 1
fi

if [ ! -f "requirements.txt" ]; then
    echo "❌ Error: requirements.txt not found"
    exit 1
fi

echo "✓ All required files found"
echo ""

echo "Step 2: Checking if app exists..."
if databricks apps get $APP_NAME &> /dev/null; then
    echo "✓ App '$APP_NAME' already exists"
    echo ""
    echo "Step 3: Deploying update..."
else
    echo "App doesn't exist yet"
    echo ""
    echo "Step 3: Creating new app..."
    databricks apps create $APP_NAME
    echo "✓ App created"
    echo ""
    echo "Step 4: Deploying source code..."
fi

databricks apps deploy $APP_NAME --source-code-path $SOURCE_PATH

echo ""
echo "✓ Deployment complete!"
echo ""

echo "Step 5: Checking app status..."
databricks apps get $APP_NAME

echo ""
echo "========================================================================"
echo "✅ DEPLOYMENT SUCCESSFUL!"
echo "========================================================================"
echo ""
echo "Your Weather MCP Server should be starting now."
echo ""
echo "App URL: https://weather-mcp-server-7474656323875812.aws.databricksapps.com"
echo ""
echo "Next steps:"
echo "1. Wait 2-3 minutes for the app to fully start"
echo "2. Check logs with: databricks apps logs $APP_NAME"
echo "3. Register in Agent Builder with the URL above"
echo ""
