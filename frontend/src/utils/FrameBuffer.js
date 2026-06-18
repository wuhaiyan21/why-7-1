import { getFrame, getFrames } from '../api.js'

export class FrameBuffer {
  constructor(trajectoryId, totalFrames, options = {}) {
    this.trajectoryId = trajectoryId
    this.totalFrames = totalFrames
    this.bufferSize = options.bufferSize || 200
    this.prefetchAhead = options.prefetchAhead || 40
    this.chunkSize = options.chunkSize || 50

    this.frames = new Map()
    this.pending = new Map()
    this.currentFrame = 0
    this._prefetchTimer = null
    this._chunkInFlight = false

    this.onFrameLoaded = options.onFrameLoaded
    this.onBufferUpdate = options.onBufferUpdate
  }

  _emitBufferUpdate() {
    if (this.onBufferUpdate) {
      this.onBufferUpdate({
        total: this.totalFrames,
        loaded: this.frames.size,
        loading: this.pending.size,
        bufferSize: this.bufferSize,
        currentFrame: this.currentFrame
      })
    }
  }

  _storeFrame(frameIndex, frame) {
    if (frameIndex < 0 || frameIndex >= this.totalFrames) return
    if (this.frames.has(frameIndex)) return
    this.frames.set(frameIndex, frame)
    this.pending.delete(frameIndex)
    if (this.onFrameLoaded) {
      this.onFrameLoaded(frameIndex, frame)
    }
  }

  async loadFrame(frameIndex) {
    if (frameIndex < 0 || frameIndex >= this.totalFrames) return null
    if (this.frames.has(frameIndex)) return this.frames.get(frameIndex)
    if (this.pending.has(frameIndex)) return this.pending.get(frameIndex)

    const promise = (async () => {
      try {
        const frame = await getFrame(this.trajectoryId, frameIndex)
        this._storeFrame(frameIndex, frame)
        this._emitBufferUpdate()
        return frame
      } catch (error) {
        this.pending.delete(frameIndex)
        this._emitBufferUpdate()
        throw error
      }
    })()

    this.pending.set(frameIndex, promise)
    this._emitBufferUpdate()
    return promise
  }

  async _loadRange(rangeStart, rangeEnd) {
    const start = Math.max(0, rangeStart)
    const end = Math.min(this.totalFrames, rangeEnd)
    if (start >= end) return

    const missing = []
    for (let i = start; i < end; i++) {
      if (!this.frames.has(i) && !this.pending.has(i)) {
        missing.push(i)
      }
    }
    if (missing.length === 0) return

    if (this._chunkInFlight) return
    this._chunkInFlight = true

    const left = missing[0]
    const right = missing[missing.length - 1] + 1
    missing.forEach(i => {
      if (!this.pending.has(i)) {
        this.pending.set(i, Promise.resolve(null))
      }
    })
    this._emitBufferUpdate()

    try {
      const data = await getFrames(this.trajectoryId, left, right)
      data.frames.forEach((frame, idx) => {
        const fi = data.start + idx
        this._storeFrame(fi, frame)
      })
      this._emitBufferUpdate()
    } catch (error) {
      console.error('[FrameBuffer] chunk load error:', error)
      missing.forEach(i => this.pending.delete(i))
      this._emitBufferUpdate()
    } finally {
      this._chunkInFlight = false
    }
  }

  _prefetch() {
    const cur = this.currentFrame
    const aheadEnd = Math.min(this.totalFrames, cur + this.prefetchAhead)
    const behindStart = Math.max(0, cur - 10)

    this._loadRange(cur, aheadEnd)
    this._loadRange(behindStart, cur)

    this._cleanOld(cur)
  }

  schedulePrefetch(frameIndex) {
    this.currentFrame = frameIndex
    if (this._prefetchTimer) clearTimeout(this._prefetchTimer)
    this._prefetchTimer = setTimeout(() => this._prefetch(), 30)
  }

  _cleanOld(cur) {
    const keepStart = Math.max(0, cur - Math.floor(this.bufferSize * 0.7))
    const keepEnd = Math.min(this.totalFrames, cur + Math.floor(this.bufferSize * 1.3))

    if (this.frames.size <= this.bufferSize) return

    const toDelete = []
    for (const [idx] of this.frames) {
      if (idx < keepStart || idx > keepEnd) {
        if (idx !== cur) toDelete.push(idx)
      }
    }
    if (toDelete.length === 0) return
    if (toDelete.length < this.bufferSize * 0.25) return

    toDelete.forEach(idx => this.frames.delete(idx))
    this._emitBufferUpdate()
  }

  getFrame(frameIndex, prioritize = false) {
    this.currentFrame = frameIndex

    if (this.frames.has(frameIndex)) {
      if (prioritize) this.schedulePrefetch(frameIndex)
      return Promise.resolve(this.frames.get(frameIndex))
    }

    const promise = this.loadFrame(frameIndex)
    if (prioritize) this.schedulePrefetch(frameIndex)
    return promise
  }

  getFrameSync(frameIndex) {
    return this.frames.get(frameIndex) || null
  }

  hasFrame(frameIndex) {
    return this.frames.has(frameIndex)
  }

  dispose() {
    if (this._prefetchTimer) clearTimeout(this._prefetchTimer)
    this.frames.clear()
    this.pending.clear()
  }
}
