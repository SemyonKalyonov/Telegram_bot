from datetime import datetime, timedelta
import redis.asyncio as aioredis
from sqlalchemy import select
from app.database.models import Booking
from app.database.models import async_session

async def get_available_times(date_str: str, redis: aioredis.Redis) -> list[str]:
    base = datetime.strptime(date_str, "%Y-%m-%d").replace(hour=9, minute=0)
    slots = [(base + timedelta(minutes=60*i)).strftime("%H:%M") for i in range(9)] # 09:00 - 17:00

    async with async_session() as session:
        res = await session.execute(
            select(Booking.slot_datetime).where(
                Booking.status.in_(["confirmed", "pending"]),
                Booking.slot_datetime >= base,
                Booking.slot_datetime < base + timedelta(days=1)
            )
        )
        booked = {dt.strftime("%H:%M") for dt in res.scalars().all()}

    # Redis locks для предотвращения гонок при вводе
    lock_key = f"lock:{date_str}"
    locked = await redis.smembers(lock_key)
    locked_times = {t.decode() for t in locked}

    return [t for t in slots if t not in booked and t not in locked_times]

async def lock_slot(date_str: str, time_str: str, redis: aioredis.Redis, ttl: int = 300):
    await redis.sadd(f"lock:{date_str}", time_str)
    await redis.expire(f"lock:{date_str}", ttl)

async def unlock_slot(date_str: str, time_str: str, redis: aioredis.Redis):
    await redis.srem(f"lock:{date_str}", time_str)