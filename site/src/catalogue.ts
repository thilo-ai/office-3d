import list from './pieces.json'
import pictures from './shots.json'

/** Where a piece stands in the office: its middle and its size in metres, y up. */
export interface Place {
  at: [number, number, number]
  size: [number, number, number]
  /** Where its front looks: north, east, south or west on the floor plan. */
  faces: 'N' | 'E' | 'S' | 'W'
}

export interface Piece {
  id: string
  name: string
  size: string
  colour: string
  count: number
  /** How many of these are kept as a reserve and do not stand in the rooms. */
  spare: number
  /** Its size is not from an order. */
  assumed: boolean
  /** Something else to know about it, or nothing. */
  note: string
  /** Its file is not in the repository and comes from /media/. */
  outside: boolean
  places: Place[]
  /** Centimetres that its picture shows, so that all pieces keep one scale. */
  shot: [number, number]
}

const shots = pictures as unknown as Record<string, [number, number]>
export const pieces = (list as unknown as Omit<Piece, 'shot'>[]).map((piece): Piece => ({ ...piece, shot: shots[piece.id] }))

/** "11 in the office, 1 spare" */
export const howMany = ({ count, spare }: Piece) => (spare ? `${count}, one of them is a spare` : String(count))
