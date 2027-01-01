import type { Stage } from './stage'

export function Zoom({ stage }: { stage?: Pick<Stage, 'zoom' | 'goHome'> }) {
  return (
    <div className="zoom">
      <button type="button" aria-label="Closer" disabled={!stage} onClick={() => stage?.zoom(0.75)}>
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 4v12M4 10h12" /></svg>
      </button>
      <button type="button" aria-label="Further away" disabled={!stage} onClick={() => stage?.zoom(1 / 0.75)}>
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10h12" /></svg>
      </button>
      <button type="button" aria-label="Show all of it" disabled={!stage} onClick={() => stage?.goHome()}>
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 7V3h4M13 3h4v4M17 13v4h-4M7 17H3v-4" /></svg>
      </button>
    </div>
  )
}
