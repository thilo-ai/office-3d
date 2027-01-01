import { type RefObject, useEffect, useRef, useState } from 'react'
import type { Office } from './office-view'
import type { Piece } from './catalogue'
import { Zoom } from './Zoom'

interface Props {
  shown: Piece | null
  onClear: () => void
  host: RefObject<HTMLDivElement | null>
}

export function Model({ shown, onClear, host }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [office, setOffice] = useState<Office>()
  const [failed, setFailed] = useState(false)
  const [low, setLow] = useState(false)

  useEffect(() => {
    let gone = false
    let made: Office | undefined
    import('./office-view')
      .then(({ createOffice }) => (gone ? undefined : createOffice(host.current!, canvas.current!)))
      .then((view) => {
        if (gone) return view?.dispose()
        made = view
        setOffice(view)
      })
      .catch((error) => {
        console.error(error)
        if (!gone) setFailed(true)
      })
    return () => {
      gone = true
      made?.dispose()
    }
  }, [host])

  useEffect(() => office?.setLow(low), [office, low])
  useEffect(() => {
    if (shown) office?.show(shown.places)
    else office?.clear()
  }, [office, shown])

  return (
    <section id="office" className="model" aria-label="The office">
      <div
        ref={host}
        className="stage"
        tabIndex={0}
        role="application"
        aria-label="Model of the office. The arrow keys turn it, plus and minus zoom, Home shows all of it."
      >
        <canvas ref={canvas} />
      </div>
      {!office && <p className="wait">{failed ? 'The model did not load. Reload the page to try again. The pictures below show every room.' : 'Loading the office'}</p>}
      {shown && (
        <p className="found" role="status">
          <span>
            {shown.name}: {shown.places.length} in the office
          </span>
          <button type="button" onClick={onClear}>
            Clear
          </button>
        </p>
      )}
      <div className="tools">
        <fieldset className="walls">
          <legend className="hidden">Height of the walls</legend>
          <label>
            <input type="radio" name="walls" checked={!low} onChange={() => setLow(false)} />
            <span>Full walls</span>
          </label>
          <label>
            <input type="radio" name="walls" checked={low} onChange={() => setLow(true)} />
            <span>Low walls (120 cm)</span>
          </label>
        </fieldset>
        <Zoom stage={office} />
      </div>
    </section>
  )
}
