POLL_INTERVAL = 30

if POLL_INTERVAL <= 0:
  raise ValueError("POLL_INTERVAL must be greater than 0")
