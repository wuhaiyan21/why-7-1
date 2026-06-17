#!/usr/bin/env python3
import pandas as pd
import numpy as np
import argparse
import os

def generate_trajectory(num_frames=100, num_atoms=50, output_file='test_trajectory.csv'):
    timesteps = np.arange(num_frames) * 10
    
    elements = ['H', 'C', 'N', 'O', 'S', 'P']
    atom_elements = np.random.choice(elements, size=num_atoms)
    
    base_positions = np.random.uniform(-5, 5, size=(num_atoms, 3))
    
    data = []
    for frame_idx, timestep in enumerate(timesteps):
        phase = frame_idx * 0.1
        for atom_id in range(num_atoms):
            element = atom_elements[atom_id]
            base = base_positions[atom_id]
            
            oscillation = np.array([
                np.sin(phase + atom_id * 0.5) * 0.5,
                np.cos(phase + atom_id * 0.7) * 0.3,
                np.sin(phase * 0.8 + atom_id * 0.3) * 0.4
            ])
            
            pos = base + oscillation
            
            energy = -1000 + np.sin(frame_idx * 0.05) * 50 + np.random.normal(0, 5)
            
            data.append({
                'timestep': timestep,
                'atom_id': atom_id + 1,
                'element': element,
                'x': pos[0],
                'y': pos[1],
                'z': pos[2],
                'energy': energy
            })
    
    df = pd.DataFrame(data)
    df.to_csv(output_file, index=False)
    print(f"Generated {output_file} with {num_frames} frames and {num_atoms} atoms")
    print(f"File size: {os.path.getsize(output_file) / 1024 / 1024:.2f} MB")
    return df

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate test MD trajectory data')
    parser.add_argument('--frames', type=int, default=100, help='Number of frames')
    parser.add_argument('--atoms', type=int, default=50, help='Number of atoms')
    parser.add_argument('--output', type=str, default='test_trajectory.csv', help='Output file name')
    args = parser.parse_args()
    
    generate_trajectory(args.frames, args.atoms, args.output)
