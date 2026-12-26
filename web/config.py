from datetime import timedelta
from os import getenv, path

from web.apis.utils.helpers import strtobool_custom


def env_bool(name, default=False):
    value = getenv(name)
    return default if value in (None, '') else bool(strtobool_custom(value))


def engine_options(uri):
    options = {'pool_pre_ping': True, 'pool_recycle': 280}
    if uri and uri.startswith('mysql'):
        options.update(
            pool_size=5,
            max_overflow=10,
            pool_timeout=10,
            connect_args={
                'connect_timeout': 5,
                'read_timeout': 30,
                'write_timeout': 30,
                'charset': 'utf8mb4',
            },
        )
    return options


class Config:
    FLASK_ENV = getenv('FLASK_ENV', 'production')
    DEBUG = False
    TESTING = False

    # Security
    SECRET_KEY = getenv('SECRET_KEY')
    RESET_PASS_TOKEN_MAX_AGE = 3600

    # JWT
    JWT_SECRET_KEY = getenv('JWT_SECRET_KEY') or SECRET_KEY
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(getenv('JWT_ACCESS_MINUTES') or 60))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    JWT_TOKEN_LOCATION = ['headers', 'cookies']
    JWT_COOKIE_SECURE = True
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_ACCESS_COOKIE_NAME = 'access_token_cookie'
    JWT_REFRESH_COOKIE_NAME = 'refresh_token_cookie'

    WTF_CSRF_ENABLED = False  # unchanged; enable if you have cookie-based HTML forms

    IMAGES_LOCATION = path.join(path.abspath(path.dirname(__file__)), 'static', 'images')

    # Database
    SQLALCHEMY_DATABASE_URI = getenv('SQLALCHEMY_DATABASE_URI')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = engine_options(SQLALCHEMY_DATABASE_URI)

    # Redis: fail fast, and keep serving if it is down
    REDIS_URI = getenv('REDIS_URI')
    CACHE_TYPE = 'redis'
    CACHE_REDIS_URL = REDIS_URI
    CACHE_DEFAULT_TIMEOUT = 300
    CACHE_OPTIONS = {'socket_connect_timeout': 2, 'socket_timeout': 2}
    RATELIMIT_STORAGE_URI = REDIS_URI
    RATELIMIT_STORAGE_URL = REDIS_URI  # older Flask-Limiter name
    RATELIMIT_DEFAULT = '100 per hour'
    RATELIMIT_IN_MEMORY_FALLBACK_ENABLED = True
    RATELIMIT_SWALLOW_ERRORS = True

    # Sessions
    SESSION_TYPE = 'redis'
    HTTPS_ONLY = env_bool('HTTPS_ONLY', False)
    SESSION_COOKIE_SECURE = HTTPS_ONLY
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # Misc
    LOG_TO_STDOUT = getenv('LOG_TO_STDOUT')
    ADMINS = ['jameschristo962@gmail.com', 'chrisjsmez@gmail.com']
    LANGUAGES = ['en', 'es']
    MS_TRANSLATOR_KEY = getenv('MS_TRANSLATOR_KEY')
    ELASTICSEARCH_URL = getenv('ELASTICSEARCH_URL')
    POSTS_PER_PAGE = 25

    # Uploads
    UPLOAD_FOLDER = getenv('UPLOAD_FOLDER', './uploads')
    MEDIA_LOCATION = 'static/images/'
    MAX_CONTENT_PATH = int(getenv('MAX_CONTENT_PATH') or 1024 * 1024)
    MAX_CONTENT_LENGTH = int(getenv('MAX_CONTENT_LENGTH') or 20 * 1024 * 1024)  # Flask enforces this one
    ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'svg', 'jpg', 'jpeg', 'gif', 'webp', 'mp4', 'mov'}

    # Password recovery / verification
    PASSWORD_RECOVERY_CODE_EXPIRY = 600
    PASSWORD_RECOVERY_RATE_LIMIT = '5 per minute'
    PASSWORD_RECOVERY_TOKEN_EXPIRY = timedelta(hours=1)
    SIGNUP_VERIFICATION_EXPIRY = 600

    # Email: secrets come from the environment only
    MAIL_SERVER = getenv('MAIL_SERVER', 's4105.mex1.stableserver.net')
    MAIL_PORT = int(getenv('MAIL_PORT') or 465)
    MAIL_USE_SSL = env_bool('MAIL_USE_SSL', True)
    MAIL_USE_TLS = env_bool('MAIL_USE_TLS', False)
    MAIL_USERNAME = getenv('MAIL_USERNAME')
    MAIL_PASSWORD = getenv('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = getenv('MAIL_DEFAULT_SENDER') or MAIL_USERNAME
    MAIL_DEBUG = env_bool('MAIL_DEBUG', False)
    MAIL_TIMEOUT = 10

    # SMS
    BREVO_API_KEY = getenv('BREVO_API_KEY')
    BREVO_SMS_API_URL = getenv('BREVO_SMS_API_URL')
    BREVO_SMS_SENDER = 'Salesnet'
    DEFAULT_COUNTRY_CODE = getenv('DEFAULT_COUNTRY_CODE', '+234')
    TERMII_API_KEY = getenv('TERMII_API_KEY')
    TERMII_API_URL = getenv('TERMII_API_URL', 'https://api.ng.termii.com/api/sms/send')
    TERMII_SENDER_ID = getenv('TERMII_SENDER_ID', 'smsalesnet')
    TERMII_CHANNEL = getenv('TERMII_CHANNEL', 'generic')
    TWILIO_ACCOUNT_SID = getenv('TWILIO_ACCOUNT_SID')
    TWILIO_AUTH_TOKEN = getenv('TWILIO_AUTH_TOKEN')
    TWILIO_PHONE_NUMBER = getenv('TWILIO_PHONE_NUMBER')

    # Payments
    RAVE_LIVE_SECRET_KEY = getenv('RAVE_LIVE_SECRET_KEY')
    RAVE_TEST_SECRET_KEY = getenv('RAVE_TEST_SECRET_KEY')
    PAYSTACK_SECRET_KEY = getenv('PAYSTACK_TEST_SK')
    PAYSTACK_PUBLIC_KEY = getenv('PAYSTACK_TEST_PK')
    FLUTTERWAVE_SECRET_KEY = getenv('FLUTTERWAVE_TEST_SK')
    FLUTTERWAVE_PUBLIC_KEY = getenv('FLUTTERWAVE_TEST_PK')

    # OAuth
    GOOGLE_CLIENT_ID = getenv('GOOGLE_CLIENT_ID')
    GOOGLE_CLIENT_SECRET = getenv('GOOGLE_CLIENT_SECRET')
    FACEBOOK_CLIENT_ID = getenv('FACEBOOK_CLIENT_ID')
    FACEBOOK_CLIENT_SECRET = getenv('FACEBOOK_CLIENT_SECRET')
    GITHUB_CLIENT_ID = getenv('GITHUB_CLIENT_ID')
    GITHUB_CLIENT_SECRET = getenv('GITHUB_CLIENT_SECRET')
    LINKEDIN_CLIENT_ID = getenv('LINKEDIN_CLIENT_ID')
    LINKEDIN_CLIENT_SECRET = getenv('LINKEDIN_CLIENT_SECRET')
    APPLE_CLIENT_ID = getenv('APPLE_CLIENT_ID')
    APPLE_CLIENT_SECRET = getenv('APPLE_CLIENT_SECRET')
    APPLE_TEAM_ID = getenv('APPLE_TEAM_ID')
    APPLE_KEY_ID = getenv('APPLE_KEY_ID')
    APPLE_PRIVATE_KEY = getenv('APPLE_PRIVATE_KEY')
    TWITTER_CLIENT_ID = getenv('TWITTER_CLIENT_ID')
    TWITTER_CLIENT_SECRET = getenv('TWITTER_CLIENT_SECRET')
    OAUTH_STATE_EXPIRES = 600
    OAUTH_MAX_RETRIES = 3
    OAUTH_REQUEST_TIMEOUT = 10

    FRONTEND_URL = getenv('FRONTEND_URL') or 'http://localhost:5173/'
    BACKEND_URL = getenv('BACKEND_URL') or 'http://localhost:8080/api'
    ALLOWED_CALLBACK_DOMAINS = [
        'localhost', '127.0.0.1', 'salesnet.ng', 'api.salesnet.ng', 'www.salesnet.ng'
    ]


class DevelopmentConfig(Config):
    FLASK_ENV = 'development'
    DEBUG = True
    JWT_COOKIE_SECURE = False
    HTTPS_ONLY = False
    SESSION_COOKIE_SECURE = False
    MAIL_SERVER = getenv('MAIL_SERVER') or 'smtp.gmail.com'
    REDIS_URI = getenv('REDIS_URI_DEV') or getenv('REDIS_URI')
    CACHE_REDIS_URL = RATELIMIT_STORAGE_URI = RATELIMIT_STORAGE_URL = REDIS_URI


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite://'
    SQLALCHEMY_ENGINE_OPTIONS = {}
    REDIS_URI = getenv('REDIS_URI_DEV')
    CACHE_TYPE = 'SimpleCache'
    RATELIMIT_STORAGE_URI = RATELIMIT_STORAGE_URL = 'memory://'


class ProductionConfig(Config):
    FLASK_ENV = 'production'
    HTTPS_ONLY = True
    SESSION_COOKIE_SECURE = True
    PAYSTACK_SECRET_KEY = getenv('PAYSTACK_LIVE_SK')
    PAYSTACK_PUBLIC_KEY = getenv('PAYSTACK_LIVE_PK')
    FLUTTERWAVE_SECRET_KEY = getenv('FLUTTERWAVE_LIVE_SK')
    FLUTTERWAVE_PUBLIC_KEY = getenv('FLUTTERWAVE_LIVE_PK')


app_config = {
    'testing': TestingConfig,
    'development': DevelopmentConfig,
    'production': ProductionConfig,
}