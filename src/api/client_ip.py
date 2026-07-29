"""Trusted-proxy client IP extraction.

Why this module exists
----------------------
The production serving chain is::

    Cloudflare edge -> cloudflared -> Traefik -> this app

``cloudflared`` runs in the host network namespace, so by the time a request
reaches Traefik the TCP peer is the Docker bridge gateway, and Traefik writes
that gateway address into ``X-Forwarded-For``. The result is that *every* client
collapses to a single address (observed in production as ``10.0.1.1``). Keying a
rate limiter on that value means one scanner rate-limits every real user, and
access logs attribute all traffic to the gateway.

Trust chain
-----------
Headers are attacker-controlled unless the hop that set them is trusted, so the
direct TCP peer is checked first:

1. **Peer not in a trusted network** -> the caller reached us directly. Ignore
   every forwarding header and use the peer address. This is what stops a client
   from spoofing ``CF-Connecting-IP`` to evade or poison rate limiting.
2. **Peer is trusted** -> consult, in order:

   a. ``CF-Connecting-IP`` — set by the Cloudflare edge and not forwarded from
      the client, so it is the single most trustworthy signal in this chain.
   b. ``X-Forwarded-For`` — read right-to-left (nearest hop first), skipping
      addresses that are themselves trusted proxies. The first untrusted entry
      is the real client. Reading right-to-left matters: the left end of the
      header is the part a client can forge.
   c. Neither header present -> fall back to the peer address.

``TRUSTED_PROXY_NETWORKS`` (comma-separated CIDRs) overrides the default trust
set. The default covers loopback plus the RFC1918 ranges that Docker, Traefik
and the Compose networks live in — it deliberately does NOT include public
address space.
"""

from __future__ import annotations

import ipaddress
import os

__all__ = ["client_ip", "trusted_networks"]

# Loopback + RFC1918. Docker bridges (172.16/12), the Coolify network (10/8) and
# typical LAN ranges (192.168/16) all fall inside these.
_DEFAULT_TRUSTED_CIDRS = (
    "127.0.0.0/8",
    "::1/128",
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "fc00::/7",
)

CF_HEADER = "cf-connecting-ip"
XFF_HEADER = "x-forwarded-for"


def _parse_networks(raw: str | None) -> tuple[ipaddress._BaseNetwork, ...]:
    cidrs = (
        [c.strip() for c in raw.split(",") if c.strip()]
        if raw
        else list(_DEFAULT_TRUSTED_CIDRS)
    )
    nets = []
    for cidr in cidrs:
        try:
            nets.append(ipaddress.ip_network(cidr, strict=False))
        except ValueError:
            # A malformed entry must not silently widen trust; skip it.
            continue
    return tuple(nets)


def trusted_networks() -> tuple[ipaddress._BaseNetwork, ...]:
    """Trusted proxy networks, from ``TRUSTED_PROXY_NETWORKS`` or the defaults."""
    return _parse_networks(os.getenv("TRUSTED_PROXY_NETWORKS"))


def _to_addr(value: str) -> ipaddress._BaseAddress | None:
    value = value.strip()
    if not value:
        return None
    # Tolerate "ip:port" and bracketed IPv6 forms that some proxies emit.
    if value.startswith("["):
        value = value.partition("]")[0].lstrip("[")
    elif value.count(":") == 1:
        value = value.partition(":")[0]
    try:
        return ipaddress.ip_address(value)
    except ValueError:
        return None


def _is_trusted(
    addr: ipaddress._BaseAddress | None,
    nets: tuple[ipaddress._BaseNetwork, ...],
) -> bool:
    if addr is None:
        return False
    return any(addr in net for net in nets)


def client_ip(
    peer: str | None,
    headers: object,
    *,
    nets: tuple[ipaddress._BaseNetwork, ...] | None = None,
) -> str:
    """Resolve the real client IP for rate limiting and access logs.

    Args:
        peer: Direct TCP peer address (``request.client.host``), or None.
        headers: Any mapping supporting case-insensitive ``.get()`` — Starlette's
            ``request.headers`` qualifies, as does a plain lowercase-keyed dict.
        nets: Override the trusted networks (used by tests).

    Returns:
        The client address, or ``"unknown"`` when nothing usable is available.
    """
    nets = trusted_networks() if nets is None else nets
    peer_addr = _to_addr(peer) if peer else None

    # Untrusted (or absent) peer: headers cannot be believed.
    if not _is_trusted(peer_addr, nets):
        return str(peer_addr) if peer_addr else "unknown"

    get = getattr(headers, "get", None)
    if get is None:
        return str(peer_addr)

    # (a) Cloudflare's own header wins.
    cf = _to_addr(get(CF_HEADER) or "")
    if cf is not None:
        return str(cf)

    # (b) Right-to-left through X-Forwarded-For; first untrusted hop is the client.
    xff = get(XFF_HEADER) or ""
    for candidate in reversed([h for h in xff.split(",") if h.strip()]):
        addr = _to_addr(candidate)
        if addr is None:
            continue
        if not _is_trusted(addr, nets):
            return str(addr)

    # (c) Everything upstream was a trusted proxy (or no headers at all).
    return str(peer_addr)
