report.json, with the times in UTC like 2026-03-01T10:00:00Z:

  start             first minute of the incident
  end               first minute after the incident, with 1% of errors or less
  detected          when the first page for this service arrived, during the incident
  cause             id of the change that caused it: the last one of this service
                    (type deploy, config or flag) before the start
  mitigation        id of the last action (type rollback, config or flag) of this
                    service before the end
  failed            failed requests during the incident
  minutes_to_detect from start to detected
  minutes_to_end    from start to end
  budget_percent    part of the error budget of slo.json that it consumed, with one decimal

The service is in slo.json. The events carry their own time zone.
