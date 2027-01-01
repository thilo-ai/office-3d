import { useRef, useState } from 'react'
import { type Media, mediaUrl, megabytes } from './media'
import { useDialog } from './useDialog'

export function Pictures({ media }: { media: Media | null | undefined }) {
  const [open, setOpen] = useState<number | null>(null)
  if (media === undefined) return <section id="pictures" className="pictures" aria-busy="true" />
  if (!media)
    return (
      <section id="pictures" className="pictures">
        <h2>Pictures, walk and PDF</h2>
        <p className="lead">They are not on this server yet. The model and the pieces above work without them.</p>
      </section>
    )
  const { walk, pdf, pictures } = media
  return (
    <section id="pictures" className="pictures">
      {walk && (
        <div className="walk">
          <h2>A walk through the office</h2>
          <p className="lead">
            {walk.seconds} seconds at eye level, from the entrance to the meeting room, without sound.
          </p>
          <video src={mediaUrl(walk.file)} poster={mediaUrl(walk.poster)} controls muted playsInline preload="none" aria-label="Walk through the office" />
          <p className="files">
            <a className="file" href={mediaUrl(walk.full?.file ?? walk.file)} download>
              Download the walk <span>MP4, {megabytes(walk.full?.bytes ?? walk.bytes)}</span>
            </a>
          </p>
        </div>
      )}
      {pdf && (
        <div className="paper">
          <div>
            <h2>The drawings</h2>
            <p className="lead">The floor plan with sizes, the walls from the front, every piece, and pictures of all rooms: {pdf.pages} pages in A3.</p>
          </div>
          <a className="file" href={mediaUrl(pdf.file)} download>
            Download the PDF <span>{megabytes(pdf.bytes)}</span>
          </a>
        </div>
      )}
      {pictures.length > 0 && (
        <>
          <h2>Every room</h2>
          <p className="lead">Open a picture to see it large or to download it.</p>
          <ul>
            {pictures.map((picture, k) => (
              <li key={picture.file}>
                <button type="button" aria-haspopup="dialog" onClick={() => setOpen(k)}>
                  <img src={mediaUrl(picture.small)} alt="" width={picture.width} height={picture.height} loading="lazy" />
                  <span>{picture.name}</span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      {open !== null && <Large pictures={pictures} at={open} onMove={setOpen} onClose={() => setOpen(null)} />}
    </section>
  )
}

function Large({ pictures, at, onMove, onClose }: { pictures: Media['pictures']; at: number; onMove: (k: number) => void; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const picture = pictures[at]
  const step = (by: number) => onMove((at + by + pictures.length) % pictures.length)
  useDialog(dialog)
  return (
    <dialog
      ref={dialog}
      className="large"
      aria-label={picture.name}
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
      onClick={(event) => event.target === dialog.current && onClose()}
      onKeyDown={(event) => {
        if (event.key === 'ArrowLeft') step(-1)
        if (event.key === 'ArrowRight') step(1)
      }}
    >
      <img key={picture.file} src={mediaUrl(picture.small)} alt={picture.name} width={picture.width} height={picture.height} />
      <div className="under">
        <p aria-live="polite">{picture.name}</p>
        <button type="button" onClick={() => step(-1)}>
          Previous
        </button>
        <button type="button" onClick={() => step(1)}>
          Next
        </button>
        <a className="file" href={mediaUrl(picture.file)} download>
          Download <span>JPG, {megabytes(picture.bytes)}</span>
        </a>
        <button type="button" onClick={onClose}>
          Close
        </button>
      </div>
    </dialog>
  )
}
