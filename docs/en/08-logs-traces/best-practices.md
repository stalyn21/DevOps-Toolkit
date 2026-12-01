# Logs and traces best practices

The templates of [`templates/logs`](../../../templates/logs/config.alloy) and [`templates/traces`](../../../templates/traces/collector.yml) apply what follows, and are the ones that the lab runs.

## Write logs

- JSON, one line per event, to `stdout`. The application does not rotate or send files.
- Constant message and variable fields: `payment failed` with `order_id`, not `payment of A-17 failed`.
- UTC, ISO 8601, with milliseconds. Units in the name: `duration_ms`.
- The same names in all the services. Use the [semantic conventions](https://opentelemetry.io/docs/specs/semconv/).
- `trace_id` and `span_id` in every event of a request.
- One event at the end of each request, with everything you know: route, status, duration, user type.
- The exception in its field, with the stack trace, in the same event.

## Do not write

- Passwords, tokens, cookies, cards, documents, complete bodies.
- The same error in each layer.
- A line per iteration of a loop.
- Successful health checks.
- What is a metric: "processed 1523 rows" each second.

## Loki

- Labels: service, environment, level and little more. Below ten, with few values.
- `trace_id` in structured metadata.
- Limits: streams, size of line, speed. An error of one service must not take the rest down.
- Retention with the compactor, and different by service with `retention_stream`.
- The label of the file name changes on each rotation: remove it.

## Pipelines

1. Join the lines of an event (`multiline`).
2. Hide secrets, **before** anything stores or copies.
3. Discard noise.
4. Analyze, and take the time of the event.
5. Labels and metadata.

Test the pipeline with real examples, including those that must **not** change.

## Spans

- Name: verb and template. `GET /orders/{id}`, `SELECT orders`, `orders process`.
- A span per remote call and per significant step; not one per function.
- Attributes that help to filter: route, status, size, version, flags.
- Record the exception **and** mark the status.
- Attributes known at the beginning go when creating the span: the sampler only sees those.
- Automatic instrumentation first; by hand, what is of your business.

## Resource

`service.name`, `service.version` and `deployment.environment.name` in everything. Without `service.name`, everything is called `unknown_service`.

## The end of the process

Spans are sent in batches. A process that ends abruptly loses the last ones, precisely those of the failure: handle `SIGTERM` and call `shutdown()`.

## Observability must not bring down the service

- Sending in the background, with a limited queue that discards when full.
- Short timeouts towards the collector.
- The service must work with the collector down: test it.

## Costs

| Lever | Effect |
|---|---|
| Discard health checks and `debug` | Usually the greatest saving in logs |
| Retention by importance | Weeks of `error`, days of `info` |
| Tail sampling | Keeps what matters with 5 to 10% of the volume |
| Metrics from logs | Counting without storing each line |
