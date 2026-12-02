from typing import Any, Dict


class ApiDocError(ValueError):
    """Safe API documentation and contract validation error without exposing internals."""


REQUIRED_DOC_SECTIONS = [
    "authentication",
    "request_response_examples",
    "validation_errors",
    "pagination",
    "webhooks",
    "rate_limits",
    "versioning",
]


def validate_pagination_params(page: int = 1, page_size: int = 20, max_page_size: int = 100) -> Dict[str, int]:
    if not isinstance(page, int) or isinstance(page, bool) or page < 1:
        raise ApiDocError("page must be a positive integer starting at 1")
    if not isinstance(page_size, int) or isinstance(page_size, bool) or page_size < 1:
        raise ApiDocError("page_size must be a positive integer")
    if page_size > max_page_size:
        raise ApiDocError(f"page_size exceeds maximum allowed limit of {max_page_size}")

    offset = (page - 1) * page_size
    return {
        "page": page,
        "page_size": page_size,
        "offset": offset,
    }


def validate_rate_limit_state(requests_made: int, quota_per_minute: int = 60) -> Dict[str, Any]:
    if not isinstance(requests_made, int) or isinstance(requests_made, bool) or requests_made < 0:
        raise ApiDocError("requests_made must be a non-negative integer")
    if not isinstance(quota_per_minute, int) or isinstance(quota_per_minute, bool) or quota_per_minute < 1:
        raise ApiDocError("quota_per_minute must be a positive integer")
    if requests_made > quota_per_minute:
        raise ApiDocError(
            f"Rate limit exceeded ({requests_made}/{quota_per_minute} requests/min); retry after 60s"
        )

    remaining = quota_per_minute - requests_made
    return {
        "status": "within_quota",
        "limit": quota_per_minute,
        "remaining": remaining,
        "retry_after_seconds": 0,
    }


def _shared_components() -> Dict[str, Any]:
    return {
        "securitySchemes": {
            "bearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": "Include Authorization: Bearer <token> on protected endpoints.",
            },
            "webhookSignature": {
                "type": "apiKey",
                "in": "header",
                "name": "X-WorkSphere-Signature-256",
                "description": "HMAC-SHA256 hex digest computed over raw webhook payload.",
            },
        },
        "schemas": {
            "ValidationErrorResponse": {
                "type": "object",
                "properties": {
                    "error": {"type": "string", "example": "validation_failed"},
                    "message": {"type": "string", "example": "Invalid query or payload fields"},
                    "details": {
                        "type": "array",
                        "items": {"type": "string"},
                        "example": ["page_size must be between 1 and 100"],
                    },
                },
            },
            "PaginationMeta": {
                "type": "object",
                "properties": {
                    "page": {"type": "integer", "example": 1},
                    "page_size": {"type": "integer", "example": 20},
                    "total_items": {"type": "integer", "example": 54},
                    "has_next": {"type": "boolean", "example": True},
                },
            },
            "WebhookEvent": {
                "type": "object",
                "properties": {
                    "event_id": {"type": "string", "example": "evt_01JXYZ"},
                    "event_type": {"type": "string", "example": "task.updated"},
                    "version": {"type": "string", "example": "v1"},
                    "payload": {"type": "object", "example": {"task_id": "tsk_101", "status": "done"}},
                },
            },
        },
    }


def build_node_openapi_spec() -> Dict[str, Any]:
    return {
        "openapi": "3.0.3",
        "info": {
            "title": "WorkSphere Node API",
            "version": "1.0.0",
            "description": "REST endpoints for workspaces, tasks, paginated listings, and outbound webhooks.",
        },
        "servers": [{"url": "https://api.worksphere.local/api/v1"}],
        "x-rate-limit": {"quota_per_minute": 60, "headers": ["X-RateLimit-Limit", "X-RateLimit-Remaining"]},
        "paths": {
            "/tasks": {
                "get": {
                    "summary": "List tasks with pagination",
                    "security": [{"bearerAuth": []}],
                    "parameters": [
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}},
                        {"name": "page_size", "in": "query", "schema": {"type": "integer", "default": 20}},
                    ],
                    "responses": {
                        "200": {
                            "description": "Paginated task list",
                            "content": {
                                "application/json": {
                                    "example": {
                                        "items": [{"id": "tsk_101", "title": "Configure CI/CD"}],
                                        "pagination": {"page": 1, "page_size": 20, "total_items": 1, "has_next": False},
                                    }
                                }
                            },
                        },
                        "400": {"description": "Validation error"},
                        "401": {"description": "Unauthorized"},
                        "429": {"description": "Too many requests"},
                    },
                },
                "post": {
                    "summary": "Create a task",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "example": {"title": "Write API docs", "priority": "high"}
                            }
                        },
                    },
                    "responses": {
                        "201": {
                            "description": "Task created",
                            "content": {
                                "application/json": {
                                    "example": {"id": "tsk_102", "title": "Write API docs", "status": "open"}
                                }
                            },
                        },
                        "422": {"description": "Validation error"},
                    },
                },
            },
            "/webhooks/events": {
                "post": {
                    "summary": "Receive signed webhook notification",
                    "security": [{"webhookSignature": []}],
                    "responses": {
                        "202": {"description": "Webhook accepted"},
                        "401": {"description": "Invalid signature"},
                    },
                }
            },
        },
        "components": _shared_components(),
    }


def build_fastapi_openapi_spec() -> Dict[str, Any]:
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "WorkSphere FastAPI Analytics & Queue Service",
            "version": "1.0.0",
            "description": "Versioned (/v1) analytics queries, job enqueueing, and rate-limited status endpoints.",
        },
        "servers": [{"url": "https://analytics.worksphere.local/v1"}],
        "x-rate-limit": {"quota_per_minute": 120, "headers": ["X-RateLimit-Limit", "X-RateLimit-Remaining"]},
        "paths": {
            "/analytics/summary": {
                "get": {
                    "summary": "Fetch paginated workload metrics",
                    "security": [{"bearerAuth": []}],
                    "parameters": [
                        {"name": "page", "in": "query", "schema": {"type": "integer", "default": 1}},
                        {"name": "page_size", "in": "query", "schema": {"type": "integer", "default": 20}},
                    ],
                    "responses": {
                        "200": {
                            "description": "Analytics summary payload",
                            "content": {
                                "application/json": {
                                    "example": {
                                        "window": "7d",
                                        "completion_rate": 0.92,
                                        "pagination": {"page": 1, "page_size": 20, "total_items": 7, "has_next": False},
                                    }
                                }
                            },
                        },
                        "422": {"description": "Validation error"},
                    },
                }
            },
            "/jobs/enqueue": {
                "post": {
                    "summary": "Enqueue background job",
                    "security": [{"bearerAuth": []}],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "example": {"job_type": "report_export", "payload": {"format": "csv"}}
                            }
                        },
                    },
                    "responses": {
                        "202": {
                            "description": "Job queued",
                            "content": {
                                "application/json": {
                                    "example": {"job_id": "job_889", "state": "queued"}
                                }
                            },
                        },
                        "429": {"description": "Rate limit exceeded"},
                    },
                }
            },
        },
        "components": _shared_components(),
    }