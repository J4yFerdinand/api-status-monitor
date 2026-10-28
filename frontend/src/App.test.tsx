import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import App from './App'

describe('App', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('shows a warning when the backend cannot be reached', async ()=> {
    vi.spyOn(console, 'error').mockImplementation(() => {})
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new TypeError('fetch failed')),
    )

    render(<App />)

    expect(
      await screen.findByRole('alert')
    ).toHaveTextContent('Backend unavailable')

    expect(
      screen.getByText(
        'Unable to connect to the backend. Check that the API server is running.',
      ),
    ).toBeInTheDocument()
  })

  it('shows the empty state when no endpoints are registered', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => [],
      }),
    )

    render(<App />)

    expect(
      await screen.findByRole('heading', { name: /no endpoints found/i }),
    ).toBeInTheDocument()

    expect(
      screen.getByText('Add an endpoint to start monitoring its status.')
    ).toBeInTheDocument()
  })

  it('shows a registered endpoint with its successful health check', async () => {
    const endpoint = {
      id: 1,
      name: 'Example API',
      url: 'https://example.com',
      method: 'GET' as const,
    }

    vi.stubGlobal(
      'fetch',
      vi.fn()
        .mockResolvedValueOnce({
          ok: true,
          json: async () => [endpoint],
        })
        .mockResolvedValueOnce({
          ok: true,
          json: async () => ({
            status: 'operational',
            latency_ms: 42.5,
            status_code: 200,
          }),
        }),
    )

    render(<App />)

    expect(
      await screen.findByText('Example API'),
    ).toBeInTheDocument()

    expect(
      await screen.findByText('🟢 Operational'),
    ).toBeInTheDocument()

    expect(
      await screen.getByText(/https:\/\/example\.com/),
    ).toBeInTheDocument()

    expect(
      await screen.findByText('42.50 ms · HTTP 200'),
    ).toBeInTheDocument()
  })
})
