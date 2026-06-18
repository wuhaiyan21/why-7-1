import pandas as pd
import numpy as np
import uuid
import os
import math
from typing import List, Dict, Tuple, Optional
from scipy.spatial.distance import cdist
from .models import AtomData, FrameData, TrajectoryInfo, ELEMENT_COLORS, ELEMENT_RADII

UPLOAD_DIR = os.environ.get('UPLOAD_DIR', '/app/uploads')
BOND_THRESHOLD = float(os.environ.get('BOND_THRESHOLD', '1.6'))
MAX_FRAMES = int(os.environ.get('MAX_FRAMES', '10000'))
BOND_MAX_ATOMS = int(os.environ.get('BOND_MAX_ATOMS', '500'))

trajectory_cache: Dict[str, Dict] = {}


def _build_frame_atoms_cache(df: pd.DataFrame, timesteps: List) -> List[List[Dict]]:
    frames_cache = []
    sorted_df = df.sort_values(['timestep', 'atom_id'])
    grouped = sorted_df.groupby('timestep', sort=True)

    for ts in timesteps:
        if ts not in grouped.groups:
            frames_cache.append([])
            continue
        g = grouped.get_group(ts)
        atom_list = []
        for row in g.itertuples(index=False):
            atom_list.append({
                'id': int(row.atom_id),
                'element': str(row.element),
                'x': float(row.x),
                'y': float(row.y),
                'z': float(row.z)
            })
        frames_cache.append(atom_list)
    return frames_cache


def parse_csv(filepath: str) -> Dict:
    try:
        df = pd.read_csv(filepath)

        required_cols = ['timestep', 'atom_id', 'element', 'x', 'y', 'z']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"CSV missing required column: {col}")

        df['element'] = df['element'].astype(str).str.strip()
        for coord_col in ['x', 'y', 'z']:
            df[coord_col] = pd.to_numeric(df[coord_col], errors='coerce')
        df = df.dropna(subset=['x', 'y', 'z'])
        df['atom_id'] = df['atom_id'].astype(int)
        df['timestep'] = pd.to_numeric(df['timestep'], errors='coerce').astype(int)
        df = df.dropna(subset=['timestep'])

        has_energy = 'energy' in df.columns
        if has_energy:
            df['energy'] = pd.to_numeric(df['energy'], errors='coerce').fillna(0.0)

        timesteps = sorted(df['timestep'].unique().tolist())

        if len(timesteps) > MAX_FRAMES:
            ratio = len(timesteps) / MAX_FRAMES
            selected_idx = [int(i * ratio) for i in range(MAX_FRAMES)]
            selected_timesteps = [timesteps[i] for i in selected_idx if i < len(timesteps)]
            timesteps = sorted(set(selected_timesteps))
            df = df[df['timestep'].isin(timesteps)]
            timesteps = sorted(df['timestep'].unique().tolist())

        num_frames = len(timesteps)
        elements = sorted(df['element'].unique().tolist())

        atoms_per_frame = df.groupby('timestep').size()
        if len(atoms_per_frame) == 0:
            raise ValueError("No valid frames in CSV")
        num_atoms = int(atoms_per_frame.mode().iloc[0])

        total_energy = None
        if has_energy:
            energy_sum = df.groupby('timestep')['energy'].sum()
            energy_first = df.groupby('timestep')['energy'].first()
            energy_count = df.groupby('timestep')['energy'].count()

            use_sum = False
            check_count = min(10, len(timesteps))
            for ts in timesteps[:check_count]:
                s = float(energy_sum.get(ts, 0.0))
                f = float(energy_first.get(ts, 0.0))
                c = int(energy_count.get(ts, 1))
                if abs(s - f) > 1e-6 and c > 1:
                    use_sum = True
                    break

            if use_sum:
                total_energy = [float(energy_sum.get(ts, 0.0)) for ts in timesteps]
            else:
                total_energy = [float(energy_first.get(ts, 0.0)) for ts in timesteps]

        trajectory_id = str(uuid.uuid4())

        frames_cache = _build_frame_atoms_cache(df, timesteps)

        trajectory_cache[trajectory_id] = {
            'timesteps': timesteps,
            'num_frames': num_frames,
            'num_atoms': num_atoms,
            'elements': elements,
            'total_energy': total_energy,
            'has_energy': has_energy,
            'frames_cache': frames_cache,
            'bonds_cache': {}
        }

        return {
            'id': trajectory_id,
            'timesteps': timesteps,
            'num_frames': num_frames,
            'num_atoms': num_atoms,
            'elements': elements,
            'total_energy': total_energy
        }
    except Exception:
        raise


def get_element_color(element: str) -> str:
    return ELEMENT_COLORS.get(element, ELEMENT_COLORS['default'])


def get_element_radius(element: str) -> float:
    return ELEMENT_RADII.get(element, ELEMENT_RADII['default'])


def calculate_bonds(atom_list: List[Dict], frame_idx: int, trajectory_id: str) -> List[Tuple[int, int]]:
    try:
        cache = trajectory_cache[trajectory_id]

        if frame_idx in cache['bonds_cache']:
            return cache['bonds_cache'][frame_idx]

        n = len(atom_list)
        if n == 0 or n > BOND_MAX_ATOMS:
            cache['bonds_cache'][frame_idx] = []
            return []

        coords = np.array([[a['x'], a['y'], a['z']] for a in atom_list], dtype=np.float32)
        atom_ids = [a['id'] for a in atom_list]

        if n <= 1:
            cache['bonds_cache'][frame_idx] = []
            return []

        dist_matrix = cdist(coords, coords)
        threshold = BOND_THRESHOLD

        bonds = []
        for i in range(n):
            for j in range(i + 1, n):
                if dist_matrix[i, j] < threshold:
                    bonds.append((atom_ids[i], atom_ids[j]))

        cache['bonds_cache'][frame_idx] = bonds
        return bonds
    except Exception:
        return []


def get_frame_data(trajectory_id: str, frame_index: int) -> Optional[FrameData]:
    try:
        if trajectory_id not in trajectory_cache:
            return None

        cache = trajectory_cache[trajectory_id]
        timesteps = cache['timesteps']
        frames_cache = cache['frames_cache']

        if frame_index < 0 or frame_index >= len(timesteps):
            return None
        if frame_index >= len(frames_cache):
            return None

        timestep = timesteps[frame_index]
        atom_list = frames_cache[frame_index]

        atoms = [
            AtomData(
                id=a['id'],
                element=a['element'],
                x=a['x'],
                y=a['y'],
                z=a['z']
            )
            for a in atom_list
        ]

        bonds = calculate_bonds(atom_list, frame_index, trajectory_id)

        energy = None
        if cache['has_energy'] and cache['total_energy'] is not None:
            if frame_index < len(cache['total_energy']):
                energy = float(cache['total_energy'][frame_index])

        return FrameData(
            timestep=int(timestep),
            atoms=atoms,
            bonds=bonds,
            energy=energy
        )
    except Exception as e:
        print(f"[ERROR] get_frame_data failed: {e}")
        return None


def get_frame_range(trajectory_id: str, start: int, end: int) -> List[FrameData]:
    try:
        if trajectory_id not in trajectory_cache:
            return []
        cache = trajectory_cache[trajectory_id]
        total = len(cache['timesteps'])
        s = max(0, int(start))
        e = min(int(end), total)
        frames = []
        for i in range(s, e):
            frame = get_frame_data(trajectory_id, i)
            if frame:
                frames.append(frame)
        return frames
    except Exception as e:
        print(f"[ERROR] get_frame_range failed: {e}")
        return []


def get_trajectory_info(trajectory_id: str, filename: str) -> Optional[TrajectoryInfo]:
    try:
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
    except Exception as e:
        print(f"[ERROR] get_trajectory_info failed: {e}")
        return None


def delete_trajectory(trajectory_id: str) -> bool:
    try:
        if trajectory_id in trajectory_cache:
            del trajectory_cache[trajectory_id]
            return True
        return False
    except Exception:
        return False


def get_element_styles() -> Dict[str, Dict]:
    return {
        element: {
            'color': get_element_color(element),
            'radius': get_element_radius(element)
        }
        for element in ELEMENT_COLORS
    }
