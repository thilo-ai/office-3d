import { Box3, BoxGeometry, EdgesGeometry, Group, LineBasicMaterial, LineSegments, Mesh, MeshBasicMaterial, SRGBColorSpace, type Object3D, TextureLoader, Vector3 } from 'three'
import { mediaUrl } from './media'
import type { Place } from './catalogue'
import { createStage, fit, loader } from './stage'

/** The picture with the light holds up to twice white, see BRIGHT in office/web.py. */
const BRIGHT = 2
const ACCENT = '#0f7a54'
/** The camera stands in front of a piece, a little to its side. */
const IN_FRONT = { N: Math.PI, E: Math.PI / 2, S: 0, W: -Math.PI / 2 }

export async function createOffice(host: HTMLElement, canvas: HTMLCanvasElement) {
  const stage = createStage(host, canvas, { inPage: true })
  const { scene, controls } = stage
  const small = Math.max(host.clientWidth, host.clientHeight) * devicePixelRatio < 1400
  const [office, light] = await Promise.all([
    loader.loadAsync('/model/office.glb'),
    new TextureLoader().loadAsync(small ? '/model/light-small.webp' : '/model/light.webp'),
  ]).catch((error) => {
    stage.dispose()
    throw error
  })
  light.flipY = false
  light.colorSpace = SRGBColorSpace
  light.anisotropy = 8
  const room = new MeshBasicMaterial({ map: light, toneMapped: false })
  room.color.setScalar(BRIGHT)

  const uppers: Object3D[] = []
  const model = new Group()
  const take = (some: Object3D) => {
    some.traverse((ob) => {
      if (ob.name.startsWith('room') && ob instanceof Mesh) ob.material = room
      if (/^(room|metal|glass|cut|art|hung)[ _]up/.test(ob.name)) {
        uppers.push(ob)
        ob.visible = !low
      }
    })
    model.add(some)
  }
  let low = false
  take(office.scene)
  scene.add(model)

  const all = new Box3().setFromObject(model)
  // On a phone the office stands upright, so that it fills the picture.
  const free = () => ({ left: -0.93, right: 0.93, top: 0.95, bottom: 140 / host.clientHeight - 0.96 }) // above the buttons
  const home = () => (stage.aspect < 1 ? fit(all, -1.27, 0.55, stage.aspect, free()) : fit(all, -0.3, 0.72, stage.aspect, free()))
  controls.minDistance = 1.5
  controls.maxDistance = 60
  controls.maxPolarAngle = Math.PI / 2 - 0.06
  stage.setHome(home())
  stage.fly(home(), true)

  // The pictures on the walls and the signs are not in the repository. Without them the walls stay empty.
  loader.loadAsync(mediaUrl('art.glb')).then(
    ({ scene: art }) => {
      take(art)
      stage.redraw()
    },
    () => {},
  )

  const marks = new Group()
  scene.add(marks)
  const line = new LineBasicMaterial({ color: ACCENT, depthTest: false, transparent: true, toneMapped: false })
  const fill = new MeshBasicMaterial({ color: ACCENT, depthTest: false, transparent: true, opacity: 0.2, toneMapped: false })
  const clear = () => {
    for (const ob of [...marks.children] as Mesh[]) {
      ob.geometry.dispose()
      marks.remove(ob)
    }
  }

  return {
    ...stage,
    goHome() {
      stage.setHome(home())
      stage.goHome()
    },
    setLow(on: boolean) {
      low = on
      for (const ob of uppers) ob.visible = !on
      stage.redraw()
    },
    /** Marks these places and flies to where all of them can be seen. */
    show(places: Place[]) {
      clear()
      const around = new Box3()
      for (const { at, size } of places) {
        const middle = new Vector3(...at)
        const extent = new Vector3(...size).addScalar(0.06)
        const box = new BoxGeometry(...extent.toArray())
        const edges = new LineSegments(new EdgesGeometry(box), line)
        const body = new Mesh(box, fill)
        edges.position.copy(middle)
        body.position.copy(middle)
        edges.renderOrder = 11
        body.renderOrder = 10
        marks.add(body, edges)
        around.union(new Box3().setFromCenterAndSize(middle, extent))
      }
      around.expandByVector(new Vector3(0.9, 0.3, 0.9))
      const [first, ...rest] = places
      const front = rest.every(({ faces }) => faces === first.faces) ? IN_FRONT[first.faces] + 0.25 : stage.aspect < 1 ? -1.27 : -0.3
      const label = 130 / host.clientHeight // over the model, at the top
      stage.fly(fit(around, front, 0.6, stage.aspect, { ...free(), top: 0.95 - label }))
    },
    clear() {
      clear()
      stage.redraw()
    },
  }
}

export type Office = Awaited<ReturnType<typeof createOffice>>
