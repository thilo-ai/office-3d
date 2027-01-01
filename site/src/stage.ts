import {
  Box3, DirectionalLight, HemisphereLight, MathUtils, NeutralToneMapping, PerspectiveCamera, PMREMGenerator, Scene, Spherical, Vector3, WebGLRenderer,
} from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

const FOV = 32
const FLIGHT_MS = 900
const KEY_TURN = Math.PI / 18
const KEY_ZOOM = 0.85

export interface View {
  target: Vector3
  /** From the target to the camera, with y up. */
  offset: Spherical
}

export const loader = new GLTFLoader().setDRACOLoader(new DRACOLoader())

/** The free part of the picture, from -1 to 1 in both directions: there may be buttons at its edges. */
export interface Free {
  left: number
  right: number
  bottom: number
  top: number
}
export const EVERYTHING: Free = { left: -0.88, right: 0.88, bottom: -0.84, top: 0.88 }

/** From where a camera that looks in this direction sees the whole box, as large as possible, in the free part of the picture. */
export function fit(box: Box3, theta: number, phi: number, aspect: number, free = EVERYTHING): View {
  const target = box.getCenter(new Vector3())
  const back = new Vector3().setFromSphericalCoords(1, phi, theta)
  const right = new Vector3().crossVectors(new Vector3(0, 1, 0), back).normalize()
  const up = new Vector3().crossVectors(back, right)
  const tall = Math.tan(MathUtils.degToRad(FOV / 2))
  const wide = tall * aspect
  const corners = [box.min.x, box.max.x].flatMap((x) => [box.min.y, box.max.y].flatMap((y) => [box.min.z, box.max.z].map((z) => new Vector3(x, y, z))))
  let far = box.getSize(new Vector3()).length() * 2
  // Move it to the middle, then nearer or further, and again: after a few rounds nothing changes.
  for (let round = 0; round < 12; round++) {
    const seen = corners.map((corner) => {
      const v = corner.clone().sub(target)
      const deep = far - v.dot(back)
      return [v.dot(right) / deep / wide, v.dot(up) / deep / tall]
    })
    const [x0, x1] = [Math.min(...seen.map(([x]) => x)), Math.max(...seen.map(([x]) => x))]
    const [y0, y1] = [Math.min(...seen.map(([, y]) => y)), Math.max(...seen.map(([, y]) => y))]
    target.addScaledVector(right, ((x0 + x1 - free.left - free.right) / 2) * wide * far)
    target.addScaledVector(up, ((y0 + y1 - free.bottom - free.top) / 2) * tall * far)
    far *= Math.max((x1 - x0) / (free.right - free.left), (y1 - y0) / (free.top - free.bottom))
  }
  return { target, offset: new Spherical(far, phi, theta) }
}

/** A picture that can be turned with a mouse, a finger or the keyboard. It is drawn only when something changes. */
export function createStage(host: HTMLElement, canvas: HTMLCanvasElement, { inPage = false } = {}) {
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true })
  renderer.toneMapping = NeutralToneMapping
  const scene = new Scene()
  const camera = new PerspectiveCamera(FOV, 1, 0.05, 200)
  const maker = new PMREMGenerator(renderer)
  const surroundings = maker.fromScene(new RoomEnvironment(), 0.04)
  maker.dispose()
  scene.environment = surroundings.texture
  scene.environmentIntensity = 0.55
  const sun = new DirectionalLight('#fff8ee', 1.6)
  sun.position.set(-4, 9, 6)
  scene.add(sun, new HemisphereLight('#ffffff', '#cfd6d2', 0.7))

  const controls = new OrbitControls(camera, host)
  controls.enableDamping = true
  controls.dampingFactor = 0.1
  controls.rotateSpeed = 0.7
  controls.enablePan = false
  // In the page, a finger that moves up or down scrolls, and one that moves sideways turns the model.
  if (inPage) host.style.touchAction = 'pan-y'

  let home: View | undefined
  let flight: { from: View; to: View; begin: number } | undefined
  let frame = 0
  let gone = false
  const calm = matchMedia('(prefers-reduced-motion: reduce)')

  const draw = () => {
    frame = 0
    if (gone) return
    let moving = false
    if (flight) {
      const k = Math.min((performance.now() - flight.begin) / FLIGHT_MS, 1)
      const e = k * k * (3 - 2 * k)
      const { from, to } = flight
      controls.target.lerpVectors(from.target, to.target, e)
      camera.position.setFromSphericalCoords(
        MathUtils.lerp(from.offset.radius, to.offset.radius, e), MathUtils.lerp(from.offset.phi, to.offset.phi, e),
        MathUtils.lerp(from.offset.theta, to.offset.theta, e),
      ).add(controls.target)
      if (k === 1) flight = undefined
      else moving = true
    }
    if (controls.update()) moving = true
    renderer.render(scene, camera)
    if (moving) redraw()
  }
  const redraw = () => {
    if (!frame) frame = requestAnimationFrame(draw)
  }
  const now = (): View => ({ target: controls.target.clone(), offset: new Spherical().setFromVector3(camera.position.clone().sub(controls.target)) })

  const fly = (to: View, at_once = false) => {
    const from = now()
    const turn = to.offset.theta - from.offset.theta
    from.offset.theta = to.offset.theta - Math.atan2(Math.sin(turn), Math.cos(turn)) // the short way round
    flight = { from, to, begin: at_once || calm.matches ? -Infinity : performance.now() }
    redraw()
  }
  const move = (change: (view: View) => void) => {
    const view = flight?.to ?? now()
    const next = { target: view.target.clone(), offset: view.offset.clone() }
    change(next)
    next.offset.phi = MathUtils.clamp(next.offset.phi, controls.minPolarAngle + 0.01, controls.maxPolarAngle)
    next.offset.radius = MathUtils.clamp(next.offset.radius, controls.minDistance, controls.maxDistance)
    fly(next)
  }
  const zoom = (by: number) => move((view) => void (view.offset.radius *= by))

  const onKey = (event: KeyboardEvent) => {
    if (event.target !== host || event.metaKey || event.ctrlKey || event.altKey) return
    const keys: Record<string, () => void> = {
      ArrowLeft: () => move((view) => void (view.offset.theta -= KEY_TURN)),
      ArrowRight: () => move((view) => void (view.offset.theta += KEY_TURN)),
      ArrowUp: () => move((view) => void (view.offset.phi -= KEY_TURN)),
      ArrowDown: () => move((view) => void (view.offset.phi += KEY_TURN)),
      '+': () => zoom(KEY_ZOOM),
      '=': () => zoom(KEY_ZOOM),
      '-': () => zoom(1 / KEY_ZOOM),
      Home: () => home && fly(home),
    }
    if (!keys[event.key]) return
    event.preventDefault()
    keys[event.key]()
  }
  // The wheel scrolls the page until the model is clicked. Two fingers on a touchpad always zoom.
  const onWheel = (event: WheelEvent) => {
    if (inPage && !event.ctrlKey && document.activeElement !== host) event.stopImmediatePropagation()
  }
  const stopFlight = () => void (flight = undefined)
  host.addEventListener('keydown', onKey)
  host.parentElement!.addEventListener('wheel', onWheel, { capture: true })
  controls.addEventListener('start', stopFlight)
  controls.addEventListener('change', redraw)

  const size = () => {
    const { clientWidth: w, clientHeight: h } = host
    if (!w || !h) return
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    renderer.setSize(w, h, false)
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    redraw()
  }
  const watcher = new ResizeObserver(size)
  watcher.observe(host)
  size()

  return {
    scene, camera, controls, renderer, redraw, fly, zoom,
    get aspect() {
      return camera.aspect
    },
    setHome(view: View) {
      home = view
    },
    goHome: () => home && fly(home),
    dispose() {
      gone = true
      cancelAnimationFrame(frame)
      watcher.disconnect()
      host.removeEventListener('keydown', onKey)
      host.parentElement?.removeEventListener('wheel', onWheel, { capture: true })
      controls.dispose()
      surroundings.dispose()
      renderer.dispose()
    },
  }
}

export type Stage = ReturnType<typeof createStage>
