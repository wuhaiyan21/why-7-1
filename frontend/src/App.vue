<template>
  <div class="app-container">
    <header class="header">
      <h1>🔬 分子动力学轨迹可视化工具</h1>
      <div class="upload-section">
        <span v-if="filename" class="file-info">{{ filename }}</span>
        <label class="upload-btn" :for="'file-upload'">
          {{ loading ? '加载中...' : '上传CSV文件' }}
        </label>
        <input
          id="file-upload"
          type="file"
          accept=".csv"
          class="file-input"
          @change="handleFileSelect"
          :disabled="loading"
        />
      </div>
    </header>

    <div class="main-content">
      <div class="viewer-container" ref="viewerContainer">
        <div v-if="!trajectoryId && !loading" class="upload-overlay">
          <h2>欢迎使用分子动力学可视化工具</h2>
          <p>上传包含时间步、原子编号、元素符号、三维坐标的CSV轨迹文件</p>
          <div
            class="upload-zone"
            :class="{ dragover: isDragging }"
            @click="triggerFileInput"
            @dragover.prevent="isDragging = true"
            @dragleave="isDragging = false"
            @drop.prevent="handleDrop"
          >
            <div class="upload-zone-icon">📁</div>
            <div>点击或拖拽CSV文件到此处</div>
          </div>
        </div>

        <div v-if="loading" class="loading">
          <div class="loading-spinner"></div>
          <div class="loading-text">{{ loadingText }}</div>
          <div v-if="uploadProgress > 0" style="margin-top: 10px; color: #888;">
            上传进度: {{ uploadProgress }}%
          </div>
        </div>

        <div v-if="trajectoryId" class="viewer-controls">
          <button class="viewer-btn" title="重置视角" @click="resetView">
            🔄
          </button>
          <button class="viewer-btn" title="显示坐标轴" @click="toggleAxes">
            📐
          </button>
          <button class="viewer-btn" title="显示所有元素" @click="showAllElements">
            👁
          </button>
        </div>

        <canvas ref="threeCanvas" class="three-canvas" v-show="trajectoryId"></canvas>
      </div>

      <aside class="sidebar">
        <div v-if="!trajectoryId" class="empty-state">
          <div class="empty-state-icon">📊</div>
          <p>上传轨迹文件后查看信息</p>
        </div>

        <template v-else>
          <div class="sidebar-section">
            <h3>体系信息</h3>
            <div class="info-grid">
              <span class="info-label">文件名称</span>
              <span class="info-value">{{ filename }}</span>
              <span class="info-label">总帧数</span>
              <span class="info-value">{{ numFrames }}</span>
              <span class="info-label">原子数</span>
              <span class="info-value">{{ numAtoms }}</span>
              <span class="info-label">元素种类</span>
              <span class="info-value">{{ elements.length }}</span>
              <span class="info-label">当前帧</span>
              <span class="info-value">{{ currentFrame + 1 }} / {{ numFrames }}</span>
              <span class="info-label">时间步</span>
              <span class="info-value">{{ currentTimestep }}</span>
              <span v-if="currentEnergy !== null" class="info-label">当前能量</span>
              <span v-if="currentEnergy !== null" class="info-value">{{ currentEnergy.toFixed(2) }}</span>
            </div>
          </div>

          <div class="sidebar-section">
            <h3>元素控制</h3>
            <div class="element-list">
              <div
                v-for="element in elements"
                :key="element"
                class="element-toggle"
                :class="{ hidden: !isElementVisible(element) }"
                @click="toggleElement(element)"
              >
                <span class="element-color" :style="{ background: getElementColor(element) }"></span>
                <span>{{ element }}</span>
              </div>
            </div>
          </div>

          <div class="sidebar-section" style="flex: 1; display: flex; flex-direction: column; min-height: 0;">
            <h3>总能量随时间变化</h3>
            <div class="energy-chart-container">
              <canvas ref="energyChartCanvas"></canvas>
            </div>
          </div>
        </template>
      </aside>
    </div>

    <div v-if="trajectoryId" class="bottom-panel">
      <div class="timeline-container">
        <div class="play-controls">
          <button class="control-btn" title="第一帧" @click="goToFirst">
            ⏮
          </button>
          <button class="control-btn" title="上一帧" @click="prevFrame">
            ◀
          </button>
          <button
            class="control-btn"
            :class="{ active: isPlaying }"
            :title="isPlaying ? '暂停' : '播放'"
            @click="togglePlay"
          >
            {{ isPlaying ? '⏸' : '▶' }}
          </button>
          <button class="control-btn" title="下一帧" @click="nextFrame">
            ▶
          </button>
          <button class="control-btn" title="最后一帧" @click="goToLast">
            ⏭
          </button>
        </div>

        <div class="speed-controls">
          <button
            v-for="speed in speeds"
            :key="speed.value"
            class="speed-btn"
            :class="{ active: currentSpeed === speed.value }"
            @click="setSpeed(speed.value)"
          >
            {{ speed.label }}
          </button>
        </div>

        <div class="slider-container">
          <input
            type="range"
            class="frame-slider"
            :min="0"
            :max="numFrames - 1"
            :value="currentFrame"
            @input="handleSliderInput"
            @change="handleSliderChange"
          />
          <span class="frame-info">
            帧 {{ currentFrame + 1 }} / {{ numFrames }}
            <span v-if="bufferStatus">
              (已缓存: {{ bufferStatus.loaded }})
            </span>
          </span>
        </div>
      </div>
    </div>

    <div
      v-if="hoveredAtom"
      class="tooltip"
      :style="{ left: hoveredAtom.screenX + 10 + 'px', top: hoveredAtom.screenY + 10 + 'px' }"
    >
      <div class="tooltip-label">原子 #{{ hoveredAtom.id }} ({{ hoveredAtom.element }})</div>
      <div class="tooltip-coords">
        X: {{ hoveredAtom.x.toFixed(3) }}<br />
        Y: {{ hoveredAtom.y.toFixed(3) }}<br />
        Z: {{ hoveredAtom.z.toFixed(3) }}
      </div>
    </div>
  </div>
</template>

<script setup>import { ref, onMounted, onUnmounted, nextTick } from 'vue';
import { Chart, registerables } from 'chart.js';
import annotationPlugin from 'chartjs-plugin-annotation';
import { MoleculeScene } from './utils/MoleculeScene.js';
import { FrameBuffer } from './utils/FrameBuffer.js';
import { uploadTrajectory, getEnergy } from './api.js';
Chart.register(...registerables, annotationPlugin);
const ELEMENT_COLORS = {
 'H': '#FFFFFF', 'C': '#909090', 'N': '#3050F8', 'O': '#FF0D0D',
 'F': '#90E050', 'P': '#FF8000', 'S': '#FFFF30', 'Cl': '#1FF01F',
 'Br': '#A62929', 'I': '#940094', 'default': '#FF1493'
};
const viewerContainer = ref(null);
const threeCanvas = ref(null);
const energyChartCanvas = ref(null);
const trajectoryId = ref(null);
const filename = ref('');
const numFrames = ref(0);
const numAtoms = ref(0);
const elements = ref([]);
const currentFrame = ref(0);
const currentTimestep = ref(0);
const currentEnergy = ref(null);
const isPlaying = ref(false);
const currentSpeed = ref(1);
const loading = ref(false);
const loadingText = ref('');
const uploadProgress = ref(0);
const isDragging = ref(false);
const hoveredAtom = ref(null);
const bufferStatus = ref(null);
const timestepsList = ref([]);
const speeds = [
 { label: '1x', value: 1 },
 { label: '2x', value: 2 },
 { label: '4x', value: 4 }
];
let moleculeScene = null;
let frameBuffer = null;
let energyChart = null;
let animationFrameId = null;
let lastFrameTime = 0;
let frameChangeSeq = 0;
const getElementColor = (element) => {
 return ELEMENT_COLORS[element] || ELEMENT_COLORS.default;
};
const isElementVisible = (element) => {
 return moleculeScene ? moleculeScene.isElementVisible(element) : true;
};
const initScene = () => {
 if (viewerContainer.value && !moleculeScene) {
 moleculeScene = new MoleculeScene(viewerContainer.value);
 moleculeScene.onAtomHover = (data) => {
 hoveredAtom.value = data;
 };
 }
};
const handleFileSelect = async (event) => {
 const file = event.target.files[0];
 if (file) {
 await processFile(file);
 }
};
const handleDrop = async (event) => {
 isDragging.value = false;
 const file = event.dataTransfer.files[0];
 if (file && file.name.endsWith('.csv')) {
 await processFile(file);
 }
};
const triggerFileInput = () => {
 document.getElementById('file-upload').click();
};
const processFile = async (file) => {
 loading.value = true;
 loadingText.value = '上传文件中...';
 uploadProgress.value = 0;
 filename.value = file.name;
 try {
 const response = await uploadTrajectory(file, (progress) => {
 uploadProgress.value = progress;
 });
 trajectoryId.value = response.trajectory_id;
 numFrames.value = response.info.num_frames;
 numAtoms.value = response.info.num_atoms;
 elements.value = response.info.elements;
 timestepsList.value = response.info.timesteps || [];
 currentFrame.value = 0;
 loadingText.value = '初始化数据...';
 initScene();
 frameBuffer = new FrameBuffer(trajectoryId.value, numFrames.value, {
 bufferSize: Math.min(200, Math.max(50, Math.floor(5000 / numAtoms.value))),
 onBufferUpdate: (status) => {
 bufferStatus.value = status;
 }
 });
 loadingText.value = '加载第一帧...';
 const firstFrame = await frameBuffer.getFrame(0, true);
 if (firstFrame && moleculeScene) {
 moleculeScene.updateFrame(firstFrame);
 currentTimestep.value = firstFrame.timestep;
 currentEnergy.value = firstFrame.energy;
 }
 loadingText.value = '加载能量数据...';
 await initEnergyChart();
 loading.value = false;
 loadingText.value = '';
 uploadProgress.value = 0;
 isPlaying.value = false;
 startPlayback();
 }
 catch (error) {
 console.error('Error processing file:', error);
 loading.value = false;
 loadingText.value = '';
 uploadProgress.value = 0;
 alert('文件加载失败: ' + (error.response?.data?.detail || error.message));
 trajectoryId.value = null;
 }
};
const initEnergyChart = async () => {
 try {
 const energyData = await getEnergy(trajectoryId.value);
 if (energyData.has_energy && energyChartCanvas.value) {
 timestepsList.value = energyData.timesteps;
 await nextTick();
 const ctx = energyChartCanvas.value.getContext('2d');
 const chartData = energyData.timesteps.map((ts, i) => ({
 x: ts,
 y: energyData.energy[i]
 }));
 const firstTs = energyData.timesteps[0];
 energyChart = new Chart(ctx, {
 type: 'line',
 data: {
 datasets: [{
 label: '总能量',
 data: chartData,
 borderColor: '#e94560',
 backgroundColor: 'rgba(233, 69, 96, 0.1)',
 borderWidth: 2,
 pointRadius: 0,
 fill: true,
 tension: 0.1
 }]
 },
 options: {
 responsive: true,
 maintainAspectRatio: false,
 parsing: false,
 interaction: {
 intersect: false,
 mode: 'nearest'
 },
 plugins: {
 legend: {
 display: false
 },
 tooltip: {
 enabled: true,
 backgroundColor: 'rgba(0, 0, 0, 0.9)',
 titleColor: '#e94560',
 bodyColor: '#fff',
 borderColor: '#333',
 borderWidth: 1,
 callbacks: {
 title: (items) => `时间步: ${items[0].parsed.x}`,
 label: (item) => `能量: ${item.parsed.y.toFixed(2)}`
 }
 },
 annotation: {
 annotations: {
 currentFrameLine: {
 type: 'line',
 xMin: firstTs,
 xMax: firstTs,
 borderColor: '#ffeb3b',
 borderWidth: 2,
 borderDash: [5, 5],
 drawTime: 'afterDatasetsDraw'
 }
 }
 }
 },
 scales: {
 x: {
 type: 'linear',
 display: true,
 grid: {
 color: 'rgba(255, 255, 255, 0.1)'
 },
 ticks: {
 color: '#888',
 maxTicksLimit: 6
 },
 title: {
 display: true,
 text: '时间步',
 color: '#888'
 }
 },
 y: {
 display: true,
 grid: {
 color: 'rgba(255, 255, 255, 0.1)'
 },
 ticks: {
 color: '#888'
 },
 title: {
 display: true,
 text: '能量',
 color: '#888'
 }
 }
 }
 }
 });
 }
 }
 catch (error) {
 console.error('Error loading energy data:', error);
 }
};
const updateEnergyChartMarker = (frameIndex) => {
 if (energyChart && timestepsList.value.length > 0) {
 const ts = timestepsList.value[frameIndex] ?? 0;
 energyChart.options.plugins.annotation.annotations.currentFrameLine.xMin = ts;
 energyChart.options.plugins.annotation.annotations.currentFrameLine.xMax = ts;
 energyChart.update('none');
 }
};
const applyFrameToUI = (frameIndex, frameData) => {
 currentTimestep.value = frameData.timestep;
 currentEnergy.value = frameData.energy;
 updateEnergyChartMarker(frameIndex);
};
const updateFrame = async (frameIndex) => {
 if (!frameBuffer || !moleculeScene) return;
 if (frameIndex < 0 || frameIndex >= numFrames.value) return;
 const seq = ++frameChangeSeq;
 const frame = frameBuffer.getFrameSync(frameIndex);
 if (frame) {
 moleculeScene.updateFramePositions(frame);
 applyFrameToUI(frameIndex, frame);
 return;
 }
 try {
 const loadedFrame = await frameBuffer.getFrame(frameIndex, true);
 if (seq !== frameChangeSeq) return;
 if (loadedFrame) {
 moleculeScene.updateFrame(loadedFrame);
 applyFrameToUI(frameIndex, loadedFrame);
 }
 } catch (error) {
 if (seq !== frameChangeSeq) return;
 console.error('Frame load error:', error);
 }
};
const startPlayback = () => {
 if (animationFrameId) {
 cancelAnimationFrame(animationFrameId);
 }
 const animate = (timestamp) => {
 if (isPlaying.value) {
 const interval = 1000 / (30 * currentSpeed.value);
 if (timestamp - lastFrameTime >= interval) {
 lastFrameTime = timestamp;
 const nextFrame = (currentFrame.value + 1) % numFrames.value;
 currentFrame.value = nextFrame;
 updateFrame(nextFrame);
 }
 }
 animationFrameId = requestAnimationFrame(animate);
 };
 animationFrameId = requestAnimationFrame(animate);
};
const togglePlay = () => {
 isPlaying.value = !isPlaying.value;
};
const setSpeed = (speed) => {
 currentSpeed.value = speed;
};
const prevFrame = () => {
 isPlaying.value = false;
 const prev = Math.max(0, currentFrame.value - 1);
 currentFrame.value = prev;
 updateFrame(prev);
};
const nextFrame = () => {
 isPlaying.value = false;
 const next = Math.min(numFrames.value - 1, currentFrame.value + 1);
 currentFrame.value = next;
 updateFrame(next);
};
const goToFirst = () => {
 isPlaying.value = false;
 currentFrame.value = 0;
 updateFrame(0);
};
const goToLast = () => {
 isPlaying.value = false;
 const last = numFrames.value - 1;
 currentFrame.value = last;
 updateFrame(last);
};
const handleSliderInput = (event) => {
 const frame = parseInt(event.target.value);
 currentFrame.value = frame;
 updateFrame(frame);
};
const handleSliderChange = (event) => {
 const frame = parseInt(event.target.value);
 currentFrame.value = frame;
 updateFrame(frame);
};
const toggleElement = (element) => {
 if (moleculeScene) {
 moleculeScene.toggleElement(element);
 }
};
const showAllElements = () => {
 if (moleculeScene) {
 moleculeScene.showAllElements();
 }
};
const resetView = () => {
 if (moleculeScene) {
 moleculeScene.resetView();
 }
};
const toggleAxes = () => {
 if (moleculeScene) {
 moleculeScene.toggleAxes();
 }
};
onMounted(() => {
 initScene();
});
onUnmounted(() => {
 if (animationFrameId) {
 cancelAnimationFrame(animationFrameId);
 }
 if (moleculeScene) {
 moleculeScene.dispose();
 }
 if (frameBuffer) {
 frameBuffer.dispose();
 }
 if (energyChart) {
 energyChart.destroy();
 }
});
</script>
