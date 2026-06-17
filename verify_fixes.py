#!/usr/bin/env python3
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app.utils import parse_csv
import pandas as pd

sample = os.path.join(os.path.dirname(__file__), 'sample_data.csv')
if os.path.exists(sample):
    result = parse_csv(sample)
    print('[OK] Backend energy calculation verification:')
    print('  - Frames:', result['num_frames'])
    print('  - First 5 energy values:', result['total_energy'][:5])
    
    df = pd.read_csv(sample)
    ts_list = sorted(df['timestep'].unique())
    frame0_ts = ts_list[0]
    frame0_sum = df[df['timestep'] == frame0_ts]['energy'].sum()
    frame0_first = df[df['timestep'] == frame0_ts]['energy'].iloc[0]
    
    print('  - Frame 0 actual SUM: {:.2f}'.format(frame0_sum))
    print('  - Frame 0 actual FIRST: {:.2f}'.format(frame0_first))
    print('  - Our parsed energy[0]: {:.2f}'.format(result['total_energy'][0]))
    print('  - Match SUM:', abs(result['total_energy'][0] - frame0_sum) < 0.01)
    print('  - Match FIRST:', abs(result['total_energy'][0] - frame0_first) < 0.01)
    print()
    
    print('[OK] Dockerfile architecture:')
    frontend_dockerfile = os.path.join(os.path.dirname(__file__), 'frontend', 'Dockerfile')
    with open(frontend_dockerfile) as f:
        content = f.read()
    print('  - Frontend uses nginx final stage:', 'FROM nginx:alpine' in content)
    print('  - Frontend build tools installed:', 'apk add' in content)
    
    print()
    print('[OK] docker-compose:')
    dc_file = os.path.join(os.path.dirname(__file__), 'docker-compose.yml')
    with open(dc_file) as f:
        dc = f.read()
    print('  - frontend service expose 80:', 'expose:' in dc and '"80"' in dc)
    print('  - No frontend-dist volume:', 'frontend-dist' not in dc)
    
    print()
    print('[OK] App.vue fixes:')
    app_file = os.path.join(os.path.dirname(__file__), 'frontend', 'src', 'App.vue')
    with open(app_file, encoding='utf-8') as f:
        app = f.read()
    print('  - Uses linear x-axis for chart:', "type: 'linear'" in app)
    print('  - Uses timesteps for marker:', "timestepsList.value[currentFrame.value]" in app)
    print('  - isPlaying default false:', "isPlaying.value = false;" in app)
    print('  - Object-style chart data:', "x: ts," in app and "y: energyData.energy[i]" in app)
else:
    print('Sample file not found:', sample)
