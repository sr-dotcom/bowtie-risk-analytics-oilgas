"""Unit tests for the trusted-proxy client IP extractor."""

from __future__ import annotations

import ipaddress

import pytest

from src.api.client_ip import client_ip

# Fixed trust set so tests never depend on TRUSTED_PROXY_NETWORKS.
NETS = tuple(
    ipaddress.ip_network(c)
    for c in ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)

TRUSTED_PEER = "10.0.1.6"  # Traefik on the Coolify network
GATEWAY = "10.0.1.1"  # Docker gateway — what cloudflared looks like
CLIENT = "203.0.113.7"  # TEST-NET-3, stands in for a real user


def resolve(peer, headers=None):
    return client_ip(peer, headers or {}, nets=NETS)


class TestUntrustedPeer:
    def test_direct_client_uses_peer(self):
        assert resolve(CLIENT) == CLIENT

    def test_spoofed_cf_header_is_ignored(self):
        # A direct caller must not be able to forge its own identity.
        assert resolve(CLIENT, {"cf-connecting-ip": "1.2.3.4"}) == CLIENT

    def test_spoofed_xff_is_ignored(self):
        assert resolve(CLIENT, {"x-forwarded-for": "1.2.3.4"}) == CLIENT


class TestTrustedPeer:
    def test_cf_connecting_ip_wins(self):
        headers = {"cf-connecting-ip": CLIENT, "x-forwarded-for": GATEWAY}
        assert resolve(TRUSTED_PEER, headers) == CLIENT

    def test_production_regression_gateway_only_xff(self):
        """The exact production bug: XFF holds only the Docker gateway.

        Without CF-Connecting-IP there is no real client to recover, so we fall
        back to the peer rather than inventing one — but crucially every caller
        no longer collapses onto the *header* value.
        """
        assert resolve(TRUSTED_PEER, {"x-forwarded-for": GATEWAY}) == TRUSTED_PEER

    def test_xff_first_untrusted_hop_from_the_right(self):
        headers = {"x-forwarded-for": f"{CLIENT}, {GATEWAY}, {TRUSTED_PEER}"}
        assert resolve(TRUSTED_PEER, headers) == CLIENT

    def test_forged_left_entries_do_not_win(self):
        # Client prepends a lie; the rightmost untrusted hop is still the truth.
        headers = {"x-forwarded-for": f"9.9.9.9, {CLIENT}, {GATEWAY}"}
        assert resolve(TRUSTED_PEER, headers) == CLIENT

    def test_no_headers_falls_back_to_peer(self):
        assert resolve(TRUSTED_PEER) == TRUSTED_PEER

    def test_all_hops_trusted_falls_back_to_peer(self):
        headers = {"x-forwarded-for": f"{GATEWAY}, {TRUSTED_PEER}"}
        assert resolve(TRUSTED_PEER, headers) == TRUSTED_PEER


class TestMalformedInput:
    def test_none_peer(self):
        assert resolve(None) == "unknown"

    def test_empty_peer(self):
        assert resolve("") == "unknown"

    def test_garbage_peer(self):
        assert resolve("not-an-ip") == "unknown"

    def test_garbage_cf_header_falls_through_to_xff(self):
        headers = {"cf-connecting-ip": "nonsense", "x-forwarded-for": CLIENT}
        assert resolve(TRUSTED_PEER, headers) == CLIENT

    def test_garbage_entries_in_xff_are_skipped(self):
        headers = {"x-forwarded-for": f"{CLIENT}, junk, {GATEWAY}"}
        assert resolve(TRUSTED_PEER, headers) == CLIENT

    def test_empty_xff(self):
        assert resolve(TRUSTED_PEER, {"x-forwarded-for": ""}) == TRUSTED_PEER

    @pytest.mark.parametrize("value", [f"{CLIENT}:41234", f"[{CLIENT}]"])
    def test_port_and_bracket_forms_are_tolerated(self, value):
        assert resolve(TRUSTED_PEER, {"cf-connecting-ip": value}) == CLIENT


class TestIPv6:
    def test_ipv6_client_via_cf_header(self):
        headers = {"cf-connecting-ip": "2001:db8::1"}
        assert resolve(TRUSTED_PEER, headers) == "2001:db8::1"

    def test_ipv6_loopback_peer_is_trusted(self):
        nets = NETS + (ipaddress.ip_network("::1/128"),)
        assert client_ip("::1", {"cf-connecting-ip": CLIENT}, nets=nets) == CLIENT
