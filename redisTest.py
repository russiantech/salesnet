# import os
from os import getenv
from dotenv import load_dotenv
import redis

# Load environment variables from .env file
load_dotenv()

# Get Redis URL from environment variable
# redis_url = getenv("REDIS_URI")

# if redis_url is None:
#     raise ValueError("REDIS_URI is not set in the environment variables.")


# r = redis.Redis.from_url("redis://default:zdZhpzaVyqLN44hKnheenk4LPAIGHCn8@redis-15493.c12.us-east-1-4.ec2.redns.redis-cloud.com:15493")

# success = r.set("foo", "bar")
# # True
# result = r.get("foo")
# print(result)
# # >>> bar


# Create a Redis connection
try:
    # r = redis.StrictRedis.from_url(redis_url)
    # r = redis.Redis.from_url(getenv('REDIS_URI', 'redis://localhost:6379/0'))
    # r = redis.Redis.from_url("rediss://red-cugfh8d6l47c73a2mlrg:9eIDJSd2NM91IP2JNUVL7XaAfcD7lgZm@oregon-keyvalue.render.com:6379")
    r = redis.Redis.from_url("redis://default:zdZhpzaVyqLN44hKnheenk4LPAIGHCn8@redis-15493.c12.us-east-1-4.ec2.redns.redis-cloud.com:15493")

    # r = redis.Redis.from_url("redis://195.250.27.134:6379")
    # r = redis.Redis.from_url("redis://salesnet.ng:6379")

    r.ping()  # Test the connection
    print("Connected to Redis")
    
    
    success = r.set('foo', 'chris can code 000')
    # True

    result = r.get('foo')
    print(result)
    # print('from', redis_url)
    print(r)
except redis.ConnectionError as e:
    print(f"Failed to connect to Redis: {e}")
    
except Exception as e:
    print(f"Failed to connect to Redis: {e}")
