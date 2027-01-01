import react from '@vitejs/plugin-react'
import { defineConfig, type Plugin } from 'vite'
import { mediaFolder, sendMedia } from './scripts/media.mjs'

/** On the server /media/ is a folder beside the page. Here it is the folder beside the project. */
const media = (): Plugin => ({
  name: 'media',
  configureServer(server) {
    const folder = mediaFolder()
    server.middlewares.use((request, response, next) => {
      if (!request.url?.startsWith('/media/')) return next()
      void sendMedia(folder, request, response)
    })
  },
})

export default defineConfig({
  plugins: [react(), media()],
  // The viewer is a file of its own and is loaded after the page.
  build: { chunkSizeWarningLimit: 900 },
})
