from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Tuple
import numpy as np

ELEMENT_COLORS = {
    'H': '#FFFFFF',
    'C': '#909090',
    'N': '#3050F8',
    'O': '#FF0D0D',
    'F': '#90E050',
    'P': '#FF8000',
    'S': '#FFFF30',
    'Cl': '#1FF01F',
    'Br': '#A62929',
    'I': '#940094',
    'He': '#D9FFFF',
    'Li': '#CC80FF',
    'Be': '#C2FF00',
    'B': '#FFB5B5',
    'Ne': '#B3E3F5',
    'Na': '#AB5CF2',
    'Mg': '#8AFF00',
    'Al': '#BFA6A6',
    'Si': '#F0C8A0',
    'Ar': '#80D1E3',
    'K': '#8F40D4',
    'Ca': '#3DFF00',
    'Fe': '#E06633',
    'Zn': '#7D80B0',
    'Cu': '#C88033',
    'Ni': '#50D050',
    'Co': '#0000FF',
    'Mn': '#9C7AC7',
    'Cr': '#8A99C7',
    'V': '#C0C0C0',
    'Ti': '#BFC2C7',
    'Sc': '#E6E6E6',
    'default': '#FF1493'
}

ELEMENT_RADII = {
    'H': 0.31, 'He': 0.28, 'Li': 1.28, 'Be': 0.96, 'B': 0.84, 'C': 0.76,
    'N': 0.71, 'O': 0.66, 'F': 0.57, 'Ne': 0.58, 'Na': 1.66, 'Mg': 1.41,
    'Al': 1.21, 'Si': 1.11, 'P': 1.07, 'S': 1.05, 'Cl': 1.02, 'Ar': 1.06,
    'K': 2.03, 'Ca': 1.76, 'Sc': 1.70, 'Ti': 1.60, 'V': 1.53, 'Cr': 1.39,
    'Mn': 1.39, 'Fe': 1.32, 'Co': 1.26, 'Ni': 1.24, 'Cu': 1.32, 'Zn': 1.22,
    'default': 1.0
}

class AtomData(BaseModel):
    id: int
    element: str
    x: float
    y: float
    z: float

class FrameData(BaseModel):
    timestep: int
    atoms: List[AtomData]
    bonds: List[Tuple[int, int]]
    energy: Optional[float] = None

class TrajectoryInfo(BaseModel):
    id: str
    filename: str
    num_frames: int
    num_atoms: int
    elements: List[str]
    total_energy: Optional[List[float]] = None
    timesteps: List[int]

class FrameChunk(BaseModel):
    frame_index: int
    timestep: int
    atoms: List[AtomData]
    bonds: List[Tuple[int, int]]
    energy: Optional[float] = None

class UploadResponse(BaseModel):
    trajectory_id: str
    info: TrajectoryInfo
