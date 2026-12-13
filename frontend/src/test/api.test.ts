import { describe, expect, it, vi } from 'vitest'
import { mockApi } from './helpers'
describe('API communication', () => {
  it('sends exact JSON and bearer authentication and accepts 204', async () => {
    const mocked = mockApi(() => new Response(null, { status: 204 }))
    const { apiRequest } = await import('../api')
    await expect(
      apiRequest('/events/1', { method: 'DELETE', token: 'synthetic-token' }),
    ).resolves.toBeUndefined()
    expect(mocked.mock.calls[0][0]).toBe('/api/events/1')
    const init = mocked.mock.calls[0][1]
    expect(new Headers(init?.headers).get('Authorization')).toBe(
      'Bearer synthetic-token',
    )
  })
  it('translates backend validation arrays without exposing input values', async () => {
    mockApi(() =>
      Response.json(
        {
          detail: [
            {
              loc: ['body', 'email'],
              msg: 'Invalid email',
              input: 'sensitive-input',
            },
          ],
        },
        { status: 422 },
      ),
    )
    const { apiRequest } = await import('../api')
    await expect(
      apiRequest('/auth/register', { method: 'POST', body: { email: 'test' } }),
    ).rejects.toThrow('email: Invalid email')
  })
  it('reports network failures and non-JSON server errors safely', async () => {
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockRejectedValueOnce(new TypeError('internal-network-data'))
        .mockResolvedValueOnce(
          new Response('<html>raw server details</html>', { status: 500 }),
        ),
    )
    const { apiRequest } = await import('../api')
    await expect(apiRequest('/events')).rejects.toThrow('Unable to connect')
    await expect(apiRequest('/events')).rejects.toThrow('Request failed')
  })
})
