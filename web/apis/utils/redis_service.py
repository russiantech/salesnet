# # redis_service.py - Redis Connection Manager
# # import redis
# import json
# import logging
# from datetime import datetime, timezone, timedelta
# from typing import Optional, Dict, Any

# from web.extensions import redis, logger

# class RedisService:
#     def __init__(self, redis_url: str):
#         # self.redis_service = redis.from_url(redis_url, decode_responses=True)
#         self.redis_service = redis
        
#     def ping(self) -> bool:
#         """Test Redis connection"""
#         try:
#             return self.redis_service.ping()
#         except Exception as e:
#             logger.error(f"Redis connection failed: {str(e)}")
#             return False
    
#     def set_recovery_data(self, user_id: int, data: Dict[str, Any], expiry: int = 3600) -> bool:
#         """Store password recovery data with expiration"""
#         try:
#             key = f"password_recovery:{user_id}"
#             recovery_data = {
#                 **data,
#                 'created_at': datetime.now(timezone.utc).isoformat(),
#                 'expires_at': (datetime.now(timezone.utc) + timedelta(seconds=expiry)).isoformat()
#             }
            
#             return self.redis_service.setex(
#                 key, 
#                 expiry, 
#                 json.dumps(recovery_data)
#             )
#         except Exception as e:
#             logger.error(f"Failed to store recovery data for user {user_id}: {str(e)}")
#             return False
    
#     def get_recovery_data(self, user_id: int) -> Optional[Dict[str, Any]]:
#         """Retrieve password recovery data"""
#         try:
#             key = f"password_recovery:{user_id}"
#             data = self.redis_service.get(key)
#             return json.loads(data) if data else None
#         except Exception as e:
#             logger.error(f"Failed to retrieve recovery data for user {user_id}: {str(e)}")
#             return None
    
#     def delete_recovery_data(self, user_id: int) -> bool:
#         """Delete password recovery data"""
#         try:
#             key = f"password_recovery:{user_id}"
#             return bool(self.redis_service.delete(key))
#         except Exception as e:
#             logger.error(f"Failed to delete recovery data for user {user_id}: {str(e)}")
#             return False
    
#     def increment_rate_limit(self, identifier: str, window: int = 300, limit: int = 5) -> tuple[int, bool]:
#         """Implement rate limiting with sliding window"""
#         try:
#             key = f"rate_limit:recovery:{identifier}"
#             current = self.redis_service.incr(key)
            
#             if current == 1:
#                 self.redis_service.expire(key, window)
            
#             return current, current <= limit
#         except Exception as e:
#             logger.error(f"Rate limiting error for {identifier}: {str(e)}")
#             return 0, True  # Allow on error

# # # Initialize Redis client
# redis_service = RedisService()

# # def init_redis(app):
# #     global redis_service
# #     redis_service = RedisService(app.config['REDIS_URI'])
# #     app.config['SESSION_REDIS'] = redis_service.redis_service

# redis_service.py - Redis Connection Manager
import json
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any

from web.extensions import redis, logger


class RedisService:
    """Wrapper around the configured Redis instance for app-specific utilities."""

    def __init__(self):
        self.redis_service = redis  # Use the already configured redis instance

    def ping(self) -> bool:
        """Test Redis connection."""
        try:
            return self.redis_service.ping()
        except Exception as e:
            logger.error(f"Redis connection failed: {str(e)}")
            return False

    def set_recovery_data(self, user_id: int, data: Dict[str, Any], expiry: int = 3600) -> bool:
        """Store password recovery data with expiration."""
        try:
            key = f"password_recovery:{user_id}"
            recovery_data = {
                **data,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=expiry)).isoformat(),
            }

            return self.redis_service.setex(key, expiry, json.dumps(recovery_data))
        except Exception as e:
            logger.error(f"Failed to store recovery data for user {user_id}: {str(e)}")
            return False

    def get_recovery_data(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve password recovery data."""
        try:
            key = f"password_recovery:{user_id}"
            data = self.redis_service.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"Failed to retrieve recovery data for user {user_id}: {str(e)}")
            return None

    def delete_recovery_data(self, user_id: int) -> bool:
        """Delete password recovery data."""
        try:
            key = f"password_recovery:{user_id}"
            return bool(self.redis_service.delete(key))
        except Exception as e:
            logger.error(f"Failed to delete recovery data for user {user_id}: {str(e)}")
            return False

    def increment_rate_limit(self, identifier: str, window: int = 300, limit: int = 5) -> tuple[int, bool]:
        """Implement rate limiting with sliding window."""
        try:
            key = f"rate_limit:recovery:{identifier}"
            current = self.redis_service.incr(key)

            if current == 1:
                self.redis_service.expire(key, window)

            return current, current <= limit
        except Exception as e:
            logger.error(f"Rate limiting error for {identifier}: {str(e)}")
            return 0, True  # Allow on error


# Single shared instance
redis_service = RedisService()
