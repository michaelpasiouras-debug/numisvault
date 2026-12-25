#!/usr/bin/env python3
"""Offline regression checks for Metal Value spot-price resilience."""
import importlib
from unittest.mock import patch

b=importlib.import_module("numisvault_backend")


class FakeResponse:
    def __init__(self, price):
        self.status_code=200
        self._price=price

    def raise_for_status(self):
        return None

    def json(self):
        return {"price":self._price}


def run():
    b.app.testing=True
    with b._METAL_SPOT_CACHE_LOCK:
        b._METAL_SPOT_CACHE.update(at=0.0,data=None)

    def live_get(url, **kwargs):
        return FakeResponse(4300.0 if url.endswith("XAU") else 64.0)

    with patch.object(b.requests,"get",side_effect=live_get), patch.object(b,"fx_rates",return_value={"EUR":1.0,"USD":1.16}):
        first=b.app.test_client().get("/api/metal-spot")
    assert first.status_code==200,first.get_data(as_text=True)
    data=first.get_json()
    assert data["silver_usd_oz"]==64.0 and data["usd_to_eur"]>0

    # A subsequent provider outage must use the last verified quote rather
    # than blanking melt value in the UI.
    with b._METAL_SPOT_CACHE_LOCK:
        b._METAL_SPOT_CACHE["at"]-=b._METAL_SPOT_FRESH_SECONDS+1
    with patch.object(b.requests,"get",side_effect=RuntimeError("provider down")), patch.object(b.SESSION,"get",side_effect=RuntimeError("fallback down")):
        second=b.app.test_client().get("/api/metal-spot")
    assert second.status_code==200,second.get_data(as_text=True)
    stale=second.get_json()
    assert stale["cache"]=="stale" and stale["silver_usd_oz"]==64.0
    # gold-api down (the Dec 2026 outage): Swissquote supplies the quote.
    class SQResponse:
        status_code=200
        def __init__(self,bid,ask):self._b,self._a=bid,ask
        def raise_for_status(self):return None
        def json(self):return [{"topo":{},"spreadProfilePrices":[{"spreadProfile":"premium","bid":self._b,"ask":self._a}],"ts":0}]
    def sq_get(url, **kwargs):
        if "gold-api" in url:raise RuntimeError("ConnectTimeout")
        return SQResponse(3636.0,3637.0) if "/XAU/" in url else SQResponse(48.0,48.1)
    with b._METAL_SPOT_CACHE_LOCK:
        b._METAL_SPOT_CACHE.update(at=0.0,data=None)
    with patch.object(b.requests,"get",side_effect=sq_get), patch.object(b.SESSION,"get",side_effect=RuntimeError("403")), patch.object(b,"fx_rates",return_value={"EUR":1.0,"USD":1.16}):
        third=b.app.test_client().get("/api/metal-spot")
    assert third.status_code==200,third.get_data(as_text=True)
    sq=third.get_json()
    assert sq["source"].startswith("swissquote.com") and sq["gold_usd_oz"]==3636.5 and abs(sq["silver_usd_oz"]-48.05)<1e-9,sq

    # Swapped/garbled quotes (silver priced like gold) are rejected.
    def bad_get(url, **kwargs):
        if "gold-api" in url:raise RuntimeError("ConnectTimeout")
        return SQResponse(3636.0,3637.0)
    with b._METAL_SPOT_CACHE_LOCK:
        b._METAL_SPOT_CACHE.update(at=0.0,data=None)
    with patch.object(b.requests,"get",side_effect=bad_get), patch.object(b.SESSION,"get",side_effect=RuntimeError("403")), patch.object(b,"fx_rates",return_value={"EUR":1.0,"USD":1.16}):
        fourth=b.app.test_client().get("/api/metal-spot")
    assert fourth.status_code==503,fourth.get_data(as_text=True)
    print("PASS metal spot live quote and stale-cache fallback")
    return 0


if __name__=="__main__":raise SystemExit(run())
