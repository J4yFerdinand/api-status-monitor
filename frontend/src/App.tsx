import { useEffect, useState } from 'react';
import type { Endpoint } from './types/endpoints';
import type { EndpointStatus } from './types/health';
import './App.css';

async function checkEndpoint(endpointId: number) {
  const response = await fetch(
    `http://localhost:8000/endpoints/${endpointId}/check`,
    {
      method: 'POST',
    }
  )

  if (!response.ok) {
    throw new Error('Failed to check endpoint')
  }

  const data: EndpointStatus = await response.json()

  return data
}

function getStatusLabel(status: EndpointStatus['status']) {
  switch (status) {
    case 'operational':
      return '🟢 Operational'

    case 'slow':
      return '🟡 Slow'

    case 'down':
      return '🔴 Down'
  }
}

function getErrorLabel(error: string) {
  switch (error) {
    case 'timeout':
      return 'Timeout'

    case 'connection_error':
      return 'Connection error'

    case 'invalid_response':
      return 'Invalid response'

    default:
      return error
  }
}

function App() {
  const [endpoints, setEndpoints] = useState<Endpoint[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [statuses, setStatuses] = useState<Record<number, EndpointStatus>>({})
  const [checkingEndpoints, setCheckingEndpoints] = useState<number[]>([])

  useEffect(() => {
    async function fetchEndpoints() {
      try {
        const response = await fetch('http://localhost:8000/endpoints')

        if (!response.ok) {
          throw new Error('Failed to fetch endpoints')
        }

        const data: Endpoint[] = await response.json()

        setEndpoints(data)

        for (const endpoint of data) {
          const status = await checkEndpoint(endpoint.id)

          setStatuses((currentStatuses) => ({
            ...currentStatuses,
            [endpoint.id]: status,
          }))
        }
      } catch {
        setError('Unable to load endpoints.')
      } finally {
        setIsLoading(false)
      }
    }

    fetchEndpoints()
  }, [])

  async function handleManualCheck(endpointId: number) {
    setCheckingEndpoints((current) => [...current, endpointId])

    try {
      const status = await checkEndpoint(endpointId)

      setStatuses((currentStatuses) => ({
        ...currentStatuses,
        [endpointId]: status,
      }))
    } finally {
      setCheckingEndpoints((current) =>
        current.filter((id) => id !== endpointId),
      )
    }
  }

  return (
    <main className="dashboard">
      <h1>API Status Monitor</h1>

      {isLoading && <p className="dashboard-message">Loading endpoints...</p>}

      {!isLoading && error && (
        <p className="dashboard-message">{error}</p>
      )}

      {!isLoading && !error && endpoints.length === 0 && (
        <p className="dashboard-message">No endpoints registered yet.</p>
      )}

      {!isLoading && !error && endpoints.length > 0 && (
        <ul className="endpoint-list">
          {endpoints.map((endpoint) => {
            const status = statuses[endpoint.id]
            const isChecking = checkingEndpoints.includes(endpoint.id)

            return (
              <li key={endpoint.id} className="endpoint-item">
                <div className="endpoint-header">
                  <strong className="endpoint-name">
                    {endpoint.name}
                  </strong>

                  <span className="endpoint-status">
                    {isChecking
                      ? '⏳ Checking...'
                      : status
                        ? getStatusLabel(status.status)
                        : '⏳ Checking...'}
                  </span>
                </div>

                <div className="endpoint-details">
                  {endpoint.method} · {endpoint.url}
                </div>

                {!isChecking && status && (
                  <div className="endpoint-result">
                    {status.latency} ms ·{' '}
                    {status.status_code !== null
                      ? `HTTP ${status.status_code}`
                      : getErrorLabel(status.error ?? 'Unknown error')}
                  </div>
                )}

                <button
                  type="button"
                  onClick={() => handleManualCheck(endpoint.id)}
                  disabled={isChecking}
                >
                  {isChecking ? 'Checking...' : 'Check'}
                </button>
              </li>
            )
          })}
        </ul>
      )}
    </main>
  )
}

export default App
