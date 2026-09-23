export type EndpointStatus = {
  status: 'operational' | 'slow' | 'down'
  latency: number
  status_code: number | null
  error?: string
}
