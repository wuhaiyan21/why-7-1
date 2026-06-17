import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'

const ELEMENT_COLORS = {
  'H': 0xFFFFFF, 'C': 0x909090, 'N': 0x3050F8, 'O': 0xFF0D0D,
  'F': 0x90E050, 'P': 0xFF8000, 'S': 0xFFFF30, 'Cl': 0x1FF01F,
  'Br': 0xA62929, 'I': 0x940094, 'default': 0xFF1493
}

const ELEMENT_RADII = {
  'H': 0.31, 'C': 0.76, 'N': 0.71, 'O': 0.66, 'F': 0.57,
  'P': 1.07, 'S': 1.05, 'Cl': 1.02, 'Br': 1.14, 'I': 1.33,
  'default': 0.5
}

export class MoleculeScene {
  constructor(container) {
    this.container = container
    this.atoms = new Map()
    this.bonds = []
    this.hiddenElements = new Set()
    this.raycaster = new THREE.Raycaster()
    this.mouse = new THREE.Vector2()
    this.hoveredAtom = null
    this.onAtomHover = null
    
    this.init()
  }
  
  init() {
    const { clientWidth: width, clientHeight: height } = this.container
    
    this.scene = new THREE.Scene()
    this.scene.background = new THREE.Color(0x0a0a1a)
    
    this.camera = new THREE.PerspectiveCamera(60, width / height, 0.1, 1000)
    this.camera.position.set(0, 0, 20)
    
    this.renderer = new THREE.WebGLRenderer({ antialias: true })
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    this.renderer.setSize(width, height)
    this.renderer.shadowMap.enabled = true
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap
    this.container.appendChild(this.renderer.domElement)
    
    this.controls = new OrbitControls(this.camera, this.renderer.domElement)
    this.controls.enableDamping = true
    this.controls.dampingFactor = 0.05
    this.controls.minDistance = 5
    this.controls.maxDistance = 100
    
    this.addLights()
    
    this.atomGroup = new THREE.Group()
    this.bondGroup = new THREE.Group()
    this.scene.add(this.atomGroup)
    this.scene.add(this.bondGroup)
    
    this.addAxesHelper()
    
    this.animate()
    
    window.addEventListener('resize', () => this.onResize())
    this.renderer.domElement.addEventListener('mousemove', (e) => this.onMouseMove(e))
    this.renderer.domElement.addEventListener('mouseleave', () => this.onMouseLeave())
  }
  
  addLights() {
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.6)
    this.scene.add(ambientLight)
    
    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8)
    directionalLight.position.set(10, 10, 10)
    directionalLight.castShadow = true
    directionalLight.shadow.mapSize.width = 2048
    directionalLight.shadow.mapSize.height = 2048
    this.scene.add(directionalLight)
    
    const backLight = new THREE.DirectionalLight(0xffffff, 0.3)
    backLight.position.set(-10, -10, -10)
    this.scene.add(backLight)
  }
  
  addAxesHelper() {
    this.axesHelper = new THREE.AxesHelper(5)
    this.axesHelper.visible = false
    this.scene.add(this.axesHelper)
  }
  
  toggleAxes() {
    this.axesHelper.visible = !this.axesHelper.visible
  }
  
  getElementColor(element) {
    return ELEMENT_COLORS[element] || ELEMENT_COLORS.default
  }
  
  getElementRadius(element) {
    return ELEMENT_RADII[element] || ELEMENT_RADII.default
  }
  
  createAtom(atomData, index) {
    const radius = this.getElementRadius(atomData.element) * 0.5
    const geometry = new THREE.SphereGeometry(radius, 16, 16)
    const color = this.getElementColor(atomData.element)
    const material = new THREE.MeshPhongMaterial({
      color: color,
      shininess: 100,
      specular: 0x333333
    })
    
    const mesh = new THREE.Mesh(geometry, material)
    mesh.position.set(atomData.x, atomData.y, atomData.z)
    mesh.castShadow = true
    mesh.receiveShadow = true
    mesh.userData = {
      atomId: atomData.id,
      element: atomData.element,
      index: index
    }
    
    return mesh
  }
  
  createBond(atom1Pos, atom2Pos) {
    const start = new THREE.Vector3(atom1Pos.x, atom1Pos.y, atom1Pos.z)
    const end = new THREE.Vector3(atom2Pos.x, atom2Pos.y, atom2Pos.z)
    const direction = end.clone().sub(start)
    const length = direction.length()
    
    const geometry = new THREE.CylinderGeometry(0.15, 0.15, length, 8)
    geometry.translate(0, length / 2, 0)
    geometry.rotateX(Math.PI / 2)
    
    const material = new THREE.MeshPhongMaterial({
      color: 0x888888,
      shininess: 50
    })
    
    const mesh = new THREE.Mesh(geometry, material)
    mesh.position.copy(start)
    mesh.lookAt(end)
    
    return mesh
  }
  
  updateFrame(frameData) {
    this.clearScene()
    
    const atomPositions = new Map()
    
    frameData.atoms.forEach((atomData, index) => {
      const atom = this.createAtom(atomData, index)
      atomPositions.set(atomData.id, { x: atomData.x, y: atomData.y, z: atomData.z })
      
      if (this.hiddenElements.has(atomData.element)) {
        atom.visible = false
      }
      
      this.atoms.set(atomData.id, atom)
      this.atomGroup.add(atom)
    })
    
    frameData.bonds.forEach(([id1, id2]) => {
      const pos1 = atomPositions.get(id1)
      const pos2 = atomPositions.get(id2)
      if (pos1 && pos2) {
        const bond = this.createBond(pos1, pos2)
        const el1 = this.atoms.get(id1)?.userData.element
        const el2 = this.atoms.get(id2)?.userData.element
        
        if (this.hiddenElements.has(el1) || this.hiddenElements.has(el2)) {
          bond.visible = false
        }
        
        bond.userData = { atomIds: [id1, id2] }
        this.bonds.push(bond)
        this.bondGroup.add(bond)
      }
    })
    
    this.centerCamera()
  }
  
  updateFramePositions(frameData) {
    const atomPositions = new Map()
    
    frameData.atoms.forEach((atomData) => {
      const atom = this.atoms.get(atomData.id)
      if (atom) {
        atom.position.set(atomData.x, atomData.y, atomData.z)
      }
      atomPositions.set(atomData.id, { x: atomData.x, y: atomData.y, z: atomData.z })
    })
    
    this.bonds.forEach((bond) => {
      const [id1, id2] = bond.userData.atomIds
      const pos1 = atomPositions.get(id1)
      const pos2 = atomPositions.get(id2)
      
      if (pos1 && pos2) {
        const start = new THREE.Vector3(pos1.x, pos1.y, pos1.z)
        const end = new THREE.Vector3(pos2.x, pos2.y, pos2.z)
        const direction = end.clone().sub(start)
        const length = direction.length()
        
        bond.scale.y = length
        bond.position.copy(start)
        bond.lookAt(end)
      }
    })
  }
  
  clearScene() {
    this.atoms.forEach((atom) => {
      atom.geometry.dispose()
      atom.material.dispose()
    })
    this.atoms.clear()
    
    this.bonds.forEach((bond) => {
      bond.geometry.dispose()
      bond.material.dispose()
    })
    this.bonds = []
    
    while (this.atomGroup.children.length > 0) {
      this.atomGroup.remove(this.atomGroup.children[0])
    }
    while (this.bondGroup.children.length > 0) {
      this.bondGroup.remove(this.bondGroup.children[0])
    }
  }
  
  centerCamera() {
    if (this.atoms.size === 0) return
    
    const box = new THREE.Box3()
    this.atoms.forEach((atom) => {
      box.expandByObject(atom)
    })
    
    const center = box.getCenter(new THREE.Vector3())
    const size = box.getSize(new THREE.Vector3())
    const maxDim = Math.max(size.x, size.y, size.z)
    const fov = this.camera.fov * (Math.PI / 180)
    let cameraZ = Math.abs(maxDim / 2 / Math.tan(fov / 2))
    cameraZ *= 2
    
    this.controls.target.copy(center)
    this.camera.position.set(center.x, center.y, center.z + cameraZ)
    this.camera.lookAt(center)
    this.controls.update()
  }
  
  toggleElement(element) {
    if (this.hiddenElements.has(element)) {
      this.hiddenElements.delete(element)
    } else {
      this.hiddenElements.add(element)
    }
    
    this.atoms.forEach((atom) => {
      if (atom.userData.element === element) {
        atom.visible = !this.hiddenElements.has(element)
      }
    })
    
    this.bonds.forEach((bond) => {
      const [id1, id2] = bond.userData.atomIds
      const el1 = this.atoms.get(id1)?.userData.element
      const el2 = this.atoms.get(id2)?.userData.element
      bond.visible = !this.hiddenElements.has(el1) && !this.hiddenElements.has(el2)
    })
  }
  
  showElement(element) {
    this.hiddenElements.delete(element)
    this.atoms.forEach((atom) => {
      if (atom.userData.element === element) {
        atom.visible = true
      }
    })
    this.bonds.forEach((bond) => {
      const [id1, id2] = bond.userData.atomIds
      const el1 = this.atoms.get(id1)?.userData.element
      const el2 = this.atoms.get(id2)?.userData.element
      if (!this.hiddenElements.has(el1) && !this.hiddenElements.has(el2)) {
        bond.visible = true
      }
    })
  }
  
  hideElement(element) {
    this.hiddenElements.add(element)
    this.atoms.forEach((atom) => {
      if (atom.userData.element === element) {
        atom.visible = false
      }
    })
    this.bonds.forEach((bond) => {
      const [id1, id2] = bond.userData.atomIds
      const el1 = this.atoms.get(id1)?.userData.element
      const el2 = this.atoms.get(id2)?.userData.element
      if (el1 === element || el2 === element) {
        bond.visible = false
      }
    })
  }
  
  isElementVisible(element) {
    return !this.hiddenElements.has(element)
  }
  
  showAllElements() {
    this.hiddenElements.clear()
    this.atoms.forEach((atom) => {
      atom.visible = true
    })
    this.bonds.forEach((bond) => {
      bond.visible = true
    })
  }
  
  onMouseMove(event) {
    const rect = this.renderer.domElement.getBoundingClientRect()
    this.mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1
    this.mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1
    
    this.raycaster.setFromCamera(this.mouse, this.camera)
    
    const atomMeshes = Array.from(this.atoms.values()).filter(a => a.visible)
    const intersects = this.raycaster.intersectObjects(atomMeshes)
    
    if (intersects.length > 0) {
      const atom = intersects[0].object
      if (this.hoveredAtom !== atom) {
        this.hoveredAtom = atom
        this.renderer.domElement.style.cursor = 'pointer'
        if (this.onAtomHover) {
          this.onAtomHover({
            id: atom.userData.atomId,
            element: atom.userData.element,
            x: atom.position.x,
            y: atom.position.y,
            z: atom.position.z,
            screenX: event.clientX,
            screenY: event.clientY
          })
        }
      }
    } else {
      if (this.hoveredAtom) {
        this.hoveredAtom = null
        this.renderer.domElement.style.cursor = 'grab'
        if (this.onAtomHover) {
          this.onAtomHover(null)
        }
      }
    }
  }
  
  onMouseLeave() {
    if (this.hoveredAtom) {
      this.hoveredAtom = null
      this.renderer.domElement.style.cursor = 'grab'
      if (this.onAtomHover) {
        this.onAtomHover(null)
      }
    }
  }
  
  onResize() {
    const { clientWidth: width, clientHeight: height } = this.container
    this.camera.aspect = width / height
    this.camera.updateProjectionMatrix()
    this.renderer.setSize(width, height)
  }
  
  animate() {
    requestAnimationFrame(() => this.animate())
    this.controls.update()
    this.renderer.render(this.scene, this.camera)
  }
  
  dispose() {
    this.clearScene()
    this.renderer.dispose()
    this.controls.dispose()
    window.removeEventListener('resize', () => this.onResize())
    if (this.renderer.domElement.parentNode) {
      this.renderer.domElement.parentNode.removeChild(this.renderer.domElement)
    }
  }
  
  resetView() {
    this.centerCamera()
  }
}
