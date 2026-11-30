# API & Service Communication Contracts

The repository has six application-defined Cloud Relay endpoints, plus FastAPI's generated documentation routes. The dashboard uses synchronous REST for login and telemetry, while the AlmaLinux daemon sends telemetry outbound; no prompt, job, or device-polling contract currently exists.

## Service Catalog

| Service | Port | Category | Purpose |
|---|---:|---|---|
| Next.js dashboard | Static hosting; no application port | API Layer client | Browser UI exported as static files for GitHub Pages. |
| Cloud Relay | 8000 in the container; Render supplies `$PORT` | API Layer | Authenticates the dashboard and accepts/serves telemetry. |
| AlmaLinux telemetry daemon | None; outbound HTTP only | Observability | Samples host state and posts telemetry to the Relay. |
| Local inference stack (external to this repository) | LiteLLM 4000; Ollama 11434 | Infrastructure | Local Vixl/LiteLLM/Ollama stack documented in the Wiki; not a receiver for Relay jobs. |

## API Endpoints Inventory

| Service | Method | Path | Request Type | Response Type |
|---|---|---|---|---|
| Cloud Relay | GET | `/` | None | Service status and links |
| Cloud Relay | GET | `/api/health` | None | Service status and in-memory sample count |
| Cloud Relay | POST | `/api/auth/login` | `LoginRequest` JSON | `LoginResponse` JSON; 401 on invalid credentials |
| Cloud Relay | POST | `/api/telemetry` | JSON object; `X-Server-Token` header | Accepted status and buffer count; 403 if token is absent or invalid |
| Cloud Relay | GET | `/api/telemetry/latest` | Bearer JWT | Telemetry object; demo fallback when the buffer is empty |
| Cloud Relay | GET | `/api/telemetry/history` | Bearer JWT | Object containing up to 100 telemetry samples |
| Cloud Relay | GET | `/docs` | None | FastAPI Swagger UI |
| Cloud Relay | GET | `/openapi.json` | None | Generated OpenAPI document |
| Cloud Relay | GET | `/redoc` | None | FastAPI ReDoc UI |

The API has no URL, header, or query-based versioning. The dashboard client currently calls the login and latest-telemetry routes; there are no prompt/job routes.

## Management & Observability Endpoints

| Service | Endpoint | Custom Metrics (if any) |
|---|---|---|
| Cloud Relay | `GET /api/health` | None; reports the volatile telemetry buffer count |
| Cloud Relay | `GET /docs`, `GET /openapi.json`, `GET /redoc` | None; generated API documentation |

No Prometheus, OpenTelemetry, or other custom metrics export endpoint was identified.

## DTOs & Contracts

- `LoginRequest` is the Pydantic request model for login; `LoginResponse` is the response model carrying the bearer-token contract.
- `TelemetryData` is the dashboard's TypeScript interface for the telemetry response. Relay ingestion accepts a generic dictionary rather than a dedicated typed request DTO.
- The AlmaLinux daemon builds its telemetry payload and posts it directly; there is no shared schema file or generated client contract in the repository.
- These models are mutable. FastAPI generates OpenAPI from the route and Pydantic model definitions; no separate OpenAPI, protobuf, or GraphQL source was found.
- No prompt, job, node-identity, lease, cancellation, or result DTO exists.

## Communication Patterns

- The browser calls the Relay synchronously over HTTPS REST for login and telemetry. The browser stores the received JWT in `sessionStorage`; latest/history reads require a bearer token.
- The daemon makes an outbound synchronous HTTP POST to the Relay with `X-Server-Token`. Its request timeout is five seconds. Failures are logged; the periodic loop tries again on a later iteration, with no explicit retry policy, exponential backoff, circuit breaker, or idempotency key.
- Relay telemetry is held in a process-local bounded deque of 100 samples. It is not durable and is lost when the process restarts. An empty latest-sample read returns demonstration data rather than an explicit unavailable response.
- There is no message broker, asynchronous job mechanism, device polling endpoint, service discovery, or inter-service gateway aggregation.
- Authentication is present at the API boundary: login issues a JWT for dashboard reads and telemetry ingestion checks a shared server token. No per-node role/permission model was identified. The application does not implement TLS itself; transport TLS is expected from the hosting edge and must be verified in deployment.
- The Relay declares an explicit origin list but currently configures CORS with wildcard origins and credentials. This is inconsistent with the declared allow-list and must be corrected before adding a control-plane API. Generated API documentation should also be restricted if the Relay becomes a control plane.
- For the proposed prompt flow, do not treat the current dashboard JWT or telemetry token as device authorization. Add separate, node-scoped agent identity and authorization, and keep inference restricted to a local model allow-list.

## Service Technology Matrix

| Service | Web | Data Access | Discovery | Gateway | Actuator | Cache | Metrics |
|---|---|---|---|---|---|---|---|
| Next.js dashboard | Next.js static export / React | None | None | None | None | Browser session storage only | None |
| Cloud Relay | FastAPI / Uvicorn | In-memory Python deque | None | Custom REST API | Custom `/api/health` | Volatile telemetry buffer | None |
| AlmaLinux telemetry daemon | Python process | Linux proc/sys interfaces | Fixed/configured Relay URL | None | None | None | Logs only |
| Local inference stack (external) | LiteLLM / Ollama APIs | Local model runtime | Localhost configuration | LiteLLM proxy | Not part of repository API | Model/runtime-managed | Not inventoried here |

## Service Communication Sequence

<!-- mermaid-checked: every participant uses `participant Id as "Label"`, no \n in aliases/messages/notes, every alt/opt/loop closed by end, no `:` inside any alias -->
```mermaid
sequenceDiagram
    participant Browser as "Mobile browser"
    participant Dashboard as "Static Next.js dashboard"
    participant Relay as "FastAPI Cloud Relay"
    participant Store as "RAM telemetry store"
    participant Daemon as "AlmaLinux telemetry daemon"

    Browser->>Dashboard: Load exported dashboard
    Dashboard->>Relay: POST /api/auth/login
    alt Credentials are valid
        Relay-->>Dashboard: LoginResponse with JWT
    else Credentials are invalid
        Relay-->>Dashboard: 401 response
    end
    loop Dashboard refresh
        Dashboard->>Relay: GET /api/telemetry/latest with bearer JWT
        Relay->>Store: Read latest sample
        alt Sample exists
            Store-->>Relay: Telemetry object
        else Buffer is empty
            Store-->>Relay: No sample
            Relay-->>Relay: Return demonstration fallback
        end
        Relay-->>Dashboard: TelemetryData JSON
    end
    loop Configured daemon interval
        Daemon->>Relay: POST /api/telemetry with X-Server-Token
        Relay->>Store: Append telemetry sample
        Store-->>Relay: Sample stored in RAM
        Relay-->>Daemon: Accepted status and buffer count
    end
    Note over Dashboard,Relay: No prompt dispatch, durable jobs, or node polling endpoints exist
```
