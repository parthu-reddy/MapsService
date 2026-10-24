#!/usr/bin/env python3
"""Third-party native fixture server, never an application service replacement."""
from pathlib import Path
import os
import uvicorn
from nominatim_api.server.falcon.server import get_application

if os.environ.get('MAPS_DISCOVERY_FIXTURE') != 'owned-disposable':
    raise SystemExit('owned native fixture required')

# The upstream development command constructs a default uvicorn configuration
# that logs complete request URLs. Configure the same native application
# directly with access logging disabled before it accepts its first request.
uvicorn.run(get_application(Path('/nominatim')), host='127.0.0.1', port=8080,
            access_log=False, log_level='warning')
