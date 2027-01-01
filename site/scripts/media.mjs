// Sends files with the right type, and in parts, so that a phone can jump in the walk.
import { createReadStream, existsSync } from 'node:fs'
import { stat } from 'node:fs/promises'
import { dirname, extname, join, normalize, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const NAME = 'office-3d-media'
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml',
  '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm', '.woff2': 'font/woff2',
  '.mp4': 'video/mp4', '.pdf': 'application/pdf',
}

/** The folder with the pictures, the walk and the PDF: beside the project, or named in MEDIA_FOLDER. */
export function mediaFolder() {
  if (process.env.MEDIA_FOLDER) return process.env.MEDIA_FOLDER
  let here = dirname(fileURLToPath(import.meta.url))
  while (dirname(here) !== here) {
    here = dirname(here)
    if (existsSync(join(here, NAME))) return join(here, NAME)
  }
  return null
}

/** Which bytes are asked for. null: all of them. false: they do not exist. */
export function range(header, size) {
  const found = /^bytes=(\d*)-(\d*)$/.exec(header ?? '')
  if (!found || (!found[1] && !found[2])) return null
  const start = found[1] ? Number(found[1]) : Math.max(size - Number(found[2]), 0)
  const end = found[1] && found[2] ? Math.min(Number(found[2]), size - 1) : size - 1
  return start > end || start >= size ? false : { start, end }
}

/** Sends one file of a folder. Gives back false, with nothing sent, when it is not there. */
export async function sendFile(folder, path, request, response, cache = 'no-cache') {
  let name
  try {
    name = normalize(join(folder, decodeURIComponent(path)))
  } catch {
    return false
  }
  if (!name.startsWith(normalize(folder) + sep)) return false
  const info = await stat(name).catch(() => null)
  if (!info?.isFile()) return false
  const head = { 'Content-Type': TYPES[extname(name)] ?? 'application/octet-stream', 'Accept-Ranges': 'bytes', 'Cache-Control': cache }
  const part = range(request.headers.range, info.size)
  if (part === false) {
    response.writeHead(416, { 'Content-Range': `bytes */${info.size}` }).end()
    return true
  }
  if (part) response.writeHead(206, { ...head, 'Content-Length': part.end - part.start + 1, 'Content-Range': `bytes ${part.start}-${part.end}/${info.size}` })
  else response.writeHead(200, { ...head, 'Content-Length': info.size })
  if (request.method === 'HEAD') response.end()
  else createReadStream(name, part ?? {}).on('error', () => response.destroy()).pipe(response)
  return true
}

export const pathOf = (request) => new URL(request.url, 'http://here').pathname

export async function sendMedia(folder, request, response) {
  if (folder && (await sendFile(folder, pathOf(request).slice('/media/'.length), request, response))) return
  response.writeHead(404, { 'Content-Type': 'text/plain' }).end('Not here')
}
