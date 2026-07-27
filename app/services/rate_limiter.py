import time
from fastapi import Request, HTTPException
from starlette.status import HTTP_429_TOO_MANY_REQUESTS
import redis.exceptions
import uuid

from app.services.cache import cache_service

class RateLimiter:
    def __init__(self, requests: int, window: int):
        self.requests = requests
        self.window = window

    async def __call__(self, request: Request):
        client_ip = request.client.host if request.client else "unknown"
        key = f"rate_limit:{request.url.path}:{client_ip}"
        
        redis_client = cache_service._get_connection(key)
        if not redis_client:
            return True
            
        current_time = int(time.time() * 1000)
        window_start = current_time - (self.window * 1000)
        
        # unique member string since multiple requests can come in same millisecond
        member = f"{current_time}-{uuid.uuid4()}"
        
        try:
            pipe = redis_client.pipeline()
            pipe.zremrangebyscore(key, 0, window_start)
            pipe.zadd(key, {member: current_time})
            pipe.zcard(key)
            pipe.expire(key, self.window)
            
            results = await pipe.execute()
            request_count = results[2]
            
            if request_count > self.requests:
                raise HTTPException(
                    status_code=HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests",
                    headers={"Retry-After": str(self.window)},
                )
        except redis.exceptions.RedisError:
            pass # Fail open on redis errors
            
        return True
