export interface ResponseTimePoint {
  checked_at: string
  latency_ms: number
}

export interface EndpointResponseTimes {
  endpoint_id: number
  average_latency_ms: number | null
  min_latency_ms: number | null
  max_latency_ms: number | null
  count: number
  series: ResponseTimePoint[]
}
