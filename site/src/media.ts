/** What lies in /media/ on the server. The page is told by media.json, so a new walk needs no new page. */
export interface Media {
  walk?: { file: string; poster: string; seconds: number; bytes: number; full?: { file: string; bytes: number } }
  pdf?: { file: string; bytes: number; pages: number }
  pictures: { name: string; file: string; small: string; bytes: number; width: number; height: number }[]
}

export const mediaUrl = (file: string) => `/media/${file}`

export async function loadMedia(): Promise<Media | null> {
  try {
    const answer = await fetch(mediaUrl('media.json'))
    return answer.ok ? ((await answer.json()) as Media) : null
  } catch {
    return null
  }
}

export const megabytes = (bytes: number) => `${bytes < 9.95e6 ? (bytes / 1e6).toFixed(1) : Math.round(bytes / 1e6)} MB`
