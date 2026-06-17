#!/usr/bin/env python3
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

try:
    import pandas as pd
    import numpy as np
    from scipy.spatial.distance import cdist
    print("[OK] pandas, numpy, scipy imported successfully")
except ImportError as e:
    print(f"Warning: {e}")
    print("Continuing with basic tests...")
    pd = None
    np = None
    cdist = None

print("\n=== Testing Backend Modules ===")

try:
    from app.models import (
        ELEMENT_COLORS, ELEMENT_RADII, AtomData, FrameData,
        TrajectoryInfo, FrameChunk, UploadResponse
    )
    print("[OK] models.py imported successfully")
    print(f"  - ELEMENT_COLORS has {len(ELEMENT_COLORS)} entries")
    print(f"  - ELEMENT_RADII has {len(ELEMENT_RADII)} entries")
except Exception as e:
    print(f"[FAIL] models.py import failed: {e}")

try:
    from app.main import app
    print("[OK] main.py imported successfully")
    print(f"  - FastAPI app created with {len(app.routes)} routes")
except Exception as e:
    print(f"[FAIL] main.py import failed: {e}")

try:
    from app.routes import router
    print("[OK] routes.py imported successfully")
    print(f"  - Router has {len(router.routes)} routes")
    for route in router.routes:
        print(f"    - {route.methods} {route.path}")
except Exception as e:
    print(f"[FAIL] routes.py import failed: {e}")

if pd is not None and np is not None:
    print("\n=== Testing CSV Parsing ===")
    try:
        from app.utils import parse_csv, get_frame_data, calculate_bonds
        
        sample_file = os.path.join(os.path.dirname(__file__), 'sample_data.csv')
        if os.path.exists(sample_file):
            print(f"Testing with {sample_file}...")
            result = parse_csv(sample_file)
            print("[OK] CSV parsed successfully")
            print(f"  - Trajectory ID: {result['id'][:8]}...")
            print(f"  - Frames: {result['num_frames']}")
            print(f"  - Atoms: {result['num_atoms']}")
            print(f"  - Elements: {result['elements']}")
            
            frame = get_frame_data(result['id'], 0)
            print(f"[OK] Frame 0 loaded: {len(frame.atoms)} atoms, {len(frame.bonds)} bonds")
            print(f"  - Timestep: {frame.timestep}")
            print(f"  - Energy: {frame.energy}")
            print(f"  - First atom: {frame.atoms[0].element} at ({frame.atoms[0].x:.2f}, {frame.atoms[0].y:.2f}, {frame.atoms[0].z:.2f})")
        else:
            print(f"Sample file not found: {sample_file}")
    except Exception as e:
        print(f"[FAIL] CSV parsing test failed: {e}")
        import traceback
        traceback.print_exc()
else:
    print("\n=== Skipping CSV Parsing Tests (pandas/numpy not available) ===")

print("\n=== Testing Frontend Build Files ===")
frontend_files = [
    'frontend/package.json',
    'frontend/vite.config.js',
    'frontend/index.html',
    'frontend/src/main.js',
    'frontend/src/App.vue',
    'frontend/src/api.js',
    'frontend/src/styles.css',
    'frontend/src/utils/MoleculeScene.js',
    'frontend/src/utils/FrameBuffer.js'
]

for f in frontend_files:
    if os.path.exists(f):
        print(f"[OK] {f} exists")
    else:
        print(f"[FAIL] {f} missing")

print("\n=== Testing Docker Configuration ===")
docker_files = [
    'docker-compose.yml',
    'backend/Dockerfile',
    'frontend/Dockerfile',
    'nginx/nginx.conf',
    '.dockerignore'
]

for f in docker_files:
    if os.path.exists(f):
        print(f"[OK] {f} exists")
    else:
        print(f"[FAIL] {f} missing")

print("\n=== All tests completed ===")
