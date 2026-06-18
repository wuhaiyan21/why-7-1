#!/usr/bin/env python3
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

import pandas as pd
import numpy as np

from app.utils import parse_csv, get_frame_data, trajectory_cache

sample = os.path.join(os.path.dirname(__file__), 'sample_data.csv')
print('Testing backend with sample_data.csv...')
print('=' * 60)

result = parse_csv(sample)
tid = result['id']
print('[OK] Parsed, trajectory_id =', tid[:12] + '...')
print('     num_frames =', result['num_frames'])
print('     num_atoms  =', result['num_atoms'])
print()

cache = trajectory_cache[tid]
print('Cache keys:', list(cache.keys()))
print('timesteps sample (first 10):', cache['timesteps'][:10])
print('len(timesteps):', len(cache['timesteps']))
print()

print('Test: fetching frames 0..5 one by one')
for i in range(6):
    try:
        frame = get_frame_data(tid, i)
        if frame is None:
            print(f'  [FAIL] frame {i}: returned None')
        else:
            print(f'  [OK]   frame {i}: ts={frame.timestep}, atoms={len(frame.atoms)}, bonds={len(frame.bonds)}, energy={frame.energy:.2f}')
    except Exception as e:
        print(f'  [CRASH] frame {i}: {e}')
        import traceback
        traceback.print_exc()

print()
print('Test: fetching frame with out-of-range index')
try:
    bad = get_frame_data(tid, 99999)
    print(f'  Result: {bad} (expected None)')
except Exception as e:
    print(f'  CRASH: {e}')

print()
print('Test: invalid trajectory id')
try:
    bad = get_frame_data('non-existent-id', 0)
    print(f'  Result: {bad} (expected None)')
except Exception as e:
    print(f'  CRASH: {e}')

print()
print('=' * 60)
print('Checking bond cache size:', len(cache['bonds_cache']))
