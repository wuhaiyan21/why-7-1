import axios from 'axios'

const API_BASE = '/api'

const api = axios.create({
  baseURL: API_BASE,
  timeout: 300000
})

export async function uploadTrajectory(file, onProgress) {
  const formData = new FormData()
  formData.append('file', file)
  
  const response = await api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress) {
        const percent = Math.round(
          (progressEvent.loaded * 100) / (progressEvent.total || 1)
        )
        onProgress(percent)
      }
    }
  })
  
  return response.data
}

export async function getTrajectoryInfo(trajectoryId) {
  const response = await api.get(`/trajectory/${trajectoryId}/info`)
  return response.data
}

export async function getFrame(trajectoryId, frameIndex) {
  const response = await api.get(`/trajectory/${trajectoryId}/frame/${frameIndex}`)
  return response.data
}

export async function getFrames(trajectoryId, start, end) {
  const response = await api.get(`/trajectory/${trajectoryId}/frames`, {
    params: { start, end }
  })
  return response.data
}

export async function getEnergy(trajectoryId) {
  const response = await api.get(`/trajectory/${trajectoryId}/energy`)
  return response.data
}

export async function getElementStyles() {
  const response = await api.get('/elements/styles')
  return response.data
}

export async function deleteTrajectory(trajectoryId) {
  const response = await api.delete(`/trajectory/${trajectoryId}`)
  return response.data
}

export default api
