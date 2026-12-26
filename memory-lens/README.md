# Memory Lens — hackathon prototype

Memory Buddy shows this inside its "My people" page, so you only need these steps to run it alone.

## Run with Python
1. Extract the ZIP.
2. Open the folder in VS Code.
3. In the terminal run `python run.py` (or `py run.py` on Windows).
4. Open http://127.0.0.1:8000 in Chrome or Edge.

No pip installs or external AI API calls are needed. Python is the local HTTP server;
the real pretrained face recognition model runs in the browser (face-api.js).
The included models and JS are served locally. Camera access requires localhost or HTTPS.

## Try it
Open Who is with me? and choose a sample photo, upload a photo, or open the camera
and scan. For enrollment select Caregiver settings, enter profile details and upload
one to five clear photographs with consent. The fictional sample photos are AI-generated.

Profiles are stored in localStorage in this browser only; photos are used to compute
embeddings at runtime. Edit or remove profiles through caregiver settings.
The matching code lives in dist/app.js: detect faces, extract descriptors, compare
Euclidean distances, then reject uncertain results. Thresholds are heuristic, not
validated for dementia care. Matching a picture is not proof of identity. Do not use
for medical care, security or patient safety without specialist validation. This is a
local single-device demo and caregiver settings are not password protected.

Integration: embed the web module in the team's Python web app or serve the dist folder
from Flask/Django. No backend database is needed for this demo.
Third-party face-api.js is MIT-licensed; pretrained weights from its public GitHub repository.
