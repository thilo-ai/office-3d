import type { IncomingMessage, ServerResponse } from 'node:http'

export function mediaFolder(): string | null
export function sendMedia(folder: string | null, request: IncomingMessage, response: ServerResponse): Promise<void>
