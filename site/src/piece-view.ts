import { Box3, Mesh, type Material, Texture } from 'three'
import type { Piece } from './catalogue'
import { mediaUrl } from './media'
import { createStage, fit, loader } from './stage'

/** One piece on its own. Its file is loaded here, when the piece is opened, and not before. */
export async function createPiece(host: HTMLElement, canvas: HTMLCanvasElement, { id, outside }: Piece, signal: AbortSignal) {
  const stage = createStage(host, canvas)
  signal.addEventListener('abort', stage.dispose)
  const { scene: model } = await loader.loadAsync(outside ? mediaUrl(`pieces/${id}.glb`) : `/model/${id}.glb`).catch((error) => {
    stage.dispose()
    throw error
  })
  const free = () =>
    model.traverse((ob) => {
      if (!(ob instanceof Mesh)) return
      ob.geometry.dispose()
      for (const material of [ob.material].flat() as Material[]) {
        for (const value of Object.values(material)) if (value instanceof Texture) value.dispose()
        material.dispose()
      }
    })
  if (signal.aborted) return void free()
  signal.addEventListener('abort', free)
  stage.scene.add(model)
  const view = fit(new Box3().setFromObject(model), 0.55, 1.2, stage.aspect, { left: -0.8, right: 0.8, top: 0.8, bottom: -0.66 })
  stage.controls.minDistance = view.offset.radius * 0.25
  stage.controls.maxDistance = view.offset.radius * 2
  stage.setHome(view)
  stage.fly(view, true)
  return stage
}
