import assert from 'node:assert/strict'
import { mkdtemp, writeFile } from 'node:fs/promises'
import { createServer } from 'node:http'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { after, before, test } from 'node:test'
import { range, sendMedia } from '../scripts/media.mjs'

let server, at

before(async () => {
  const folder = await mkdtemp(join(tmpdir(), 'media-'))
  await writeFile(join(folder, 'walk.mp4'), '0123456789')
  server = createServer((request, response) => void sendMedia(folder, request, response))
  await new Promise((done) => server.listen(0, done))
  at = `http://localhost:${server.address().port}/media/`
})
after(() => server.close())

test('a part of a file', () => {
  assert.equal(range(undefined, 10), null)
  assert.deepEqual(range('bytes=2-4', 10), { start: 2, end: 4 })
  assert.deepEqual(range('bytes=2-', 10), { start: 2, end: 9 })
  assert.deepEqual(range('bytes=-3', 10), { start: 7, end: 9 })
  assert.deepEqual(range('bytes=0-99', 10), { start: 0, end: 9 })
  assert.equal(range('bytes=10-', 10), false)
})

test('a phone can ask for a part of the walk', async () => {
  const answer = await fetch(`${at}walk.mp4`, { headers: { Range: 'bytes=2-4' } })
  assert.equal(answer.status, 206)
  assert.equal(answer.headers.get('content-range'), 'bytes 2-4/10')
  assert.equal(answer.headers.get('content-type'), 'video/mp4')
  assert.equal(await answer.text(), '234')
})

test('nothing outside the folder is sent', async () => {
  for (const path of ['..%2f..%2fetc%2fpasswd', '%2e%2e/secret', 'nothing.jpg', '%zz', '']) assert.equal((await fetch(at + path)).status, 404, path)
})
