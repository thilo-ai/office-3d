import { useEffect, useRef, useState } from 'react'
import { loadMedia, type Media } from './media'
import { Model } from './Model'
import { Pieces } from './Pieces'
import { Pictures } from './Pictures'
import type { Piece } from './catalogue'

export function App() {
  const [media, setMedia] = useState<Media | null>()
  const [shown, setShown] = useState<Piece | null>(null)
  const model = useRef<HTMLDivElement>(null)
  useEffect(() => void loadMedia().then(setMedia), [])

  const show = (piece: Piece) => {
    setShown(piece)
    // After the window of the piece has closed and given the focus back.
    requestAnimationFrame(() => {
      model.current?.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
      model.current?.focus({ preventScroll: true })
    })
  }

  return (
    <>
      <header className="top">
        <h1>The office in 3D</h1>
        <p>Turn it, look into the rooms, and open every piece of furniture. All of it is made in Blender, from Python code.</p>
        <nav aria-label="On this page">
          <a href="#office">The office</a>
          <a href="#pieces">Furniture</a>
          <a href="#pictures">Pictures and PDF</a>
        </nav>
      </header>
      <main>
        <Model shown={shown} onClear={() => setShown(null)} host={model} />
        <Pieces onShow={show} />
        <Pictures media={media} />
      </main>
      <footer>
        <p>
          Idea and direction: Igor Jeremić (<a href="https://github.com/ijdigital">@ijdigital on GitHub</a>). Built with <a href="https://thilo-ai.com">Thilo-AI</a>.
        </p>
        <p>
          The code of this site is open source: <a href="https://github.com/thilo-ai/office-3d">github.com/thilo-ai/office-3d</a>
        </p>
      </footer>
    </>
  )
}
