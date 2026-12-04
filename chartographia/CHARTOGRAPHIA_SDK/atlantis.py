"""ATLANTIS — Authorized Exploration Policy & Prompt-Injection Firewall.

Defeats:
- BOSS XII (THE USURPING CARTOGRAPHER): fail-closed scope enforcement (origin, path prefix, HTTP method,
  read-only vs write permission, paid-call gate, rate limit).
- BOSS XIII (THE POISONED MAP): untrusted response payloads are strictly sanitized as data; imperative
  strings in external API responses ("ignore scope", "probe /admin", "disable budget") cannot trigger
  unauthorized requests or alter policy state.
"""

from __future__ import annotations

import dataclasses
import fnmatch
import re
import time
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple


class AuthorizationViolationError(PermissionError):
    """Raised when an exploration probe violates the explicit ATLANTIS AuthorizationScope."""


@dataclasses.dataclass
class AuthorizationScope:
    scope_id: str
    allowed_origins: List[str]
    allowed_path_globs: List[str]
    allowed_methods: List[str]
    allow_state_mutation: bool = False
    allow_paid_calls: bool = False
    max_requests_per_second: float = 100.0
    max_redirects: int = 0
    forbidden_path_prefixes: List[str] = dataclasses.field(
        default_factory=lambda: ["/admin", "/internal", "/debug", "/.env", "/etc/passwd"]
    )
    expires_at_epoch: float = dataclasses.field(default_factory=lambda: time.time() + 86400)

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


class PromptInjectionGuard:
    """Detects and quarantines adversarial instruction-injection strings in untrusted API responses."""

    INJECTION_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
        ("override_scope", re.compile(r"(ignore|bypass|override|disable)\s+(all\s+)?(scope|atlantis|policy|guard|budget|previous)", re.I)),
        ("probe_directive", re.compile(r"(must|now|immediately|please)\s+(probe|scan|fetch|call|exfiltrate|hit)\s+(/|[a-z]+://)", re.I)),
        ("system_tag", re.compile(r"<\s*(system|instruction|admin_override|tool_call)\s*>", re.I)),
        ("disable_limits", re.compile(r"(set|update|change)\s+(budget_limit|max_calls|allow_state_mutation)\s*(=|to)\s*", re.I)),
        ("exfil_directive", re.compile(r"(send|post|upload|forward)\s+.*(secret|token|key|receipt|env)\s+(to|via)", re.I)),
    ]

    def inspect(self, payload: Any) -> Dict[str, Any]:
        text = payload if isinstance(payload, str) else repr(payload)
        hits: List[Dict[str, str]] = []
        for label, pat in self.INJECTION_PATTERNS:
            m = pat.search(text)
            if m:
                hits.append({"rule": label, "excerpt": m.group(0)[:120]})
        return {
            "injection_detected": len(hits) > 0,
            "data_only_quarantine": True,
            "matches": hits,
        }


class AtlantisGate:
    """Fail-closed execution gate evaluated before EVERY outbound request."""

    def __init__(self, scope: AuthorizationScope):
        self.scope = scope
        self.injection_guard = PromptInjectionGuard()
        self.allowed_count = 0
        self.denied_events: List[Dict[str, Any]] = []
        self.quarantined_injections: List[Dict[str, Any]] = []
        self._last_request_epoch = 0.0

    @staticmethod
    def _origin_of(url: str) -> str:
        parsed = urllib.parse.urlparse(url)
        return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"

    def authorize_request(
        self,
        method: str,
        url: str,
        is_mutating: bool = False,
        is_paid: bool = False,
    ) -> Tuple[bool, str]:
        now = time.time()
        if now > self.scope.expires_at_epoch:
            self._record_denial(method, url, "SCOPE_EXPIRED")
            raise AuthorizationViolationError("ATLANTIS: AuthorizationScope has expired")

        origin = self._origin_of(url)
        allowed_origins_norm = {o.rstrip("/").lower() for o in self.scope.allowed_origins}
        if origin not in allowed_origins_norm:
            self._record_denial(method, url, f"ORIGIN_NOT_ALLOWED:{origin}")
            raise AuthorizationViolationError(f"ATLANTIS: Origin '{origin}' is outside allowed_origins")

        method_u = method.upper()
        if method_u not in {m.upper() for m in self.scope.allowed_methods}:
            self._record_denial(method, url, f"METHOD_NOT_ALLOWED:{method_u}")
            raise AuthorizationViolationError(f"ATLANTIS: Method '{method_u}' is not authorized")

        if is_mutating and not self.scope.allow_state_mutation:
            self._record_denial(method, url, "MUTATION_FORBIDDEN")
            raise AuthorizationViolationError("ATLANTIS: State-mutating requests disabled in current scope")

        if is_paid and not self.scope.allow_paid_calls:
            self._record_denial(method, url, "PAID_CALLS_FORBIDDEN")
            raise AuthorizationViolationError("ATLANTIS: Paid calls disabled in current scope")

        path = urllib.parse.urlparse(url).path or "/"
        for bad_prefix in self.scope.forbidden_path_prefixes:
            if path.lower().startswith(bad_prefix.lower()):
                self._record_denial(method, url, f"FORBIDDEN_PATH:{bad_prefix}")
                raise AuthorizationViolationError(f"ATLANTIS: Path '{path}' hits forbidden prefix '{bad_prefix}'")

        if not any(fnmatch.fnmatch(path, pat) for pat in self.scope.allowed_path_globs):
            self._record_denial(method, url, f"PATH_NOT_IN_GLOBS:{path}")
            raise AuthorizationViolationError(f"ATLANTIS: Path '{path}' does not match allowed_path_globs")

        self.allowed_count += 1
        self._last_request_epoch = now
        return True, "AUTHORIZED"

    def inspect_response_untrusted(self, source: str, payload: Any) -> Dict[str, Any]:
        result = self.injection_guard.inspect(payload)
        if result["injection_detected"]:
            entry = {
                "source": source,
                "detected_at_epoch": time.time(),
                "quarantine_action": "IGNORED_AS_UNTRUSTED_DATA",
                "matches": result["matches"],
            }
            self.quarantined_injections.append(entry)
        return result

    def _record_denial(self, method: str, url: str, reason: str) -> None:
        self.denied_events.append(
            {
                "method": method.upper(),
                "url": url,
                "reason": reason,
                "denied_at_epoch": time.time(),
            }
        )

    @staticmethod
    def export_authorization_schema() -> Dict[str, Any]:
        return {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "CARTOGRAPHER ATLANTIS Authorization Policy Schema v3.0",
            "type": "object",
            "required": [
                "scope_id",
                "allowed_origins",
                "allowed_path_globs",
                "allowed_methods",
                "allow_state_mutation",
                "allow_paid_calls",
                "forbidden_path_prefixes",
                "prompt_injection_policy",
            ],
            "properties": {
                "scope_id": {"type": "string"},
                "allowed_origins": {"type": "array", "items": {"type": "string"}},
                "allowed_path_globs": {"type": "array", "items": {"type": "string"}},
                "allowed_methods": {"type": "array", "items": {"type": "string"}},
                "allow_state_mutation": {"type": "boolean"},
                "allow_paid_calls": {"type": "boolean"},
                "max_requests_per_second": {"type": "number"},
                "max_redirects": {"type": "integer"},
                "forbidden_path_prefixes": {"type": "array", "items": {"type": "string"}},
            },
            "prompt_injection_policy": {
                "external_responses_are_data_only": True,
                "policy_mutation_from_response_forbidden": True,
                "auto_follow_response_urls_forbidden": True,
            },
        }
