# Logs and traces concepts

## The three signals

| | Metric | Log | Trace |
|---|---|---|---|
| It is | A number over time | An event | The path of a request |
| Answers | Is it wrong? How much? | Why? | Where? |
| Cost grows with | The series | The volume | The requests and their depth |
| Detail of each request | No | Yes | Yes |

## A structured event

```json
{"ts": "2026-03-01T10:00:00.123+00:00", "level": "error", "service": "shop", "message": "payment failed", "order_id": "A-17", "duration_ms": 812, "trace_id": "4e599a7cb08e0f7fe81a54ff701dacf2"}
```

The message is constant and what varies goes in fields. That way it can be counted, filtered and grouped without regular expressions.

## Levels

| Level | Meaning |
|---|---|
| `error` | An operation failed and someone should look |
| `warn` | Something unexpected, but the operation worked |
| `info` | A relevant event of the business |
| `debug` | Detail for developing; off in production |

An error that is handled and repeated at each layer is one error: log it only once, where it is decided what to do.

## Loki: streams

Loki only indexes the **labels**. Each combination of labels is a stream, stored in compressed blocks; the content is read when asking.

| Where to put a field | For | Cost |
|---|---|---|
| Label | Few values: service, environment, level | A stream per combination |
| Structured metadata | Many values that are searched for: `trace_id` | Small |
| The line | Everything else | Reading it when asking |

One label with the user creates thousands of tiny streams: slow, expensive, and finally rejected.

## Trace and span

```mermaid
flowchart TD
  A[gateway: POST /orders, 120 ms] --> B[orders: POST /orders, 100 ms]
  B --> C[(database: SELECT, 15 ms)]
  B --> D[payments: POST /charge, 70 ms]
```

A **span** is an operation with a beginning, an end, a name, attributes, events and a status. A **trace** is the tree of spans that share `trace_id`; each one points to its parent.

| Kind | Who |
|---|---|
| `SERVER` | Attends a request |
| `CLIENT` | Makes a request |
| `PRODUCER` / `CONSUMER` | Puts in a queue / takes out of it |
| `INTERNAL` | A step inside of the process |

## Status

| Case | Status |
|---|---|
| 5xx in the server | Error |
| 4xx in the server | Unset: it is an error of who calls |
| 4xx or 5xx in the client | Error |
| An attempt failed and the next one worked | Unset, with an exception event |

An exception that you catch does **not** mark the span. You have to do it.

## Context and propagation

The context is the active span. Within a process the library carries it; between processes it travels in a header:

```text
traceparent: 00-4e599a7cb08e0f7fe81a54ff701dacf2-a64d91a2ce292c1c-01
             version  trace_id                     parent span     sampled
```

Who calls must **inject** and who receives must **extract**. If either is missing, the trace is cut in two. It is also lost in queues, threads and scheduled tasks, if it is not carried on purpose.

**Baggage** are key-value pairs that travel with the context. They go out to every service, even to those of others: nothing private.

## Child or link

| Relation | Use |
|---|---|
| Child | The operation is part of the request, even if it goes through a queue |
| Link | A batch that processes messages of many traces, or a much later process |

## Sampling

| | Head | Tail |
|---|---|---|
| Decides | When the trace begins | When it ends |
| Knows if it failed | No | Yes |
| Cost | None | Memory, and that all its spans reach the same collector |

`ParentBased` makes every service respect the decision of the first one: otherwise there are incomplete traces.

**Calculate the metrics before sampling.** Afterwards, the number of requests is that of the sample.
