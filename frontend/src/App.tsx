import { useEffect, useRef, useState } from 'react';
import type { Endpoint } from './types/endpoints';
import type { EndpointStatus } from './types/health';
import type { EndpointResponseTimes } from './types/responseTimes';
import './App.css';

const API_URL = import.meta.env.VITE_API_URL;

class BackendHttpError extends Error {}

type ApiHealthResult = Omit<EndpointStatus, 'latency'> & {
  latency_ms: number;
};

async function checkEndpoint(endpointId: number): Promise<EndpointStatus> {
  const response = await fetch(
    `${API_URL}/endpoints/${endpointId}/check`,
    { method: 'POST' },
  );

  if (!response.ok) {
    throw new BackendHttpError('Failed to check endpoint');
  }

  const data: ApiHealthResult = await response.json();

  return {
    status: data.status,
    latency: data.latency_ms,
    status_code: data.status_code,
    ...(data.error !== undefined ? { error: data.error } : {}),
  };
}

async function fetchResponseTimes(endpointId: number): Promise<EndpointResponseTimes> {
  const response = await fetch(
    `${API_URL}/endpoints/${endpointId}/response-times`,
  );

  if (!response.ok) {
    throw new BackendHttpError('Failed to fetch response times');
  }

  return response.json() as Promise<EndpointResponseTimes>;
}

function getStatusLabel(status: EndpointStatus['status']): string {
  switch (status) {
    case 'operational':
      return '🟢 Operational';

    case 'slow':
      return '🟡 Slow';

    case 'down':
      return '🔴 Down';
  }
}

function getStatusClass(status: EndpointStatus['status']): string {
  return `endpoint-status-${status}`;
}

function getErrorLabel(error: string): string {
  switch (error) {
    case 'timeout':
      return '⏱ Request timed out.';

    case 'connection_error':
      return '⚠ Unable to connect to the endpoint';

    case 'invalid_response':
      return '⚠ The endpoint returned an invalid response.';

    default:
      return `⚠ ${error}`;
  }
}

function formatLatency(latency: number | null) {
  return latency === null ? '—' : `${latency.toFixed(2)} ms`;
}

function App () {
  const [endpoints, setEndpoints] = useState<Endpoint[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isBackendUnavailable, setIsBackendUnavailable] = useState(false)

  const [statuses, setStatuses] = useState<Record<number, EndpointStatus>>({})
  const [checkErrors, setCheckErrors] = useState<Record<number, string>>({})
  const [checkingEndpoint, setCheckingEndpoint] = useState<number[]>([])

  const [expandedEndpoints, setExpandedEndpoints] = useState<number[]>([])
  const [responseTimes, setResponseTimes] = useState<Record<number, EndpointResponseTimes>>({})
  const [loadingResponseTimes, setLoadingResponseTimes] = useState<number[]>([])
  const [responseTimesErrors, setResponseTimesErrors] = useState<Record<number, string>>({})

  //* Immediate block to prevent duplicate historical requests.
  //* Unlike useState, useRef is updated without waiting for another render.
  const responseTimesRequests = useRef<Set<number>>(new Set());

  useEffect(() => {
    let isActive = true;

    async function loadEndpoints() {
      try {
        const response = await fetch(`${API_URL}/endpoints`)

        if (!response.ok) {
          throw new BackendHttpError('Failed to load endpoints')
        }

        const data: Endpoint[] = await response.json()

        if (!isActive) return

        setEndpoints(data)
        setError(null)
        setIsBackendUnavailable(false)

        //* We maintain the initial sequential check of the endpoints.
        for (const endpoint of data) {
          if (!isActive) return

          try {
            const result = await checkEndpoint(endpoint.id)

            if (!isActive) return

            setStatuses((current) => ({
              ...current,
              [endpoint.id]: result,
            }))

            setCheckErrors((current) => {
              const next = { ...current }
              delete next[endpoint.id]
              return next
            })
          } catch (checkError) {
            if (!isActive) return

            console.error(
              `Failed to check endpoint ${endpoint.id}`,
              checkError,
            );
            setCheckErrors((current) => ({
              ...current,
              [endpoint.id]:
                checkError instanceof TypeError
                  ? '⚠ Unable to connect to the backend.'
                  : '⚠ Unable to check this endpoint.',
            }))
          }
        }
      } catch (loadError) {
        if (!isActive) return

        console.error('Failed to load endpoints:', loadError);
        setIsBackendUnavailable(loadError instanceof TypeError)
        setError('⚠ Unable to load endpoints.')
      } finally {
        if (isActive) {
          setIsLoading(false)
        }
      }
    }

    void loadEndpoints()

    return () => {
      isActive = false
    };
  }, []);

  async function handlerManualCheck(endpointId: number) {
    if (checkingEndpoint.includes(endpointId)) return;

    setCheckingEndpoint((current) => [...current, endpointId])

    setCheckErrors((current) => {
      const next = { ...current }
      delete next[endpointId]
      return next
    })

    try {
      const result = await checkEndpoint(endpointId)

      setStatuses((current) => ({
        ...current,
        [endpointId]: result,
      }))
    } catch (checkError) {
      console.error(
        `Failed to check endpoint ${endpointId}`,
        error,
      );
      setCheckErrors((current) => ({
        ...current,
        [endpointId]:
          checkError instanceof TypeError
            ? '⚠ Unable to connect to the backend.'
            : '⚠ Unable to check this endpoint.',
      }))
    } finally {
      setCheckingEndpoint((current) =>
        current.filter((id) => id !== endpointId),
      )
    }
  }

  async function loadResponseTimes(
    endpointId: number,
    forceRefresh = false,
  ) {
    //* Avoid simultaneous requests to the same endpoint.
    if (responseTimesRequests.current.has(endpointId)) return

    //* Reuse the previous data unless a retry is requested.
    if (!forceRefresh && responseTimes[endpointId]) return

    responseTimesRequests.current.add(endpointId)

    setLoadingResponseTimes((current) =>
      current.includes(endpointId) ? current : [...current, endpointId],
    )

    setResponseTimesErrors((current) => {
      const next = { ...current }
      delete next[endpointId]
      return next
    })

    try {
      const data = await fetchResponseTimes(endpointId)

      //* We only replace the cache when the request is successful.
      setResponseTimes((current) =>({
        ...current,
        [endpointId]: data,
      }))
    } catch (requestError) {
      console.error(
        `Failed to fetch response times for endpoint ${endpointId}:`,
        requestError,
      );
      setResponseTimesErrors((current) => ({
        ...current,
        [endpointId]:
          requestError instanceof TypeError
            ? '⚠ Unable to connect to the backend.'
            : '⚠ Unable to load historical statistics.'
      }))
    } finally {
      responseTimesRequests.current.delete(endpointId)

      setLoadingResponseTimes((current) =>
        current.filter((id) => id !== endpointId),
      )
    }
  }

  async function handleToggleResponseTimes(endpointId: number) {
    const isExpanded = expandedEndpoints.includes(endpointId)

    if (isExpanded) {
      setExpandedEndpoints((current) =>
        current.filter((id) => id !== endpointId),
      );

      return;
    }
    setExpandedEndpoints((current) =>
      current.includes(endpointId) ? current : [...current, endpointId],
    );

    await loadResponseTimes(endpointId)
  }

  async function handleRetryResponseTimes(endpointId: number) {
    await loadResponseTimes(endpointId, true)
  }

  return (
    <main className="dashboard">
      <h1>API Status Monitor</h1>

      {isBackendUnavailable && (
        <section className="backend-warning" role="alert">
          <strong>⚠ Backend unavailable</strong>
          <p>
            Unable to connect to the backend. Check that the API server is running.
          </p>
        </section>
      )}

      {error && <p className="dashboard-message">Loading endpoints...</p>}

      {isLoading ? (
        <p className="dashboard-message">⏳ Loading endpoints...</p>
      ) : endpoints.length === 0 && !error ? (
        <section className="empty-state">
          <h2>📭 No endpoints found</h2>
          <p>Add an endpoint to start monitoring its status.</p>
        </section>
      ) : (
        <>
          <p className="dashboard-message">
            Displayed statuses may be outdated.
          </p>

          <ul className="endpoint-list">
            {endpoints.map((endpoint) => {
              const status = statuses[endpoint.id]
              const checkError = checkErrors[endpoint.id]
              const isChecking = checkingEndpoint.includes(endpoint.id)

              const isExpanded = expandedEndpoints.includes(endpoint.id)
              const historicalData = responseTimes[endpoint.id]
              const isLoadingHistory = loadingResponseTimes.includes(endpoint.id)
              const historyError = responseTimesErrors[endpoint.id]

              const panelId = `response-times-${endpoint.id}`

              return (
                <li className="endpoint-item" key={endpoint.id}>
                  <div className="endpoint-header">
                    <h2 className="endpoint-name">{endpoint.name}</h2>

                    <span
                      className={
                        status
                          ? `endpoint-status ${getStatusClass(status.status)}`
                          : 'endpoint-status endpoint-status-checking'
                      }
                    >
                      {isChecking
                        ? '⏳ Checking...'
                        : status
                          ? getStatusLabel(status.status)
                          : checkError
                            ? '⚠ Check failed'
                            : '⏳ Checking...'}
                    </span>
                  </div>

                  <div className="endpoint-details">
                    <div>🔗 URL: {endpoint.url}</div>
                    <div>📡 Method: {endpoint.method}</div>
                  </div>

                  {status && !isChecking && (
                    <div className="endpoint-result">
                      {formatLatency(status.latency)}
                      {' · '}
                      HTTP {status.status_code ?? '—'}
                    </div>
                  )}

                  {checkError && (
                    <p className="endpoint-result endpoint-result-error">
                      {checkError}
                    </p>
                  )}

                  {status?.error && (
                    <p className="endpoint-result endpoint-result-error">
                      {getErrorLabel(status.error)}
                    </p>
                  )}

                  <div className="endpoint-actions">
                    <button
                      type="button"
                      onClick={() => void handlerManualCheck(endpoint.id)}
                      disabled={isChecking}
                    >
                      {isChecking ? '⏳ Checking...' : '🔄 Check'}
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleToggleResponseTimes(endpoint.id)}
                      aria-expanded={isExpanded}
                      aria-controls={panelId}
                    >
                      {isExpanded
                        ? '➖ Hide statistics'
                        : '📊 View statistics'}
                    </button>
                  </div>

                  {isExpanded && (
                    <section
                      className="response-times-panel"
                      id={panelId}
                      aria-labelledby={`${panelId}-title`}
                    >
                      <h2 id={`${panelId}-title`}>
                        📈 Historical response times
                      </h2>

                      {isLoadingHistory ? (
                        <p className="dashboard-message">
                          ⏳ Loading historical statistics...
                        </p>
                      ) : historyError ? (
                        <div className="history-error" role="alert">
                          <p>{historyError}</p>
                          <button
                            type="button"
                            onClick={() => void handleRetryResponseTimes(endpoint.id)}
                            disabled={isLoadingHistory}
                          >
                            🔄 Retry
                          </button>
                        </div>
                      ) : historicalData ? (
                        historicalData.count === 0 ? (
                          <p className="dashboard-message">
                            📭 No valid response-time measurements are available yet.
                          </p>
                        ) : (
                          <div className="response-times-grid">
                            <div className="response-time-metric">
                              <span>📊 Average latency</span>
                              <strong>
                                {formatLatency(
                                  historicalData.average_latency_ms,
                                )}
                              </strong>
                            </div>

                            <div className="response-time-metric">
                              <span>⬇ Minimum latency</span>
                              <strong>
                                {formatLatency(
                                  historicalData.min_latency_ms,
                                )}
                              </strong>
                            </div>

                            <div className="response-time-metric">
                              <span>⬆ Maximum latency</span>
                              <strong>
                                {formatLatency(
                                  historicalData.max_latency_ms,
                                )}
                              </strong>
                            </div>

                            <div className="response-time-metric">
                              <span>🔢 Valid measurements</span>
                              <strong>{historicalData.count}</strong>
                            </div>
                          </div>
                        )
                      ) : (
                        <p className="dashboard-message">
                          Historical statistics are not available.
                        </p>
                      )}
                    </section>
                  )}
                </li>
              )
            })}
          </ul>
        </>
      )}
    </main>
  )
}

export default App;
