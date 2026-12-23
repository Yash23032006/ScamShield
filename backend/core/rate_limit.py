from slowapi import Limiter
from slowapi.util import get_remote_address


# Use the client's IP address as the rate-limit key.
# No global limit is applied to other endpoints.
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[]
)
