<template>
  <el-dialog
    v-model="visible"
    :title="`3D 数字样机视界: ${docName || docCode || '三维模型'}`"
    width="92%"
    top="3vh"
    destroy-on-close
    class="threed-viewer-dialog"
    :before-close="handleBeforeClose"
  >
    <div class="threed-wrapper">
      <!-- 顶部控制面板 -->
      <div class="threed-toolbar">
        <div class="toolbar-group">
          <span class="group-label">视角切转:</span>
          <el-button-group size="small">
            <el-button
              :type="currentView === 'iso' ? 'primary' : 'default'"
              @click="setCameraView('iso')"
            >
              等轴测
            </el-button>
            <el-button
              :type="currentView === 'front' ? 'primary' : 'default'"
              @click="setCameraView('front')"
            >
              正视
            </el-button>
            <el-button
              :type="currentView === 'top' ? 'primary' : 'default'"
              @click="setCameraView('top')"
            >
              俯视
            </el-button>
            <el-button
              :type="currentView === 'left' ? 'primary' : 'default'"
              @click="setCameraView('left')"
            >
              左视
            </el-button>
            <el-button @click="resetCamera">
              复位居中
            </el-button>
          </el-button-group>
        </div>

        <div class="toolbar-group">
          <span class="group-label">显示模式:</span>
          <el-radio-group
            v-model="renderMode"
            size="small"
            @change="updateRenderMode"
          >
            <el-radio-button label="solid">
              实体 PBR
            </el-radio-button>
            <el-radio-button label="wireframe">
              网格线框
            </el-radio-button>
            <el-radio-button label="ghost">
              半透明透视
            </el-radio-button>
          </el-radio-group>
        </div>

        <div class="toolbar-group explode-group">
          <span class="group-label">装配爆炸度:</span>
          <el-slider
            v-model="explodeProgress"
            :min="0"
            :max="100"
            :step="1"
            size="small"
            style="width: 130px; margin: 0 10px;"
            @input="handleExplodeChange"
          />
          <span class="value-tag">{{ explodeProgress }}%</span>
        </div>

        <div class="toolbar-group section-group">
          <el-checkbox
            v-model="sectionEnabled"
            size="small"
            @change="toggleSectionPlane"
          >
            启用剖切面
          </el-checkbox>
          <template v-if="sectionEnabled">
            <el-select
              v-model="sectionAxis"
              size="small"
              style="width: 70px; margin-left: 8px;"
              @change="updateSectionPlane"
            >
              <el-option
                label="X 轴"
                value="x"
              />
              <el-option
                label="Y 轴"
                value="y"
              />
              <el-option
                label="Z 轴"
                value="z"
              />
            </el-select>
            <el-slider
              v-model="sectionOffset"
              :min="-50"
              :max="50"
              :step="1"
              size="small"
              style="width: 90px; margin: 0 8px;"
              @input="updateSectionPlane"
            />
          </template>
        </div>

        <div class="toolbar-group action-group">
          <el-checkbox
            v-model="showGrid"
            size="small"
            @change="toggleGrid"
          >
            地网
          </el-checkbox>
          <el-checkbox
            v-model="autoRotate"
            size="small"
            @change="toggleAutoRotate"
          >
            巡展
          </el-checkbox>
          <el-button
            size="small"
            type="warning"
            plain
            @click="loadProceduralDemoModel"
          >
            加载试压阀样例
          </el-button>
        </div>
      </div>

      <!-- 主工作区：左侧模型装配树，右侧 WebGL Canvas -->
      <div class="threed-main">
        <!-- 左侧零件树 -->
        <div class="threed-tree-sidebar">
          <div class="tree-header">
            <span>装配零部件树 ({{ partsList.length }})</span>
            <el-tag
              size="small"
              type="info"
            >
              {{ isProcedural ? '仿真样机' : '轻量GLB' }}
            </el-tag>
          </div>
          <div class="tree-content">
            <div
              v-for="part in partsList"
              :key="part.uuid"
              :class="['tree-item', { 'is-active': selectedPartUuid === part.uuid }]"
              @click="selectPart(part)"
            >
              <div class="tree-item-title">
                <span
                  class="part-indicator"
                  :style="{ backgroundColor: part.color || '#409EFF' }"
                />
                <span
                  class="part-name"
                  :title="part.name"
                >{{ part.name }}</span>
              </div>
              <div class="tree-item-meta">
                <span
                  v-if="part.code"
                  class="part-code"
                >{{ part.code }}</span>
                <el-button
                  link
                  type="primary"
                  size="small"
                  @click.stop="togglePartVisibility(part)"
                >
                  {{ part.visible ? '隐藏' : '显示' }}
                </el-button>
              </div>
            </div>
            <div
              v-if="partsList.length === 0"
              class="empty-parts"
            >
              未检测到独立零部件
            </div>
          </div>

          <!-- 选中零件属性面板 -->
          <div
            v-if="activePartData"
            class="part-detail-box"
          >
            <div class="detail-title">
              当前零件特征属性
            </div>
            <div class="detail-row">
              <span>名称:</span> <strong>{{ activePartData.name }}</strong>
            </div>
            <div class="detail-row">
              <span>编号:</span> <strong>{{ activePartData.code || '标准构件' }}</strong>
            </div>
            <div class="detail-row">
              <span>材质:</span> <strong>{{ activePartData.materialType || '金属合金' }}</strong>
            </div>
            <div class="detail-row">
              <span>面片数:</span> <strong>{{ activePartData.polyCount || '-' }}</strong>
            </div>
          </div>
        </div>

        <!-- 3D 渲染画布容器 (外层负责布局与悬浮UI，内层canvasMount独占WebGL画布) -->
        <div
          class="canvas-container"
          @click="handleCanvasClick"
        >
          <!-- 纯画布挂载节点 (无Vue子节点，杜绝Virtual DOM卸载冲突) -->
          <div
            ref="canvasMount"
            class="canvas-mount"
          />

          <!-- 悬浮加载中提示 -->
          <div
            v-if="loading"
            class="loading-overlay"
          >
            <el-icon
              class="is-loading"
              :size="32"
            >
              <Loading />
            </el-icon>
            <span class="loading-text">{{ loadingMessage }}</span>
          </div>

          <!-- 悬浮操作提示 -->
          <div class="canvas-tips">
            <span>🖱️ 左键: 空间旋转 | 右键: 平移 | 滚轮: 缩放 | 点击拾取零件</span>
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <div class="footer-meta">
          <span v-if="modelSource">模型载入路径: {{ modelSource }}</span>
          <span v-else>内置 70MPa 高压调压阀组轻量化三维数字样机</span>
        </div>
        <div>
          <el-button
            type="primary"
            @click="handleClose"
          >
            关闭视窗
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onBeforeUnmount } from 'vue'
import { Loading } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()

interface Props {
  modelValue: boolean
  docCode?: string
  docName?: string
  modelUrl?: string
  fileExt?: string
}

const props = withDefaults(defineProps<Props>(), {
  modelValue: false,
  docCode: '',
  docName: '',
  modelUrl: '',
  fileExt: ''
})

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
}>()

const visible = computed({
  get: () => props.modelValue,
  set: (val: boolean) => emit('update:modelValue', val)
})

const canvasMount = ref<HTMLDivElement | null>(null)
const loading = ref(false)
const loadingMessage = ref('正在初始化 WebGL 3D 渲染视窗...')

const currentView = ref('iso')
const renderMode = ref<'solid' | 'wireframe' | 'ghost'>('solid')
const explodeProgress = ref(0)
const sectionEnabled = ref(false)
const sectionAxis = ref<'x' | 'y' | 'z'>('y')
const sectionOffset = ref(0)
const showGrid = ref(true)
const autoRotate = ref(false)
const isProcedural = ref(false)
const modelSource = ref('')

interface PartItem {
  uuid: string
  name: string
  code?: string
  color?: string
  visible: boolean
  mesh: THREE.Mesh
  originalPos: THREE.Vector3
  explodeDir: THREE.Vector3
  materialType?: string
  polyCount?: number
}

const partsList = ref<PartItem[]>([])
const selectedPartUuid = ref('')
const activePartData = computed(() => {
  return partsList.value.find(p => p.uuid === selectedPartUuid.value) || null
})

// Three.js 内部对象
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let renderer: THREE.WebGLRenderer | null = null
let controls: OrbitControls | null = null
let gridHelper: THREE.GridHelper | null = null
let axesHelper: THREE.AxesHelper | null = null
let modelRootGroup: THREE.Group | null = null
let animationFrameId: number | null = null
let clippingPlane: THREE.Plane | null = null
let resizeObserver: ResizeObserver | null = null
let activeDracoLoader: InstanceType<typeof DRACOLoader> | null = null

// 监听弹窗开启与关闭
watch(
  () => props.modelValue,
  (newVal) => {
    if (newVal) {
      nextTick(() => {
        initThreeScene()
        loadTargetModel()
      })
    } else {
      cleanupThreeScene()
    }
  }
)

const handleClose = () => {
  cleanupThreeScene()
  emit('update:modelValue', false)
}

const handleBeforeClose = (done: () => void) => {
  cleanupThreeScene()
  done()
}

// 1. 初始化 Three.js 场景
const initThreeScene = () => {
  if (!canvasMount.value) return

  const width = canvasMount.value.clientWidth || 800
  const height = canvasMount.value.clientHeight || 550

  // 场景
  scene = new THREE.Scene()
  scene.background = new THREE.Color('#1a1d24')

  // 相机
  camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 2000)
  camera.position.set(120, 100, 140)

  // 渲染器
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
  renderer.setSize(width, height)
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.shadowMap.enabled = true
  renderer.localClippingEnabled = true

  // 挂载 Canvas 到隔离的 mount 节点
  canvasMount.value.replaceChildren(renderer.domElement)

  // 控制器
  controls = new OrbitControls(camera, renderer.domElement)
  controls.enableDamping = true
  controls.dampingFactor = 0.05
  controls.screenSpacePanning = true
  controls.maxDistance = 1000
  controls.minDistance = 5

  // 光照
  const ambientLight = new THREE.AmbientLight(0xffffff, 0.8)
  scene.add(ambientLight)

  const dirLight1 = new THREE.DirectionalLight(0xffffff, 1.2)
  dirLight1.position.set(100, 150, 80)
  dirLight1.castShadow = true
  scene.add(dirLight1)

  const dirLight2 = new THREE.DirectionalLight(0x8cb5ff, 0.6)
  dirLight2.position.set(-100, -50, -80)
  scene.add(dirLight2)

  // 辅助标尺地网
  gridHelper = new THREE.GridHelper(200, 20, 0x409EFF, 0x333b4d)
  gridHelper.position.y = -30
  scene.add(gridHelper)

  axesHelper = new THREE.AxesHelper(40)
  axesHelper.position.y = -29.9
  scene.add(axesHelper)

  // 模型承载 Group
  modelRootGroup = new THREE.Group()
  scene.add(modelRootGroup)

  // 剖切平面
  clippingPlane = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1000)

  // 监听容器大小自适应
  if (window.ResizeObserver && canvasMount.value) {
    resizeObserver = new ResizeObserver(() => {
      onWindowResize()
    })
    resizeObserver.observe(canvasMount.value)
  }

  // 启动渲染循环
  animate()
}

// 动画渲染帧
const animate = () => {
  if (!renderer || !scene || !camera) {
    animationFrameId = null
    return
  }
  animationFrameId = requestAnimationFrame(animate)
  if (controls) {
    controls.autoRotate = autoRotate.value
    controls.update()
  }
  renderer.render(scene, camera)
}

// 视口自适应
const onWindowResize = () => {
  if (!canvasMount.value || !camera || !renderer) return
  const width = canvasMount.value.clientWidth
  const height = canvasMount.value.clientHeight
  if (width === 0 || height === 0) return
  camera.aspect = width / height
  camera.updateProjectionMatrix()
  renderer.setSize(width, height)
}

// 构造带鉴权 Token 的安全模型访问 URL
const getAuthorizedUrl = (rawUrl: string) => {
  if (!rawUrl) return ''
  let url = rawUrl.trim()
  // 如果是 /uploads/documents/xxx，转换为安全下载接口 /api/v1/documents/file/xxx
  if (url.startsWith('/uploads/documents/')) {
    const filename = url.split('/').pop()?.split('?')[0]
    url = `/api/v1/documents/file/${filename}`
  }
  // 注入 token 参数，供后端 get_current_user_flexible 校验
  const token = authStore.token || localStorage.getItem('token') || ''
  if (token && !url.includes('token=')) {
    const sep = url.includes('?') ? '&' : '?'
    url = `${url}${sep}token=${encodeURIComponent(token)}&disposition=inline`
  }
  return url
}

// 2. 加载目标模型 (GLB / STL 或 Fallback 到仿真样例)
const loadTargetModel = () => {
  if (!modelRootGroup) return
  clearModelGroup()

  const rawUrl = props.modelUrl || ''
  const cleanUrl = rawUrl.split('?')[0].toLowerCase()
  const cleanExt = (props.fileExt || '').toLowerCase()

  const isGlb = cleanUrl.endsWith('.glb') || cleanUrl.endsWith('.gltf') || cleanExt === '.glb' || cleanExt === '.gltf'
  const isStl = cleanUrl.endsWith('.stl') || cleanExt === '.stl'

  if (rawUrl && isGlb) {
    loadGLBModel(getAuthorizedUrl(rawUrl))
  } else if (rawUrl && isStl) {
    loadSTLModel(getAuthorizedUrl(rawUrl))
  } else {
    // 未上传任何 3D 伴生模型时自动加载工业仿真样机
    loadProceduralDemoModel()
  }
}

const clearModelGroup = () => {
  if (!modelRootGroup) return
  while (modelRootGroup.children.length > 0) {
    const obj = modelRootGroup.children[0]
    modelRootGroup.remove(obj)
  }
  modelRootGroup.position.set(0, 0, 0)
  modelRootGroup.rotation.set(0, 0, 0)
  modelRootGroup.scale.set(1, 1, 1)
  partsList.value = []
  selectedPartUuid.value = ''
  explodeProgress.value = 0
}

// 加载外部 GLB 模型
const loadGLBModel = (url: string) => {
  loading.value = true
  loadingMessage.value = '正在解析 SolidWorks 伴生轻量化 GLB 模型...'
  isProcedural.value = false
  modelSource.value = url

  const loader = new GLTFLoader()
  
  // 注入 Draco 离散网格解码器 (完美兼容 SolidWorks XR 导出的 KHR_draco_mesh_compression 模型)
  const dracoLoader = new DRACOLoader()
  dracoLoader.setDecoderPath('/draco/gltf/')
  loader.setDRACOLoader(dracoLoader)
  activeDracoLoader = dracoLoader

  const token = authStore.token || localStorage.getItem('token')
  if (token) {
    loader.setRequestHeader({
      Authorization: `Bearer ${token}`
    })
  }

  loader.load(
    url,
    (gltf) => {
      if (!modelRootGroup) return
      const loadedMesh = gltf.scene
      modelRootGroup.add(loadedMesh)

      // 调整居中与比例
      const box = new THREE.Box3().setFromObject(loadedMesh)
      const size = box.getSize(new THREE.Vector3())
      const center = box.getCenter(new THREE.Vector3())

      loadedMesh.position.x += (loadedMesh.position.x - center.x)
      loadedMesh.position.y += (loadedMesh.position.y - center.y)
      loadedMesh.position.z += (loadedMesh.position.z - center.z)

      const maxDim = Math.max(size.x, size.y, size.z)
      if (maxDim > 0) {
        const scale = 60 / maxDim
        loadedMesh.scale.set(scale, scale, scale)
      }

      // 解析装配树中的所有 Mesh
      const parsedParts: PartItem[] = []
      loadedMesh.traverse((child) => {
        if ((child as THREE.Mesh).isMesh) {
          const mesh = child as THREE.Mesh
          mesh.castShadow = true
          mesh.receiveShadow = true

          // 保存原始位置与位移方向
          const originPos = mesh.position.clone()
          const explodeDir = mesh.position.clone().normalize()
          if (explodeDir.length() === 0) {
            explodeDir.set(Math.random() - 0.5, Math.random(), Math.random() - 0.5).normalize()
          }

          parsedParts.push({
            uuid: mesh.uuid,
            name: mesh.name || `零件构件 #${parsedParts.length + 1}`,
            code: `COMP-${parsedParts.length + 1}`,
            color: '#409EFF',
            visible: true,
            mesh,
            originalPos: originPos,
            explodeDir: explodeDir,
            materialType: 'CAD标准实体',
            polyCount: mesh.geometry ? (mesh.geometry.attributes.position?.count || 0) : 0
          })
        }
      })

      partsList.value = parsedParts
      loading.value = false
      ElMessage.success(`SolidWorks 伴生 3D 模型解析成功，共提取 ${parsedParts.length} 个装配子项`)
      resetCamera()
    },
    (xhr) => {
      if (xhr.total > 0) {
        const pct = Math.round((xhr.loaded / xhr.total) * 100)
        loadingMessage.value = `正在加载 3D 模型数据 (${pct}%)...`
      }
    },
    (err: any) => {
      console.error('GLB 加载失败:', err)
      loading.value = false
      const msg = err?.message || ''
      if (msg.includes('Invalid typed array length') || msg.includes('DataView') || msg.includes('RangeError')) {
        ElMessage.error('3D 模型加载失败：GLB 文件几何网格数据缺失或不完整（BIN 块为空），已切换至系统仿真样机演示')
      } else if (msg.includes('401') || msg.includes('403')) {
        ElMessage.error('3D 模型加载失败：暂无图文档查图权限或登录已超时')
      } else {
        ElMessage.warning(`实际 3D 模型解析失败: ${msg || '网络或数据格式异常'}，已切换至系统仿真样机演示`)
      }
      loadProceduralDemoModel()
    }
  )
}

// 加载外部 STL 模型 (SolidWorks 原生标配轻量网格格式)
const loadSTLModel = (url: string) => {
  loading.value = true
  loadingMessage.value = '正在解析 SolidWorks 伴生 STL 实体数模...'
  isProcedural.value = false
  modelSource.value = url

  const loader = new STLLoader()
  const token = authStore.token || localStorage.getItem('token')
  if (token) {
    loader.setRequestHeader({
      Authorization: `Bearer ${token}`
    })
  }

  loader.load(
    url,
    (geometry) => {
      if (!modelRootGroup) return
      geometry.computeVertexNormals()
      geometry.center() // 顶点自动精确对齐居中

      const material = new THREE.MeshStandardMaterial({
        color: 0x78909c,
        metalness: 0.6,
        roughness: 0.4,
        side: THREE.DoubleSide,
        clippingPlanes: sectionEnabled.value && clippingPlane ? [clippingPlane] : []
      })
      const mesh = new THREE.Mesh(geometry, material)
      mesh.castShadow = true
      mesh.receiveShadow = true

      // 自适应尺寸比例缩放
      geometry.computeBoundingBox()
      const box = geometry.boundingBox || new THREE.Box3().setFromObject(mesh)
      const size = box.getSize(new THREE.Vector3())

      const maxDim = Math.max(size.x, size.y, size.z)
      if (maxDim > 0) {
        const scale = 60 / maxDim
        modelRootGroup.scale.set(scale, scale, scale)
      }

      modelRootGroup.add(mesh)

      const polyCount = geometry.attributes.position ? Math.floor(geometry.attributes.position.count / 3) : 0
      const parsedParts: PartItem[] = [{
        uuid: mesh.uuid,
        name: props.docName || props.docCode || 'SolidWorks 实体零件 (STL)',
        code: props.docCode || 'SW-PART-01',
        color: '#78909c',
        visible: true,
        mesh,
        originalPos: mesh.position.clone(),
        explodeDir: new THREE.Vector3(0, 1, 0),
        materialType: 'SolidWorks 实体网格',
        polyCount: polyCount
      }]

      partsList.value = parsedParts
      loading.value = false
      ElMessage.success(`实际 3D 图纸 [${props.docCode || 'STL'}] 解析成功！三角形面片数: ${polyCount.toLocaleString()}`)
      resetCamera()
    },
    (xhr) => {
      if (xhr.total > 0) {
        const pct = Math.round((xhr.loaded / xhr.total) * 100)
        const loadedMB = (xhr.loaded / (1024 * 1024)).toFixed(1)
        const totalMB = (xhr.total / (1024 * 1024)).toFixed(1)
        loadingMessage.value = `正在加载实际 STL 3D 模型 (${pct}%, ${loadedMB}MB / ${totalMB}MB)...`
      } else if (xhr.loaded > 0) {
        const loadedMB = (xhr.loaded / (1024 * 1024)).toFixed(1)
        loadingMessage.value = `正在传输 STL 模型数据 (已传输 ${loadedMB}MB)...`
      }
    },
    (err) => {
      console.error('STL 加载失败:', err)
      loading.value = false
      ElMessage.error(`实际 STL 3D 模型加载解析失败: ${err?.message || '网络或数据格式异常'}`)
      loadProceduralDemoModel()
    }
  )
}

// 3. 构建高仿真高压试压机阀组装配体 (Procedural Demo Assembly)
const loadProceduralDemoModel = () => {
  if (!modelRootGroup) return
  clearModelGroup()
  loading.value = true
  loadingMessage.value = '正在装配工业级高压调压阀体数字样机...'
  isProcedural.value = true
  modelSource.value = '系统内置 70MPa 超高压调压阀组 (数字样机)'

  const parts: PartItem[] = []

  // 材质辅助创建
  const createMaterial = (color: number, metalness = 0.7, roughness = 0.3, transparent = false, opacity = 1.0) => {
    return new THREE.MeshStandardMaterial({
      color,
      metalness,
      roughness,
      transparent,
      opacity,
      clippingPlanes: sectionEnabled.value && clippingPlane ? [clippingPlane] : []
    })
  }

  // 构件 1: 主阀体 (70MPa 锻钢重型阀体)
  const bodyGeo = new THREE.CylinderGeometry(18, 18, 55, 32)
  const bodyMat = createMaterial(0x3a4b5c, 0.8, 0.25)
  const bodyMesh = new THREE.Mesh(bodyGeo, bodyMat)
  bodyMesh.name = '70MPa 主阀体外壳 (锻钢)'
  bodyMesh.position.set(0, 0, 0)
  modelRootGroup.add(bodyMesh)
  parts.push({
    uuid: bodyMesh.uuid,
    name: bodyMesh.name,
    code: 'MAT-VALVE-BODY-01',
    color: '#409EFF',
    visible: true,
    mesh: bodyMesh,
    originalPos: bodyMesh.position.clone(),
    explodeDir: new THREE.Vector3(0, 0, 0),
    materialType: '42CrMo 锻造高压合金钢',
    polyCount: bodyGeo.attributes.position.count
  })

  // 构件 2: 超高压柱塞杆 (上部轴向分离)
  const plungerGeo = new THREE.CylinderGeometry(6, 6, 45, 32)
  const plungerMat = createMaterial(0xd8d8d8, 0.95, 0.1) // 镀硬铬高光镜面
  const plungerMesh = new THREE.Mesh(plungerGeo, plungerMat)
  plungerMesh.name = '超高压镀铬柱塞杆'
  plungerMesh.position.set(0, 22, 0)
  modelRootGroup.add(plungerMesh)
  parts.push({
    uuid: plungerMesh.uuid,
    name: plungerMesh.name,
    code: 'MAT-PLUNGER-02',
    color: '#67C23A',
    visible: true,
    mesh: plungerMesh,
    originalPos: plungerMesh.position.clone(),
    explodeDir: new THREE.Vector3(0, 1, 0),
    materialType: '38CrMoAlA 表面渗氮镀硬铬',
    polyCount: plungerGeo.attributes.position.count
  })

  // 构件 3: 阀顶调压盖板法兰 (向上扩散)
  const topCapGeo = new THREE.CylinderGeometry(24, 24, 8, 32)
  const topCapMat = createMaterial(0x2f3e4e, 0.8, 0.3)
  const topCapMesh = new THREE.Mesh(topCapGeo, topCapMat)
  topCapMesh.name = '阀顶端盖法兰'
  topCapMesh.position.set(0, 31, 0)
  modelRootGroup.add(topCapMesh)
  parts.push({
    uuid: topCapMesh.uuid,
    name: topCapMesh.name,
    code: 'MAT-FLANGE-TOP-03',
    color: '#E6A23C',
    visible: true,
    mesh: topCapMesh,
    originalPos: topCapMesh.position.clone(),
    explodeDir: new THREE.Vector3(0, 1.8, 0),
    materialType: '304 不锈钢紧固法兰',
    polyCount: topCapGeo.attributes.position.count
  })

  // 构件 4: PTFE + 氟橡胶高压密封组件 (内部密封圈)
  const sealGroup = new THREE.Group()
  const sealGeo = new THREE.TorusGeometry(8, 1.8, 16, 48)
  const sealMat = createMaterial(0xf56c6c, 0.1, 0.6) // 亮红密封圈
  const seal1 = new THREE.Mesh(sealGeo, sealMat)
  seal1.rotation.x = Math.PI / 2
  seal1.position.set(0, 8, 0)
  sealGroup.add(seal1)

  const seal2 = new THREE.Mesh(sealGeo, sealMat)
  seal2.rotation.x = Math.PI / 2
  seal2.position.set(0, -5, 0)
  sealGroup.add(seal2)

  const sealDummyMesh = seal1
  sealDummyMesh.name = 'PTFE超高压密封圈组件 (2件套)'
  modelRootGroup.add(sealGroup)
  parts.push({
    uuid: sealDummyMesh.uuid,
    name: sealDummyMesh.name,
    code: 'MAT-SEAL-RING-70M',
    color: '#F56C6C',
    visible: true,
    mesh: sealDummyMesh,
    originalPos: new THREE.Vector3(0, 0, 0),
    explodeDir: new THREE.Vector3(1, 0.5, 0).normalize(),
    materialType: '聚四氟乙烯 PTFE + 进口氟橡胶',
    polyCount: sealGeo.attributes.position.count * 2
  })

  // 构件 5: 侧向高压进出油口法兰 (向右扩散)
  const portGeo = new THREE.CylinderGeometry(8, 8, 20, 24)
  const portMat = createMaterial(0x4a5d6e, 0.8, 0.3)
  const portMesh = new THREE.Mesh(portGeo, portMat)
  portMesh.name = '侧向进出高压油口接头'
  portMesh.rotation.z = Math.PI / 2
  portMesh.position.set(22, 0, 0)
  modelRootGroup.add(portMesh)
  parts.push({
    uuid: portMesh.uuid,
    name: portMesh.name,
    code: 'MAT-PORT-HIGH-05',
    color: '#909399',
    visible: true,
    mesh: portMesh,
    originalPos: portMesh.position.clone(),
    explodeDir: new THREE.Vector3(1.5, 0, 0),
    materialType: '高压碳钢对接扣压接头',
    polyCount: portGeo.attributes.position.count
  })

  // 构件 6: 阀底稳压弹簧与单向锥阀芯 (向下扩散)
  const springGeo = new THREE.CylinderGeometry(5, 5, 20, 16)
  const springMat = createMaterial(0xf5a623, 0.85, 0.2) // 铜金/弹簧钢色
  const springMesh = new THREE.Mesh(springGeo, springMat)
  springMesh.name = '稳压合金弹簧与阀芯组件'
  springMesh.position.set(0, -22, 0)
  modelRootGroup.add(springMesh)
  parts.push({
    uuid: springMesh.uuid,
    name: springMesh.name,
    code: 'MAT-SPRING-VALVE-06',
    color: '#B37FEB',
    visible: true,
    mesh: springMesh,
    originalPos: springMesh.position.clone(),
    explodeDir: new THREE.Vector3(0, -1.5, 0),
    materialType: '60Si2MnA 高强度弹簧钢',
    polyCount: springGeo.attributes.position.count
  })

  partsList.value = parts
  loading.value = false
  resetCamera()
  ElMessage.success('已载入 70MPa 工业级试压机高压阀体数字样机！')
}

// 4. 视角与交互逻辑
const setCameraView = (view: string) => {
  if (!camera || !controls) return
  currentView.value = view
  const dist = 160
  if (view === 'front') {
    camera.position.set(0, 0, dist)
  } else if (view === 'top') {
    camera.position.set(0, dist, 0)
  } else if (view === 'left') {
    camera.position.set(-dist, 0, 0)
  } else {
    // iso
    camera.position.set(120, 100, 140)
  }
  camera.lookAt(0, 0, 0)
  controls.target.set(0, 0, 0)
  controls.update()
}

const resetCamera = () => {
  setCameraView('iso')
}

// 显示模式切换 (实体/线框/半透明)
const updateRenderMode = () => {
  if (!modelRootGroup) return
  const mode = renderMode.value
  modelRootGroup.traverse((child) => {
    if ((child as THREE.Mesh).isMesh) {
      const mesh = child as THREE.Mesh
      if (Array.isArray(mesh.material)) {
        mesh.material.forEach(m => applyMatMode(m, mode))
      } else if (mesh.material) {
        applyMatMode(mesh.material, mode)
      }
    }
  })
}

const applyMatMode = (mat: THREE.Material, mode: string) => {
  if (mat instanceof THREE.MeshStandardMaterial || mat instanceof THREE.MeshBasicMaterial) {
    if (mode === 'wireframe') {
      mat.wireframe = true
      mat.transparent = false
      mat.opacity = 1.0
    } else if (mode === 'ghost') {
      mat.wireframe = false
      mat.transparent = true
      mat.opacity = 0.35
    } else {
      mat.wireframe = false
      mat.transparent = false
      mat.opacity = 1.0
    }
    mat.needsUpdate = true
  }
}

// 在线爆炸图无级扩散
const handleExplodeChange = (val: number) => {
  const factor = (val / 100) * 45
  partsList.value.forEach((part) => {
    const targetOffset = part.explodeDir.clone().multiplyScalar(factor)
    part.mesh.position.copy(part.originalPos).add(targetOffset)
  })
}

// 剖切面控制
const toggleSectionPlane = () => {
  updateSectionPlane()
}

const updateSectionPlane = () => {
  if (!renderer || !modelRootGroup) return
  if (!sectionEnabled.value) {
    renderer.clippingPlanes = []
    return
  }

  const normal = new THREE.Vector3(0, 0, 0)
  if (sectionAxis.value === 'x') normal.set(1, 0, 0)
  else if (sectionAxis.value === 'y') normal.set(0, 1, 0)
  else normal.set(0, 0, 1)

  clippingPlane = new THREE.Plane(normal, sectionOffset.value)
  renderer.clippingPlanes = [clippingPlane]

  // 更新所有材质
  modelRootGroup.traverse((child) => {
    if ((child as THREE.Mesh).isMesh) {
      const mesh = child as THREE.Mesh
      if (mesh.material) {
        if (Array.isArray(mesh.material)) {
          mesh.material.forEach(m => { m.clippingPlanes = [clippingPlane!]; m.needsUpdate = true })
        } else {
          mesh.material.clippingPlanes = [clippingPlane!]
          mesh.material.needsUpdate = true
        }
      }
    }
  })
}

// 标尺网格开关
const toggleGrid = () => {
  if (gridHelper) gridHelper.visible = showGrid.value
  if (axesHelper) axesHelper.visible = showGrid.value
}

const toggleAutoRotate = () => {
  if (controls) controls.autoRotate = autoRotate.value
}

// 零件选择与双向高亮
const selectPart = (part: PartItem) => {
  selectedPartUuid.value = part.uuid

  partsList.value.forEach((p) => {
    const mesh = p.mesh
    if (mesh && mesh.material && !Array.isArray(mesh.material)) {
      const stdMat = mesh.material as THREE.MeshStandardMaterial
      if (stdMat.emissive) {
        if (p.uuid === part.uuid) {
          stdMat.emissive.setHex(0x3388ff)
          stdMat.emissiveIntensity = 0.5
        } else {
          stdMat.emissive.setHex(0x000000)
          stdMat.emissiveIntensity = 0
        }
      }
    }
  })

  if (controls && part.mesh) {
    const worldPos = new THREE.Vector3()
    part.mesh.getWorldPosition(worldPos)
    controls.target.lerp(worldPos, 0.4)
    controls.update()
  }
}

// 单独隐藏/显示构件
const togglePartVisibility = (part: PartItem) => {
  part.visible = !part.visible
  if (part.mesh) {
    part.mesh.visible = part.visible
  }
}

// 点击画布拾取零件 (Raycasting)
const handleCanvasClick = (event: MouseEvent) => {
  if (!canvasMount.value || !camera || !modelRootGroup) return

  const rect = canvasMount.value.getBoundingClientRect()
  const mouse = new THREE.Vector2(
    ((event.clientX - rect.left) / rect.width) * 2 - 1,
    -((event.clientY - rect.top) / rect.height) * 2 + 1
  )

  const raycaster = new THREE.Raycaster()
  raycaster.setFromCamera(mouse, camera)

  const intersects = raycaster.intersectObjects(modelRootGroup.children, true)
  if (intersects.length > 0) {
    const hitObj = intersects[0].object
    const matched = partsList.value.find(p => p.uuid === hitObj.uuid || p.mesh.uuid === hitObj.uuid)
    if (matched) {
      selectPart(matched)
    }
  }
}

// 资源销毁与清理 (防重复与防内存泄漏)
const cleanupThreeScene = () => {
  if (animationFrameId !== null) {
    cancelAnimationFrame(animationFrameId)
    animationFrameId = null
  }
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }
  if (controls) {
    controls.dispose()
    controls = null
  }
  if (canvasMount.value) {
    canvasMount.value.replaceChildren()
  }
  if (renderer) {
    renderer.dispose()
    renderer = null
  }
  if (activeDracoLoader) {
    try {
      activeDracoLoader.dispose()
    } catch {
      // ignore
    }
    activeDracoLoader = null
  }
  scene = null
  camera = null
  modelRootGroup = null
  partsList.value = []
  selectedPartUuid.value = ''
}

onBeforeUnmount(() => {
  cleanupThreeScene()
})
</script>

<style scoped>
.threed-viewer-dialog :deep(.el-dialog__body) {
  padding: 10px 16px 16px 16px;
  background-color: #14171d;
  color: #fff;
}

.threed-wrapper {
  display: flex;
  flex-direction: column;
  height: 720px;
}

.threed-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16px;
  padding: 8px 12px;
  background: #1e222d;
  border-radius: 6px;
  border: 1px solid #2d3343;
  margin-bottom: 10px;
}

.toolbar-group {
  display: flex;
  align-items: center;
}

.group-label {
  font-size: 12px;
  color: #909399;
  margin-right: 8px;
  white-space: nowrap;
}

.value-tag {
  font-size: 12px;
  color: #409EFF;
  font-weight: bold;
}

.action-group {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 12px;
}

.threed-main {
  display: flex;
  flex: 1;
  gap: 12px;
  position: relative;
  min-height: 0;
}

/* 左侧装配零件树 */
.threed-tree-sidebar {
  width: 280px;
  background: #1e222d;
  border: 1px solid #2d3343;
  border-radius: 6px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.tree-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  background: #252a38;
  font-size: 13px;
  font-weight: bold;
  border-bottom: 1px solid #2d3343;
}

.tree-content {
  flex: 1;
  overflow-y: auto;
  padding: 6px;
}

.tree-item {
  display: flex;
  flex-direction: column;
  padding: 8px;
  margin-bottom: 4px;
  background: #181b24;
  border-radius: 4px;
  border: 1px solid transparent;
  cursor: pointer;
  transition: all 0.2s;
}

.tree-item:hover {
  background: #242a38;
  border-color: #3b455b;
}

.tree-item.is-active {
  background: #1a3250;
  border-color: #409EFF;
}

.tree-item-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #e4e7ed;
}

.part-indicator {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

.part-name {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tree-item-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 4px;
  font-size: 11px;
  color: #909399;
}

.empty-parts {
  text-align: center;
  padding: 30px 10px;
  color: #909399;
  font-size: 12px;
}

.part-detail-box {
  padding: 10px 12px;
  background: #252a38;
  border-top: 1px solid #2d3343;
  font-size: 12px;
}

.detail-title {
  font-weight: bold;
  color: #409EFF;
  margin-bottom: 6px;
}

.detail-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 3px;
  color: #c0c4cc;
}

.detail-row strong {
  color: #ffffff;
}

/* 3D 渲染画布区 */
.canvas-container {
  flex: 1;
  background: #14171d;
  border: 1px solid #2d3343;
  border-radius: 6px;
  position: relative;
  overflow: hidden;
}

.canvas-mount {
  width: 100%;
  height: 100%;
  position: absolute;
  top: 0;
  left: 0;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(20, 23, 29, 0.85);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  z-index: 10;
  gap: 12px;
  color: #409EFF;
}

.loading-text {
  font-size: 14px;
}

.canvas-tips {
  position: absolute;
  bottom: 12px;
  left: 14px;
  background: rgba(0, 0, 0, 0.65);
  padding: 4px 10px;
  border-radius: 4px;
  font-size: 11px;
  color: #909399;
  pointer-events: none;
}

.dialog-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.footer-meta {
  font-size: 12px;
  color: #909399;
}
</style>
