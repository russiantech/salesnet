

#MS_TRANSLATOR_KEY = getenv('MS_TRANSLATOR_KEY')
# Enhanced Flask Social Authentication Routes

# Enhanced OAuth Providers Configuration
# web/apis/utils/oauth_providers.py
import os

def get_oauth2providers(app=None):
    """
    Return OAuth2 provider configurations.
    Pass Flask `app` to read from app.config, otherwise fallback to os.environ.
    """
    config = (app.config if app else os.environ)

    oauth2providers = {
        'google': {
            'client_id': config.get('GOOGLE_CLIENT_ID'),
            'client_secret': config.get('GOOGLE_CLIENT_SECRET'),
            'authorize_url': 'https://accounts.google.com/o/oauth2/auth',
            'token_url': 'https://accounts.google.com/o/oauth2/token',
            'userinfo': {
                'url': 'https://www.googleapis.com/oauth2/v1/userinfo',
                'email': lambda json: json['email'],
                'name': lambda json: json.get('name', ''),
                'picture': lambda json: json.get('picture', ''),
                'id': lambda json: json['id'],
                'userinfo': {
        'email': lambda data: data.get('email'),
        'name': lambda data: data.get('name') or f"{data.get('given_name', '')} {data.get('family_name', '')}".strip(),
        'picture': lambda data: data.get('picture'),
        'id': lambda data: data.get('sub'),
        'phone_number': lambda data: data.get('phone_number'),  # Google uses this
        'locale': lambda data: data.get('locale'),

    }
            },
            'scopes': ['openid', 'email', 'profile'],
        },
        'facebook': {
            'client_id': config.get('FACEBOOK_CLIENT_ID'),
            'client_secret': config.get('FACEBOOK_CLIENT_SECRET'),
            'authorize_url': 'https://www.facebook.com/dialog/oauth',
            'token_url': 'https://graph.facebook.com/oauth/access_token',
            'userinfo': {
                'url': 'https://graph.facebook.com/me?fields=id,email,name,picture',
                'email': lambda json: json['email'],
                'name': lambda json: json.get('name', ''),
                'picture': lambda json: json.get('picture', {}).get('data', {}).get('url', ''),
                'id': lambda json: json['id'],
                'mobile': lambda json: json.get('mobile_phone', None) # Facebook may not provide phone number
            },
            'scopes': ['email', 'public_profile'],
        },
        'github': {
            'client_id': config.get('GITHUB_CLIENT_ID'),
            'client_secret': config.get('GITHUB_CLIENT_SECRET'),
            'authorize_url': 'https://github.com/login/oauth/authorize',
            'token_url': 'https://github.com/login/oauth/access_token',
            'userinfo': {
                'url': 'https://api.github.com/user',
                'email': lambda json: json.get('email'),
                'name': lambda json: json.get('name', ''),
                'picture': lambda json: json.get('avatar_url', ''),
                'id': lambda json: str(json['id'])
            },
            'scopes': ['user:email'],
        },
        'linkedin': {
            'client_id': config.get('LINKEDIN_CLIENT_ID'),
            'client_secret': config.get('LINKEDIN_CLIENT_SECRET'),
            'authorize_url': 'https://www.linkedin.com/oauth/v2/authorization',
            'token_url': 'https://www.linkedin.com/oauth/v2/accessToken',
            'userinfo': {
                'url': 'https://api.linkedin.com/v2/people/~?projection=(id,firstName,lastName,emailAddress,profilePicture(displayImage~:playableStreams))',
                'email': lambda json: json.get('emailAddress'),
                'name': lambda json: f"{json.get('firstName', {}).get('localized', {}).get('en_US', '')} {json.get('lastName', {}).get('localized', {}).get('en_US', '')}".strip(),
                'picture': lambda json: json.get('profilePicture', {}).get('displayImage~', {}).get('elements', [{}])[0].get('identifiers', [{}])[0].get('identifier', ''),
                'id': lambda json: json['id'],
                'mobile': lambda json: json.get('mobile', None)
            },
            'scopes': ['r_liteprofile', 'r_emailaddress'],
        },
        'apple': {
            'client_id': config.get('APPLE_CLIENT_ID'),
            'client_secret': config.get('APPLE_CLIENT_SECRET'),
            'authorize_url': 'https://appleid.apple.com/auth/authorize',
            'token_url': 'https://appleid.apple.com/auth/token',
            'userinfo': {
                'url': None,  # Apple doesn't provide a userinfo endpoint, data comes in the token response
                'email': lambda json: json.get('email'),
                'name': lambda json: json.get('name', ''),
                'picture': lambda json: '',
                'id': lambda json: json.get('sub')
            },
            'scopes': ['email', 'name'],
        }
    }

    return oauth2providers


# see usage
""" from flask import current_app
from web.apis.utils.oauth_providers import get_oauth2providers

# Inside a route or function
providers = get_oauth2providers(current_app)
google_conf = providers['google']
print(google_conf) """