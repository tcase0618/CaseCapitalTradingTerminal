from datetime import datetime, timezone
import pytest
from services import pricer, public_api

@pytest.fixture
def setup(monkeypatch):
    monkeypatch.setattr(pricer,"_now",lambda:datetime(2026,12,20,18,tzinfo=timezone.utc))
    monkeypatch.setattr(pricer,"_public_configured",lambda:True)
    result={"days":[],"rows":[],"fallback":[]}
    class C:
        async def __aenter__(self):return self
        async def __aexit__(self,*_):pass
        async def bars(self,ticker,days):
            result["days"].append(days);return {"bars":result["rows"]}
    monkeypatch.setattr(public_api,"PublicAPIClient",C)
    async def fallback(*args):
        result["fallback"].append(args);return result.get("fallback_rows",{})
    monkeypatch.setattr(pricer,"_massive_range",fallback)
    return result
@pytest.mark.asyncio
async def test_old_date_range_anchored_to_now(setup):
    setup["rows"]=[{"timestamp":"2025-01-02","close":10},{"timestamp":"2025-01-03","close":11},{"timestamp":"2026-12-18","close":99}]
    assert await pricer.get_history_range("ABC","2025-01-02","2025-01-03")=={"2025-01-02":10.0,"2025-01-03":11.0}
    assert setup["days"][0]>365 and not setup["fallback"]
@pytest.mark.asyncio
async def test_partial_public_source_never_blended(setup):
    setup["rows"]=[{"timestamp":"2025-01-02","close":10}]
    setup["fallback_rows"]={"2025-01-03":11}
    assert await pricer.get_history_range("ABC","2025-01-02","2025-01-03")=={}
    assert setup["fallback"]
@pytest.mark.asyncio
async def test_complete_fallback(setup):
    setup["rows"]=[{"timestamp":"2025-01-02","close":100}]
    setup["fallback_rows"]={"2025-01-02":10,"2025-01-03":11}
    assert await pricer.get_history_range("ABC","2025-01-02","2025-01-03")=={"2025-01-02":10.0,"2025-01-03":11.0}
@pytest.mark.asyncio
async def test_holiday_not_required(setup):
    setup["rows"]=[{"timestamp":"2025-01-02","close":10}]
    assert await pricer.get_history_range("ABC","2025-01-01","2025-01-02")=={"2025-01-02":10.0}
@pytest.mark.asyncio
async def test_future_endpoint_not_required(setup):
    setup["rows"]=[{"timestamp":"2026-12-18","close":10}]
    assert await pricer.get_history_range("ABC","2026-12-18","2026-12-23")=={"2026-12-18":10.0}
