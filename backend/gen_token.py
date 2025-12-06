from app.core.config import settings
from datetime import datetime, timedelta
import jwt
import warnings
warnings.filterwarnings('ignore')

# Token claims
claims = {
    'sub': '0f80dd6a-8b51-4a63-89e8-7365c9056ff8',
    'exp': int((datetime.utcnow() + timedelta(days=30)).timestamp())
}

# Create token
token = jwt.encode(claims, settings.API_SECRET_KEY, algorithm=settings.ALGORITHM)
print(token)
