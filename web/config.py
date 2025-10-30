
from datetime import timedelta
from os import getenv, path

from web.apis.utils.helpers import strtobool_custom

class Config:
    
    # Security
    SECRET_KEY = getenv('SECRET_KEY')
    RESET_PASS_TOKEN_MAX_AGE = 3600  # Token valid for 1 hour (3600 seconds)

    # Flask Jwt extended/JWT Configuration
    JWT_SECRET_KEY = getenv('JWT_SECRET_KEY') or SECRET_KEY
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(10**6)  # Tokens last for ~3 years
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    JWT_TOKEN_LOCATION = ['headers', 'cookies', 'query_string', 'json']
    JWT_COOKIE_SECURE = getenv('FLASK_ENV') == 'production'
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_ACCESS_COOKIE_NAME = 'access_token_cookie'
    JWT_REFRESH_COOKIE_NAME = 'refresh_token_cookie'
    JWT_AUTH_USERNAME_KEY = 'username'
    JWT_AUTH_HEADER_PREFIX = 'Bearer'
    # ++++++++++++++
    
    # Payment
    RAVE_LIVE_SECRET_KEY = getenv('RAVE_LIVE_SECRET_KEY')
    RAVE_TEST_SECRET_KEY = getenv('RAVE_TEST_SECRET_KEY')
    
    """Base configuration."""
    # TESTING = getenv('TESTING') == True # This would'nt allow flask-mail send actual email in real time.
    DEBUG = getenv('DEBUG') == True
    FLASK_ENV = getenv('FLASK_ENV', 'production')
    WTF_CSRF_ENABLED = False  # Disable CSRF for development/testing
    
    # IMAGES_LOCATION = getenv('IMAGES_LOCATION')
    IMAGES_LOCATION = path.join(path.abspath(path.dirname(__file__)), 'static', 'images')
    
    # Database & Storages  
    REDIS_URI = getenv('REDIS_URI') # redis
    CACHE_TYPE = 'redis'
    CACHE_REDIS_URL = REDIS_URI
    CACHE_DEFAULT_TIMEOUT = 300  # 5 minutes
    
    SQLALCHEMY_DATABASE_URI = getenv('SQLALCHEMY_DATABASE_URI')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_POOL_SIZE = 50
    SQLALCHEMY_POOL_TIMEOUT = 30
    SQLALCHEMY_MAX_OVERFLOW = 20
    SQLALCHEMY_COMMIT_ON_TEARDOWN = False
    SQLALCHEMY_ENGINE_OPTIONS = {
    
    'pool_pre_ping': True,
    'pool_recycle': 1800,      # recycle connections (30 mins)
    'pool_timeout': 30,       # wait longer before timeout
    'max_overflow': 20,       # allow temporary extra connections
    'pool_size': 10,                   # increased pool
    'connect_args': {
        'connect_timeout': 3,
        'read_timeout': 5,
        'write_timeout': 5,
        'charset': 'utf8mb4',
        'autocommit': False,
        'init_command': "SET SESSION wait_timeout=60, interactive_timeout=60",
    },

    }

    # Miscellaneous
    LOG_TO_STDOUT = getenv('LOG_TO_STDOUT')
    ADMINS = ['jameschristo962@gmail.com', 'chrisjsmez@gmail.com']
    LANGUAGES = ['en', 'es']
    MS_TRANSLATOR_KEY = getenv('MS_TRANSLATOR_KEY')
    ELASTICSEARCH_URL = getenv('ELASTICSEARCH_URL')
    POSTS_PER_PAGE = 25

    # Uploads
    UPLOAD_FOLDER = getenv('UPLOAD_FOLDER', './uploads')
    MEDIA_LOCATION = "static/images/"
    MAX_CONTENT_PATH = int(getenv('MAX_CONTENT_PATH') or 1024 * 1024)  # Default to 1MB
    # ALLOWED_EXTENSIONS = getenv('ALLOWED_EXTENSIONS', 'jpg, jpeg, png, gif, mov, mp4').split(',')
    ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'svg', 'jpg', 'jpeg', 'gif', 'webp', 'mp4', 'mov'}  # Use set for O(1) lookups. put here not .env since it's not sensitive info

    # Password Recovery Settings
    PASSWORD_RECOVERY_CODE_EXPIRY = 3600  # 1 hour in seconds
    PASSWORD_RECOVERY_RATE_LIMIT = "5 per minute"
    PASSWORD_RECOVERY_TOKEN_EXPIRY = timedelta(hours=1)
    
    # Session Configuration
    SESSION_TYPE = 'redis'
    # SESSION_REDIS = None  # Will be set in app initialization
    # 
    # SESSION_TYPE = 'filesystem'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = True  # Ensure HTTPS
    
    PAYSTACK_SECRET_KEY = getenv('PAYSTACK_TEST_SK')
    PAYSTACK_PUBLIC_KEY = getenv('PAYSTACK_TEST_PK')
    
    # Email Configuration
    MAIL_SERVER = getenv('MAIL_SERVER') or 'smtp.gmail.com'
    MAIL_PORT = int(getenv('MAIL_PORT') or 587)
    MAIL_USE_TLS = getenv('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USERNAME = getenv('MAIL_USERNAME', 'Salenet Support <hi@salesnet.ng>')
    MAIL_PASSWORD = getenv('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = getenv('MAIL_DEFAULT_SENDER') or MAIL_USERNAME
    MAIL_DEBUG = True if getenv('MAIL_DEBUG') is None else int(getenv('MAIL_DEBUG'))

    # SMS Configuration (Brevo)
    BREVO_API_KEY=getenv('BREVO_API_KEY')
    BREVO_SMS_API_URL=getenv('BREVO_SMS_API_URL')
    BREVO_SMS_SENDER="Salesnet"
    DEFAULT_COUNTRY_CODE = getenv('DEFAULT_COUNTRY_CODE', '+234')  # For Nigeria

    # SMS Configuration (Termii)
    TERMII_API_KEY = getenv('TERMII_API_KEY', '#')
    TERMII_API_URL = getenv('TERMII_API_URL', 'https://api.ng.termii.com/api/sms/send')
    TERMII_SENDER_ID = getenv('TERMII_SENDER_ID', 'smsalesnet')
    TERMII_CHANNEL = getenv('TERMII_CHANNEL', 'generic')


    # Security Configuration
    HTTPS_ONLY = getenv('HTTPS_ONLY', 'false').lower() in ['true', 'on', '1']
    SESSION_COOKIE_SECURE = HTTPS_ONLY
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Rate Limiting
    RATELIMIT_STORAGE_URL = REDIS_URI
    RATELIMIT_DEFAULT = "100 per hour"
    
    # =================
    # OAUTH CONFIGURATION
    # =================
    
    # Google OAuth
    GOOGLE_CLIENT_ID = getenv('GOOGLE_CLIENT_ID')
    GOOGLE_CLIENT_SECRET = getenv('GOOGLE_CLIENT_SECRET')
    
    # Facebook OAuth
    FACEBOOK_CLIENT_ID = getenv('FACEBOOK_CLIENT_ID')
    FACEBOOK_CLIENT_SECRET = getenv('FACEBOOK_CLIENT_SECRET')
    
    # GitHub OAuth
    GITHUB_CLIENT_ID = getenv('GITHUB_CLIENT_ID')
    GITHUB_CLIENT_SECRET = getenv('GITHUB_CLIENT_SECRET')
    
    # LinkedIn OAuth
    LINKEDIN_CLIENT_ID = getenv('LINKEDIN_CLIENT_ID')
    LINKEDIN_CLIENT_SECRET = getenv('LINKEDIN_CLIENT_SECRET')
    
    # Apple OAuth (Sign in with Apple)
    APPLE_CLIENT_ID = getenv('APPLE_CLIENT_ID')
    APPLE_CLIENT_SECRET = getenv('APPLE_CLIENT_SECRET')
    APPLE_TEAM_ID = getenv('APPLE_TEAM_ID')
    APPLE_KEY_ID = getenv('APPLE_KEY_ID')
    APPLE_PRIVATE_KEY = getenv('APPLE_PRIVATE_KEY')
    
    # Twitter OAuth (if needed)
    TWITTER_CLIENT_ID = getenv('TWITTER_CLIENT_ID')
    TWITTER_CLIENT_SECRET = getenv('TWITTER_CLIENT_SECRET')
    
    # OAuth Security Settings
    OAUTH_STATE_EXPIRES = 600  # 10 minutes
    OAUTH_MAX_RETRIES = 3
    OAUTH_REQUEST_TIMEOUT = 30  # seconds
    
    # Application URLs
    FRONTEND_URL = getenv('FRONTEND_URL') or 'http://localhost:5173/'
    BACKEND_URL = getenv('BACKEND_URL') or 'http://localhost:8080/api'
    
    # 
    # Verification settings
    SIGNUP_VERIFICATION_EXPIRY = 600  # 10 minutes in seconds
    PASSWORD_RECOVERY_CODE_EXPIRY = 600
    
    # SMS Provider (Twilio)
    TWILIO_ACCOUNT_SID = getenv('TWILIO_ACCOUNT_SID')
    TWILIO_AUTH_TOKEN = getenv('TWILIO_AUTH_TOKEN')
    TWILIO_PHONE_NUMBER = getenv('TWILIO_PHONE_NUMBER')

    # Allowed domains for callback URLs
    ALLOWED_CALLBACK_DOMAINS = [
        'localhost',
        '127.0.0.1',
        'salesnet.ng',
        'api.salesnet.ng',
        'www.salesnet.ng'
    ]

class DevelopmentConfig1(Config):
    """Development-specific configuration."""
    FLASK_ENV = 'development'
    FLASK_DEBUG = True
    FLASK_APP = 'app.py'
    JWT_COOKIE_SECURE = False
    HTTPS_ONLY = False
    DEBUG = True
    TESTING = True

    # Email Configuration
    MAIL_DEBUG = int(getenv('MAIL_DEBUG', 1))
    MAIL_SERVER = getenv('MAIL_SERVER') or 'smtp.gmail.com'
    MAIL_PORT = int(getenv('MAIL_PORT') or 465)
    MAIL_USE_TLS = getenv('MAIL_USE_TLS', False)
    MAIL_USE_SSL = getenv('MAIL_USE_SSL', True)
    MAIL_USERNAME = getenv('MAIL_USERNAME', 'Salenet Support <hi@salesnet.ng>')
    MAIL_PASSWORD = getenv('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = getenv('MAIL_DEFAULT_SENDER') or MAIL_USERNAME
    
    PAYSTACK_SECRET_KEY = getenv('PAYSTACK_TEST_SK')
    PAYSTACK_PUBLIC_KEY = getenv('PAYSTACK_TEST_PK')
    
    FLUTTERWAVE_SECRET_KEY = getenv('FLUTTERWAVE_TEST_SK')
    FLUTTERWAVE_PUBLIC_KEY = getenv('FLUTTERWAVE_TEST_PK')
    
    REDIS_URI = getenv('REDIS_URI_DEV') # redis

class DevelopmentConfig(Config):
    FLASK_ENV = 'development'
    DEBUG = True
    TESTING = False   # must be False to really send mails
    MAIL_DEBUG = False # disable debug for mail in development to actually send mails
    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 465
    MAIL_USE_SSL = True
    MAIL_USE_TLS = False
    MAIL_USERNAME = "salesnet8@gmail.com"
    MAIL_PASSWORD = "iusc pifk cftx aylx"
    MAIL_DEFAULT_SENDER = ("Salesnet", "salesnet8@gmail.com")

class TestingConfig(Config):
    """Testing-specific configuration."""
    # TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///'  # In-memory database for tests
    REDIS_URI = getenv('REDIS_URI_DEV') # redis
    # configuration of mail  
    MAIL_PORT = int(getenv('MAIL_PORT', 587))  # Ensure this is an integer
    MAIL_USE_TLS = bool(strtobool_custom(getenv('MAIL_USE_TLS', 'False'))) #ensure type is compatible to avoid Flask-Mail [SSL: WRONG_VERSION_NUMBER] wrong version number (_ssl.c:1123)
    MAIL_USE_SSL = bool(strtobool_custom(getenv('MAIL_USE_SSL', 'False')))
    MAIL_DEFAULT_SENDER = getenv('MAIL_DEFAULT_SENDER', 'Salenet Support <support@salenet.ng>')
    MAIL_SERVER = getenv('MAIL_SERVER')
    MAIL_USERNAME = getenv('MAIL_USERNAME')
    MAIL_PASSWORD = getenv('MAIL_PASSWORD')
    
    PAYSTACK_SECRET_KEY = getenv('PAYSTACK_TEST_SK')
    PAYSTACK_PUBLIC_KEY = getenv('PAYSTACK_TEST_PK')
    
    FLUTTERWAVE_SECRET_KEY = getenv('FLUTTERWAVE_TEST_SK')
    FLUTTERWAVE_PUBLIC_KEY = getenv('FLUTTERWAVE_TEST_PK')

class ProductionConfig(Config):
    
    FLASK_ENV = Config.FLASK_ENV or 'production'
    TESTING = False
    DEBUG = False
    SQLALCHEMY_ECHO = False
    JWT_COOKIE_SECURE = True
    HTTPS_ONLY = True
    
    # Comment to use default from Config while setting MAIL_DEBUG to 1 for production testing
    
    # MAIL_SERVER = getenv('MAIL_SERVER', 'localhost')
    # MAIL_PORT = int(getenv('MAIL_PORT', 25))
    # MAIL_USE_TLS = getenv('MAIL_USE_TLS', 'false').lower() in ('true', '1', 't')
    # MAIL_USE_SSL = getenv('MAIL_USE_SSL', 'false').lower() in ('true', '1', 't')
    # MAIL_USERNAME = getenv('MAIL_USERNAME')
    # MAIL_PASSWORD = getenv('MAIL_PASSWORD')
    # MAIL_DEFAULT_SENDER = getenv('MAIL_DEFAULT_SENDER', 'Sales Support <hi@salesnet.ng>')
    # MAIL_DEBUG = 1
    
    MAIL_SERVER = getenv('MAIL_SERVER_ZEPTOMAIL', 'smtp.zeptomail.com')
    MAIL_PORT = int(getenv('MAIL_PORT_ZEPTOMAIL', 587))
    MAIL_USE_TLS = getenv('MAIL_USE_TLS_ZEPTOMAIL', 'false').lower() in ('true', '1', 't')
    MAIL_USE_SSL = getenv('MAIL_USE_SSL_ZEPTOMAIL', 'false').lower() in ('true', '1', 't')
    MAIL_USERNAME = getenv('MAIL_USERNAME_ZEPTOMAIL')
    MAIL_PASSWORD = getenv('MAIL_PASSWORD_ZEPTOMAIL')
    MAIL_DEFAULT_SENDER = getenv('MAIL_DEFAULT_SENDER_ZEPTOMAIL', 'Sales Support <noreply@salesnet.ng>')
    MAIL_DEBUG = 1
    
    """ 
        prevents Shared Session Cookies, this can help ensure other similar browsers would 
        not have access to same first logged-in user account 
    """
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = True  # If using HTTPS
    """  SESSION_TYPE = 'redis' # 'filesystem', 'mongodb' etc #//only suitable for small projects """
    
    PAYSTACK_SECRET_KEY = getenv('PAYSTACK_LIVE_SK')
    PAYSTACK_PUBLIC_KEY = getenv('PAYSTACK_LIVE_PK')
    
    FLUTTERWAVE_SECRET_KEY = getenv('FLUTTERWAVE_LIVE_SK')
    FLUTTERWAVE_PUBLIC_KEY = getenv('FLUTTERWAVE_LIVE_PK')
    
    REDIS_URI = getenv('REDIS_URI') # redis
    
app_config = {
    'testing': TestingConfig,
    'development': DevelopmentConfig,
    'production': ProductionConfig
}