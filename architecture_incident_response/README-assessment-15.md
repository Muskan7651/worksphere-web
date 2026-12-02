# WorkSphere Architecture & Incident Response (Assessment 15)

Documents the system architecture and data flows for WorkSphere, implements concurrent task update protection and retry-safe notification deduplication, and captures incident drills, root-cause analysis (RCA), and recovery steps across failure scenarios.

## Architecture Diagram

```mermaid
flowchart LR
    Client[Next.js Client] --> Proxy[Reverse Proxy / HTTPS]
    Proxy --> NodeAPI[Node.js API Service]
    Proxy --> FastAPI[FastAPI Analytics Service]
    NodeAPI --> DB[(Primary Database)]
    FastAPI --> DB
    NodeAPI --> Redis[(Redis Queue & Cache)]
    Redis --> Worker[Notification & Job Worker]
    Worker --> DB