import { getFrame, getFrames } from '../api.js'

export class FrameBuffer {
  constructor(trajectoryId, totalFrames, options = {}) {
    this.trajectoryId = trajectoryId
    this.totalFrames = totalFrames
    this.bufferSize = options.bufferSize || 100
    this.prefetchAhead = options.prefetchAhead || 30
    this.chunkSize = options.chunkSize || 20
    
    this.frames = new Map()
    this.loadingPromises = new Map()
    this.currentFrame = 0
    this.isPlaying = false
    this.lastLoadTime = 0
    this.minLoadInterval = 100
    
    this.onFrameLoaded = options.onFrameLoaded
    this.onBufferUpdate = options.onBufferUpdate
  }
  
  async init(startFrame = 0) {
    this.currentFrame = startFrame
    await this.loadFrame(startFrame)
    await this.prefetch(startFrame)
  }
  
  async loadFrame(frameIndex) {
    if (frameIndex < 0 || frameIndex >= this.totalFrames) {
      return null
    }
    
    if (this.frames.has(frameIndex)) {
      return this.frames.get(frameIndex)
    }
    
    if (this.loadingPromises.has(frameIndex)) {
      return this.loadingPromises.get(frameIndex)
    }
    
    const promise = (async () => {
      try {
        const frame = await getFrame(this.trajectoryId, frameIndex)
        this.frames.set(frameIndex, frame)
        this.loadingPromises.delete(frameIndex)
        
        if (this.onFrameLoaded) {
          this.onFrameLoaded(frameIndex, frame)
        }
        if (this.onBufferUpdate) {
          this.onBufferUpdate(this.getBufferStatus())
        }
        
        return frame
      } catch (error) {
        this.loadingPromises.delete(frameIndex)
        throw error
      }
    })()
    
    this.loadingPromises.set(frameIndex, promise)
    return promise
  }
  
  async loadFramesChunk(start, end) {
    const framesToLoad = []
    
    for (let i = start; i < Math.min(end, this.totalFrames); i++) {
      if (!this.frames.has(i) && !this.loadingPromises.has(i)) {
        framesToLoad.push(i)
      }
    }
    
    if (framesToLoad.length === 0) return
    
    try {
      const data = await getFrames(
        this.trajectoryId,
        framesToLoad[0],
        framesToLoad[framesToLoad.length - 1] + 1
      )
      
      data.frames.forEach((frame, idx) => {
        const frameIdx = data.start + idx
        if (!this.frames.has(frameIdx)) {
          this.frames.set(frameIdx, frame)
          if (this.onFrameLoaded) {
            this.onFrameLoaded(frameIdx, frame)
          }
        }
      })
      
      if (this.onBufferUpdate) {
        this.onBufferUpdate(this.getBufferStatus())
      }
    } catch (error) {
      console.error('Error loading frames chunk:', error)
    }
  }
  
  async prefetch(currentFrame) {
    const start = Math.max(0, currentFrame - Math.floor(this.bufferSize / 2))
    const end = Math.min(this.totalFrames, currentFrame + this.bufferSize)
    
    const missingFrames = []
    for (let i = start; i < end; i++) {
      if (!this.frames.has(i) && !this.loadingPromises.has(i)) {
        missingFrames.push(i)
      }
    }
    
    if (missingFrames.length === 0) return
    
    const chunks = []
    for (let i = 0; i < missingFrames.length; i += this.chunkSize) {
      chunks.push(missingFrames.slice(i, i + this.chunkSize))
    }
    
    for (const chunk of chunks) {
      if (chunk.length > 0) {
        await this.loadFramesChunk(chunk[0], chunk[chunk.length - 1] + 1)
      }
    }
  }
  
  async getFrame(frameIndex, prioritize = false) {
    this.currentFrame = frameIndex
    
    if (this.frames.has(frameIndex)) {
      if (prioritize) {
        this.schedulePrefetch(frameIndex)
      }
      return this.frames.get(frameIndex)
    }
    
    const frame = await this.loadFrame(frameIndex)
    
    if (prioritize) {
      this.schedulePrefetch(frameIndex)
    }
    
    return frame
  }
  
  schedulePrefetch(frameIndex) {
    if (this.prefetchTimeout) {
      clearTimeout(this.prefetchTimeout)
    }
    
    this.prefetchTimeout = setTimeout(() => {
      const aheadStart = frameIndex + 1
      const aheadEnd = Math.min(this.totalFrames, frameIndex + this.prefetchAhead)
      
      const behindStart = Math.max(0, frameIndex - 10)
      const behindEnd = frameIndex
      
      this.prefetch(frameIndex)
      
      this.cleanOldFrames(frameIndex)
    }, 50)
  }
  
  cleanOldFrames(currentFrame) {
    const keepStart = Math.max(0, currentFrame - this.bufferSize)
    const keepEnd = Math.min(this.totalFrames, currentFrame + this.bufferSize)
    
    const framesToDelete = []
    for (const [idx] of this.frames) {
      if (idx < keepStart || idx > keepEnd) {
        framesToDelete.push(idx)
      }
    }
    
    if (framesToDelete.length > this.bufferSize * 0.5) {
      framesToDelete.forEach(idx => {
        if (idx !== currentFrame) {
          this.frames.delete(idx)
        }
      })
      
      if (this.onBufferUpdate) {
        this.onBufferUpdate(this.getBufferStatus())
      }
    }
  }
  
  getBufferStatus() {
    return {
      total: this.totalFrames,
      loaded: this.frames.size,
      loading: this.loadingPromises.size,
      bufferSize: this.bufferSize,
      currentFrame: this.currentFrame
    }
  }
  
  getFrameSync(frameIndex) {
    return this.frames.get(frameIndex) || null
  }
  
  hasFrame(frameIndex) {
    return this.frames.has(frameIndex)
  }
  
  dispose() {
    if (this.prefetchTimeout) {
      clearTimeout(this.prefetchTimeout)
    }
    this.frames.clear()
    this.loadingPromises.clear()
  }
}
