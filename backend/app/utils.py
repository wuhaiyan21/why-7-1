import pandas as pd
import numpy as np
import uuid
import os
from typing import List, Dict, Tuple, Optional
from scipy.spatial.distance import cdist
from .models import AtomData, FrameData, TrajectoryInfo, ELEMENT_COLORS, ELEMENT_RADII

UPLOAD_DIR = os.environ.get('UPLOAD_DIR', '/app/uploads')
BOND_THRESHOLD = float(os.environ.get('BOND_THRESHOLD', '1.6'))
MAX_FRAMES = int(os.environ.get('MAX_FRAMES', '10000'))

trajectory_cache: Dict[str, Dict] = {}

def parse_csv(filepath: str) -> Dict:
    df = pd.read_csv(filepath)
    
    required_cols = ['timestep', 'atom_id', 'element', 'x', 'y', 'z']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"CSV missing required column: {col}")
    
    df['element'] = df['element'].astype(str).str.strip()
    
    has_energy = 'energy' in df.columns
    
    timesteps = sorted(df['timestep'].unique())
    
    if len(timesteps) > MAX_FRAMES:
        step = len(timesteps) // MAX_FRAMES
        timesteps = timesteps[::step]
        df = df[df['timestep'].isin(timesteps)]
        timesteps = sorted(df['timestep'].unique())
    
    num_frames = len(timesteps)
    elements = sorted(df['element'].unique().tolist())
    
    atoms_per_frame = df.groupby('timestep').size()
    num_atoms = int(atoms_per_frame.mode().iloc[0])
    
    total_energy = None
    if has_energy:
        energy_sum = df.groupby('timestep')['energy'].sum()
        energy_first = df.groupby('timestep')['energy'].first()
        energy_count = df.groupby('timestep')['energy'].count()
        
        use_sum = False
        for ts in timesteps[:min(10, len(timesteps))]:
            s = energy_sum.get(ts, 0.0)
            f = energy_first.get(ts, 0.0)
            c = energy_count.get(ts, 1)
            if abs(s - f) > 1e-10 and c > 1:
                use_sum = True
                break
        
        if use_sum:
            total_energy = [float(energy_sum.get(ts, 0.0)) for ts in timesteps]
        else:
            total_energy = [float(energy_first.get(ts, 0.0)) for ts in timesteps]
    
    trajectory_id = str(uuid.uuid4())
    
    trajectory_cache[trajectory_id] = {
        'df': df,
        'timesteps': timesteps,
        'num_frames': num_frames,
        'num_atoms': num_atoms,
        'elements': elements,
        'total_energy': total_energy,
        'has_energy': has_energy,
        'bonds_cache': {},
        'atom_ids': sorted(df['atom_id'].unique().tolist())
    }
    
    return {
        'id': trajectory_id,
        'timesteps': timesteps,
        'num_frames': num_frames,
        'num_atoms': num_atoms,
        'elements': elements,
        'total_energy': total_energy
    }

def get_element_color(element: str) -> str:
    return ELEMENT_COLORS.get(element, ELEMENT_COLORS['default'])

def get_element_radius(element: str) -> float:
    return ELEMENT_RADII.get(element, ELEMENT_RADII['default'])

def calculate_bonds(coords: np.ndarray, atom_ids: List[int], frame_idx: int, trajectory_id: str) -> List[Tuple[int, int]]:
    cache = trajectory_cache[trajectory_id]
    
    if frame_idx in cache['bonds_cache']:
        return cache['bonds_cache'][frame_idx]
    
    n = len(coords)
    if n == 0:
        return []
    
    dist_matrix = cdist(coords, coords)
    
    bonds = []
    for i in range(n):
        for j in range(i + 1, n):
            if dist_matrix[i, j] < BOND_THRESHOLD:
                bonds.append((atom_ids[i], atom_ids[j]))
    
    cache['bonds_cache'][frame_idx] = bonds
    return bonds

def get_frame_data(trajectory_id: str, frame_index: int) -> Optional[FrameData]:
    if trajectory_id not in trajectory_cache:
        return None
    
    cache = trajectory_cache[trajectory_id]
    timesteps = cache['timesteps']
    
    if frame_index < 0 or frame_index >= len(timesteps):
        return None
    
    timestep = timesteps[frame_index]
    df = cache['df']
    
    frame_df = df[df['timestep'] == timestep].sort_values('atom_id')
    
    atoms = []
    coords = []
    atom_ids = []
    
    for _, row in frame_df.iterrows():
        atom = AtomData(
            id=int(row['atom_id']),
            element=str(row['element']),
            x=float(row['x']),
            y=float(row['y']),
            z=float(row['z'])
        )
        atoms.append(atom)
        coords.append([row['x'], row['y'], row['z']])
        atom_ids.append(int(row['atom_id']))
    
    coords_array = np.array(coords)
    bonds = calculate_bonds(coords_array, atom_ids, frame_index, trajectory_id)
    
    energy = None
    if cache['has_energy'] and cache['total_energy'] is not None:
        energy = cache['total_energy'][frame_index]
    
    return FrameData(
        timestep=int(timestep),
        atoms=atoms,
        bonds=bonds,
        energy=energy
    )

def get_frame_range(trajectory_id: str, start: int, end: int) -> List[FrameData]:
    frames = []
    for i in range(start, min(end, len(trajectory_cache[trajectory_id]['timesteps']))):
        frame = get_frame_data(trajectory_id, i)
        if frame:
            frames.append(frame)
    return frames

def get_trajectory_info(trajectory_id: str, filename: str) -> Optional[TrajectoryInfo]:
    if trajectory_id not in trajectory_cache:
        return None
    
    cache = trajectory_cache[trajectory_id]
    
    return TrajectoryInfo(
        id=trajectory_id,
        filename=filename,
        num_frames=cache['num_frames'],
        num_atoms=cache['num_atoms'],
        elements=cache['elements'],
        total_energy=cache['total_energy'],
        timesteps=cache['timesteps']
    )

def delete_trajectory(trajectory_id: str) -> bool:
    if trajectory_id in trajectory_cache:
        del trajectory_cache[trajectory_id]
        return True
    return False

def get_element_styles() -> Dict[str, Dict]:
    return {
        element: {
            'color': get_element_color(element),
            'radius': get_element_radius(element)
        }
        for element in ELEMENT_COLORS
    }
