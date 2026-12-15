"""Bounded, authenticated collector invocation for serverless deployments."""

import asyncio
import time
from sqlalchemy import update
from .db import SessionLocal
from .models import Lease, uid
from .providers import Providers
from .worker import run_once


async def collect_once(settings):
    owner = uid()
    providers = Providers(settings)
    try:
        # This must finish inside the serverless request; never detach a task.
        return await asyncio.wait_for(run_once(providers, settings, owner), timeout=90)
    finally:
        await providers.close()
        # A completed invocation releases only its own lease. Interrupted runs
        # remain fenced by the ordinary lease expiry and snapshot constraints.
        with SessionLocal() as db:
            db.execute(
                update(Lease)
                .where(Lease.name == "collector", Lease.owner == owner)
                .values(expires_at=int(time.time()))
            )
            db.commit()
