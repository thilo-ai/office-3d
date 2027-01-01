// Serves the built page. The port comes from PORT.
import { createServer } from 'node:http'
import { fileURLToPath } from 'node:url'
import { mediaFolder, pathOf, sendFile, sendMedia } from './media.mjs'

const dist = fileURLToPath(new URL('../dist', import.meta.url))
const media = mediaFolder()
const port = Number(process.env.PORT) || 4173

createServer(async (request, response) => {
  if (request.method !== 'GET' && request.method !== 'HEAD') return void response.writeHead(405).end()
  const path = pathOf(request)
  if (path.startsWith('/media/')) return void (await sendMedia(media, request, response))
  const cache = path.startsWith('/assets/') ? 'public, max-age=31536000, immutable' : 'no-cache'
  if (await sendFile(dist, path === '/' ? 'index.html' : path.slice(1), request, response, cache)) return
  response.writeHead(404, { 'Content-Type': 'text/plain' }).end('Not here')
}).listen(port, () => {
  console.log(`The page is on http://localhost:${port}`)
  if (!media) console.log('There is no folder office-3d-media beside the project, so the page has no pictures, no walk and no PDF.')
})
