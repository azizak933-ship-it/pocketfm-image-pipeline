#!/usr/bin/env python3
import os, sys, asyncio

sys.path.insert(0, os.path.dirname(__file__))

port = int(os.environ.get("PORT", 8420))

import uvicorn
from dashboard.server import app

uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")
