import { useEffect, useState } from 'react';
import type { Endpoint } from "./types/endpoints";
import type { EndpointStatus } from "./types/health";
import './App.css'

class BackendHttpError extends Error {}

async function checkEndpoint(endpointId: number) {
  const response = await fetch(
    `http://localhost:8000/endpoints/${endpointId}/check`,
    {
      method: 'POST',
    },
  )

  if (!response.ok) {
    throw new BackendHttpError('Failed to check endpoint')
  }

  const data: EndpointStatus = await response.json();

  return data;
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

function getStatusClass(status: EndpointStatus['status']) {
  return  `endpoint-status-${status}`
}

function getErrorLabel(error: string) {
  switch (error) {
    case 'timeout':
      return 'Timeout'

    case 'connection_error':
      return 'Connection Error'

    case 'invalid_response':
      return 'Invalid Response'

    default:
      return error
  }
}

function App() {
  const [endpoints, setEndpoints] = useState<Endpoint[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isBackendUnavailable, setIsBackendUnavailable] = useState(false)
  const [statuses, setStatuses] = useState<Record<number, EndpointStatus>>({})
  const [checkErrors, setCheckErrors] = useState<Record<number, string>>({})
  const [checkingEndpoint, setCheckingEndpoint] = useState<number[]>([])

  useEffect(() => {
    let isActive = true

    async function fetchEndpoints() {
      let data: Endpoint[]

      try {
        const response = await fetch('http://localhost:8000/endpoints')

        if (!isActive) {
          return
        }

        setIsBackendUnavailable(false)

        if (!response.ok) {
          throw new BackendHttpError('Failed to fetch endpoints')
        }
        data = await response.json()
      } catch (error) {
        if (!isActive) {
          return
        }

        if (error instanceof TypeError) {
          setIsBackendUnavailable(true)
        }

        setError('Unable to load endpoints.')
        setIsLoading(false)
        return
      }

      if (!isActive) {
        return
      }

      setEndpoints(data)
      setIsLoading(false)

      for (const endpoint of data) {
        try {
          const status = await checkEndpoint(endpoint.id)

          if (!isActive) {
            return
          }

          setIsBackendUnavailable(false)

          setStatuses((currentStatuses) => ({
            ...currentStatuses,
            [endpoint.id]: status,
          }))

          setCheckErrors((currentErrors) => {
            const nextErrors = { ...currentErrors }

            delete nextErrors[endpoint.id]

            return nextErrors
          })
        } catch (error) {
          console.error(
            `Failed to check endpoint ${endpoint.id}:`,
            error
          )
          if (!isActive) {
            return
          }

          if (error instanceof TypeError) {
            setIsBackendUnavailable(true)
          } else if (error instanceof BackendHttpError) {
            setIsBackendUnavailable(false)
          }

          setCheckErrors((currentErrors) => ({
            ...currentErrors,
            [endpoint.id]: 'Unable to check endpoint.',
          }))
        }
      }
    }

    fetchEndpoints()

    return () => {
      isActive = false
    }
  }, [])

  async function handlerManualCheck(endpointId: number) {
    setCheckingEndpoint((current) => [
      ...current,
      endpointId,
    ])

    setCheckErrors((currentErrors) => {
      const nextErrors = { ...currentErrors }

      delete nextErrors[endpointId]

      return nextErrors
    })

    try {
      const status = await checkEndpoint(endpointId)

      setIsBackendUnavailable(false)

      setStatuses((currentStatuses) => ({
        ...currentStatuses,
        [endpointId]: status,
      }))
    } catch (error) {
      console.error(
        `Failed to check endpoint ${endpointId}:`,
        error,
      )
      if (error instanceof TypeError) {
        setIsBackendUnavailable(true)
      } else if (error instanceof BackendHttpError) {
        setIsBackendUnavailable(false)
      }

      setCheckErrors((currentErrors) => ({
        ...currentErrors,
        [endpointId]: 'Unable to check endpoint.',
      }))
    } finally {
      setCheckingEndpoint((current) =>
        current.filter((id) => id !== endpointId)
      )
    }
  }

  return(
    <main className="dashboard">
      <h1>API Status Monitor</h1>

      {isLoading && <p className="dashboard-message">Loading endpoints...</p>}

      {!isLoading && error && (
        <p className="dashboard-message">{error}</p>
      )}

      {!isLoading && !error && isBackendUnavailable && (
        <div className="backend-warning" role="alert">
          <strong>Backend connection lost</strong>
          <p>
            Unable to connect to the monitoring server.
            Displayed statuses may be outdated.
          </p>
        </div>
      )}

      {!isLoading && !error && endpoints.length === 0 && (
        <div className="empty-state">
          <h2>No endpoints yet</h2>
          <p>No endpoints have been registered yet.</p>
        </div>
      )}

      {!isLoading && !error && endpoints.length > 0 && (
        <ul className="endpoint-list">
          {endpoints.map((endpoint) => {
            const status = statuses[endpoint.id]
            const checkError = checkErrors[endpoint.id]
            const isChecking = checkingEndpoint.includes(endpoint.id)

            return (
              <li key={endpoint.id} className="endpoint-item">
                <div className="endpoint-header">
                  <strong className="endpoint-name">
                    {endpoint.name}
                  </strong>

                  <span
                    className={`endpoint-status ${
                      isChecking
                      ? 'endpoint-status-checking'
                      : checkError
                        ? 'endpoint-status-error'
                        : status
                          ? getStatusClass(status.status)
                          : 'endpoint-status-checking'
                    }`}
                  >
                    {isChecking
                      ? '⏳ Checking...'
                      : checkError
                        ? '⚠ Unable to check'
                        : status
                          ? getStatusLabel(status.status)
                          : '⏳ Checking...'}
                  </span>
                </div>

                <div className="endpoint-details">
                  {endpoint.method} · {endpoint.url}
                </div>

                {!isChecking && checkError && (
                  <div className="endpoint-result endpoint-result-error">
                    {checkError}
                  </div>
                )}

                {!isChecking && !checkError && status && (
                  <div className="endpoint-result">
                    {status.latency} ms ·{' '}
                    {status.status_code !== null
                      ? `HTTP ${status.status_code}`
                      : getErrorLabel(status.error ?? 'Unknown error')}
                  </div>
                )}

                <button
                  type="button"
                  onClick={() => handlerManualCheck(endpoint.id)}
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
