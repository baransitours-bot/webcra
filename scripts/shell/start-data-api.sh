#!/bin/bash
echo "Starting Immigration Data Pool API..."
echo ""
echo "API will be available at: http://localhost:8001"
echo "Documentation: http://localhost:8001/docs"
echo ""
python -m uvicorn services.data_api.main:app --host 0.0.0.0 --port 8001 --reload
