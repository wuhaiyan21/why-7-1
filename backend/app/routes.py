import os
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import JSONResponse
from typing import Optional, List
from .utils import (
    parse_csv, get_frame_data, get_trajectory_info,
    delete_trajectory, get_element_styles,
    get_frame_range, UPLOAD_DIR
)
from .models import UploadResponse, TrajectoryInfo, FrameData

router = APIRouter()

os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload", response_model=UploadResponse)
async def upload_trajectory(file: UploadFile = File(...)):
    if not file.filename and not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed")
    
    filepath = os.path.join(UPLOAD_DIR, file.filename)
    
    try:
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        result = parse_csv(filepath)
        
        info = get_trajectory_info(result['id'], file.filename)
        
        return UploadResponse(
            trajectory_id=result['id'],
            info=info
        )
    except ValueError as e:
        if os.path.exists(filepath):
            os.remove(filepath)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        if os.path.exists(filepath):
            os.remove(filepath)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@router.get("/trajectory/{trajectory_id}/info", response_model=TrajectoryInfo)
async def get_info(trajectory_id: str):
    info = get_trajectory_info(trajectory_id, "")
    if not info:
        raise HTTPException(status_code=404, detail="Trajectory not found")
    return info

@router.get("/trajectory/{trajectory_id}/frame/{frame_index}", response_model=FrameData)
async def get_frame(trajectory_id: str, frame_index: int):
    frame = get_frame_data(trajectory_id, frame_index)
    if not frame:
        raise HTTPException(status_code=404, detail="Frame not found")
    return frame

@router.get("/trajectory/{trajectory_id}/frames")
async def get_frames(
    trajectory_id: str,
    start: int = Query(0, ge=0),
    end: int = Query(100, ge=0)
):
    try:
        frames = get_frame_range(trajectory_id, start, end)
        return {
            "trajectory_id": trajectory_id,
            "start": start,
            "end": start + len(frames),
            "frames": frames
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/trajectory/{trajectory_id}/energy")
async def get_energy(trajectory_id: str):
    info = get_trajectory_info(trajectory_id, "")
    if not info:
        raise HTTPException(status_code=404, detail="Trajectory not found")
    
    if info.total_energy is None:
        return {
            "trajectory_id": trajectory_id,
            "has_energy": False,
            "energy": []
        }
    
    return {
        "trajectory_id": trajectory_id,
        "has_energy": True,
        "timesteps": info.timesteps,
        "energy": info.total_energy
    }

@router.delete("/trajectory/{trajectory_id}")
async def delete_traj(trajectory_id: str):
    success = delete_trajectory(trajectory_id)
    if not success:
        raise HTTPException(status_code=404, detail="Trajectory not found")
    return {"status": "success", "message": "Trajectory deleted"}

@router.get("/elements/styles")
async def get_styles():
    return get_element_styles()
