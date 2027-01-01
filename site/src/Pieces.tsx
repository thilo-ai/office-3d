import { type CSSProperties, useEffect, useRef, useState } from 'react'
import { mediaUrl } from './media'
import { howMany, type Piece, pieces } from './catalogue'
import type { Stage } from './stage'
import { Zoom } from './Zoom'
import { useDialog } from './useDialog'

export function Pieces({ onShow }: { onShow: (piece: Piece) => void }) {
  const [open, setOpen] = useState<Piece | null>(null)
  return (
    <section id="pieces" className="pieces" aria-labelledby="pieces-title">
      <h2 id="pieces-title">Everything in the office</h2>
      <p className="lead">All pieces at the same scale. Open one to turn it.</p>
      <ul>
        {pieces.map((piece) => (
          <li key={piece.id}>
            <button type="button" aria-haspopup="dialog" onClick={() => setOpen(piece)}>
              <Shot piece={piece} />
              <span className="name">{piece.name}</span>
              <span className="count">{piece.count === 1 ? 'One' : `${piece.count} pieces`}</span>
            </button>
          </li>
        ))}
      </ul>
      {open && (
        <PieceWindow
          key={open.id}
          piece={open}
          onClose={() => setOpen(null)}
          onShow={() => {
            setOpen(null)
            onShow(open)
          }}
        />
      )}
    </section>
  )
}

function Shot({ piece }: { piece: Piece }) {
  const [missing, setMissing] = useState(false)
  const [wide, high] = piece.shot
  const style = { '--wide': wide, '--high': high } as CSSProperties
  return missing ? (
    <span className="shot empty" style={style} />
  ) : (
    <img className="shot" style={style} src={mediaUrl(`pieces/${piece.id}.webp`)} alt="" loading="lazy" onError={() => setMissing(true)} />
  )
}

function PieceWindow({ piece, onClose, onShow }: { piece: Piece; onClose: () => void; onShow: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const host = useRef<HTMLDivElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const [stage, setStage] = useState<Stage>()
  const [failed, setFailed] = useState(false)

  useDialog(dialog)
  useEffect(() => {
    const stop = new AbortController()
    import('./piece-view')
      .then(({ createPiece }) => (stop.signal.aborted ? undefined : createPiece(host.current!, canvas.current!, piece, stop.signal)))
      .then((made) => made && setStage(made))
      .catch((error) => {
        console.error(error)
        if (!stop.signal.aborted) setFailed(true)
      })
    return () => stop.abort()
  }, [piece])

  return (
    <dialog
      ref={dialog}
      className="piece"
      aria-labelledby="piece-name"
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
      onClick={(event) => event.target === dialog.current && onClose()}
    >
      <div className="inside">
        <div className="turn">
          <div ref={host} className="stage" tabIndex={0} role="application" aria-label={`${piece.name}. The arrow keys turn it, plus and minus zoom.`}>
            <canvas ref={canvas} />
          </div>
          {!stage && <p className="wait">{failed ? 'This piece did not load. Close it and open it again.' : 'Loading'}</p>}
          <div className="tools">
            <Zoom stage={stage} />
          </div>
        </div>
        <div className="facts">
          <h3 id="piece-name">{piece.name}</h3>
          <dl>
            <dt>Size</dt>
            <dd>
              {piece.size}
              {piece.assumed && ' (assumed)'}
            </dd>
            <dt>Colour</dt>
            <dd>{piece.colour}</dd>
            <dt>How many</dt>
            <dd>{howMany(piece)}</dd>
          </dl>
          {piece.note && <p className="note">{piece.note}</p>}
          <button type="button" className="main" onClick={onShow}>
            Show in the office
          </button>
        </div>
        <button type="button" className="close" aria-label="Close" onClick={onClose}>
          <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 5l10 10M15 5L5 15" /></svg>
        </button>
      </div>
    </dialog>
  )
}
