#!/bin/bash
cd /Users/aziz/Claude/production-pipeline
PORT=${PORT:-8420}
exec python3 -c "
import uvicorn
from dashboard.server import app
uvicorn.run(app, host='0.0.0.0', port=$PORT, log_level='warning')
"
