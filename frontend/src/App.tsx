import { useEffect, useState } from 'react';
import type { Endpoint } from './types/endpoints';
import './App.css';

function App() {
  const [endpoints, setEndpoints] = useState<Endpoint[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function fetchEndpoints() {
      try {
        const response = await fetch('http://localhost:8000/endpoints')

        if (!response.ok) {
          throw new Error('Failed to fetch endpoints')
        }

        const data: Endpoint[] = await response.json()

        setEndpoints(data)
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
          {endpoints.map((endpoint) => (
            <li key={endpoint.id}>
              <strong>{endpoint.name}</strong>
              <div>
                {endpoint.method} · {endpoint.url}
              </div>
            </li>
          ))}
        </ul>
      )}
    </main>
  )
}

export default App
