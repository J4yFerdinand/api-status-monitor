import { useEffect, useState } from 'react';
import type { Endpoint } from './types/endpoints';
import type { EndpointStatus } from './types/health';
import './App.css';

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

function App() {
  const [endpoints, setEndpoints] = useState<Endpoint[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [statuses, setStatuses] = useState<Record<number, EndpointStatus>>({})

  useEffect(() => {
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

  return (
    <main>
      <h1>API Status Monitor</h1>

      {isLoading && <p>Loading endpoints...</p>}
      {!isLoading && error && <p>{error}</p>}

      {!isLoading && !error && endpoints.length === 0 && (
        <p>No endpoints registered yet.</p>
      )}

      {!isLoading && !error && endpoints.length > 0 && (
        <ul>
          {endpoints.map((endpoint) => {
            const status = statuses[endpoint.id]

            return (
              <li key={endpoint.id}>
                <strong>{endpoint.name}</strong>

                <div>
                  {status
                    ? getStatusLabel(status.status)
                    : '⏳ Checking...'}
                </div>
                <div>
                  {endpoint.method} · {endpoint.url}
                </div>
              </li>
            )
          })}
        </ul>
      )}
    </main>
  )
}

export default App
