
# from datetime import datetime, timedelta, timezone
# import re, json, secrets, requests, sqlalchemy as sa, traceback
# # from sqlalchemy.exc import IntegrityError, SQLAlchemyError
# from requests.exceptions import ConnectionError, Timeout, RequestException
# from urllib.parse import urlencode
# # from flask_jwt_extended import jwt_optional, get_jwt_claims // deprecated
# from flask_jwt_extended import get_jwt, jwt_required, get_jwt_identity, current_user  # Instead of get_jwt_claims
# from jsonschema import validate, ValidationError
# from sqlalchemy import desc, func
# from flask import (
#     current_app, make_response, redirect, session, render_template, 
#     url_for, request
# )

# from web.apis.models.languages import Language
# from web.apis.models.pages import Page
# from web.apis.utils.get_or_create import get_or_create
# from web.apis.utils.decorators import access_required
# from web.apis.utils.uploader import uploader
# from web.apis.utils.users.email import handle_verify_email

# from web.apis.utils.users.helpers import (
#     _construct_default_callback_url, _is_valid_callback_url, generate_secure_code, 
#     handle_reset_password
# )
# # from web.apis.utils.users.sms_service import send_password_reset_sms, send_verification_sms # brevo
# from web.apis.utils.users.termii_msg_service import send_password_reset_sms, send_verification_sms # termii
# from web.extensions import db, csrf, fake, limiter
# from web.apis.utils.helpers import user_ip
# from web.apis.models.roles import Role
# from web.apis.models.users import User
# from web.apis.utils.serializers import (
#     PageSerializer, error_response, success_response
# )

# from web.apis.schemas.user import (
#     enhanced_validation, friendly_error, sanitize_input, signin_schema, signup_schema, request_schema, recover_password_schema, 
#     process_token_schema, complete_password_reset_schema, validTokenSchema, change_password_schema, validate_email_format, 
#     validate_phone_format, validate_username_format
# )

# from flask_jwt_extended import get_jwt_identity, jwt_required
# from flask import make_response
# from flask_limiter.util import get_remote_address

# from web.apis.utils.users import email as emailer
# from web.apis.utils.redis_service import redis_service

# from web.apis.utils.oauth_providers import get_oauth2providers
# from web.extensions import redis as redis_clients, logger
# from web.apis import api_bp as user_bp

# from flask_expects_json import expects_json
# from jsonschema import ValidationError
# import traceback


# # Requests form route
# @user_bp.route('/users/message', methods=['POST'])
# @csrf.exempt
# def send_message():
#     try:
        
#         data = request.get_json()
        
#         name = data.get('name')
#         email = data.get('email')
#         phone = data.get('phone')
#         details = data.get('details')
#         concern = data.get('concern')
#         budget = int(data.get('budget', 0))

#         # Validate email and request content
#         if not email or not phone or not details:
#             return error_response('Email, Phone & Details  Are Required')

#         # Validate the data against the schema
#         try:
#             validate(instance=data, schema=request_schema)
#         except ValidationError as e:
#             return error_response(e.message)
        
#         # Prepare email content for support
#         subject = "[Incoming Requests ] from {}".format(email)
#         text_body = f"From: {email} (Phone: {phone})\n\nDetails:\n{details}"
        
#         context = {
#             "name":name,
#             "email":email, 
#             "phone":phone, 
#             "budget":budget, 
#             "concern":concern,
#             "details":details,
#         }
        
#         html_body = render_template('email/requests.html', **context)

#         # Send email to support team
#         emailer.send_email(
#             subject=subject,
#             # sender=email, // can be omitted if 'DEFAULT_MAIL_SENDER' is configured
#             recipients=[current_app.config['MAIL_USERNAME'], "chrisjsmez@gmail.com"],  # The contact email for receiving messages
#             text_body=text_body,
#             html_body=html_body
#         )

#         return success_response(f'Your Request has been submitted successfully. Thank you!')
    
#     except ConnectionError:
#             traceback.print_exc()
#             return error_response("No internet connection. pls check your network and try again.")

#     except Timeout:
#         traceback.format_exc()
#         return error_response("The request timed out. Please try again later.")

#     except RequestException as e:
#         traceback.print_exc()
#         return error_response(f"error: {str(e)}")
    
#     except Exception as e:
#         traceback.format_exc()
#         return error_response(str(e))

# # Updated route handlers with proper validation order and additional checks

# # Enhanced signup with social account merging
# @user_bp.route("/users/signup", methods=['POST'])
# @csrf.exempt
# @limiter.exempt
# @jwt_required(optional=True)
# @enhanced_validation(signup_schema)
# def signup():
#     try:
#         user_identity = get_jwt_identity()
#         if user_identity:
#             return error_response("You're already signed in. Logout first to create new accounts.")
        
#         if request.content_type != 'application/json':
#             return error_response("Content-Type must be application/json")
        
#         data = getattr(request, 'validated_json', request.get_json())
#         if not data:
#             return error_response("Invalid JSON data.")

#         # Check for existing user details
#         existing_username = db.session.scalar(sa.select(User).where(User.username == data['username']))
#         if existing_username:
#             return error_response("This username is already taken. Please choose a different one.")

#         existing_email = db.session.scalar(sa.select(User).where(User.email == data['email']))
#         if existing_email:
#             # Check if this is a social-only account that can be merged
#             if existing_email.oauth_providers and not existing_email.password:
#                 return error_response("An account with this email exists via social login. Please sign in with your social account first, then set a password.")
#             return error_response("An account with this email address already exists. Try logging in instead if it's yours.")

#         existing_phone = db.session.scalar(sa.select(User).where(User.phone == data['phone']))
#         if existing_phone:
#             return error_response("This phone number is already registered, you probably should try logging in instead instead.")

#         # admin-only
#         role = get_or_create(db.session, Role, {'name': "user"}, name="user")[0]

#         try:
#             user = User(
#                 username=data['username'],
#                 email=data['email'],
#                 phone=data['phone'],
#                 name=data.get('name', ''),
#                 ip=user_ip()
#             )
#             user.roles.append(role)
#             user.set_password(data['password'])
#             db.session.add(user)
#             db.session.flush()
#             db.session.commit()

#             # Send welcome email & # Send verification email
#             try:
#                 emailer.verify_email(user)

#                 if user.phone:
#                     try:
#                         # generate a short verification code and send via the imported function
#                         sms_code = generate_secure_code(5)
#                         send_verification_sms(user.phone, sms_code)
#                     except Exception as sms_err:
#                         print(f"Failed to send verification SMS: {sms_err}")

#                 emailer.welcome_email(user)
                
#             except Exception as e:
#                 print(f"Failed to send welcome email: {e}")

#             response_data = user.get_summary()
#             response_data.update({"redirect": "./auth/signin"})

#             return success_response("Sign up successful.", data=response_data)

#         except sa.exc.IntegrityError as e:
#             db.session.rollback()
#             print(f"IntegrityError: {str(e)}")
#             return error_response("This username, email, or phone number is already taken.")
    
#     except Exception as e:
#         db.session.rollback()
#         error_message = traceback.format_exc()
#         print(error_message)
#         return error_response(str(e))

# @user_bp.route("/users/signin", methods=['POST'])
# @csrf.exempt
# @limiter.exempt
# @jwt_required(optional=True)
# @enhanced_validation(signin_schema)  # Use the enhanced validation decorator
# def signin():
#     try:
#         if request.content_type != 'application/json' or not request.json:
#             return error_response("Content-Type must be application/json & JSON payload expected.")

#         if current_user:
#             return success_response(
#                 f"signed in already as {current_user.username}", 
#                 data={"redirect": '/account'}
#             )

#         # Get the validated data from the decorator
#         data = getattr(request, 'validated_json', request.get_json())

#         # Authentication logic - the username field can be username, email, or phone
#         user = User.query.filter(
#             sa.or_(
#                 User.email == data['username'],
#                 User.phone == data['username'],
#                 User.username == data['username']
#             )
#         ).first()
        
#         if user and user.check_password(data['password']):
#             access_token = user.make_token(token_type='access')
#             refresh_token = user.make_token(token_type='refresh')

#             user_data = user.get_summary()
#             user_data['access_token'] = access_token
#             user_data['refresh_token'] = refresh_token

#             response = make_response(
#                 success_response("Sign in successful", data=user_data)
#             )

#             # Set secure cookies
#             response.set_cookie('access_token', access_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('access_token_cookie', access_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('refresh_token_cookie', refresh_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('refresh_token', refresh_token, httponly=True, secure=True, samesite='Strict')

#             return response
        
#         return error_response("Invalid username or password.", status_code=401)

#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"Error signing in: {e}", status_code=400)

# @user_bp.route('/users/authorize/<provider>')
# @jwt_required(optional=True)
# @limiter.exempt
# def oauth2_authorize(provider):
#     """
#     Initialize OAuth flow for specified provider
#     """
#     try:

#         # ===============================
#         print("===== Incoming OAuth2 Authorize =====")
#         print(f"Headers: {request.headers}")
#         print(f"Provider: {provider}")

#         # Fix: Correct spelling
#         print(f"Referrer: {request.referrer}")
#         print(f"Origin: {request.headers.get('Origin')}")
#         print(f"Client-Callback-Url: {request.headers.get('"Client-Callback-Url"')}")
        
#         # Who sent it
#         ip = request.headers.get('X-Forwarded-For', request.remote_addr)
#         print(f"Client IP: {ip}")
#         print(f"User-Agent: {request.headers.get('User-Agent')}")
#         print(f"Authorization Header: {request.headers.get('Authorization')}")

#         # What was sent
#         print(f"Query Params (GET): {request.args.to_dict()}")
#         print(f"Form Data (POST): {request.form.to_dict()}")

#         # ===============================

#         # Check if the user is already authenticated
#         if get_jwt_identity() is not None:
#             user_data = current_user.get_summary() if current_user else {}
#             return success_response(f"Already signed in", data={
#                 "redirect": "/users/personal",
#                 "user": user_data
#             })
            
        
#         # print(request.json)
            
#         # oauth2providers = get_oauth2providers(current_app).get(provider.lower())
#         provider_data = get_oauth2providers(current_app).get(provider.lower())
        
#         # provider_data = oauth2providers.get(provider.lower())
#         if provider_data is None:
#             return error_response(f"OAuth provider '{provider}' not supported", status_code=404)

#         # Check if provider is configured
#         if not provider_data.get('client_id') or not provider_data.get('client_secret'):
#             return error_response(f"{provider} OAuth is not configured", status_code=503)

#         # Generate secure state parameter
#         oauth2_state = secrets.token_urlsafe(32)
        
#         # Store state with provider and timestamp for security
#         state_data = {
#             'provider': provider.lower(),
#             'timestamp': datetime.now(timezone.utc).isoformat(),
#             'ip': user_ip()
#         }
        
#         redis_clients.setex(f'oauth2_state:{oauth2_state}', 600, str(state_data))  # 10-minute expiration
        
#         # Get client callback URL from headers or use default
#         client_callback_url = request.headers.get('Client-Callback-Url') or request.referrer
#         if client_callback_url:
#             redis_clients.setex(f'callback_url:{oauth2_state}', 600, client_callback_url)
#             # redis_clients.setex(f'client_callback_reference:{oauth2_state}', client_callback_url)
        
#         # Build redirect URI for this server
#         redirect_uri = url_for('apis.oauth2_callback', provider=provider.lower(), _external=True)
        
#         # Build authorization URL
#         auth_params = {
#             'client_id': provider_data['client_id'],
#             'redirect_uri': redirect_uri,
#             'response_type': 'code',
#             'scope': ' '.join(provider_data['scopes']),
#             'state': oauth2_state,
#         }
        
#         # Add provider-specific parameters
#         if provider.lower() == 'apple':
#             auth_params['response_mode'] = 'form_post'
#         elif provider.lower() == 'linkedin':
#             auth_params['scope'] = ' '.join(provider_data['scopes'])
        
#         authorization_url = f"{provider_data['authorize_url']}?{urlencode(auth_params)}"
        
#         return success_response(f"Redirecting to {provider} for authentication", data={
#             "redirect": authorization_url,
#             "provider": provider,
#             "state": oauth2_state
#         })
    
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"Authentication initialization failed: {str(e)}", status_code=500)


# @user_bp.route('/users/callback/<provider>', methods=['GET', 'POST'])
# @jwt_required(optional=True)
# @limiter.exempt
# def oauth2_callback(provider):
#     """
#     Handle OAuth callback from providers
#     """
#     # Helper function to handle redirects with error messages
#     def handle_error_redirect(error_message, status_code=400):
#         # Try to get client callback URL from state if available
#         oauth2_state = request.args.get('state') or request.form.get('state')
#         client_callback_url = None
        
#         if oauth2_state:
#             try:
#                 client_callback_url = redis_clients.get(f'callback_url:{oauth2_state}')
#                 if client_callback_url:
#                     if isinstance(client_callback_url, bytes):
#                         client_callback_url = client_callback_url.decode('utf-8')
                    
#                     # Clean up Redis data
#                     redis_clients.delete(f'oauth2_state:{oauth2_state}')
#                     redis_clients.delete(f'callback_url:{oauth2_state}')
                    
#                     # Redirect to client with error
#                     error_data = {
#                         "success": False,
#                         "error": error_message,
#                         "status_code": status_code
#                     }
#                     return redirect(f"{client_callback_url}?{urlencode(error_data)}")
#             except Exception:
#                 pass  # Fall back to referrer or default
        
#         # Fallback to referrer if available
#         if request.referrer:
#             error_data = {
#                 "success": False,
#                 "error": error_message,
#                 "status_code": status_code
#             }
#             return redirect(f"{request.referrer}?{urlencode(error_data)}")
        
#         # Final fallback to API response
#         return error_response(error_message, status_code=status_code)

#     try:
#         # Check if user is already authenticated
#         if get_jwt_identity() is not None:
#             oauth2_state = request.args.get('state') or request.form.get('state')
#             client_callback_url = None
            
#             if oauth2_state:
#                 try:
#                     client_callback_url = redis_clients.get(f'callback_url:{oauth2_state}')
#                     if client_callback_url:
#                         if isinstance(client_callback_url, bytes):
#                             client_callback_url = client_callback_url.decode('utf-8')
                        
#                         # Clean up Redis data
#                         redis_clients.delete(f'oauth2_state:{oauth2_state}')
#                         redis_clients.delete(f'callback_url:{oauth2_state}')
                        
#                         # Redirect to client with success
#                         user_data = current_user.get_summary() if current_user else {}
#                         success_data = {
#                             "success": True,
#                             "message": "Already authenticated",
#                             "redirect": "/users/personal",
#                             "user": json.dumps(user_data)
#                         }
#                         return redirect(f"{client_callback_url}?{urlencode(success_data)}")
#                 except Exception:
#                     pass
            
#             # Fallback to referrer if available
#             if request.referrer:
#                 user_data = current_user.get_summary() if current_user else {}
#                 success_data = {
#                     "success": True,
#                     "message": "Already authenticated",
#                     "redirect": "/users/personal",
#                     "user": json.dumps(user_data)
#                 }
#                 return redirect(f"{request.referrer}?{urlencode(success_data)}")
                
#             return success_response("Already authenticated", data={"redirect": "/users/personal"})

#         provider_data = get_oauth2providers(current_app).get(provider.lower())
        
#         if provider_data is None:
#             return handle_error_redirect(f"Provider '{provider}' not found", 404)

#         # Handle authentication errors from provider
#         if 'error' in request.args or 'error' in request.form:
#             error_description = request.args.get('error_description') or request.form.get('error_description') or 'Authentication failed'
#             return handle_error_redirect(f"Authentication error: {error_description}", 400)

#         # Validate state parameter
#         oauth2_state = request.args.get('state') or request.form.get('state')
#         if not oauth2_state:
#             return handle_error_redirect("Missing state parameter", 400)
        
#         stored_state_data = redis_clients.get(f'oauth2_state:{oauth2_state}')
#         if not stored_state_data:
#             return handle_error_redirect("Invalid or expired state parameter", 401)

#         # Get authorization code
#         auth_code = request.args.get('code') or request.form.get('code')
#         if not auth_code:
#             return handle_error_redirect("Missing authorization code", 400)

#         # Exchange code for access token
#         redirect_uri = url_for('apis.oauth2_callback', provider=provider.lower(), _external=True)
        
#         token_data = {
#             'client_id': provider_data['client_id'],
#             'client_secret': provider_data['client_secret'],
#             'code': auth_code,
#             'grant_type': 'authorization_code',
#             'redirect_uri': redirect_uri,
#         }

#         headers = {'Accept': 'application/json'}
#         if provider.lower() == 'apple':
#             headers['Content-Type'] = 'application/x-www-form-urlencoded'

#         token_response = requests.post(
#             provider_data['token_url'],
#             data=token_data,
#             headers=headers,
#             timeout=30
#         )

#         if token_response.status_code != 200:
#             return handle_error_redirect(f"Failed to obtain access token: {token_response.text}", 401)

#         token_json = token_response.json()
#         access_token = token_json.get('access_token')
#         if not access_token:
#             return handle_error_redirect("No access token received from provider", 401)

#         # Get user information from provider
#         user_info = None
#         if provider_data['userinfo']['url']:
#             user_response = requests.get(
#                 provider_data['userinfo']['url'],
#                 headers={'Authorization': f'Bearer {access_token}'},
#                 timeout=30
#             )
            
#             if user_response.status_code != 200:
#                 return handle_error_redirect("Failed to retrieve user information", 401)
            
#             user_info = user_response.json()
#         else:
#             # For Apple, user info comes in the token response or form data
#             user_info = token_json.get('id_token_payload', {})
#             if request.form.get('user'):
#                 user_data = json.loads(request.form.get('user'))
#                 user_info.update(user_data)

#         # Extract user data using provider-specific extractors
#         email = provider_data['userinfo']['email'](user_info)
#         name = provider_data['userinfo']['name'](user_info)
#         picture = provider_data['userinfo']['picture'](user_info)
#         provider_id = provider_data['userinfo']['id'](user_info)
        
#         # Extract phone number if available (check multiple possible keys)
#         phone = None
#         phone_keys = ['phone', 'phone_number', 'phoneNumber', 'mobile', 'mobile_number', 'mobileNumber']
        
#         for phone_key in phone_keys:
#             if phone_key in provider_data['userinfo'] and callable(provider_data['userinfo'][phone_key]):
#                 try:
#                     phone = provider_data['userinfo'][phone_key](user_info)
#                     if phone:  # Break if we found a valid phone number
#                         break
#                 except Exception as e:
#                     print(f"Failed to extract phone number from '{phone_key}': {e}")
#                     continue

#         if not email:
#             return handle_error_redirect("Email not provided by OAuth provider", 400)

#         # Find existing user or create new one
#         user = db.session.scalar(sa.select(User).where(User.email == email))
        
#         if user is None:
#             # Create new user
#             username = email.split('@')[0]
#             # Ensure username is unique
#             counter = 1
#             original_username = username
#             while db.session.scalar(sa.select(User).where(User.username == username)):
#                 username = f"{original_username}{counter}"
#                 counter += 1

#             # Get default role
#             role = get_or_create(db.session, Role, {'name': "user"}, name="user")[0]
            
#             user = User(
#                 email=email,
#                 username=username,
#                 name=name or '',
#                 avatar=picture or '',
#                 phone=phone or '',  # Add phone number support
#                 oauth_providers=provider.lower(),
#                 ip=user_ip(),
#                 isvalid_email=True,  # OAuth users are considered verified
#                 provider_id=provider_id
#             )
#             user.set_password(secrets.token_urlsafe(16))  # Random password
#             user.roles.append(role)
            
#             db.session.add(user)
#             db.session.commit()
            
#             # Send welcome email
#             try:
#                 emailer.welcome_email(user)
#             except Exception as e:
#                 print(f"Failed to send welcome email: {e}")
        
#         else:
#             # Update existing user's OAuth provider info if not already set
#             if provider.lower() not in (user.oauth_providers or ''):
#                 providers = user.oauth_providers.split(',') if user.oauth_providers else []
#                 providers.append(provider.lower())
#                 user.oauth_providers = ','.join(providers)
                
#             # Update user info if needed
#             if not user.name and name:
#                 user.name = name
#             if not user.avatar and picture:
#                 user.avatar = picture
#             if not user.phone and phone:
#                 user.phone = phone
#             if not user.provider_id and provider_id:
#                 user.provider_id = provider_id
                
#             user.last_seen = datetime.utcnow()
#             db.session.commit()

#         # Generate JWT tokens
#         access_token_jwt = user.make_token(token_type='access')
#         refresh_token_jwt = user.make_token(token_type='refresh')

#         # Prepare response data
#         user_summary = user.get_summary()
#         response_data = {
#             "success": True,
#             "access_token": access_token_jwt,
#             "refresh_token": refresh_token_jwt,
#             "user": json.dumps(user_summary),
#             "provider": provider,
#             "redirect": "/users/personal"
#         }

#         # Clean up Redis state data
#         redis_clients.delete(f'oauth2_state:{oauth2_state}')
        
#         # Get client callback URL
#         client_callback_url = redis_clients.get(f'callback_url:{oauth2_state}')
#         if client_callback_url:
#             if isinstance(client_callback_url, bytes):
#                 client_callback_url = client_callback_url.decode('utf-8')
#             redis_clients.delete(f'callback_url:{oauth2_state}')
            
#             # Redirect to client with tokens
#             return redirect(f"{client_callback_url}?{urlencode(response_data)}")

#         # If no client callback, fallback to referrer
#         if request.referrer:
#             return redirect(f"{request.referrer}?{urlencode(response_data)}")
            
#         # Final fallback: create response with cookies
#         response = make_response(success_response(f"{provider} authentication successful", data=response_data))
        
#         # Set secure cookies
#         cookie_options = {
#             'httponly': True,
#             'secure': current_app.config.get('HTTPS_ONLY', False),
#             'samesite': 'Strict',
#             'max_age': current_app.config.get('JWT_ACCESS_TOKEN_EXPIRES', timedelta(hours=1)).total_seconds()
#         }
        
#         response.set_cookie('access_token', access_token_jwt, **cookie_options)
#         response.set_cookie('refresh_token', refresh_token_jwt, **cookie_options)
        
#         return response

#     except requests.Timeout:
#         return handle_error_redirect("Authentication request timed out", 408)
#     except requests.RequestException as e:
#         traceback.print_exc()
#         return handle_error_redirect(f"Network error during authentication: {str(e)}", 503)
#     except Exception as e:
#         traceback.print_exc()
#         return handle_error_redirect(f"Authentication failed: {str(e)}", 500)


# @user_bp.route('/users/link-social', methods=['POST'])
# @jwt_required()
# @limiter.exempt
# def link_social_account():
#     """
#     Link a social account to existing user account
#     """
#     try:
#         data = request.get_json()
#         if not data:
#             return error_response("No data provided", status_code=400)
        
#         provider = data.get('provider', '').lower()
#         if provider not in oauth2providers:
#             return error_response("Invalid provider", status_code=400)
        
#         # This would typically be called after OAuth flow
#         # Implementation depends on your specific requirements
        
#         user = current_user
#         if provider not in (user.oauth_providers or ''):
#             providers = user.oauth_providers.split(',') if user.oauth_providers else []
#             providers.append(provider)
#             user.oauth_providers = ','.join(providers)
#             db.session.commit()
        
#         return success_response(f"{provider} account linked successfully")
    
#     except Exception as e:
#         return error_response(f"Failed to link account: {str(e)}", status_code=500)

# @user_bp.route('/users/unlink-social/<provider>', methods=['DELETE'])
# @jwt_required()
# @limiter.exempt
# def unlink_social_account(provider):
#     """
#     Unlink a social account from user account
#     """
#     try:
#         user = current_user
#         if not user.oauth_providers:
#             return error_response("No linked social accounts", status_code=400)
        
#         providers = user.oauth_providers.split(',')
#         if provider.lower() not in providers:
#             return error_response(f"{provider} account is not linked", status_code=400)
        
#         # Check if user has password or other OAuth providers
#         providers.remove(provider.lower())
#         if not providers and not user.password_hash:
#             return error_response("Cannot unlink last authentication method. Set a password first.", status_code=400)
        
#         user.oauth_providers = ','.join(providers) if providers else None
#         db.session.commit()
        
#         return success_response(f"{provider} account unlinked successfully")
    
#     except Exception as e:
#         return error_response(f"Failed to unlink account: {str(e)}", status_code=500)

# @user_bp.route('/users/linked-accounts', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_linked_accounts():
#     """
#     Get user's linked social accounts
#     """
#     try:
#         user = current_user
#         linked_accounts = []
        
#         if user.oauth_providers:
#             providers = user.oauth_providers.split(',')
#             for provider in providers:
#                 if provider in oauth2providers:
#                     linked_accounts.append({
#                         'provider': provider,
#                         'linked_at': user.created_at.isoformat(),  # This could be more specific
#                         'can_unlink': len(providers) > 1 or user.password_hash is not None
#                     })
        
#         return success_response("Linked accounts retrieved", data={
#             'linked_accounts': linked_accounts,
#             'has_password': user.password_hash is not None,
#             'total_methods': len(linked_accounts) + (1 if user.password_hash else 0)
#         })
    
#     except Exception as e:
#         return error_response(f"Failed to get linked accounts: {str(e)}", status_code=500)

# @user_bp.route('/users/<user_id>', methods=['PUT', 'POST'])
# @user_bp.route('/users', methods=['PUT'])
# @jwt_required()
# @limiter.exempt
# def update_user(user_id=None):
#     try:
#         # Get the user to update
#         if user_id is not None:
#             user = User.get_user(username=user_id)
#             if not user:
#                 return error_response("User not found.", status_code=404)
#         else:
#             user = current_user
            
#         # Handle both JSON and multipart data
#         data = None
#         has_files = False
        
#         if request.content_type and 'multipart/form-data' in request.content_type:
#             data = request.form.to_dict()
#             has_files = bool(request.files)
#         elif request.content_type == 'application/json':
#             data = request.json
#         else:
#             # Fallback for other content types
#             data = request.form.to_dict() if request.form else request.json
#             has_files = bool(request.files)
        
#         if not data and not has_files:
#             return error_response("No data provided for update.", status_code=400)
        
#         # Sanitize input data only if it exists
#         if data:
#             data = sanitize_input(data)
        
#         # Restrict access to only the account owner or an admin
#         if current_user.id != user.id and not getattr(current_user, "is_admin", False):
#             return error_response("Unauthorized: Only the account owner or admin can update this user.", status_code=403)

#         # Handle your existing validation logic for JSON data
#         if data:
#             # Your existing email validation
#             if 'email' in data and data['email'] != user.email:
#                 if not validate_email_format(data['email']):
#                     return error_response("Invalid email format", status_code=400)
#                 if db.session.scalar(sa.select(User).where(User.email == data['email'])):
#                     return error_response('Please use a different email address')
            
#             # Your existing phone validation  
#             if 'phone' in data and data['phone'] != user.phone:
#                 if not validate_phone_format(data['phone']):
#                     return error_response("Phone number must contain only digits (10-15 characters)", status_code=400)
#                 if db.session.scalar(sa.select(User).where(User.phone == data['phone'])):
#                     return error_response('Please use a different phone number')
            
#             # Your existing username validation
#             if 'username' in data and data['username'] != user.username:
#                 if not validate_username_format(data['username']):
#                     return error_response("Username must contain only letters, numbers, and underscores (3-30 characters)", status_code=400)
#                 if db.session.scalar(sa.select(User).where(User.username == data['username'])):
#                     return error_response('Please use a different username')

#             # Your existing password validation
#             if 'current_password' in data and not user.check_password(data['current_password']):
#                 return error_response('Current password is incorrect')

#             if 'confirm_password' in data and data['confirm_password'] != data.get('new_password'):
#                 return error_response('Confirm password does not match new password')

#             # Update user attributes with your existing logic
#             if 'name' in data:
#                 if data['name'] and not re.match(r"^[a-zA-Z\s'-]{2,100}$", data['name']):
#                     return error_response(f"Name must contain only letters, spaces, hyphens, and apostrophes (2-100 characters) {data['name']}")
#                 user.name = data['name']
            
#             if 'username' in data:
#                 user.username = data['username']
#             if 'phone' in data:
#                 user.phone = data['phone']
#             if 'email' in data:
#                 user.email = data['email']
#             if 'about_me' in data:
#                 if len(data['about_me']) > 1000:
#                     return error_response("About me section cannot exceed 1000 characters")
#                 user.about_me = data['about_me']
#             if 'avatar' in data:
#                 user.avatar = data['avatar']
#             if 'cover_image' in data:
#                 user.cover_image = data['cover_image']
#             if 'website' in data:
#                 user.website = data['website']
            
#             # Your existing DOB handling
#             if 'dob' in data:
#                 if data['dob']:
#                     try:
#                         user.dob = datetime.strptime(data['dob'], '%Y-%m-%d').date()
#                     except ValueError:
#                         return error_response("Invalid date format. Use YYYY-MM-DD")
#                 else:
#                     user.dob = None
            
#             # Your existing languages handling
#             if 'languages' in data:
#                 user.languages = []
#                 for lang_id in data['languages']:
#                     language = Language.query.get(lang_id)
#                     if language:
#                         user.languages.append(language)

#             # Your existing password update
#             if 'new_password' in data and data['new_password']:
#                 if len(data['new_password']) < 3:
#                     return error_response("New password must be at least 8 characters long")
#                 user.set_password(data['new_password'])

#         # NEW: Handle file uploads
#         if has_files and request.files:
#             # Handle avatar upload
#             if 'avatar' in request.files:
#                 avatar_file = request.files['avatar']
#                 if avatar_file and avatar_file.filename:
#                     try:
#                         # Use your existing uploader function
#                         avatar_url, error = uploader(
#                             avatar_file, 
#                             upload_subdir='users/avatars'
#                         )
#                         if error:
#                             return error_response(f"Avatar upload failed: {error}")
#                         user.avatar = avatar_url
#                     except Exception as e:
#                         return error_response(f"Avatar upload failed: {str(e)}")
            
#             # Handle cover image upload
#             if 'cover_image' in request.files:
#                 cover_file = request.files['cover_image']
#                 if cover_file and cover_file.filename:
#                     try:
#                         # Use your existing uploader function
#                         cover_url, error = uploader(
#                             cover_file, 
#                             upload_subdir='users/covers'
#                         )
#                         if error:
#                             return error_response(f"Cover image upload failed: {error}")
#                         user.cover_image = cover_url
#                     except Exception as e:
#                         return error_response(f"Cover image upload failed: {str(e)}")

#         user.updated_at = func.now()

#         # Commit changes
#         db.session.commit()
        
#         # Get updated user data
#         updated_user_data = user.get_summary()
        
#         # Your existing token refresh logic
#         email_changed = 'email' in data and data['email'] != user.email if data else False
#         phone_changed = 'phone' in data and data['phone'] != user.phone if data else False
#         username_changed = 'username' in data and data['username'] != user.username if data else False
        
#         if email_changed or phone_changed or username_changed:
#             # Generate new tokens for security
#             access_token = user.make_token(token_type='access')
#             refresh_token = user.make_token(token_type='refresh')

#             updated_user_data['access_token'] = access_token
#             updated_user_data['refresh_token'] = refresh_token

#             response = make_response(
#                 success_response(
#                     f"{user.username} updated successfully.",
#                     data=updated_user_data
#                 )
#             )

#             # Set cookies for web clients
#             response.set_cookie('access_token', access_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('access_token_cookie', access_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('refresh_token_cookie', refresh_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('refresh_token', refresh_token, httponly=True, secure=True, samesite='Strict')
            
#             return response
        
#         return success_response("User updated successfully.", data=updated_user_data)
    
#     except Exception as e:
#         print(f"Error updating user: {e}")
#         db.session.rollback()
#         return error_response(f"An error occurred while updating user: {str(e)}")

# # ++++++++++++++++

# @user_bp.route("/users/refresh-token", methods=['POST', 'GET'])
# @limiter.exempt
# @jwt_required(refresh=True, optional=True)  # Ensure the user is sending a valid refresh token
# def refresh_token():
#     try:
#         print(request.json)
#         # Get the identity of the current user (from the refresh token)
#         # current_user = get_jwt_identity()
#         user = current_user

#         # Ensure the current user is valid
#         if user:
#             # Create a new access token
#             new_access_token = user.make_token(token_type='access')

#             # Create response object
#             response = make_response(success_response(
#                 "Token refreshed successfully",
#                 data={
#                     "access_token": new_access_token,
#                     "redirect": "url_for('showcase.index')"
#                 }
#             ))

#             # Set cookies for web clients
#             response.set_cookie('access_token_cookie', new_access_token, httponly=True, secure=True, samesite='Strict')

#             return response

#         # If user not found or authentication failed
#         return error_response("User not found.")

#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"Error refreshing token: {str(e)}")

# @user_bp.route("/users/signout", methods=['GET', 'POST'])
# @jwt_required()
# @limiter.exempt
# def signout():
#     try:
#         # Get the JWT token from the current request
#         token = get_jwt()
#         # Respond to the client (success response with a redirect or message)
#         data = {
#             "access_token": None,
#             "refresh_token": None,
#             "redirect": "/signin"
#             }
        
#         # Create a response object
#         response = make_response(
#             success_response("Sign out successful.", data=data)
#         )
#         # Remove the cookies
#         response.delete_cookie('access_token')
#         response.delete_cookie('refresh_token')
        
#         # Add the token to a blacklist (using the token's jti)
#         from web.extensions import redis as r
#         r.sadd("blacklist", token['jti'])

#         # Mark the user as offline in the database (optional)
#         current_user.online = False
#         db.session.commit()

#         return response

#     except Exception as e:
#         return error_response(f'Error signing out: {str(e)}')

# @user_bp.route('/users/change-password', methods=['PUT'])
# @limiter.exempt
# @jwt_required()
# def change_password():
#     """Allow authenticated users to change their password."""
#     try:
#         if not get_jwt_identity():
#             return error_response("You are not authenticated. sign-in first", data={"redirect": url_for('apis.signin')})

#         data = request.json
        
#         try:
#             validate(instance=data, schema=change_password_schema)
#         except ValidationError as e:
#             # return error_response(f"Validation error: {e.message}")
#             return error_response(friendly_error(e))
        
#         current_password = data.get('current_password')
#         new_password = data.get('new_password')
#         confirm_password = data.get('confirm_password')

#         if not all([current_password, new_password, confirm_password]):
#             return error_response("All fields are required.", status_code=400)

#         if new_password != confirm_password:
#             return error_response("New password and confirmation do not match.", status_code=400)

#         if not current_user.check_password(current_password):
#             return error_response("Current password is incorrect.", status_code=403)

#         current_user.set_password(new_password)
#         db.session.commit()

#         return success_response("Password changed successfully.")

#     except Exception as e:
#         return error_response(f"Unexpected error: {str(e)}", status_code=500)

# # v2
# @user_bp.route("/users/recover-password", methods=['POST'])
# @jwt_required(optional=True)
# @expects_json(recover_password_schema)
# @limiter.limit("15 per minute")
# def recover_password():
#     """
#     Initiate password recovery process with client callback support.
    
#     Expected payload:
#     {
#         "username": "user@example.com",
#         "rememberFor30Days": false,
#         "callback_url": "https://your-frontend.com/auth/verify-recovery"
#     }
    
#     Headers (optional):
#     - X-Callback-URL: Alternative way to specify callback URL
#     - Origin: Will be used as fallback for callback URL construction
#     """
#     try:
#         # Check authentication status
#         current_user_identity = get_jwt_identity()
#         if current_user_identity:
#             logger.info(f"Authenticated user {current_user_identity} attempted password recovery")
#             return error_response(
#                 "You are already signed in. Please sign out first to recover a different account's password.",
#                 data={"redirect": url_for('showcase.index')},
#                 status_code=400
#             )

#         # Get and validate request data
#         data = request.get_json()
#         username = data['username'].strip()
#         remember_preference = data.get('rememberFor30Days', False)
        
#         # Get callback URL from multiple sources with priority
#         # callback_url = (
#         #     data.get('callback_url') or 
#         #     request.headers.get('X-Callback-URL') or
#         #     self._construct_default_callback_url()
#         # )
        
#         callback_url = (
#             data.get('callback_url')
#             or request.headers.get('X-Callback-URL')
#             or _construct_default_callback_url()
#         )

#         if not username:
#             return error_response('Username cannot be empty.', status_code=400)

#         # Validate callback URL
#         if callback_url and not _is_valid_callback_url(callback_url):
#             return error_response('Invalid callback URL provided.', status_code=400)

#         # Rate limiting check
#         client_ip = get_remote_address()
#         attempts, allowed = redis_service.increment_rate_limit(
#             f"{client_ip}:{username}", 
#             window=300, 
#             limit=5
#         )
        
#         if not allowed:
#             logger.warning(f"Rate limit exceeded for recovery attempt: {client_ip}:{username}")
#             return error_response(
#                 'Too many recovery attempts. Please try again in 5 minutes.',
#                 status_code=429
#             )

#         # Find user by identifier
#         user = User.get_user(username)
        
#         if not user:
#             # Security: Always return success to prevent user enumeration
#             logger.warning(f"Password recovery attempted for non-existent user: {username}")
#             return success_response(
#                 'If an account exists with that identifier, recovery instructions have been sent.',
#                 data={"message": "If an account exists with that identifier, recovery instructions have been sent."}
#                 # data={"message": "Please check your email for recovery instructions."}
#             )

#         # Check user account status
#         if hasattr(user, 'is_active') and not user.is_active:
#             logger.warning(f"Password recovery attempted for inactive user: {user.id}")
#             return error_response('Account is inactive. Please contact support.', status_code=400)

#         # Generate secure verification code
#         verification_code = generate_secure_code()
        
#         # Generate verification codes (separate for email and SMS)
#         email_verification_code = generate_secure_code(6)
#         sms_verification_code = generate_secure_code(6)
        
#         # Generate secure reset token
#         recover_token = user.make_token(token_type="recover_password")
        
#         # Construct recovery link
#         if callback_url:
#             # Use client-specified callback URL
#             recovery_link = f"{callback_url.rstrip('/')}?token={recover_token}"
#         else:
#             # Fallback to backend route (for direct API usage)
#             recovery_link = url_for('users.process_token', token=recover_token, _external=True)
        
#         # # print(recover_token, recovery_link)
#         # Store recovery data in Redis
#         recovery_data = {
#             'verification_code': verification_code or email_verification_code,
#             'user_id': user.id,
#             'username': username,
#             'remember_preference': remember_preference,
#             'client_ip': client_ip,
#             'user_agent': request.headers.get('User-Agent', 'Unknown'),
#             'callback_url': callback_url,
#             'recovery_link': recovery_link,
#             'token': recover_token
#         }
        
#         if not redis_service.set_recovery_data(
#             user.id, 
#             recovery_data, 
#             current_app.config['PASSWORD_RECOVERY_CODE_EXPIRY']
#         ):
#             logger.error(f"Failed to store recovery data for user {user.id}")
#             return error_response(
#                 'Unable to process recovery request. Please try again.',
#                 status_code=500
#             )
        
#         # Prepare user object for email template
#         user.verification_code = verification_code
#         user.remember_preference = remember_preference
#         user.recovery_link = recovery_link
#         user.recovery_token = recover_token
#         user.client_ip = client_ip
#         user.user_agent = request.headers.get('User-Agent', 'Unknown')
        
#         # # Send recovery email
#         # try:
            
#         #     email_sent = emailer.recover_password_email(user)
#         #     if not email_sent:
#         #         logger.error(f"Failed to send recovery email to user <{user.email, user.id, email_sent}>")
#         #         return error_response(
#         #             'Unable to send recovery email. Please try again later.',
#         #             status_code=500
#         #         )
                
#         # except Exception as email_error:
#         #     traceback.print_exc()
#         #     logger.error(f"Email sending error for user {user.id}: {str(email_error)}")
#         #     return error_response(
#         #         'Unable to send recovery email. Please try again later.',
#         #         status_code=500
#         #     )
        
#         # Send recovery via email and SMS
#         email_sent = False
#         sms_sent = False
        
#         try:
#             # Send email with verification code
#             email_sent = emailer.recover_password_email(user)
#             if not email_sent:
#                 logger.error(f"Failed to send recovery email to user {user.id}")
#         except Exception as email_error:
#             traceback.print_exc()
#             logger.error(f"Email sending error for user {user.id}: {str(email_error)}")
        
#         # Send SMS if phone number available
#         if user.phone:
#             try:
#                 sms_sent = send_password_reset_sms(user.phone, sms_verification_code)
#                 if not sms_sent:
#                     logger.warning(f"Failed to send recovery SMS to {user.phone}")
#             except Exception as sms_error:
#                 traceback.print_exc()
#                 logger.error(f"SMS sending error for user {user.id}: {str(sms_error)}")
        
#         # Check if at least one method succeeded
#         if not email_sent and not sms_sent:
#             redis_service.delete_recovery_data(user.id)
#             return error_response(
#                 'Unable to send recovery codes. Please try again later.',
#                 status_code=500
#             )
        
#         # Prepare response
#         response_data = {
#             'token': recover_token,
#             'recovery_link': recovery_link,
#             'expires_in': '1 hour',
#             'next_step': 'Check your email for the verification code and recovery link',
#             'callback_url': callback_url
#         }
        
#         logger.info(f"Password recovery initiated for user {user.id} via {username}")
        
#         return success_response(
#             'Recovery instructions have been sent to your email. Please check your inbox.',
#             data=response_data
#         )

#     except ValidationError as ve:
#         logger.warning(f"Invalid recovery request: {str(ve)}")
#         return error_response(
#             'Invalid request format. Please check your input.',
#             status_code=400
#         )
    
#     except Exception as e:
#         logger.error(f"Password recovery error: {str(e)}")
#         traceback.print_exc()
#         return error_response(
#             'An unexpected error occurred. Please try again later.',
#             status_code=500
#         )

# @user_bp.route("/users/verify-recovery-code", methods=['POST'])
# @jwt_required(optional=True)
# @expects_json(process_token_schema)
# @limiter.limit("10 per minute")
# def verify_recovery_code():
#     """
#     Verify recovery code and optionally complete password reset.
    
#     Expected payload:
#     {
#         "token": "recovery_token",
#         "verification_code": "ABC12",
#         "new_password": "optional_new_password",
#         "confirm_password": "optional_confirmation"
#     }
#     """
#     try:
#         data = request.get_json()
#         token = data['token']
#         verification_code = data.get('verification_code', '').upper()
#         new_password = data.get('new_password')
#         confirm_password = data.get('confirm_password')

#         # Validate token
#         valid_token = User.check_token(token)
#         if not valid_token or valid_token.get("token_type") != 'recover_password':
#             return error_response('Invalid or expired token.', status_code=400)

#         # Find user
#         email = valid_token.get('email')
#         user = User.get_user(email)
#         if not user:
#             return error_response('User not found.', status_code=404)

#         # Get recovery data from Redis
#         recovery_data = redis_service.get_recovery_data(user.id)
#         if not recovery_data:
#             return error_response(
#                 'Recovery session expired. Please start the recovery process again.',
#                 status_code=400
#             )

#         # Verify code
#         if not verification_code:
#             return error_response('Verification code is required.', status_code=400)

#         stored_code = recovery_data.get('verification_code')
#         if stored_code != verification_code:
#             logger.warning(f"Invalid recovery code attempt for user {user.id}")
#             # return error_response(f'Invalid verification code. {stored_code, verification_code}', status_code=400)
#             return error_response(f'Invalid verification code.', status_code=400)

#         # If passwords provided, complete the reset
#         if new_password and confirm_password:
#             if new_password != confirm_password:
#                 return error_response('Passwords do not match.', status_code=400)
            
#             # Update password
#             user.set_password(new_password)
#             user.save()
            
#             # Clean up recovery data
#             redis_service.delete_recovery_data(user.id)
            
#             logger.info(f"Password successfully reset for user {user.id}")
            
#             return success_response(
#                 'Password has been successfully reset. You can now sign in with your new password.',
#                 data={"redirect": url_for('auth.signin')}
#             )
        
#         # Just verification, return success for next step
#         return success_response(
#             'Verification code confirmed. You can now set your new password.',
#             data={
#                 "verified": True,
#                 "token": token,
#                 "next_step": "Set your new password"
#             }
#         )

#     except Exception as e:
#         logger.error(f"Recovery verification error: {str(e)}")
#         traceback.print_exc()
#         return error_response(
#             'An error occurred during verification. Please try again.',
#             status_code=500
#         )

# @user_bp.route("/users/complete-password-reset", methods=['POST'])
# @jwt_required(optional=True)
# @expects_json(complete_password_reset_schema)
# @limiter.limit("10 per minute")
# def complete_password_reset():
#     """Complete password reset after code verification."""
#     try:
#         data = request.get_json()
#         token = data['token']
#         verification_code = data['verification_code'].upper()
#         new_password = data['new_password']
#         confirm_password = data['confirm_password']

#         # Validation
#         if not all([token, verification_code, new_password, confirm_password]):
#             return error_response('All fields are required.', status_code=400)

#         # Password confirmation check
#         if new_password != confirm_password:
#             return error_response('Passwords do not match.', status_code=400)

#         # Validate token
#         valid_token = User.check_token(token)
#         if not valid_token or valid_token.get("token_type") != 'recover_password':
#             return error_response('Invalid or expired token.', status_code=400)

#         # Find user
#         email = valid_token.get('email')
#         user = User.query.filter_by(email=email).first()
#         if not user:
#             return error_response('User not found.', status_code=404)

#         # Get and verify recovery data
#         recovery_data = redis_service.get_recovery_data(user.id)
#         if not recovery_data:
#             return error_response(
#                 'Recovery session expired. Please start over.',
#                 status_code=400
#             )

#         if recovery_data.get('verification_code') != verification_code:
#             return error_response('Invalid verification code.', status_code=400)

#         # Update password
#         user.set_password(new_password)
#         db.session.commit()
        
#         # Clean up
#         redis_service.delete_recovery_data(user.id)
        
#         logger.info(f"Password reset completed for user {user.id}")
        

#         return success_response(
#             'Password successfully reset. You can now sign in with your new password.',
#             data={"redirect": "/auth/signin"}
#         )

#     except Exception as e:
#         logger.error(f"Password reset completion error: {str(e)}")
#         traceback.print_exc()
#         return error_response(
#             'Failed to reset password. Please try again.',
#             status_code=500
#         )

# # # Unified route to handle all token-related actions (reset password, email verification, etc.)
# @user_bp.route("/users/process-token/<token>", methods=['GET', 'POST'])
# @jwt_required(optional=True)
# def process_token(token: str = None):
#     try:
#         # Ensure the token is provided
#         if not token:
#             return error_response('Invalid request. Token is missing.')

#         # Gather and validate incoming data against the JSON schema
#         data = request.json if request.is_json else {}
        
#         # Include the token from the URL in the data if not present
#         if 'token' not in data:
#             data['token'] = token

#         # Validate the incoming data against the schema
#         try:
#             validate(instance=data, schema=validTokenSchema)
#         except ValidationError as e:
#             return error_response(friendly_error(e))

#         # Validate the token
#         valid_token = User.check_token(data['token'])
#         if not valid_token:
#             return error_response('Invalid or expired token.')

#         # Determine the type of token
#         token_type = valid_token["token_type"]

#         # Handle token types
#         email = valid_token.get('email')
#         user = User.query.filter_by(email=email).first()
#         if not user:
#             return error_response(f'User not found with this email address: {email}')

#         if token_type == 'reset_password':
#             verification_code = data.get('verification_code')
#             if not verification_code:
#                 return error_response('Verification code is required.', status_code=400)

#             # Validate the verification code from the session using the email as the key
#             stored_code = session.get(email)
#             if stored_code != verification_code:
#                 return error_response('Invalid verification code.', status_code=403)

#             # Optionally clear the verification code from the session after use
#             session.pop(email, None)

#             return handle_reset_password(user, data)

#         elif token_type == 'verify_email':
#             return handle_verify_email(user)

#         # If the token type is unknown, return an error
#         return error_response('Unexpected error with token type.')

#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'An error occurred: {str(e)}')


# # ========================== VERIFICATION AUTH ====================

# @user_bp.route("/users/initiate-signup", methods=['POST'])
# @csrf.exempt
# # @limiter.limit("10 per hour")
# @limiter.exempt
# @jwt_required(optional=True)
# @enhanced_validation(signup_schema)
# def initiate_signup():
#     """
#     Step 1: Validate user data and send verification codes
#     Does NOT create user in database yet
#     """
#     try:
#         user_identity = get_jwt_identity()
#         if user_identity:
#             return error_response("You're already signed in. Logout first to create new accounts.")
        
#         if request.content_type != 'application/json':
#             return error_response("Content-Type must be application/json")
        
#         data = getattr(request, 'validated_json', request.get_json())
        
#         # print(data)
        
#         if not data: 
#             return error_response("Invalid JSON data.")

#         # Check for existing user details
#         existing_username = db.session.scalar(sa.select(User).where(User.username == data['username']))
#         if existing_username:
#             return error_response("This username is already taken. Please choose a different one.")

#         existing_email = db.session.scalar(sa.select(User).where(User.email == data['email']))
#         if existing_email:
#             if existing_email.oauth_providers and not existing_email.password:
#                 return error_response("An account with this email exists via social login. Please sign in with your social account first.")
#             return error_response("An account with this email address already exists.")

#         existing_phone = db.session.scalar(sa.select(User).where(User.phone == data['phone']))
#         if existing_phone:
#             return error_response("This phone number is already registered.")

#         # Generate verification codes
#         email_code = generate_secure_code(5)
#         phone_code = generate_secure_code(5)
        
#         # Generate temporary token for this signup session
#         signup_token = secrets.token_urlsafe(32)
        
#         # Store signup data in Redis (expires in 10 minutes)
#         signup_data = {
#             'username': data['username'],
#             'email': data['email'],
#             'phone': data['phone'],
#             'name': data.get('name', ''),
#             'password': data['password'],  # Store hashed in production
#             'email_code': email_code,
#             'phone_code': phone_code,
#             'ip': user_ip(),
#             'created_at': datetime.now(timezone.utc).isoformat()
#         }
        
#         redis_key = f'signup_pending:{signup_token}'
#         redis_clients.setex(redis_key, 600, json.dumps(signup_data))  # 10 min expiry
        
#         # Create temporary user object for email template
#         temp_user = type('TempUser', (), {
#             'email': data['email'],
#             'phone': data['phone'],
#             'name': data.get('name', data['username']),
#             'username': data['username'],
#             'email_verification_code': email_code,
#             'phone_verification_code': phone_code
#         })()
        
#         print(email_code, phone_code)
        
#         # Send verification emails/SMS
#         try:
#             # Send email with verification code
#             email_sent = emailer.send_verification_code_email(temp_user)
#             if not email_sent:
#                 logger.error(f"Failed to send verification email to {data['email']}")
#                 return error_response("Unable to send verification email. Please try again.")
            
#             # Send SMS with verification code (implement your SMS service)
#             sms_sent = send_verification_sms(data['phone'], phone_code)
#             if not sms_sent:
#                 logger.warning(f"Failed to send verification SMS to {data['phone']}")
#                 # Continue anyway - user can use email code
                
#         except Exception as email_error:
#             traceback.print_exc()
#             logger.error(f"Verification sending error: {str(email_error)}")
#             # Clean up Redis data
#             redis_clients.delete(redis_key)
#             return error_response("Unable to send verification codes. Please try again.")
        
#         response_data = {
#             'token': signup_token,
#             'email': data['email'],
#             'phone': data['phone'],
#             'expires_in': '10 minutes',
#             'next_step': 'Verify the codes sent to your email and phone'
#         }
        
#         logger.info(f"Signup initiated for {data['email']}")
        
#         return success_response(
#             "Verification codes sent! Please check your email and phone.",
#             data=response_data
#         )

#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         return error_response(str(e))


# @user_bp.route("/users/verify-signup", methods=['POST'])
# @csrf.exempt
# @limiter.limit("500 per minute")
# @jwt_required(optional=True)
# def verify_signup():
#     """
#     Step 2: Verify codes and create user account
#     At least one of email or phone must be verified
#     """
#     try:
#         user_identity = get_jwt_identity()
#         if user_identity:
#             return error_response("You're already signed in.")
        
#         data = request.get_json()
#         if not data:
#             return error_response("Invalid JSON data.")
        
#         token = data.get('token')
#         email_code = data.get('email_code', '').strip().upper()
#         phone_code = data.get('phone_code', '').strip().upper()
        
#         if not token:
#             return error_response("Verification token is required.")

#         # If both email and phone are missing, reject
#         if not email_code and not phone_code:
#             return error_response("At least one of email or phone verification code is required.")
        
#         # Rate limiting check
#         client_ip = get_remote_address()
#         attempts, allowed = redis_service.increment_rate_limit(
#             f"verify_signup:{client_ip}", 
#             window=300, 
#             limit=10
#         )
        
#         if not allowed:
#             return error_response("Too many verification attempts. Please try again later.", status_code=429)
        
#         # Get signup data from Redis
#         redis_key = f'signup_pending:{token}'
#         signup_data_str = redis_clients.get(redis_key)
        
#         if not signup_data_str:
#             return error_response("Verification session expired. Please sign up again.", status_code=400)
        
#         if isinstance(signup_data_str, bytes):
#             signup_data_str = signup_data_str.decode('utf-8')
        
#         signup_data = json.loads(signup_data_str)

#         # Verification flags
#         email_verified = False
#         phone_verified = False
        
#         # Verify email if provided
#         if email_code:
#             if signup_data['email_code'] != email_code:
#                 return error_response("Invalid email verification code.", status_code=400)
#             email_verified = True
        
#         # Verify phone if provided
#         if phone_code:
#             if signup_data['phone_code'] != phone_code:
#                 return error_response("Invalid phone verification code.", status_code=400)
#             phone_verified = True
        
#         # If neither verified successfully (should not happen)
#         if not (email_verified or phone_verified):
#             return error_response("At least one verification code must be correct.", status_code=400)
        
#         # Create user
#         role = get_or_create(db.session, Role, {'name': "user"}, name="user")[0]
        
#         try:
#             user = User(
#                 username=signup_data['username'],
#                 email=signup_data['email'],
#                 phone=signup_data['phone'],
#                 name=signup_data.get('name', ''),
#                 ip=signup_data['ip'],
#                 isvalid_email=email_verified,
#                 isvalid_phone=phone_verified,
#             )
#             user.roles.append(role)
#             user.set_password(signup_data['password'])
#             db.session.add(user)
#             db.session.flush()
#             db.session.commit()
            
#             # Clean up Redis
#             redis_clients.delete(redis_key)
            
#             # Send welcome email (if email verified)
#             if email_verified:
#                 try:
#                     emailer.welcome_email(user)
#                 except Exception as e:
#                     logger.error(f"Failed to send welcome email: {e}")
            
#             response_data = user.get_summary()
#             response_data.update({"redirect": "/auth/signin"})
            
#             logger.info(f"User {user.username} successfully created after verification")
            
#             return success_response(
#                 "Account created successfully! You can now sign in.",
#                 data=response_data
#             )
            
#         except sa.exc.IntegrityError as e:
#             db.session.rollback()
#             redis_clients.delete(redis_key)
#             logger.error(f"IntegrityError during user creation: {str(e)}")
#             return error_response("This account information is already in use.")
    
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         return error_response(f"Verification failed: {str(e)}")


# @user_bp.route("/users/resend-verification", methods=['POST'])
# @csrf.exempt
# @limiter.limit("5 per hour")
# @jwt_required(optional=True)
# def resend_verification():
#     """
#     Resend verification code for email or phone
#     """
#     try:
#         data = request.get_json()
#         if not data:
#             return error_response("Invalid JSON data.")
        
#         token = data.get('token')
#         resend_type = data.get('type')  # 'email' or 'phone'
        
#         if not token or resend_type not in ['email', 'phone']:
#             return error_response("Invalid request parameters.")
        
#         # Get signup data from Redis
#         redis_key = f'signup_pending:{token}'
#         signup_data_str = redis_clients.get(redis_key)
        
#         if not signup_data_str:
#             return error_response("Verification session expired. Please sign up again.", status_code=400)
        
#         if isinstance(signup_data_str, bytes):
#             signup_data_str = signup_data_str.decode('utf-8')
        
#         signup_data = json.loads(signup_data_str)
        
#         # Generate new code
#         new_code = generate_secure_code(5)
        
#         # Update the code in Redis
#         if resend_type == 'email':
#             signup_data['email_code'] = new_code
            
#             # Create temp user for email
#             temp_user = type('TempUser', (), {
#                 'email': signup_data['email'],
#                 'name': signup_data.get('name', signup_data['username']),
#                 'email_verification_code': new_code
#             })()
            
#             # Resend email
#             email_sent = emailer.send_verification_code_email(temp_user)
#             if not email_sent:
#                 return error_response("Failed to send verification email.")
                
#         else:  # phone
#             signup_data['phone_code'] = new_code
            
#             # Resend SMS
#             sms_sent = send_verification_sms(signup_data['phone'], new_code)
#             if not sms_sent:
#                 return error_response("Failed to send verification SMS.")
        
#         # Update Redis with new code (extend expiry)
#         redis_clients.setex(redis_key, 600, json.dumps(signup_data))
        
#         logger.info(f"Verification code resent for {resend_type}: {signup_data.get(resend_type)}")
        
#         return success_response(f"New {resend_type} verification code sent successfully.")
    
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"Failed to resend code: {str(e)}")


# # v3
# @user_bp.route('/users', methods=['GET'])
# @user_bp.route('/users/<identifier>', methods=['GET'])
# @jwt_required(optional=True)
# @limiter.exempt
# def get_users(identifier=None):
#     try:
#         # Pagination for all users
#         if identifier is None:
#             page = request.args.get('page', 1, type=int)
#             page_size = request.args.get('page_size', 5, type=int)

#             paginated_users = User.query.order_by(desc(User.created_at)).paginate(page=page, per_page=page_size)
#             data = PageSerializer(pagination_obj=paginated_users, resource_name="users").get_data()
#             return success_response("Users fetched successfully", data=data)

#         # First try to find as user
#         user = None
#         if identifier.isdigit():
#             user = User.query.get(int(identifier))
#         else:
#             user = User.query.filter_by(username=identifier).first()

#         # If not found as user, try to find as page
#         page = None
#         if not user:
#             page = Page.query.filter_by(username=identifier).first()

#         # If neither found, return 404
#         if not user and not page:
#             return error_response("Profile/Page not found.", status_code=404)

#         # Determine the profile entity
#         profile = user if user else page

#         # Public data common to both users and pages
#         public_data = { 
#             "id": profile.id,
#             "username": profile.username,
#             "name": profile.name,
#             "avatar": profile.avatar,
#             "cover_image": profile.cover_image,
#             "about_me": profile.about_me,
#             "website": profile.website,
#             "created_at": profile.created_at.isoformat(),
#             "categories": [{"id": c.id, "name": c.name, "slug": c.slug} for c in profile.categories],
#             "business_hours": profile.business_hours,
#             "type": "user" if user else "page",
#             "addresses": [address.get_summary() for address in profile.addresses],
#             "is_following": current_user in user.followers if current_user and user else False,
#             "is_own_profile": current_user == user if current_user else False,
#         }
        
#         # Add page-specific fields
#         if page:
#             public_data["slug"] = page.slug
        
#         # Add stats to the main data object
#         public_data["stats"] = {
#             "products_count": profile.products.count(),
#             "followers_count": profile.followers.count(),
#             "rating": profile.get_average_rating()
#         }
        
#         # Check if current user is following this profile
#         # public_data["is_following"] = False
#         # if current_user:
#         #     # Don't allow users to follow themselves
#         #     if user and current_user.id != user.id:
#         #         public_data["is_following"] = current_user in user.followers
#         #     elif page and current_user.id != page.owner_id:
#         #         public_data["is_following"] = current_user in page.followers
        
#         # Add private info only for authorized owners/admins
#         if current_user and hasattr(current_user, 'roles'):
#             is_owner = False
#             if user:
#                 is_owner = (str(current_user.id) == str(user.id) or 
#                           current_user.email == user.email or 
#                           current_user.username == user.username)
#             elif page:
#                 is_owner = str(current_user.id) == str(page.owner_id)

#             is_admin = any(role.name in ["admin", "dev", "user"] for role in current_user.roles)
            
#             if is_owner or is_admin:
#                 private_data = {
#                     "email": profile.email if hasattr(profile, 'email') else None,
#                     "phone": profile.phone,
#                     "address": profile.address if hasattr(profile, 'address') else None,
#                 }
#                 public_data.update(private_data)

#         return success_response("Profile fetched successfully.", data=public_data)

#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"An error occurred: {str(e)}", status_code=500)


# @user_bp.route('/users/current', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_current_user():
#     try:
#         user = User.get_user(current_user.id)
#         if not user:
#             return error_response("User not found.", status_code=404)

#         data = user.get_summary(include_products=True, include_roles=True)
#         return success_response("Current user fetched successfully.", data=data)

#     except Exception as e:
#         return error_response(f"An error occurred: {str(e)}", status_code=500)


# # # Separate route for password changes (recommended)
# @user_bp.route('/users/<user_id>', methods=['DELETE'])
# @jwt_required()
# @access_required('admin', 'editor', strict=False)  # Specify required roles
# def delete_user(user_id=None):
#     try:
#         # return current_user.get_roles()
#         if user_id is not None:
#             # Check if the user_id is an integer
#             if user_id.isdigit():
#                 # Query by user ID
#                 user = User.query.get(int(user_id))
#             else:
#                 # Otherwise, treat it as a username and query by username
#                 user = User.query.filter_by(username=user_id).first()
                
#             if not user:
#                 return error_response("User not found.", status_code=404)
            
#             # Check if the current user is an admin or the user to be deleted
#             if current_user.is_admin or current_user.id == user.id:
#                 # Delete the user
#                 db.session.delete(user)
#                 db.session.commit()
#                 return success_response("User deleted successfully.")
#             else:
#                 return error_response("You do not have permission to delete this user.", status_code=403)
        
#         return error_response(f"user cannot be none")
    
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"{str(e)}")
    

# # NEW TODAY - 7/13/2025
# @user_bp.route('/users/<string:user_id>/follow', methods=['POST'])
# @jwt_required()
# @limiter.exempt
# def follow_user(user_id):
#     try:
#         # current_user_id = get_jwt_identity()
#         user_to_follow = User.query.get(user_id)
        
#         if not user_to_follow:
#             return error_response("User not found", 404)
        
#         # Ensure user is not trying to follow themselves
#         if current_user == user_to_follow:
#             return error_response("Cannot follow yourself", 400)
        
#         # Check if already following
#         if current_user in user_to_follow.followers:
#             return success_response("Already following", data={"following": True})
        
#         # Add to followers
#         user_to_follow.followers.append(current_user)
#         db.session.commit()
        
#         return success_response("User followed", data={
#             "following": True,
#             "followers_count": user_to_follow.followers.count()
#         })
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"{str(e)}")
    

# @user_bp.route('/users/<string:user_id>/follow', methods=['DELETE'])
# @jwt_required()
# @limiter.exempt
# def unfollow_user(user_id):
#     try:
#         # current_user_id = get_jwt_identity()
#         user_to_unfollow = User.query.get(user_id)
        
#         if not user_to_unfollow:
#             return error_response("User not found", 404)
        
#         # Remove from followers if exists
#         if current_user in user_to_unfollow.followers:
#             user_to_unfollow.followers.remove(current_user)
#             db.session.commit()
        
#         return success_response("User unfollowed", data={
#             "following": False,
#             "followers_count": user_to_unfollow.followers.count()
#         })
    
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"{str(e)}")



# # v2
# from datetime import datetime, timedelta, timezone
# import re, json, secrets, requests, sqlalchemy as sa, traceback
# # from sqlalchemy.exc import IntegrityError, SQLAlchemyError
# from requests.exceptions import ConnectionError, Timeout, RequestException
# from urllib.parse import urlencode
# # from flask_jwt_extended import jwt_optional, get_jwt_claims // deprecated
# from flask_jwt_extended import get_jwt, jwt_required, get_jwt_identity, current_user  # Instead of get_jwt_claims
# from jsonschema import validate, ValidationError
# from sqlalchemy import desc, func
# from flask import (
#     current_app, make_response, redirect, session, render_template, 
#     url_for, request
# )

# from web.apis.models.languages import Language
# from web.apis.models.pages import Page
# from web.apis.utils.get_or_create import get_or_create
# from web.apis.utils.decorators import access_required
# from web.apis.utils.uploader import uploader
# from web.apis.utils.users.email import handle_verify_email

# from web.apis.utils.users.helpers import (
#     _construct_default_callback_url, _is_valid_callback_url, generate_secure_code, 
#     handle_reset_password
# )
# # from web.apis.utils.users.sms_service import send_password_reset_sms, send_verification_sms # brevo
# from web.apis.utils.users.termii_msg_service import send_password_reset_sms, send_verification_sms # termii
# from web.extensions import db, csrf, fake, limiter
# from web.apis.utils.helpers import user_ip
# from web.apis.models.roles import Role
# from web.apis.models.users import User
# from web.apis.utils.serializers import (
#     PageSerializer, error_response, success_response
# )

# from web.apis.schemas.user import (
#     enhanced_validation, friendly_error, sanitize_input, signin_schema, signup_schema, request_schema, recover_password_schema, 
#     process_token_schema, complete_password_reset_schema, validTokenSchema, change_password_schema, validate_email_format, 
#     validate_phone_format, validate_username_format
# )

# from flask_jwt_extended import get_jwt_identity, jwt_required
# from flask import make_response
# from flask_limiter.util import get_remote_address

# from web.apis.utils.users import email as emailer
# from web.apis.utils.redis_service import redis_service

# from web.apis.utils.oauth_providers import get_oauth2providers
# from web.extensions import redis as redis_clients, logger
# from web.apis import api_bp as user_bp

# from flask_expects_json import expects_json
# from jsonschema import ValidationError
# import traceback


# # Requests form route
# @user_bp.route('/users/message', methods=['POST'])
# @csrf.exempt
# def send_message():
#     try:
        
#         data = request.get_json()
        
#         name = data.get('name')
#         email = data.get('email')
#         phone = data.get('phone')
#         details = data.get('details')
#         concern = data.get('concern')
#         budget = int(data.get('budget', 0))

#         # Validate email and request content
#         if not email or not phone or not details:
#             return error_response('Email, Phone & Details  Are Required')

#         # Validate the data against the schema
#         try:
#             validate(instance=data, schema=request_schema)
#         except ValidationError as e:
#             return error_response(e.message)
        
#         # Prepare email content for support
#         subject = "[Incoming Requests ] from {}".format(email)
#         text_body = f"From: {email} (Phone: {phone})\n\nDetails:\n{details}"
        
#         context = {
#             "name":name,
#             "email":email, 
#             "phone":phone, 
#             "budget":budget, 
#             "concern":concern,
#             "details":details,
#         }
        
#         html_body = render_template('email/requests.html', **context)

#         # Send email to support team
#         emailer.send_email(
#             subject=subject,
#             # sender=email, // can be omitted if 'DEFAULT_MAIL_SENDER' is configured
#             recipients=[current_app.config['MAIL_USERNAME'], "chrisjsmez@gmail.com"],  # The contact email for receiving messages
#             text_body=text_body,
#             html_body=html_body
#         )

#         return success_response(f'Your Request has been submitted successfully. Thank you!')
    
#     except ConnectionError:
#             traceback.print_exc()
#             return error_response("No internet connection. pls check your network and try again.")

#     except Timeout:
#         traceback.format_exc()
#         return error_response("The request timed out. Please try again later.")

#     except RequestException as e:
#         traceback.print_exc()
#         return error_response(f"error: {str(e)}")
    
#     except Exception as e:
#         traceback.format_exc()
#         return error_response(str(e))

# # Updated route handlers with proper validation order and additional checks

# # Enhanced signup with social account merging
# @user_bp.route("/users/signup", methods=['POST'])
# @csrf.exempt
# @limiter.exempt
# @jwt_required(optional=True)
# @enhanced_validation(signup_schema)
# def signup():
#     try:
#         user_identity = get_jwt_identity()
#         if user_identity:
#             return error_response("You're already signed in. Logout first to create new accounts.")
        
#         if request.content_type != 'application/json':
#             return error_response("Content-Type must be application/json")
        
#         data = getattr(request, 'validated_json', request.get_json())
#         if not data:
#             return error_response("Invalid JSON data.")

#         # Check for existing user details
#         existing_username = db.session.scalar(sa.select(User).where(User.username == data['username']))
#         if existing_username:
#             return error_response("This username is already taken. Please choose a different one.")

#         existing_email = db.session.scalar(sa.select(User).where(User.email == data['email']))
#         if existing_email:
#             # Check if this is a social-only account that can be merged
#             if existing_email.oauth_providers and not existing_email.password:
#                 return error_response("An account with this email exists via social login. Please sign in with your social account first, then set a password.")
#             return error_response("An account with this email address already exists. Try logging in instead if it's yours.")

#         existing_phone = db.session.scalar(sa.select(User).where(User.phone == data['phone']))
#         if existing_phone:
#             return error_response("This phone number is already registered, you probably should try logging in instead instead.")

#         # admin-only
#         role = get_or_create(db.session, Role, {'name': "user"}, name="user")[0]

#         try:
#             user = User(
#                 username=data['username'],
#                 email=data['email'],
#                 phone=data['phone'],
#                 name=data.get('name', ''),
#                 ip=user_ip()
#             )
#             user.roles.append(role)
#             user.set_password(data['password'])
#             db.session.add(user)
#             db.session.flush()
#             db.session.commit()

#             # Send welcome email & # Send verification email
#             try:
#                 emailer.verify_email(user)

#                 if user.phone:
#                     try:
#                         # generate a short verification code and send via the imported function
#                         sms_code = generate_secure_code(5)
#                         send_verification_sms(user.phone, sms_code)
#                     except Exception as sms_err:
#                         print(f"Failed to send verification SMS: {sms_err}")

#                 emailer.welcome_email(user)
                
#             except Exception as e:
#                 print(f"Failed to send welcome email: {e}")

#             response_data = user.get_summary()
#             response_data.update({"redirect": "./auth/signin"})

#             return success_response("Sign up successful.", data=response_data)

#         except sa.exc.IntegrityError as e:
#             db.session.rollback()
#             print(f"IntegrityError: {str(e)}")
#             return error_response("This username, email, or phone number is already taken.")
    
#     except Exception as e:
#         db.session.rollback()
#         error_message = traceback.format_exc()
#         print(error_message)
#         return error_response(str(e))

# @user_bp.route("/users/signin", methods=['POST'])
# @csrf.exempt
# @limiter.limit("10 per minute")
# @jwt_required(optional=True)
# @enhanced_validation(signin_schema)  # Use the enhanced validation decorator
# def signin():
#     try:
#         if request.content_type != 'application/json' or not request.json:
#             return error_response("Content-Type must be application/json & JSON payload expected.")

#         if current_user:
#             return success_response(
#                 f"signed in already as {current_user.username}", 
#                 data={"redirect": '/account'}
#             )

#         # Get the validated data from the decorator
#         data = getattr(request, 'validated_json', request.get_json())

#         # Authentication logic - the username field can be username, email, or phone
#         user = User.query.filter(
#             sa.or_(
#                 User.email == data['username'],
#                 User.phone == data['username'],
#                 User.username == data['username']
#             )
#         ).first()
        
#         if user and user.check_password(data['password']):
#             access_token = user.make_token(token_type='access')
#             refresh_token = user.make_token(token_type='refresh')

#             user_data = user.get_summary()
#             user_data['access_token'] = access_token
#             user_data['refresh_token'] = refresh_token

#             response = make_response(
#                 success_response("Sign in successful", data=user_data)
#             )

#             # Set secure cookies
#             response.set_cookie('access_token', access_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('access_token_cookie', access_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('refresh_token_cookie', refresh_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('refresh_token', refresh_token, httponly=True, secure=True, samesite='Strict')

#             return response
        
#         return error_response("Invalid username or password.", status_code=401)

#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"Error signing in: {e}", status_code=400)

# @user_bp.route('/users/authorize/<provider>')
# @jwt_required(optional=True)
# @limiter.exempt
# def oauth2_authorize(provider):
#     """
#     Initialize OAuth flow for specified provider
#     """
#     try:

#         # ===============================
#         print("===== Incoming OAuth2 Authorize =====")
#         print(f"Provider: {provider}")

#         # Fix: Correct spelling
#         print(f"Referrer: {request.referrer}")
#         print(f"Origin: {request.headers.get('Origin')}")
#         print(f"Client-Callback-Url: {request.headers.get('"Client-Callback-Url"')}")
        
#         # Who sent it
#         ip = request.headers.get('X-Forwarded-For', request.remote_addr)
#         print(f"Client IP: {ip}")
#         print(f"User-Agent: {request.headers.get('User-Agent')}")

#         # What was sent
#         print(f"Query Params (GET): {request.args.to_dict()}")

#         # ===============================

#         # Check if the user is already authenticated
#         if get_jwt_identity() is not None:
#             user_data = current_user.get_summary() if current_user else {}
#             return success_response(f"Already signed in", data={
#                 "redirect": "/users/personal",
#                 "user": user_data
#             })
            
        
#         # print(request.json)
            
#         # oauth2providers = get_oauth2providers(current_app).get(provider.lower())
#         provider_data = get_oauth2providers(current_app).get(provider.lower())
        
#         # provider_data = oauth2providers.get(provider.lower())
#         if provider_data is None:
#             return error_response(f"OAuth provider '{provider}' not supported", status_code=404)

#         # Check if provider is configured
#         if not provider_data.get('client_id') or not provider_data.get('client_secret'):
#             return error_response(f"{provider} OAuth is not configured", status_code=503)

#         # Generate secure state parameter
#         oauth2_state = secrets.token_urlsafe(32)
        
#         # Store state with provider and timestamp for security
#         state_data = {
#             'provider': provider.lower(),
#             'timestamp': datetime.now(timezone.utc).isoformat(),
#             'ip': user_ip()
#         }
        
#         redis_clients.setex(f'oauth2_state:{oauth2_state}', 600, str(state_data))  # 10-minute expiration
        
#         # Get client callback URL from headers or use default
#         client_callback_url = request.headers.get('Client-Callback-Url') or request.referrer
#         if client_callback_url:
#             redis_clients.setex(f'callback_url:{oauth2_state}', 600, client_callback_url)
#             # redis_clients.setex(f'client_callback_reference:{oauth2_state}', client_callback_url)
        
#         # Build redirect URI for this server
#         redirect_uri = url_for('apis.oauth2_callback', provider=provider.lower(), _external=True)
        
#         # Build authorization URL
#         auth_params = {
#             'client_id': provider_data['client_id'],
#             'redirect_uri': redirect_uri,
#             'response_type': 'code',
#             'scope': ' '.join(provider_data['scopes']),
#             'state': oauth2_state,
#         }
        
#         # Add provider-specific parameters
#         if provider.lower() == 'apple':
#             auth_params['response_mode'] = 'form_post'
#         elif provider.lower() == 'linkedin':
#             auth_params['scope'] = ' '.join(provider_data['scopes'])
        
#         authorization_url = f"{provider_data['authorize_url']}?{urlencode(auth_params)}"
        
#         return success_response(f"Redirecting to {provider} for authentication", data={
#             "redirect": authorization_url,
#             "provider": provider,
#             "state": oauth2_state
#         })
    
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"Authentication initialization failed: {str(e)}", status_code=500)


# @user_bp.route('/users/callback/<provider>', methods=['GET', 'POST'])
# @jwt_required(optional=True)
# @limiter.exempt
# def oauth2_callback(provider):
#     """
#     Handle OAuth callback from providers
#     """
#     # Helper function to handle redirects with error messages
#     def handle_error_redirect(error_message, status_code=400):
#         # Try to get client callback URL from state if available
#         oauth2_state = request.args.get('state') or request.form.get('state')
#         client_callback_url = None
        
#         if oauth2_state:
#             try:
#                 client_callback_url = redis_clients.get(f'callback_url:{oauth2_state}')
#                 if client_callback_url:
#                     if isinstance(client_callback_url, bytes):
#                         client_callback_url = client_callback_url.decode('utf-8')
                    
#                     # Clean up Redis data
#                     redis_clients.delete(f'oauth2_state:{oauth2_state}')
#                     redis_clients.delete(f'callback_url:{oauth2_state}')
                    
#                     # Redirect to client with error
#                     error_data = {
#                         "success": False,
#                         "error": error_message,
#                         "status_code": status_code
#                     }
#                     return redirect(f"{client_callback_url}?{urlencode(error_data)}")
#             except Exception:
#                 pass  # Fall back to referrer or default
        
#         # Fallback to referrer if available
#         if request.referrer:
#             error_data = {
#                 "success": False,
#                 "error": error_message,
#                 "status_code": status_code
#             }
#             return redirect(f"{request.referrer}?{urlencode(error_data)}")
        
#         # Final fallback to API response
#         return error_response(error_message, status_code=status_code)

#     try:
#         # Check if user is already authenticated
#         if get_jwt_identity() is not None:
#             oauth2_state = request.args.get('state') or request.form.get('state')
#             client_callback_url = None
            
#             if oauth2_state:
#                 try:
#                     client_callback_url = redis_clients.get(f'callback_url:{oauth2_state}')
#                     if client_callback_url:
#                         if isinstance(client_callback_url, bytes):
#                             client_callback_url = client_callback_url.decode('utf-8')
                        
#                         # Clean up Redis data
#                         redis_clients.delete(f'oauth2_state:{oauth2_state}')
#                         redis_clients.delete(f'callback_url:{oauth2_state}')
                        
#                         # Redirect to client with success
#                         user_data = current_user.get_summary() if current_user else {}
#                         success_data = {
#                             "success": True,
#                             "message": "Already authenticated",
#                             "redirect": "/users/personal",
#                             "user": json.dumps(user_data)
#                         }
#                         return redirect(f"{client_callback_url}?{urlencode(success_data)}")
#                 except Exception:
#                     pass
            
#             # Fallback to referrer if available
#             if request.referrer:
#                 user_data = current_user.get_summary() if current_user else {}
#                 success_data = {
#                     "success": True,
#                     "message": "Already authenticated",
#                     "redirect": "/users/personal",
#                     "user": json.dumps(user_data)
#                 }
#                 return redirect(f"{request.referrer}?{urlencode(success_data)}")
                
#             return success_response("Already authenticated", data={"redirect": "/users/personal"})

#         provider_data = get_oauth2providers(current_app).get(provider.lower())
        
#         if provider_data is None:
#             return handle_error_redirect(f"Provider '{provider}' not found", 404)

#         # Handle authentication errors from provider
#         if 'error' in request.args or 'error' in request.form:
#             error_description = request.args.get('error_description') or request.form.get('error_description') or 'Authentication failed'
#             return handle_error_redirect(f"Authentication error: {error_description}", 400)

#         # Validate state parameter
#         oauth2_state = request.args.get('state') or request.form.get('state')
#         if not oauth2_state:
#             return handle_error_redirect("Missing state parameter", 400)
        
#         stored_state_data = redis_clients.get(f'oauth2_state:{oauth2_state}')
#         if not stored_state_data:
#             return handle_error_redirect("Invalid or expired state parameter", 401)

#         # Get authorization code
#         auth_code = request.args.get('code') or request.form.get('code')
#         if not auth_code:
#             return handle_error_redirect("Missing authorization code", 400)

#         # Exchange code for access token
#         redirect_uri = url_for('apis.oauth2_callback', provider=provider.lower(), _external=True)
        
#         token_data = {
#             'client_id': provider_data['client_id'],
#             'client_secret': provider_data['client_secret'],
#             'code': auth_code,
#             'grant_type': 'authorization_code',
#             'redirect_uri': redirect_uri,
#         }

#         headers = {'Accept': 'application/json'}
#         if provider.lower() == 'apple':
#             headers['Content-Type'] = 'application/x-www-form-urlencoded'

#         token_response = requests.post(
#             provider_data['token_url'],
#             data=token_data,
#             headers=headers,
#             timeout=30
#         )

#         if token_response.status_code != 200:
#             return handle_error_redirect(f"Failed to obtain access token: {token_response.text}", 401)

#         token_json = token_response.json()
#         access_token = token_json.get('access_token')
#         if not access_token:
#             return handle_error_redirect("No access token received from provider", 401)

#         # Get user information from provider
#         user_info = None
#         if provider_data['userinfo']['url']:
#             user_response = requests.get(
#                 provider_data['userinfo']['url'],
#                 headers={'Authorization': f'Bearer {access_token}'},
#                 timeout=30
#             )
            
#             if user_response.status_code != 200:
#                 return handle_error_redirect("Failed to retrieve user information", 401)
            
#             user_info = user_response.json()
#         else:
#             # For Apple, user info comes in the token response or form data
#             user_info = token_json.get('id_token_payload', {})
#             if request.form.get('user'):
#                 user_data = json.loads(request.form.get('user'))
#                 user_info.update(user_data)

#         # Extract user data using provider-specific extractors
#         email = provider_data['userinfo']['email'](user_info)
#         name = provider_data['userinfo']['name'](user_info)
#         picture = provider_data['userinfo']['picture'](user_info)
#         provider_id = provider_data['userinfo']['id'](user_info)
        
#         # Extract phone number if available (check multiple possible keys)
#         phone = None
#         phone_keys = ['phone', 'phone_number', 'phoneNumber', 'mobile', 'mobile_number', 'mobileNumber']
        
#         for phone_key in phone_keys:
#             if phone_key in provider_data['userinfo'] and callable(provider_data['userinfo'][phone_key]):
#                 try:
#                     phone = provider_data['userinfo'][phone_key](user_info)
#                     if phone:  # Break if we found a valid phone number
#                         break
#                 except Exception as e:
#                     print(f"Failed to extract phone number from '{phone_key}': {e}")
#                     continue

#         if not email:
#             return handle_error_redirect("Email not provided by OAuth provider", 400)

#         # Find existing user or create new one
#         user = db.session.scalar(sa.select(User).where(User.email == email))
        
#         if user is None:
#             # Create new user
#             username = email.split('@')[0]
#             # Ensure username is unique
#             counter = 1
#             original_username = username
#             while db.session.scalar(sa.select(User).where(User.username == username)):
#                 username = f"{original_username}{counter}"
#                 counter += 1

#             # Get default role
#             role = get_or_create(db.session, Role, {'name': "user"}, name="user")[0]
            
#             user = User(
#                 email=email,
#                 username=username,
#                 name=name or '',
#                 avatar=picture or '',
#                 phone=phone or '',  # Add phone number support
#                 oauth_providers=provider.lower(),
#                 ip=user_ip(),
#                 isvalid_email=True,  # OAuth users are considered verified
#                 provider_id=provider_id
#             )
#             user.set_password(secrets.token_urlsafe(16))  # Random password
#             user.roles.append(role)
            
#             db.session.add(user)
#             db.session.commit()
            
#             # Send welcome email
#             try:
#                 emailer.welcome_email(user)
#             except Exception as e:
#                 print(f"Failed to send welcome email: {e}")
        
#         else:
#             # Update existing user's OAuth provider info if not already set
#             if provider.lower() not in (user.oauth_providers or ''):
#                 providers = user.oauth_providers.split(',') if user.oauth_providers else []
#                 providers.append(provider.lower())
#                 user.oauth_providers = ','.join(providers)
                
#             # Update user info if needed
#             if not user.name and name:
#                 user.name = name
#             if not user.avatar and picture:
#                 user.avatar = picture
#             if not user.phone and phone:
#                 user.phone = phone
#             if not user.provider_id and provider_id:
#                 user.provider_id = provider_id
                
#             user.last_seen = datetime.utcnow()
#             db.session.commit()

#         # Generate JWT tokens
#         access_token_jwt = user.make_token(token_type='access')
#         refresh_token_jwt = user.make_token(token_type='refresh')

#         # Prepare response data
#         user_summary = user.get_summary()
#         response_data = {
#             "success": True,
#             "access_token": access_token_jwt,
#             "refresh_token": refresh_token_jwt,
#             "user": json.dumps(user_summary),
#             "provider": provider,
#             "redirect": "/users/personal"
#         }

#         # Clean up Redis state data
#         redis_clients.delete(f'oauth2_state:{oauth2_state}')
        
#         # Get client callback URL
#         client_callback_url = redis_clients.get(f'callback_url:{oauth2_state}')
#         if client_callback_url:
#             if isinstance(client_callback_url, bytes):
#                 client_callback_url = client_callback_url.decode('utf-8')
#             redis_clients.delete(f'callback_url:{oauth2_state}')
            
#             # Redirect to client with tokens
#             return redirect(f"{client_callback_url}?{urlencode(response_data)}")

#         # If no client callback, fallback to referrer
#         if request.referrer:
#             return redirect(f"{request.referrer}?{urlencode(response_data)}")
            
#         # Final fallback: create response with cookies
#         response = make_response(success_response(f"{provider} authentication successful", data=response_data))
        
#         # Set secure cookies
#         cookie_options = {
#             'httponly': True,
#             'secure': current_app.config.get('HTTPS_ONLY', False),
#             'samesite': 'Strict',
#             'max_age': current_app.config.get('JWT_ACCESS_TOKEN_EXPIRES', timedelta(hours=1)).total_seconds()
#         }
        
#         response.set_cookie('access_token', access_token_jwt, **cookie_options)
#         response.set_cookie('refresh_token', refresh_token_jwt, **cookie_options)
        
#         return response

#     except requests.Timeout:
#         return handle_error_redirect("Authentication request timed out", 408)
#     except requests.RequestException as e:
#         traceback.print_exc()
#         return handle_error_redirect(f"Network error during authentication: {str(e)}", 503)
#     except Exception as e:
#         traceback.print_exc()
#         return handle_error_redirect(f"Authentication failed: {str(e)}", 500)


# @user_bp.route('/users/link-social', methods=['POST'])
# @jwt_required()
# @limiter.exempt
# def link_social_account():
#     """
#     Link a social account to existing user account
#     """
#     try:
#         data = request.get_json()
#         if not data:
#             return error_response("No data provided", status_code=400)
        
#         provider = data.get('provider', '').lower()
#         if provider not in oauth2providers:
#             return error_response("Invalid provider", status_code=400)
        
#         # This would typically be called after OAuth flow
#         # Implementation depends on your specific requirements
        
#         user = current_user
#         if provider not in (user.oauth_providers or ''):
#             providers = user.oauth_providers.split(',') if user.oauth_providers else []
#             providers.append(provider)
#             user.oauth_providers = ','.join(providers)
#             db.session.commit()
        
#         return success_response(f"{provider} account linked successfully")
    
#     except Exception as e:
#         return error_response(f"Failed to link account: {str(e)}", status_code=500)

# @user_bp.route('/users/unlink-social/<provider>', methods=['DELETE'])
# @jwt_required()
# @limiter.exempt
# def unlink_social_account(provider):
#     """
#     Unlink a social account from user account
#     """
#     try:
#         user = current_user
#         if not user.oauth_providers:
#             return error_response("No linked social accounts", status_code=400)
        
#         providers = user.oauth_providers.split(',')
#         if provider.lower() not in providers:
#             return error_response(f"{provider} account is not linked", status_code=400)
        
#         # Check if user has password or other OAuth providers
#         providers.remove(provider.lower())
#         if not providers and not user.password_hash:
#             return error_response("Cannot unlink last authentication method. Set a password first.", status_code=400)
        
#         user.oauth_providers = ','.join(providers) if providers else None
#         db.session.commit()
        
#         return success_response(f"{provider} account unlinked successfully")
    
#     except Exception as e:
#         return error_response(f"Failed to unlink account: {str(e)}", status_code=500)

# @user_bp.route('/users/linked-accounts', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_linked_accounts():
#     """
#     Get user's linked social accounts
#     """
#     try:
#         user = current_user
#         linked_accounts = []
        
#         if user.oauth_providers:
#             providers = user.oauth_providers.split(',')
#             for provider in providers:
#                 if provider in oauth2providers:
#                     linked_accounts.append({
#                         'provider': provider,
#                         'linked_at': user.created_at.isoformat(),  # This could be more specific
#                         'can_unlink': len(providers) > 1 or user.password_hash is not None
#                     })
        
#         return success_response("Linked accounts retrieved", data={
#             'linked_accounts': linked_accounts,
#             'has_password': user.password_hash is not None,
#             'total_methods': len(linked_accounts) + (1 if user.password_hash else 0)
#         })
    
#     except Exception as e:
#         return error_response(f"Failed to get linked accounts: {str(e)}", status_code=500)

# @user_bp.route('/users/<user_id>', methods=['PUT', 'POST'])
# @user_bp.route('/users', methods=['PUT'])
# @jwt_required()
# @limiter.exempt
# def update_user(user_id=None):
#     try:
#         # Get the user to update
#         if user_id is not None:
#             user = User.get_user(username=user_id)
#             if not user:
#                 return error_response("User not found.", status_code=404)
#         else:
#             user = current_user
            
#         # Handle both JSON and multipart data
#         data = None
#         has_files = False
        
#         if request.content_type and 'multipart/form-data' in request.content_type:
#             data = request.form.to_dict()
#             has_files = bool(request.files)
#         elif request.content_type == 'application/json':
#             data = request.json
#         else:
#             # Fallback for other content types
#             data = request.form.to_dict() if request.form else request.json
#             has_files = bool(request.files)
        
#         if not data and not has_files:
#             return error_response("No data provided for update.", status_code=400)
        
#         # Sanitize input data only if it exists
#         if data:
#             data = sanitize_input(data)
        
#         # Restrict access to only the account owner or an admin
#         if current_user.id != user.id and not getattr(current_user, "is_admin", False):
#             return error_response("Unauthorized: Only the account owner or admin can update this user.", status_code=403)

#         # Handle your existing validation logic for JSON data
#         if data:
#             # Your existing email validation
#             if 'email' in data and data['email'] != user.email:
#                 if not validate_email_format(data['email']):
#                     return error_response("Invalid email format", status_code=400)
#                 if db.session.scalar(sa.select(User).where(User.email == data['email'])):
#                     return error_response('Please use a different email address')
            
#             # Your existing phone validation  
#             if 'phone' in data and data['phone'] != user.phone:
#                 if not validate_phone_format(data['phone']):
#                     return error_response("Phone number must contain only digits (10-15 characters)", status_code=400)
#                 if db.session.scalar(sa.select(User).where(User.phone == data['phone'])):
#                     return error_response('Please use a different phone number')
            
#             # Your existing username validation
#             if 'username' in data and data['username'] != user.username:
#                 if not validate_username_format(data['username']):
#                     return error_response("Username must contain only letters, numbers, and underscores (3-30 characters)", status_code=400)
#                 if db.session.scalar(sa.select(User).where(User.username == data['username'])):
#                     return error_response('Please use a different username')

#             # Your existing password validation
#             if 'current_password' in data and not user.check_password(data['current_password']):
#                 return error_response('Current password is incorrect')

#             if 'confirm_password' in data and data['confirm_password'] != data.get('new_password'):
#                 return error_response('Confirm password does not match new password')

#             # Update user attributes with your existing logic
#             if 'name' in data:
#                 if data['name'] and not re.match(r"^[a-zA-Z\s'-]{2,100}$", data['name']):
#                     return error_response(f"Name must contain only letters, spaces, hyphens, and apostrophes (2-100 characters) {data['name']}")
#                 user.name = data['name']
            
#             if 'username' in data:
#                 user.username = data['username']
#             if 'phone' in data:
#                 user.phone = data['phone']
#             if 'email' in data:
#                 user.email = data['email']
#             if 'about_me' in data:
#                 if len(data['about_me']) > 1000:
#                     return error_response("About me section cannot exceed 1000 characters")
#                 user.about_me = data['about_me']
#             if 'avatar' in data:
#                 user.avatar = data['avatar']
#             if 'cover_image' in data:
#                 user.cover_image = data['cover_image']
#             if 'website' in data:
#                 user.website = data['website']
            
#             # Your existing DOB handling
#             if 'dob' in data:
#                 if data['dob']:
#                     try:
#                         user.dob = datetime.strptime(data['dob'], '%Y-%m-%d').date()
#                     except ValueError:
#                         return error_response("Invalid date format. Use YYYY-MM-DD")
#                 else:
#                     user.dob = None
            
#             # Your existing languages handling
#             if 'languages' in data:
#                 user.languages = []
#                 for lang_id in data['languages']:
#                     language = Language.query.get(lang_id)
#                     if language:
#                         user.languages.append(language)

#             # Your existing password update
#             if 'new_password' in data and data['new_password']:
#                 if len(data['new_password']) < 3:
#                     return error_response("New password must be at least 8 characters long")
#                 user.set_password(data['new_password'])

#         # NEW: Handle file uploads
#         if has_files and request.files:
#             # Handle avatar upload
#             if 'avatar' in request.files:
#                 avatar_file = request.files['avatar']
#                 if avatar_file and avatar_file.filename:
#                     try:
#                         # Use your existing uploader function
#                         avatar_url, error = uploader(
#                             avatar_file, 
#                             upload_subdir='users/avatars'
#                         )
#                         if error:
#                             return error_response(f"Avatar upload failed: {error}")
#                         user.avatar = avatar_url
#                     except Exception as e:
#                         return error_response(f"Avatar upload failed: {str(e)}")
            
#             # Handle cover image upload
#             if 'cover_image' in request.files:
#                 cover_file = request.files['cover_image']
#                 if cover_file and cover_file.filename:
#                     try:
#                         # Use your existing uploader function
#                         cover_url, error = uploader(
#                             cover_file, 
#                             upload_subdir='users/covers'
#                         )
#                         if error:
#                             return error_response(f"Cover image upload failed: {error}")
#                         user.cover_image = cover_url
#                     except Exception as e:
#                         return error_response(f"Cover image upload failed: {str(e)}")

#         user.updated_at = func.now()

#         # Commit changes
#         db.session.commit()
        
#         # Get updated user data
#         updated_user_data = user.get_summary()
        
#         # Your existing token refresh logic
#         email_changed = 'email' in data and data['email'] != user.email if data else False
#         phone_changed = 'phone' in data and data['phone'] != user.phone if data else False
#         username_changed = 'username' in data and data['username'] != user.username if data else False
        
#         if email_changed or phone_changed or username_changed:
#             # Generate new tokens for security
#             access_token = user.make_token(token_type='access')
#             refresh_token = user.make_token(token_type='refresh')

#             updated_user_data['access_token'] = access_token
#             updated_user_data['refresh_token'] = refresh_token

#             response = make_response(
#                 success_response(
#                     f"{user.username} updated successfully.",
#                     data=updated_user_data
#                 )
#             )

#             # Set cookies for web clients
#             response.set_cookie('access_token', access_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('access_token_cookie', access_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('refresh_token_cookie', refresh_token, httponly=True, secure=True, samesite='Strict')
#             response.set_cookie('refresh_token', refresh_token, httponly=True, secure=True, samesite='Strict')
            
#             return response
        
#         return success_response("User updated successfully.", data=updated_user_data)
    
#     except Exception as e:
#         print(f"Error updating user: {e}")
#         db.session.rollback()
#         return error_response(f"An error occurred while updating user: {str(e)}")

# # ++++++++++++++++

# @user_bp.route("/users/refresh-token", methods=['POST', 'GET'])
# @limiter.exempt
# @jwt_required(refresh=True, optional=True)  # Ensure the user is sending a valid refresh token
# def refresh_token():
#     try:
#         # Get the identity of the current user (from the refresh token)
#         # current_user = get_jwt_identity()
#         user = current_user

#         # Ensure the current user is valid
#         if user:
#             # Create a new access token
#             new_access_token = user.make_token(token_type='access')

#             # Create response object
#             response = make_response(success_response(
#                 "Token refreshed successfully",
#                 data={
#                     "access_token": new_access_token,
#                     "redirect": "url_for('showcase.index')"
#                 }
#             ))

#             # Set cookies for web clients
#             response.set_cookie('access_token_cookie', new_access_token, httponly=True, secure=True, samesite='Strict')

#             return response

#         # If user not found or authentication failed
#         return error_response("User not found.")

#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"Error refreshing token: {str(e)}")

# @user_bp.route("/users/signout", methods=['GET', 'POST'])
# @jwt_required()
# @limiter.exempt
# def signout():
#     try:
#         # Get the JWT token from the current request
#         token = get_jwt()
#         # Respond to the client (success response with a redirect or message)
#         data = {
#             "access_token": None,
#             "refresh_token": None,
#             "redirect": "/signin"
#             }
        
#         # Create a response object
#         response = make_response(
#             success_response("Sign out successful.", data=data)
#         )
#         # Remove the cookies
#         response.delete_cookie('access_token')
#         response.delete_cookie('refresh_token')
        
#         # Add the token to a blacklist (using the token's jti)
#         from web.extensions import redis as r
#         r.sadd("blacklist", token['jti'])

#         # Mark the user as offline in the database (optional)
#         current_user.online = False
#         db.session.commit()

#         return response

#     except Exception as e:
#         return error_response(f'Error signing out: {str(e)}')

# @user_bp.route('/users/change-password', methods=['PUT'])
# @limiter.exempt
# @jwt_required()
# def change_password():
#     """Allow authenticated users to change their password."""
#     try:
#         if not get_jwt_identity():
#             return error_response("You are not authenticated. sign-in first", data={"redirect": url_for('apis.signin')})

#         data = request.json
        
#         try:
#             validate(instance=data, schema=change_password_schema)
#         except ValidationError as e:
#             # return error_response(f"Validation error: {e.message}")
#             return error_response(friendly_error(e))
        
#         current_password = data.get('current_password')
#         new_password = data.get('new_password')
#         confirm_password = data.get('confirm_password')

#         if not all([current_password, new_password, confirm_password]):
#             return error_response("All fields are required.", status_code=400)

#         if new_password != confirm_password:
#             return error_response("New password and confirmation do not match.", status_code=400)

#         if not current_user.check_password(current_password):
#             return error_response("Current password is incorrect.", status_code=403)

#         current_user.set_password(new_password)
#         db.session.commit()

#         return success_response("Password changed successfully.")

#     except Exception as e:
#         return error_response(f"Unexpected error: {str(e)}", status_code=500)

# # v2
# @user_bp.route("/users/recover-password", methods=['POST'])
# @jwt_required(optional=True)
# @expects_json(recover_password_schema)
# @limiter.limit("15 per minute")
# def recover_password():
#     """
#     Initiate password recovery process with client callback support.
    
#     Expected payload:
#     {
#         "username": "user@example.com",
#         "rememberFor30Days": false,
#         "callback_url": "https://your-frontend.com/auth/verify-recovery"
#     }
    
#     Headers (optional):
#     - X-Callback-URL: Alternative way to specify callback URL
#     - Origin: Will be used as fallback for callback URL construction
#     """
#     try:
#         # Check authentication status
#         current_user_identity = get_jwt_identity()
#         if current_user_identity:
#             logger.info(f"Authenticated user {current_user_identity} attempted password recovery")
#             return error_response(
#                 "You are already signed in. Please sign out first to recover a different account's password.",
#                 data={"redirect": url_for('showcase.index')},
#                 status_code=400
#             )

#         # Get and validate request data
#         data = request.get_json()
#         username = data['username'].strip()
#         remember_preference = data.get('rememberFor30Days', False)
        
#         # Get callback URL from multiple sources with priority
#         # callback_url = (
#         #     data.get('callback_url') or 
#         #     request.headers.get('X-Callback-URL') or
#         #     self._construct_default_callback_url()
#         # )
        
#         callback_url = (
#             data.get('callback_url')
#             or request.headers.get('X-Callback-URL')
#             or _construct_default_callback_url()
#         )

#         if not username:
#             return error_response('Username cannot be empty.', status_code=400)

#         # Validate callback URL
#         if callback_url and not _is_valid_callback_url(callback_url):
#             return error_response('Invalid callback URL provided.', status_code=400)

#         # Rate limiting check
#         client_ip = get_remote_address()
#         attempts, allowed = redis_service.increment_rate_limit(
#             f"{client_ip}:{username}", 
#             window=300, 
#             limit=5
#         )
        
#         if not allowed:
#             logger.warning(f"Rate limit exceeded for recovery attempt: {client_ip}:{username}")
#             return error_response(
#                 'Too many recovery attempts. Please try again in 5 minutes.',
#                 status_code=429
#             )

#         # Find user by identifier
#         user = User.get_user(username)
        
#         if not user:
#             # Security: Always return success to prevent user enumeration
#             logger.warning(f"Password recovery attempted for non-existent user: {username}")
#             return success_response(
#                 'If an account exists with that identifier, recovery instructions have been sent.',
#                 data={"message": "If an account exists with that identifier, recovery instructions have been sent."}
#                 # data={"message": "Please check your email for recovery instructions."}
#             )

#         # Check user account status
#         if hasattr(user, 'is_active') and not user.is_active:
#             logger.warning(f"Password recovery attempted for inactive user: {user.id}")
#             return error_response('Account is inactive. Please contact support.', status_code=400)

#         # Generate secure verification code
#         verification_code = generate_secure_code()
        
#         # Generate verification codes (separate for email and SMS)
#         email_verification_code = generate_secure_code(6)
#         sms_verification_code = verification_code  # must match the stored code
        
#         # Generate secure reset token
#         recover_token = user.make_token(token_type="recover_password")
        
#         # Construct recovery link
#         if callback_url:
#             # Use client-specified callback URL
#             recovery_link = f"{callback_url.rstrip('/')}?token={recover_token}"
#         else:
#             # Fallback to backend route (for direct API usage)
#             recovery_link = url_for('users.process_token', token=recover_token, _external=True)
        
#         # # print(recover_token, recovery_link)
#         # Store recovery data in Redis
#         recovery_data = {
#             'verification_code': verification_code or email_verification_code,
#             'user_id': user.id,
#             'username': username,
#             'remember_preference': remember_preference,
#             'client_ip': client_ip,
#             'user_agent': request.headers.get('User-Agent', 'Unknown'),
#             'callback_url': callback_url,
#             'recovery_link': recovery_link,
#             'token': recover_token
#         }
        
#         if not redis_service.set_recovery_data(
#             user.id, 
#             recovery_data, 
#             current_app.config['PASSWORD_RECOVERY_CODE_EXPIRY']
#         ):
#             logger.error(f"Failed to store recovery data for user {user.id}")
#             return error_response(
#                 'Unable to process recovery request. Please try again.',
#                 status_code=500
#             )
        
#         # Prepare user object for email template
#         user.verification_code = verification_code
#         user.remember_preference = remember_preference
#         user.recovery_link = recovery_link
#         user.recovery_token = recover_token
#         user.client_ip = client_ip
#         user.user_agent = request.headers.get('User-Agent', 'Unknown')
        
#         # # Send recovery email
#         # try:
            
#         #     email_sent = emailer.recover_password_email(user)
#         #     if not email_sent:
#         #         logger.error(f"Failed to send recovery email to user <{user.email, user.id, email_sent}>")
#         #         return error_response(
#         #             'Unable to send recovery email. Please try again later.',
#         #             status_code=500
#         #         )
                
#         # except Exception as email_error:
#         #     traceback.print_exc()
#         #     logger.error(f"Email sending error for user {user.id}: {str(email_error)}")
#         #     return error_response(
#         #         'Unable to send recovery email. Please try again later.',
#         #         status_code=500
#         #     )
        
#         # Send recovery via email and SMS
#         email_sent = False
#         sms_sent = False
        
#         try:
#             # Send email with verification code
#             email_sent = emailer.recover_password_email(user)
#             if not email_sent:
#                 logger.error(f"Failed to send recovery email to user {user.id}")
#         except Exception as email_error:
#             traceback.print_exc()
#             logger.error(f"Email sending error for user {user.id}: {str(email_error)}")
        
#         # Send SMS if phone number available
#         if user.phone:
#             try:
#                 sms_sent = send_password_reset_sms(user.phone, sms_verification_code)
#                 if not sms_sent:
#                     logger.warning(f"Failed to send recovery SMS to {user.phone}")
#             except Exception as sms_error:
#                 traceback.print_exc()
#                 logger.error(f"SMS sending error for user {user.id}: {str(sms_error)}")
        
#         # Check if at least one method succeeded
#         if not email_sent and not sms_sent:
#             redis_service.delete_recovery_data(user.id)
#             return error_response(
#                 'Unable to send recovery codes. Please try again later.',
#                 status_code=500
#             )
        
#         # Prepare response
#         response_data = {
#             'expires_in': '10 minutes',
#             'next_step': 'Check your email or phone for recovery instructions',
#         }
        
#         logger.info(f"Password recovery initiated for user {user.id} via {username}")
        
#         return success_response(
#             'Recovery instructions have been sent to your email. Please check your inbox.',
#             data=response_data
#         )

#     except ValidationError as ve:
#         logger.warning(f"Invalid recovery request: {str(ve)}")
#         return error_response(
#             'Invalid request format. Please check your input.',
#             status_code=400
#         )
    
#     except Exception as e:
#         logger.error(f"Password recovery error: {str(e)}")
#         traceback.print_exc()
#         return error_response(
#             'An unexpected error occurred. Please try again later.',
#             status_code=500
#         )

# @user_bp.route("/users/verify-recovery-code", methods=['POST'])
# @jwt_required(optional=True)
# @expects_json(process_token_schema)
# @limiter.limit("10 per minute")
# def verify_recovery_code():
#     """
#     Verify recovery code and optionally complete password reset.
    
#     Expected payload:
#     {
#         "token": "recovery_token",
#         "verification_code": "ABC12",
#         "new_password": "optional_new_password",
#         "confirm_password": "optional_confirmation"
#     }
#     """
#     try:
#         data = request.get_json()
#         token = data['token']
#         verification_code = data.get('verification_code', '').upper()
#         new_password = data.get('new_password')
#         confirm_password = data.get('confirm_password')

#         # Validate token
#         valid_token = User.check_token(token)
#         if not valid_token or valid_token.get("token_type") != 'recover_password':
#             return error_response('Invalid or expired token.', status_code=400)

#         # Find user
#         email = valid_token.get('email')
#         user = User.get_user(email)
#         if not user:
#             return error_response('User not found.', status_code=404)

#         # Get recovery data from Redis
#         recovery_data = redis_service.get_recovery_data(user.id)
#         if not recovery_data:
#             return error_response(
#                 'Recovery session expired. Please start the recovery process again.',
#                 status_code=400
#             )

#         # Verify code
#         if not verification_code:
#             return error_response('Verification code is required.', status_code=400)

#         stored_code = recovery_data.get('verification_code')
#         if stored_code != verification_code:
#             logger.warning(f"Invalid recovery code attempt for user {user.id}")
#             # return error_response(f'Invalid verification code. {stored_code, verification_code}', status_code=400)
#             return error_response(f'Invalid verification code.', status_code=400)

#         # If passwords provided, complete the reset
#         if new_password and confirm_password:
#             if new_password != confirm_password:
#                 return error_response('Passwords do not match.', status_code=400)
            
#             # Update password
#             user.set_password(new_password)
#             user.save()
            
#             # Clean up recovery data
#             redis_service.delete_recovery_data(user.id)
            
#             logger.info(f"Password successfully reset for user {user.id}")
            
#             return success_response(
#                 'Password has been successfully reset. You can now sign in with your new password.',
#                 data={"redirect": url_for('auth.signin')}
#             )
        
#         # Just verification, return success for next step
#         return success_response(
#             'Verification code confirmed. You can now set your new password.',
#             data={
#                 "verified": True,
#                 "token": token,
#                 "next_step": "Set your new password"
#             }
#         )

#     except Exception as e:
#         logger.error(f"Recovery verification error: {str(e)}")
#         traceback.print_exc()
#         return error_response(
#             'An error occurred during verification. Please try again.',
#             status_code=500
#         )

# @user_bp.route("/users/complete-password-reset", methods=['POST'])
# @jwt_required(optional=True)
# @expects_json(complete_password_reset_schema)
# @limiter.limit("10 per minute")
# def complete_password_reset():
#     """Complete password reset after code verification."""
#     try:
#         data = request.get_json()
#         token = data['token']
#         verification_code = data['verification_code'].upper()
#         new_password = data['new_password']
#         confirm_password = data['confirm_password']

#         # Validation
#         if not all([token, verification_code, new_password, confirm_password]):
#             return error_response('All fields are required.', status_code=400)

#         # Password confirmation check
#         if new_password != confirm_password:
#             return error_response('Passwords do not match.', status_code=400)

#         # Validate token
#         valid_token = User.check_token(token)
#         if not valid_token or valid_token.get("token_type") != 'recover_password':
#             return error_response('Invalid or expired token.', status_code=400)

#         # Find user
#         email = valid_token.get('email')
#         user = User.query.filter_by(email=email).first()
#         if not user:
#             return error_response('User not found.', status_code=404)

#         # Get and verify recovery data
#         recovery_data = redis_service.get_recovery_data(user.id)
#         if not recovery_data:
#             return error_response(
#                 'Recovery session expired. Please start over.',
#                 status_code=400
#             )

#         if recovery_data.get('verification_code') != verification_code:
#             return error_response('Invalid verification code.', status_code=400)

#         # Update password
#         user.set_password(new_password)
#         db.session.commit()
        
#         # Clean up
#         redis_service.delete_recovery_data(user.id)
        
#         logger.info(f"Password reset completed for user {user.id}")
        

#         return success_response(
#             'Password successfully reset. You can now sign in with your new password.',
#             data={"redirect": "/auth/signin"}
#         )

#     except Exception as e:
#         logger.error(f"Password reset completion error: {str(e)}")
#         traceback.print_exc()
#         return error_response(
#             'Failed to reset password. Please try again.',
#             status_code=500
#         )

# # # Unified route to handle all token-related actions (reset password, email verification, etc.)
# @user_bp.route("/users/process-token/<token>", methods=['GET', 'POST'])
# @jwt_required(optional=True)
# def process_token(token: str = None):
#     try:
#         # Ensure the token is provided
#         if not token:
#             return error_response('Invalid request. Token is missing.')

#         # Gather and validate incoming data against the JSON schema
#         data = request.json if request.is_json else {}
        
#         # Include the token from the URL in the data if not present
#         if 'token' not in data:
#             data['token'] = token

#         # Validate the incoming data against the schema
#         try:
#             validate(instance=data, schema=validTokenSchema)
#         except ValidationError as e:
#             return error_response(friendly_error(e))

#         # Validate the token
#         valid_token = User.check_token(data['token'])
#         if not valid_token:
#             return error_response('Invalid or expired token.')

#         # Determine the type of token
#         token_type = valid_token["token_type"]

#         # Handle token types
#         email = valid_token.get('email')
#         user = User.query.filter_by(email=email).first()
#         if not user:
#             return error_response(f'User not found with this email address: {email}')

#         if token_type == 'reset_password':
#             verification_code = data.get('verification_code')
#             if not verification_code:
#                 return error_response('Verification code is required.', status_code=400)

#             # Validate the verification code from the session using the email as the key
#             stored_code = session.get(email)
#             if stored_code != verification_code:
#                 return error_response('Invalid verification code.', status_code=403)

#             # Optionally clear the verification code from the session after use
#             session.pop(email, None)

#             return handle_reset_password(user, data)

#         elif token_type == 'verify_email':
#             return handle_verify_email(user)

#         # If the token type is unknown, return an error
#         return error_response('Unexpected error with token type.')

#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'An error occurred: {str(e)}')


# # ========================== VERIFICATION AUTH ====================

# @user_bp.route("/users/initiate-signup", methods=['POST'])
# @csrf.exempt
# # @limiter.limit("10 per hour")
# @limiter.exempt
# @jwt_required(optional=True)
# @enhanced_validation(signup_schema)
# def initiate_signup():
#     """
#     Step 1: Validate user data and send verification codes
#     Does NOT create user in database yet
#     """
#     try:
#         user_identity = get_jwt_identity()
#         if user_identity:
#             return error_response("You're already signed in. Logout first to create new accounts.")
        
#         if request.content_type != 'application/json':
#             return error_response("Content-Type must be application/json")
        
#         data = getattr(request, 'validated_json', request.get_json())
        
#         # print(data)
        
#         if not data: 
#             return error_response("Invalid JSON data.")

#         # Check for existing user details
#         existing_username = db.session.scalar(sa.select(User).where(User.username == data['username']))
#         if existing_username:
#             return error_response("This username is already taken. Please choose a different one.")

#         existing_email = db.session.scalar(sa.select(User).where(User.email == data['email']))
#         if existing_email:
#             if existing_email.oauth_providers and not existing_email.password:
#                 return error_response("An account with this email exists via social login. Please sign in with your social account first.")
#             return error_response("An account with this email address already exists.")

#         existing_phone = db.session.scalar(sa.select(User).where(User.phone == data['phone']))
#         if existing_phone:
#             return error_response("This phone number is already registered.")

#         # Generate verification codes
#         email_code = generate_secure_code(5)
#         phone_code = generate_secure_code(5)
        
#         # Generate temporary token for this signup session
#         signup_token = secrets.token_urlsafe(32)
        
#         # Store signup data in Redis (expires in 10 minutes)
#         signup_data = {
#             'username': data['username'],
#             'email': data['email'],
#             'phone': data['phone'],
#             'name': data.get('name', ''),
#             'password': data['password'],  # Store hashed in production
#             'email_code': email_code,
#             'phone_code': phone_code,
#             'ip': user_ip(),
#             'created_at': datetime.now(timezone.utc).isoformat()
#         }
        
#         redis_key = f'signup_pending:{signup_token}'
#         redis_clients.setex(redis_key, 600, json.dumps(signup_data))  # 10 min expiry
        
#         # Create temporary user object for email template
#         temp_user = type('TempUser', (), {
#             'email': data['email'],
#             'phone': data['phone'],
#             'name': data.get('name', data['username']),
#             'username': data['username'],
#             'email_verification_code': email_code,
#             'phone_verification_code': phone_code
#         })()
        
#         print(email_code, phone_code)
        
#         # Send verification emails/SMS
#         try:
#             # Send email with verification code
#             email_sent = emailer.send_verification_code_email(temp_user)
#             if not email_sent:
#                 logger.error(f"Failed to send verification email to {data['email']}")
#                 return error_response("Unable to send verification email. Please try again.")
            
#             # Send SMS with verification code (implement your SMS service)
#             sms_sent = send_verification_sms(data['phone'], phone_code)
#             if not sms_sent:
#                 logger.warning(f"Failed to send verification SMS to {data['phone']}")
#                 # Continue anyway - user can use email code
                
#         except Exception as email_error:
#             traceback.print_exc()
#             logger.error(f"Verification sending error: {str(email_error)}")
#             # Clean up Redis data
#             redis_clients.delete(redis_key)
#             return error_response("Unable to send verification codes. Please try again.")
        
#         response_data = {
#             'token': signup_token,
#             'email': data['email'],
#             'phone': data['phone'],
#             'expires_in': '10 minutes',
#             'next_step': 'Verify the codes sent to your email and phone'
#         }
        
#         logger.info(f"Signup initiated for {data['email']}")
        
#         return success_response(
#             "Verification codes sent! Please check your email and phone.",
#             data=response_data
#         )

#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         return error_response(str(e))


# @user_bp.route("/users/verify-signup", methods=['POST'])
# @csrf.exempt
# @limiter.limit("500 per minute")
# @jwt_required(optional=True)
# def verify_signup():
#     """
#     Step 2: Verify codes and create user account
#     At least one of email or phone must be verified
#     """
#     try:
#         user_identity = get_jwt_identity()
#         if user_identity:
#             return error_response("You're already signed in.")
        
#         data = request.get_json()
#         if not data:
#             return error_response("Invalid JSON data.")
        
#         token = data.get('token')
#         email_code = data.get('email_code', '').strip().upper()
#         phone_code = data.get('phone_code', '').strip().upper()
        
#         if not token:
#             return error_response("Verification token is required.")

#         # If both email and phone are missing, reject
#         if not email_code and not phone_code:
#             return error_response("At least one of email or phone verification code is required.")
        
#         # Rate limiting check
#         client_ip = get_remote_address()
#         attempts, allowed = redis_service.increment_rate_limit(
#             f"verify_signup:{client_ip}", 
#             window=300, 
#             limit=10
#         )
        
#         if not allowed:
#             return error_response("Too many verification attempts. Please try again later.", status_code=429)
        
#         # Get signup data from Redis
#         redis_key = f'signup_pending:{token}'
#         signup_data_str = redis_clients.get(redis_key)
        
#         if not signup_data_str:
#             return error_response("Verification session expired. Please sign up again.", status_code=400)
        
#         if isinstance(signup_data_str, bytes):
#             signup_data_str = signup_data_str.decode('utf-8')
        
#         signup_data = json.loads(signup_data_str)

#         # Verification flags
#         email_verified = False
#         phone_verified = False
        
#         # Verify email if provided
#         if email_code:
#             if signup_data['email_code'] != email_code:
#                 return error_response("Invalid email verification code.", status_code=400)
#             email_verified = True
        
#         # Verify phone if provided
#         if phone_code:
#             if signup_data['phone_code'] != phone_code:
#                 return error_response("Invalid phone verification code.", status_code=400)
#             phone_verified = True
        
#         # If neither verified successfully (should not happen)
#         if not (email_verified or phone_verified):
#             return error_response("At least one verification code must be correct.", status_code=400)
        
#         # Create user
#         role = get_or_create(db.session, Role, {'name': "user"}, name="user")[0]
        
#         try:
#             user = User(
#                 username=signup_data['username'],
#                 email=signup_data['email'],
#                 phone=signup_data['phone'],
#                 name=signup_data.get('name', ''),
#                 ip=signup_data['ip'],
#                 isvalid_email=email_verified,
#                 isvalid_phone=phone_verified,
#             )
#             user.roles.append(role)
#             user.set_password(signup_data['password'])
#             db.session.add(user)
#             db.session.flush()
#             db.session.commit()
            
#             # Clean up Redis
#             redis_clients.delete(redis_key)
            
#             # Send welcome email (if email verified)
#             if email_verified:
#                 try:
#                     emailer.welcome_email(user)
#                 except Exception as e:
#                     logger.error(f"Failed to send welcome email: {e}")
            
#             response_data = user.get_summary()
#             response_data.update({"redirect": "/auth/signin"})
            
#             logger.info(f"User {user.username} successfully created after verification")
            
#             return success_response(
#                 "Account created successfully! You can now sign in.",
#                 data=response_data
#             )
            
#         except sa.exc.IntegrityError as e:
#             db.session.rollback()
#             redis_clients.delete(redis_key)
#             logger.error(f"IntegrityError during user creation: {str(e)}")
#             return error_response("This account information is already in use.")
    
#     except Exception as e:
#         db.session.rollback()
#         traceback.print_exc()
#         return error_response(f"Verification failed: {str(e)}")


# @user_bp.route("/users/resend-verification", methods=['POST'])
# @csrf.exempt
# @limiter.limit("5 per hour")
# @jwt_required(optional=True)
# def resend_verification():
#     """
#     Resend verification code for email or phone
#     """
#     try:
#         data = request.get_json()
#         if not data:
#             return error_response("Invalid JSON data.")
        
#         token = data.get('token')
#         resend_type = data.get('type')  # 'email' or 'phone'
        
#         if not token or resend_type not in ['email', 'phone']:
#             return error_response("Invalid request parameters.")
        
#         # Get signup data from Redis
#         redis_key = f'signup_pending:{token}'
#         signup_data_str = redis_clients.get(redis_key)
        
#         if not signup_data_str:
#             return error_response("Verification session expired. Please sign up again.", status_code=400)
        
#         if isinstance(signup_data_str, bytes):
#             signup_data_str = signup_data_str.decode('utf-8')
        
#         signup_data = json.loads(signup_data_str)
        
#         # Generate new code
#         new_code = generate_secure_code(5)
        
#         # Update the code in Redis
#         if resend_type == 'email':
#             signup_data['email_code'] = new_code
            
#             # Create temp user for email
#             temp_user = type('TempUser', (), {
#                 'email': signup_data['email'],
#                 'name': signup_data.get('name', signup_data['username']),
#                 'email_verification_code': new_code
#             })()
            
#             # Resend email
#             email_sent = emailer.send_verification_code_email(temp_user)
#             if not email_sent:
#                 return error_response("Failed to send verification email.")
                
#         else:  # phone
#             signup_data['phone_code'] = new_code
            
#             # Resend SMS
#             sms_sent = send_verification_sms(signup_data['phone'], new_code)
#             if not sms_sent:
#                 return error_response("Failed to send verification SMS.")
        
#         # Update Redis with new code (extend expiry)
#         redis_clients.setex(redis_key, 600, json.dumps(signup_data))
        
#         logger.info(f"Verification code resent for {resend_type}: {signup_data.get(resend_type)}")
        
#         return success_response(f"New {resend_type} verification code sent successfully.")
    
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"Failed to resend code: {str(e)}")


# # v3
# @user_bp.route('/users', methods=['GET'])
# @user_bp.route('/users/<identifier>', methods=['GET'])
# @jwt_required(optional=True)
# @limiter.exempt
# def get_users(identifier=None):
#     try:
#         # Pagination for all users
#         if identifier is None:
#             page = request.args.get('page', 1, type=int)
#             page_size = request.args.get('page_size', 5, type=int)

#             paginated_users = User.query.order_by(desc(User.created_at)).paginate(page=page, per_page=page_size)
#             data = PageSerializer(pagination_obj=paginated_users, resource_name="users").get_data()
#             return success_response("Users fetched successfully", data=data)

#         # First try to find as user
#         user = None
#         if identifier.isdigit():
#             user = User.query.get(int(identifier))
#         else:
#             user = User.query.filter_by(username=identifier).first()

#         # If not found as user, try to find as page
#         page = None
#         if not user:
#             page = Page.query.filter_by(username=identifier).first()

#         # If neither found, return 404
#         if not user and not page:
#             return error_response("Profile/Page not found.", status_code=404)

#         # Determine the profile entity
#         profile = user if user else page

#         # Public data common to both users and pages
#         public_data = { 
#             "id": profile.id,
#             "username": profile.username,
#             "name": profile.name,
#             "avatar": profile.avatar,
#             "cover_image": profile.cover_image,
#             "about_me": profile.about_me,
#             "website": profile.website,
#             "created_at": profile.created_at.isoformat(),
#             "categories": [{"id": c.id, "name": c.name, "slug": c.slug} for c in profile.categories],
#             "business_hours": profile.business_hours,
#             "type": "user" if user else "page",
#             "addresses": [address.get_summary() for address in profile.addresses],
#             "is_following": current_user in user.followers if current_user and user else False,
#             "is_own_profile": current_user == user if current_user else False,
#         }
        
#         # Add page-specific fields
#         if page:
#             public_data["slug"] = page.slug
        
#         # Add stats to the main data object
#         public_data["stats"] = {
#             "products_count": profile.products.count(),
#             "followers_count": profile.followers.count(),
#             "rating": profile.get_average_rating()
#         }
        
#         # Check if current user is following this profile
#         # public_data["is_following"] = False
#         # if current_user:
#         #     # Don't allow users to follow themselves
#         #     if user and current_user.id != user.id:
#         #         public_data["is_following"] = current_user in user.followers
#         #     elif page and current_user.id != page.owner_id:
#         #         public_data["is_following"] = current_user in page.followers
        
#         # Add private info only for authorized owners/admins
#         if current_user and hasattr(current_user, 'roles'):
#             is_owner = False
#             if user:
#                 is_owner = (str(current_user.id) == str(user.id) or 
#                           current_user.email == user.email or 
#                           current_user.username == user.username)
#             elif page:
#                 is_owner = str(current_user.id) == str(page.owner_id)

#             is_admin = any(role.name in ["admin", "dev", "user"] for role in current_user.roles)
            
#             if is_owner or is_admin:
#                 private_data = {
#                     "email": profile.email if hasattr(profile, 'email') else None,
#                     "phone": profile.phone,
#                     "address": profile.address if hasattr(profile, 'address') else None,
#                 }
#                 public_data.update(private_data)

#         return success_response("Profile fetched successfully.", data=public_data)

#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"An error occurred: {str(e)}", status_code=500)


# @user_bp.route('/users/current', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def get_current_user():
#     try:
#         user = User.get_user(current_user.id)
#         if not user:
#             return error_response("User not found.", status_code=404)

#         data = user.get_summary(include_products=True, include_roles=True)
#         return success_response("Current user fetched successfully.", data=data)

#     except Exception as e:
#         return error_response(f"An error occurred: {str(e)}", status_code=500)


# # # Separate route for password changes (recommended)
# @user_bp.route('/users/<user_id>', methods=['DELETE'])
# @jwt_required()
# @access_required('admin', 'editor', strict=False)  # Specify required roles
# def delete_user(user_id=None):
#     try:
#         # return current_user.get_roles()
#         if user_id is not None:
#             # Check if the user_id is an integer
#             if user_id.isdigit():
#                 # Query by user ID
#                 user = User.query.get(int(user_id))
#             else:
#                 # Otherwise, treat it as a username and query by username
#                 user = User.query.filter_by(username=user_id).first()
                
#             if not user:
#                 return error_response("User not found.", status_code=404)
            
#             # Check if the current user is an admin or the user to be deleted
#             if current_user.is_admin or current_user.id == user.id:
#                 # Delete the user
#                 db.session.delete(user)
#                 db.session.commit()
#                 return success_response("User deleted successfully.")
#             else:
#                 return error_response("You do not have permission to delete this user.", status_code=403)
        
#         return error_response(f"user cannot be none")
    
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"{str(e)}")
    

# # NEW TODAY - 7/13/2025
# @user_bp.route('/users/<string:user_id>/follow', methods=['POST'])
# @jwt_required()
# @limiter.exempt
# def follow_user(user_id):
#     try:
#         # current_user_id = get_jwt_identity()
#         user_to_follow = User.query.get(user_id)
        
#         if not user_to_follow:
#             return error_response("User not found", 404)
        
#         # Ensure user is not trying to follow themselves
#         if current_user == user_to_follow:
#             return error_response("Cannot follow yourself", 400)
        
#         # Check if already following
#         if current_user in user_to_follow.followers:
#             return success_response("Already following", data={"following": True})
        
#         # Add to followers
#         user_to_follow.followers.append(current_user)
#         db.session.commit()
        
#         return success_response("User followed", data={
#             "following": True,
#             "followers_count": user_to_follow.followers.count()
#         })
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"{str(e)}")
    

# @user_bp.route('/users/<string:user_id>/follow', methods=['DELETE'])
# @jwt_required()
# @limiter.exempt
# def unfollow_user(user_id):
#     try:
#         # current_user_id = get_jwt_identity()
#         user_to_unfollow = User.query.get(user_id)
        
#         if not user_to_unfollow:
#             return error_response("User not found", 404)
        
#         # Remove from followers if exists
#         if current_user in user_to_unfollow.followers:
#             user_to_unfollow.followers.remove(current_user)
#             db.session.commit()
        
#         return success_response("User unfollowed", data={
#             "following": False,
#             "followers_count": user_to_unfollow.followers.count()
#         })
    
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"{str(e)}")





# v3
from datetime import datetime, timedelta, timezone
import re, json, secrets, requests, sqlalchemy as sa, traceback
# from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from requests.exceptions import ConnectionError, Timeout, RequestException
from urllib.parse import urlencode
# from flask_jwt_extended import jwt_optional, get_jwt_claims // deprecated
from flask_jwt_extended import get_jwt, jwt_required, get_jwt_identity, current_user  # Instead of get_jwt_claims
from jsonschema import validate, ValidationError
from sqlalchemy import desc, func
from flask import (
    current_app, make_response, redirect, session, render_template, 
    url_for, request
)

from web.apis.models.languages import Language
from web.apis.models.pages import Page
from web.apis.utils.get_or_create import get_or_create
from web.apis.utils.decorators import access_required
from web.apis.utils.uploader import uploader
from web.apis.utils.users.email import handle_verify_email

from web.apis.utils.users.helpers import (
    _construct_default_callback_url, _is_valid_callback_url, generate_secure_code, 
    handle_reset_password
)
# from web.apis.utils.users.sms_service import send_password_reset_sms, send_verification_sms # brevo
from web.apis.utils.users.termii_msg_service import send_password_reset_sms, send_verification_sms # termii
from web.extensions import db, csrf, fake, limiter
from web.apis.utils.helpers import user_ip
from web.apis.models.roles import Role
from web.apis.models.users import User
from web.apis.utils.serializers import (
    PageSerializer, error_response, success_response
)

from web.apis.schemas.user import (
    enhanced_validation, friendly_error, sanitize_input, signin_schema, signup_schema, request_schema, recover_password_schema, 
    process_token_schema, complete_password_reset_schema, validTokenSchema, change_password_schema, validate_email_format, 
    validate_phone_format, validate_username_format
)

from flask_jwt_extended import get_jwt_identity, jwt_required
from flask import make_response
from flask_limiter.util import get_remote_address

from web.apis.utils.users import email as emailer
from web.apis.utils.redis_service import redis_service

from web.apis.utils.oauth_providers import get_oauth2providers
from web.extensions import redis as redis_clients, logger
from web.apis import api_bp as user_bp

from flask_expects_json import expects_json
from jsonschema import ValidationError
import traceback


# Requests form route
@user_bp.route('/users/message', methods=['POST'])
@csrf.exempt
def send_message():
    try:
        
        data = request.get_json()
        
        name = data.get('name')
        email = data.get('email')
        phone = data.get('phone')
        details = data.get('details')
        concern = data.get('concern')
        budget = int(data.get('budget', 0))

        # Validate email and request content
        if not email or not phone or not details:
            return error_response('Email, Phone & Details  Are Required')

        # Validate the data against the schema
        try:
            validate(instance=data, schema=request_schema)
        except ValidationError as e:
            return error_response(e.message)
        
        # Prepare email content for support
        subject = "[Incoming Requests ] from {}".format(email)
        text_body = f"From: {email} (Phone: {phone})\n\nDetails:\n{details}"
        
        context = {
            "name":name,
            "email":email, 
            "phone":phone, 
            "budget":budget, 
            "concern":concern,
            "details":details,
        }
        
        html_body = render_template('email/requests.html', **context)

        # Send email to support team
        emailer.send_email(
            subject=subject,
            # sender=email, // can be omitted if 'DEFAULT_MAIL_SENDER' is configured
            recipients=[current_app.config['MAIL_USERNAME'], "chrisjsmez@gmail.com"],  # The contact email for receiving messages
            text_body=text_body,
            html_body=html_body
        )

        return success_response(f'Your Request has been submitted successfully. Thank you!')
    
    except ConnectionError:
            traceback.print_exc()
            return error_response("No internet connection. pls check your network and try again.")

    except Timeout:
        traceback.format_exc()
        return error_response("The request timed out. Please try again later.")

    except RequestException as e:
        traceback.print_exc()
        return error_response(f"error: {str(e)}")
    
    except Exception as e:
        traceback.format_exc()
        return error_response(str(e))

# Updated route handlers with proper validation order and additional checks

# Enhanced signup with social account merging
@user_bp.route("/users/signup", methods=['POST'])
@csrf.exempt
@limiter.exempt
@jwt_required(optional=True)
@enhanced_validation(signup_schema)
def signup():
    try:
        user_identity = get_jwt_identity()
        if user_identity:
            return error_response("You're already signed in. Logout first to create new accounts.")
        
        if request.content_type != 'application/json':
            return error_response("Content-Type must be application/json")
        
        data = getattr(request, 'validated_json', request.get_json())
        if not data:
            return error_response("Invalid JSON data.")

        # Check for existing user details
        existing_username = db.session.scalar(sa.select(User).where(User.username == data['username']))
        if existing_username:
            return error_response("This username is already taken. Please choose a different one.")

        existing_email = db.session.scalar(sa.select(User).where(User.email == data['email']))
        if existing_email:
            # Check if this is a social-only account that can be merged
            if existing_email.oauth_providers and not existing_email.password:
                return error_response("An account with this email exists via social login. Please sign in with your social account first, then set a password.")
            return error_response("An account with this email address already exists. Try logging in instead if it's yours.")

        existing_phone = db.session.scalar(sa.select(User).where(User.phone == data['phone']))
        if existing_phone:
            return error_response("This phone number is already registered, you probably should try logging in instead instead.")

        # admin-only
        role = get_or_create(db.session, Role, {'name': "user"}, name="user")[0]

        try:
            user = User(
                username=data['username'],
                email=data['email'],
                phone=data['phone'],
                name=data.get('name', ''),
                ip=user_ip()
            )
            user.roles.append(role)
            user.set_password(data['password'])
            db.session.add(user)
            db.session.flush()
            db.session.commit()

            # Send welcome email & # Send verification email
            try:
                emailer.verify_email(user)

                if user.phone:
                    try:
                        # generate a short verification code and send via the imported function
                        sms_code = generate_secure_code(5)
                        send_verification_sms(user.phone, sms_code)
                    except Exception as sms_err:
                        print(f"Failed to send verification SMS: {sms_err}")

                emailer.welcome_email(user)
                
            except Exception as e:
                print(f"Failed to send welcome email: {e}")

            response_data = user.get_summary()
            response_data.update({"redirect": "./auth/signin"})

            return success_response("Sign up successful.", data=response_data)

        except sa.exc.IntegrityError as e:
            db.session.rollback()
            print(f"IntegrityError: {str(e)}")
            return error_response("This username, email, or phone number is already taken.")
    
    except Exception as e:
        db.session.rollback()
        error_message = traceback.format_exc()
        print(error_message)
        return error_response(str(e))

@user_bp.route("/users/signin", methods=['POST'])
@csrf.exempt
@limiter.limit("10 per minute")
@jwt_required(optional=True)
@enhanced_validation(signin_schema)  # Use the enhanced validation decorator
def signin():
    try:
        if request.content_type != 'application/json' or not request.json:
            return error_response("Content-Type must be application/json & JSON payload expected.")

        if current_user:
            return success_response(
                f"signed in already as {current_user.username}", 
                data={"redirect": '/account'}
            )

        # Get the validated data from the decorator
        data = getattr(request, 'validated_json', request.get_json())

        # Authentication logic - the username field can be username, email, or phone
        user = User.query.filter(
            sa.or_(
                User.email == data['username'],
                User.phone == data['username'],
                User.username == data['username']
            )
        ).first()
        
        if user and user.check_password(data['password']):
            access_token = user.make_token(token_type='access')
            refresh_token = user.make_token(token_type='refresh')

            user_data = user.get_summary()
            user_data['access_token'] = access_token
            user_data['refresh_token'] = refresh_token

            response = make_response(
                success_response("Sign in successful", data=user_data)
            )

            # Set secure cookies
            response.set_cookie('access_token', access_token, httponly=True, secure=True, samesite='Strict')
            response.set_cookie('access_token_cookie', access_token, httponly=True, secure=True, samesite='Strict')
            response.set_cookie('refresh_token_cookie', refresh_token, httponly=True, secure=True, samesite='Strict')
            response.set_cookie('refresh_token', refresh_token, httponly=True, secure=True, samesite='Strict')

            return response
        
        return error_response("Invalid username or password.", status_code=401)

    except Exception as e:
        traceback.print_exc()
        return error_response(f"Error signing in: {e}", status_code=400)

@user_bp.route('/users/authorize/<provider>')
@jwt_required(optional=True)
@limiter.exempt
def oauth2_authorize(provider):
    """
    Initialize OAuth flow for specified provider
    """
    try:

        # ===============================
        print("===== Incoming OAuth2 Authorize =====")
        print(f"Provider: {provider}")

        # Fix: Correct spelling
        print(f"Referrer: {request.referrer}")
        print(f"Origin: {request.headers.get('Origin')}")
        print(f"Client-Callback-Url: {request.headers.get('"Client-Callback-Url"')}")
        
        # Who sent it
        ip = request.headers.get('X-Forwarded-For', request.remote_addr)
        print(f"Client IP: {ip}")
        print(f"User-Agent: {request.headers.get('User-Agent')}")

        # What was sent
        print(f"Query Params (GET): {request.args.to_dict()}")

        # ===============================

        # Check if the user is already authenticated
        if get_jwt_identity() is not None:
            user_data = current_user.get_summary() if current_user else {}
            return success_response(f"Already signed in", data={
                "redirect": "/users/personal",
                "user": user_data
            })
            
        
        # print(request.json)
            
        # oauth2providers = get_oauth2providers(current_app).get(provider.lower())
        provider_data = get_oauth2providers(current_app).get(provider.lower())
        
        # provider_data = oauth2providers.get(provider.lower())
        if provider_data is None:
            return error_response(f"OAuth provider '{provider}' not supported", status_code=404)

        # Check if provider is configured
        if not provider_data.get('client_id') or not provider_data.get('client_secret'):
            return error_response(f"{provider} OAuth is not configured", status_code=503)

        # Generate secure state parameter
        oauth2_state = secrets.token_urlsafe(32)
        
        # Store state with provider and timestamp for security
        state_data = {
            'provider': provider.lower(),
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'ip': user_ip()
        }
        
        redis_clients.setex(f'oauth2_state:{oauth2_state}', 600, str(state_data))  # 10-minute expiration
        
        # Get client callback URL from headers or use default
        client_callback_url = request.headers.get('Client-Callback-Url') or request.referrer
        if client_callback_url:
            redis_clients.setex(f'callback_url:{oauth2_state}', 600, client_callback_url)
            # redis_clients.setex(f'client_callback_reference:{oauth2_state}', client_callback_url)
        
        # Build redirect URI for this server
        redirect_uri = url_for('apis.oauth2_callback', provider=provider.lower(), _external=True)
        
        # Build authorization URL
        auth_params = {
            'client_id': provider_data['client_id'],
            'redirect_uri': redirect_uri,
            'response_type': 'code',
            'scope': ' '.join(provider_data['scopes']),
            'state': oauth2_state,
        }
        
        # Add provider-specific parameters
        if provider.lower() == 'apple':
            auth_params['response_mode'] = 'form_post'
        elif provider.lower() == 'linkedin':
            auth_params['scope'] = ' '.join(provider_data['scopes'])
        
        authorization_url = f"{provider_data['authorize_url']}?{urlencode(auth_params)}"
        
        return success_response(f"Redirecting to {provider} for authentication", data={
            "redirect": authorization_url,
            "provider": provider,
            "state": oauth2_state
        })
    
    except Exception as e:
        traceback.print_exc()
        return error_response(f"Authentication initialization failed: {str(e)}", status_code=500)


@user_bp.route('/users/callback/<provider>', methods=['GET', 'POST'])
@jwt_required(optional=True)
@limiter.exempt
def oauth2_callback(provider):
    """
    Handle OAuth callback from providers
    """
    # Helper function to handle redirects with error messages
    def handle_error_redirect(error_message, status_code=400):
        # Try to get client callback URL from state if available
        oauth2_state = request.args.get('state') or request.form.get('state')
        client_callback_url = None
        
        if oauth2_state:
            try:
                client_callback_url = redis_clients.get(f'callback_url:{oauth2_state}')
                if client_callback_url:
                    if isinstance(client_callback_url, bytes):
                        client_callback_url = client_callback_url.decode('utf-8')
                    
                    # Clean up Redis data
                    redis_clients.delete(f'oauth2_state:{oauth2_state}')
                    redis_clients.delete(f'callback_url:{oauth2_state}')
                    
                    # Redirect to client with error
                    error_data = {
                        "success": False,
                        "error": error_message,
                        "status_code": status_code
                    }
                    return redirect(f"{client_callback_url}?{urlencode(error_data)}")
            except Exception:
                pass  # Fall back to referrer or default
        
        # Fallback to referrer if available
        if request.referrer:
            error_data = {
                "success": False,
                "error": error_message,
                "status_code": status_code
            }
            return redirect(f"{request.referrer}?{urlencode(error_data)}")
        
        # Final fallback to API response
        return error_response(error_message, status_code=status_code)

    try:
        # Check if user is already authenticated
        if get_jwt_identity() is not None:
            oauth2_state = request.args.get('state') or request.form.get('state')
            client_callback_url = None
            
            if oauth2_state:
                try:
                    client_callback_url = redis_clients.get(f'callback_url:{oauth2_state}')
                    if client_callback_url:
                        if isinstance(client_callback_url, bytes):
                            client_callback_url = client_callback_url.decode('utf-8')
                        
                        # Clean up Redis data
                        redis_clients.delete(f'oauth2_state:{oauth2_state}')
                        redis_clients.delete(f'callback_url:{oauth2_state}')
                        
                        # Redirect to client with success
                        user_data = current_user.get_summary() if current_user else {}
                        success_data = {
                            "success": True,
                            "message": "Already authenticated",
                            "redirect": "/users/personal",
                            "user": json.dumps(user_data)
                        }
                        return redirect(f"{client_callback_url}?{urlencode(success_data)}")
                except Exception:
                    pass
            
            # Fallback to referrer if available
            if request.referrer:
                user_data = current_user.get_summary() if current_user else {}
                success_data = {
                    "success": True,
                    "message": "Already authenticated",
                    "redirect": "/users/personal",
                    "user": json.dumps(user_data)
                }
                return redirect(f"{request.referrer}?{urlencode(success_data)}")
                
            return success_response("Already authenticated", data={"redirect": "/users/personal"})

        provider_data = get_oauth2providers(current_app).get(provider.lower())
        
        if provider_data is None:
            return handle_error_redirect(f"Provider '{provider}' not found", 404)

        # Handle authentication errors from provider
        if 'error' in request.args or 'error' in request.form:
            error_description = request.args.get('error_description') or request.form.get('error_description') or 'Authentication failed'
            return handle_error_redirect(f"Authentication error: {error_description}", 400)

        # Validate state parameter
        oauth2_state = request.args.get('state') or request.form.get('state')
        if not oauth2_state:
            return handle_error_redirect("Missing state parameter", 400)
        
        stored_state_data = redis_clients.get(f'oauth2_state:{oauth2_state}')
        if not stored_state_data:
            return handle_error_redirect("Invalid or expired state parameter", 401)

        # Get authorization code
        auth_code = request.args.get('code') or request.form.get('code')
        if not auth_code:
            return handle_error_redirect("Missing authorization code", 400)

        # Exchange code for access token
        redirect_uri = url_for('apis.oauth2_callback', provider=provider.lower(), _external=True)
        
        token_data = {
            'client_id': provider_data['client_id'],
            'client_secret': provider_data['client_secret'],
            'code': auth_code,
            'grant_type': 'authorization_code',
            'redirect_uri': redirect_uri,
        }

        headers = {'Accept': 'application/json'}
        if provider.lower() == 'apple':
            headers['Content-Type'] = 'application/x-www-form-urlencoded'

        token_response = requests.post(
            provider_data['token_url'],
            data=token_data,
            headers=headers,
            timeout=30
        )

        if token_response.status_code != 200:
            return handle_error_redirect(f"Failed to obtain access token: {token_response.text}", 401)

        token_json = token_response.json()
        access_token = token_json.get('access_token')
        if not access_token:
            return handle_error_redirect("No access token received from provider", 401)

        # Get user information from provider
        user_info = None
        if provider_data['userinfo']['url']:
            user_response = requests.get(
                provider_data['userinfo']['url'],
                headers={'Authorization': f'Bearer {access_token}'},
                timeout=30
            )
            
            if user_response.status_code != 200:
                return handle_error_redirect("Failed to retrieve user information", 401)
            
            user_info = user_response.json()
        else:
            # For Apple, user info comes in the token response or form data
            user_info = token_json.get('id_token_payload', {})
            if request.form.get('user'):
                user_data = json.loads(request.form.get('user'))
                user_info.update(user_data)

        # Extract user data using provider-specific extractors
        email = provider_data['userinfo']['email'](user_info)
        name = provider_data['userinfo']['name'](user_info)
        picture = provider_data['userinfo']['picture'](user_info)
        provider_id = provider_data['userinfo']['id'](user_info)
        
        # Extract phone number if available (check multiple possible keys)
        phone = None
        phone_keys = ['phone', 'phone_number', 'phoneNumber', 'mobile', 'mobile_number', 'mobileNumber']
        
        for phone_key in phone_keys:
            if phone_key in provider_data['userinfo'] and callable(provider_data['userinfo'][phone_key]):
                try:
                    phone = provider_data['userinfo'][phone_key](user_info)
                    if phone:  # Break if we found a valid phone number
                        break
                except Exception as e:
                    print(f"Failed to extract phone number from '{phone_key}': {e}")
                    continue

        if not email:
            return handle_error_redirect("Email not provided by OAuth provider", 400)

        # Find existing user or create new one
        user = db.session.scalar(sa.select(User).where(User.email == email))
        
        if user is None:
            # Create new user
            username = email.split('@')[0]
            # Ensure username is unique
            counter = 1
            original_username = username
            while db.session.scalar(sa.select(User).where(User.username == username)):
                username = f"{original_username}{counter}"
                counter += 1

            # Get default role
            role = get_or_create(db.session, Role, {'name': "user"}, name="user")[0]
            
            user = User(
                email=email,
                username=username,
                name=name or '',
                avatar=picture or '',
                phone=phone or '',  # Add phone number support
                oauth_providers=provider.lower(),
                ip=user_ip(),
                isvalid_email=True,  # OAuth users are considered verified
                provider_id=provider_id
            )
            user.set_password(secrets.token_urlsafe(16))  # Random password
            user.roles.append(role)
            
            db.session.add(user)
            db.session.commit()
            
            # Send welcome email
            try:
                emailer.welcome_email(user)
            except Exception as e:
                print(f"Failed to send welcome email: {e}")
        
        else:
            # Update existing user's OAuth provider info if not already set
            if provider.lower() not in (user.oauth_providers or ''):
                providers = user.oauth_providers.split(',') if user.oauth_providers else []
                providers.append(provider.lower())
                user.oauth_providers = ','.join(providers)
                
            # Update user info if needed
            if not user.name and name:
                user.name = name
            if not user.avatar and picture:
                user.avatar = picture
            if not user.phone and phone:
                user.phone = phone
            if not user.provider_id and provider_id:
                user.provider_id = provider_id
                
            user.last_seen = datetime.utcnow()
            db.session.commit()

        # Generate JWT tokens
        access_token_jwt = user.make_token(token_type='access')
        refresh_token_jwt = user.make_token(token_type='refresh')

        # Prepare response data
        user_summary = user.get_summary()
        response_data = {
            "success": True,
            "access_token": access_token_jwt,
            "refresh_token": refresh_token_jwt,
            "user": json.dumps(user_summary),
            "provider": provider,
            "redirect": "/users/personal"
        }

        # Clean up Redis state data
        redis_clients.delete(f'oauth2_state:{oauth2_state}')
        
        # Get client callback URL
        client_callback_url = redis_clients.get(f'callback_url:{oauth2_state}')
        if client_callback_url:
            if isinstance(client_callback_url, bytes):
                client_callback_url = client_callback_url.decode('utf-8')
            redis_clients.delete(f'callback_url:{oauth2_state}')
            
            # Redirect to client with tokens
            return redirect(f"{client_callback_url}?{urlencode(response_data)}")

        # If no client callback, fallback to referrer
        if request.referrer:
            return redirect(f"{request.referrer}?{urlencode(response_data)}")
            
        # Final fallback: create response with cookies
        response = make_response(success_response(f"{provider} authentication successful", data=response_data))
        
        # Set secure cookies
        cookie_options = {
            'httponly': True,
            'secure': current_app.config.get('HTTPS_ONLY', False),
            'samesite': 'Strict',
            'max_age': current_app.config.get('JWT_ACCESS_TOKEN_EXPIRES', timedelta(hours=1)).total_seconds()
        }
        
        response.set_cookie('access_token', access_token_jwt, **cookie_options)
        response.set_cookie('refresh_token', refresh_token_jwt, **cookie_options)
        
        return response

    except requests.Timeout:
        return handle_error_redirect("Authentication request timed out", 408)
    except requests.RequestException as e:
        traceback.print_exc()
        return handle_error_redirect(f"Network error during authentication: {str(e)}", 503)
    except Exception as e:
        traceback.print_exc()
        return handle_error_redirect(f"Authentication failed: {str(e)}", 500)


@user_bp.route('/users/link-social', methods=['POST'])
@jwt_required()
@limiter.exempt
def link_social_account():
    """
    Link a social account to existing user account
    """
    try:
        data = request.get_json()
        if not data:
            return error_response("No data provided", status_code=400)
        
        provider = data.get('provider', '').lower()
        if provider not in oauth2providers:
            return error_response("Invalid provider", status_code=400)
        
        # This would typically be called after OAuth flow
        # Implementation depends on your specific requirements
        
        user = current_user
        if provider not in (user.oauth_providers or ''):
            providers = user.oauth_providers.split(',') if user.oauth_providers else []
            providers.append(provider)
            user.oauth_providers = ','.join(providers)
            db.session.commit()
        
        return success_response(f"{provider} account linked successfully")
    
    except Exception as e:
        return error_response(f"Failed to link account: {str(e)}", status_code=500)

@user_bp.route('/users/unlink-social/<provider>', methods=['DELETE'])
@jwt_required()
@limiter.exempt
def unlink_social_account(provider):
    """
    Unlink a social account from user account
    """
    try:
        user = current_user
        if not user.oauth_providers:
            return error_response("No linked social accounts", status_code=400)
        
        providers = user.oauth_providers.split(',')
        if provider.lower() not in providers:
            return error_response(f"{provider} account is not linked", status_code=400)
        
        # Check if user has password or other OAuth providers
        providers.remove(provider.lower())
        if not providers and not user.password_hash:
            return error_response("Cannot unlink last authentication method. Set a password first.", status_code=400)
        
        user.oauth_providers = ','.join(providers) if providers else None
        db.session.commit()
        
        return success_response(f"{provider} account unlinked successfully")
    
    except Exception as e:
        return error_response(f"Failed to unlink account: {str(e)}", status_code=500)

@user_bp.route('/users/linked-accounts', methods=['GET'])
@jwt_required()
@limiter.exempt
def get_linked_accounts():
    """
    Get user's linked social accounts
    """
    try:
        user = current_user
        linked_accounts = []
        
        if user.oauth_providers:
            providers = user.oauth_providers.split(',')
            for provider in providers:
                if provider in oauth2providers:
                    linked_accounts.append({
                        'provider': provider,
                        'linked_at': user.created_at.isoformat(),  # This could be more specific
                        'can_unlink': len(providers) > 1 or user.password_hash is not None
                    })
        
        return success_response("Linked accounts retrieved", data={
            'linked_accounts': linked_accounts,
            'has_password': user.password_hash is not None,
            'total_methods': len(linked_accounts) + (1 if user.password_hash else 0)
        })
    
    except Exception as e:
        return error_response(f"Failed to get linked accounts: {str(e)}", status_code=500)

@user_bp.route('/users/<user_id>', methods=['PUT', 'POST'])
@user_bp.route('/users', methods=['PUT'])
@jwt_required()
@limiter.exempt
def update_user(user_id=None):
    try:
        # Get the user to update
        if user_id is not None:
            user = User.get_user(username=user_id)
            if not user:
                return error_response("User not found.", status_code=404)
        else:
            user = current_user
            
        # Handle both JSON and multipart data
        data = None
        has_files = False
        
        if request.content_type and 'multipart/form-data' in request.content_type:
            data = request.form.to_dict()
            has_files = bool(request.files)
        elif request.content_type == 'application/json':
            data = request.json
        else:
            # Fallback for other content types
            data = request.form.to_dict() if request.form else request.json
            has_files = bool(request.files)
        
        if not data and not has_files:
            return error_response("No data provided for update.", status_code=400)
        
        # Sanitize input data only if it exists
        if data:
            data = sanitize_input(data)
        
        # Restrict access to only the account owner or an admin
        if current_user.id != user.id and not getattr(current_user, "is_admin", False):
            return error_response("Unauthorized: Only the account owner or admin can update this user.", status_code=403)

        # Handle your existing validation logic for JSON data
        if data:
            # Your existing email validation
            if 'email' in data and data['email'] != user.email:
                if not validate_email_format(data['email']):
                    return error_response("Invalid email format", status_code=400)
                if db.session.scalar(sa.select(User).where(User.email == data['email'])):
                    return error_response('Please use a different email address')
            
            # Your existing phone validation  
            if 'phone' in data and data['phone'] != user.phone:
                if not validate_phone_format(data['phone']):
                    return error_response("Phone number must contain only digits (10-15 characters)", status_code=400)
                if db.session.scalar(sa.select(User).where(User.phone == data['phone'])):
                    return error_response('Please use a different phone number')
            
            # Your existing username validation
            if 'username' in data and data['username'] != user.username:
                if not validate_username_format(data['username']):
                    return error_response("Username must contain only letters, numbers, and underscores (3-30 characters)", status_code=400)
                if db.session.scalar(sa.select(User).where(User.username == data['username'])):
                    return error_response('Please use a different username')

            # Your existing password validation
            if 'current_password' in data and not user.check_password(data['current_password']):
                return error_response('Current password is incorrect')

            if 'confirm_password' in data and data['confirm_password'] != data.get('new_password'):
                return error_response('Confirm password does not match new password')

            # Update user attributes with your existing logic
            if 'name' in data:
                if data['name'] and not re.match(r"^[a-zA-Z\s'-]{2,100}$", data['name']):
                    return error_response(f"Name must contain only letters, spaces, hyphens, and apostrophes (2-100 characters) {data['name']}")
                user.name = data['name']
            
            if 'username' in data:
                user.username = data['username']
            if 'phone' in data:
                user.phone = data['phone']
            if 'email' in data:
                user.email = data['email']
            if 'about_me' in data:
                if len(data['about_me']) > 1000:
                    return error_response("About me section cannot exceed 1000 characters")
                user.about_me = data['about_me']
            if 'avatar' in data:
                user.avatar = data['avatar']
            if 'cover_image' in data:
                user.cover_image = data['cover_image']
            if 'website' in data:
                user.website = data['website']
            
            # Your existing DOB handling
            if 'dob' in data:
                if data['dob']:
                    try:
                        user.dob = datetime.strptime(data['dob'], '%Y-%m-%d').date()
                    except ValueError:
                        return error_response("Invalid date format. Use YYYY-MM-DD")
                else:
                    user.dob = None
            
            # Your existing languages handling
            if 'languages' in data:
                user.languages = []
                for lang_id in data['languages']:
                    language = Language.query.get(lang_id)
                    if language:
                        user.languages.append(language)

            # Your existing password update
            if 'new_password' in data and data['new_password']:
                if len(data['new_password']) < 3:
                    return error_response("New password must be at least 8 characters long")
                user.set_password(data['new_password'])

        # NEW: Handle file uploads
        if has_files and request.files:
            # Handle avatar upload
            if 'avatar' in request.files:
                avatar_file = request.files['avatar']
                if avatar_file and avatar_file.filename:
                    try:
                        # Use your existing uploader function
                        avatar_url, error = uploader(
                            avatar_file, 
                            upload_subdir='users/avatars'
                        )
                        if error:
                            return error_response(f"Avatar upload failed: {error}")
                        user.avatar = avatar_url
                    except Exception as e:
                        return error_response(f"Avatar upload failed: {str(e)}")
            
            # Handle cover image upload
            if 'cover_image' in request.files:
                cover_file = request.files['cover_image']
                if cover_file and cover_file.filename:
                    try:
                        # Use your existing uploader function
                        cover_url, error = uploader(
                            cover_file, 
                            upload_subdir='users/covers'
                        )
                        if error:
                            return error_response(f"Cover image upload failed: {error}")
                        user.cover_image = cover_url
                    except Exception as e:
                        return error_response(f"Cover image upload failed: {str(e)}")

        user.updated_at = func.now()

        # Commit changes
        db.session.commit()
        
        # Get updated user data
        updated_user_data = user.get_summary()
        
        # Your existing token refresh logic
        email_changed = 'email' in data and data['email'] != user.email if data else False
        phone_changed = 'phone' in data and data['phone'] != user.phone if data else False
        username_changed = 'username' in data and data['username'] != user.username if data else False
        
        if email_changed or phone_changed or username_changed:
            # Generate new tokens for security
            access_token = user.make_token(token_type='access')
            refresh_token = user.make_token(token_type='refresh')

            updated_user_data['access_token'] = access_token
            updated_user_data['refresh_token'] = refresh_token

            response = make_response(
                success_response(
                    f"{user.username} updated successfully.",
                    data=updated_user_data
                )
            )

            # Set cookies for web clients
            response.set_cookie('access_token', access_token, httponly=True, secure=True, samesite='Strict')
            response.set_cookie('access_token_cookie', access_token, httponly=True, secure=True, samesite='Strict')
            response.set_cookie('refresh_token_cookie', refresh_token, httponly=True, secure=True, samesite='Strict')
            response.set_cookie('refresh_token', refresh_token, httponly=True, secure=True, samesite='Strict')
            
            return response
        
        return success_response("User updated successfully.", data=updated_user_data)
    
    except Exception as e:
        print(f"Error updating user: {e}")
        db.session.rollback()
        return error_response(f"An error occurred while updating user: {str(e)}")

# ++++++++++++++++

@user_bp.route("/users/refresh-token", methods=['POST', 'GET'])
@limiter.exempt
@jwt_required(refresh=True, optional=True)  # Ensure the user is sending a valid refresh token
def refresh_token():
    try:
        # Get the identity of the current user (from the refresh token)
        # current_user = get_jwt_identity()
        user = current_user

        # Ensure the current user is valid
        if user:
            # Create a new access token
            new_access_token = user.make_token(token_type='access')

            # Create response object
            response = make_response(success_response(
                "Token refreshed successfully",
                data={
                    "access_token": new_access_token,
                    "redirect": "url_for('showcase.index')"
                }
            ))

            # Set cookies for web clients
            response.set_cookie('access_token_cookie', new_access_token, httponly=True, secure=True, samesite='Strict')

            return response

        # If user not found or authentication failed
        return error_response("User not found.")

    except Exception as e:
        traceback.print_exc()
        return error_response(f"Error refreshing token: {str(e)}")

@user_bp.route("/users/signout", methods=['GET', 'POST'])
@jwt_required()
@limiter.exempt
def signout():
    try:
        # Get the JWT token from the current request
        token = get_jwt()
        # Respond to the client (success response with a redirect or message)
        data = {
            "access_token": None,
            "refresh_token": None,
            "redirect": "/signin"
            }
        
        # Create a response object
        response = make_response(
            success_response("Sign out successful.", data=data)
        )
        # Remove the cookies
        response.delete_cookie('access_token')
        response.delete_cookie('refresh_token')
        
        # Add the token to a blacklist (using the token's jti)
        from web.extensions import redis as r
        r.sadd("blacklist", token['jti'])

        # Mark the user as offline in the database (optional)
        current_user.online = False
        db.session.commit()

        return response

    except Exception as e:
        return error_response(f'Error signing out: {str(e)}')

@user_bp.route('/users/change-password', methods=['PUT'])
@limiter.exempt
@jwt_required()
def change_password():
    """Allow authenticated users to change their password."""
    try:
        if not get_jwt_identity():
            return error_response("You are not authenticated. sign-in first", data={"redirect": url_for('apis.signin')})

        data = request.json
        
        try:
            validate(instance=data, schema=change_password_schema)
        except ValidationError as e:
            # return error_response(f"Validation error: {e.message}")
            return error_response(friendly_error(e))
        
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        confirm_password = data.get('confirm_password')

        if not all([current_password, new_password, confirm_password]):
            return error_response("All fields are required.", status_code=400)

        if new_password != confirm_password:
            return error_response("New password and confirmation do not match.", status_code=400)

        if not current_user.check_password(current_password):
            return error_response("Current password is incorrect.", status_code=403)

        current_user.set_password(new_password)
        db.session.commit()

        return success_response("Password changed successfully.")

    except Exception as e:
        return error_response(f"Unexpected error: {str(e)}", status_code=500)

# v2
@user_bp.route("/users/recover-password", methods=['POST'])
@jwt_required(optional=True)
@expects_json(recover_password_schema)
@limiter.limit("15 per minute")
def recover_password():
    """
    Initiate password recovery process with client callback support.
    
    Expected payload:
    {
        "username": "user@example.com",
        "rememberFor30Days": false,
        "callback_url": "https://your-frontend.com/auth/verify-recovery"
    }
    
    Headers (optional):
    - X-Callback-URL: Alternative way to specify callback URL
    - Origin: Will be used as fallback for callback URL construction
    """
    try:
        # Check authentication status
        current_user_identity = get_jwt_identity()
        if current_user_identity:
            logger.info(f"Authenticated user {current_user_identity} attempted password recovery")
            return error_response(
                "You are already signed in. Please sign out first to recover a different account's password.",
                data={"redirect": url_for('showcase.index')},
                status_code=400
            )

        # Get and validate request data
        data = request.get_json()
        username = data['username'].strip()
        remember_preference = data.get('rememberFor30Days', False)
        
        # Get callback URL from multiple sources with priority
        # callback_url = (
        #     data.get('callback_url') or 
        #     request.headers.get('X-Callback-URL') or
        #     self._construct_default_callback_url()
        # )
        
        callback_url = (
            data.get('callback_url')
            or request.headers.get('X-Callback-URL')
            or _construct_default_callback_url()
        )

        if not username:
            return error_response('Username cannot be empty.', status_code=400)

        # Validate callback URL
        if callback_url and not _is_valid_callback_url(callback_url):
            return error_response('Invalid callback URL provided.', status_code=400)

        # Rate limiting check
        client_ip = get_remote_address()
        attempts, allowed = redis_service.increment_rate_limit(
            f"{client_ip}:{username}", 
            window=300, 
            limit=5
        )
        
        if not allowed:
            logger.warning(f"Rate limit exceeded for recovery attempt: {client_ip}:{username}")
            return error_response(
                'Too many recovery attempts. Please try again in 5 minutes.',
                status_code=429
            )

        # Find user by identifier
        user = User.get_user(username)
        
        if not user:
            # Security: Always return success to prevent user enumeration
            logger.warning(f"Password recovery attempted for non-existent user: {username}")
            return success_response(
                'If an account exists with that identifier, recovery instructions have been sent.',
                data={"message": "If an account exists with that identifier, recovery instructions have been sent."}
                # data={"message": "Please check your email for recovery instructions."}
            )

        # Check user account status
        if hasattr(user, 'is_active') and not user.is_active:
            logger.warning(f"Password recovery attempted for inactive user: {user.id}")
            return error_response('Account is inactive. Please contact support.', status_code=400)

        # Generate secure verification code
        verification_code = generate_secure_code()
        
        # Generate verification codes (separate for email and SMS)
        email_verification_code = generate_secure_code(6)
        sms_verification_code = verification_code  # must match the stored code
        
        # Generate secure reset token
        recover_token = user.make_token(token_type="recover_password")
        
        # Construct recovery link
        if callback_url:
            # Use client-specified callback URL
            recovery_link = f"{callback_url.rstrip('/')}?token={recover_token}"
        else:
            # Fallback to backend route (for direct API usage)
            recovery_link = url_for('users.process_token', token=recover_token, _external=True)
        
        # # print(recover_token, recovery_link)
        # Store recovery data in Redis
        recovery_data = {
            'verification_code': verification_code or email_verification_code,
            'user_id': user.id,
            'username': username,
            'remember_preference': remember_preference,
            'client_ip': client_ip,
            'user_agent': request.headers.get('User-Agent', 'Unknown'),
            'callback_url': callback_url,
            'recovery_link': recovery_link,
            'token': recover_token
        }
        
        if not redis_service.set_recovery_data(
            user.id, 
            recovery_data, 
            current_app.config['PASSWORD_RECOVERY_CODE_EXPIRY']
        ):
            logger.error(f"Failed to store recovery data for user {user.id}")
            return error_response(
                'Unable to process recovery request. Please try again.',
                status_code=500
            )
        
        # Prepare user object for email template
        user.verification_code = verification_code
        user.remember_preference = remember_preference
        user.recovery_link = recovery_link
        user.recovery_token = recover_token
        user.client_ip = client_ip
        user.user_agent = request.headers.get('User-Agent', 'Unknown')
        
        # # Send recovery email
        # try:
            
        #     email_sent = emailer.recover_password_email(user)
        #     if not email_sent:
        #         logger.error(f"Failed to send recovery email to user <{user.email, user.id, email_sent}>")
        #         return error_response(
        #             'Unable to send recovery email. Please try again later.',
        #             status_code=500
        #         )
                
        # except Exception as email_error:
        #     traceback.print_exc()
        #     logger.error(f"Email sending error for user {user.id}: {str(email_error)}")
        #     return error_response(
        #         'Unable to send recovery email. Please try again later.',
        #         status_code=500
        #     )
        
        # Send recovery via email and SMS
        email_sent = False
        sms_sent = False
        
        try:
            # Send email with verification code
            email_sent = emailer.recover_password_email(user)
            if not email_sent:
                logger.error(f"Failed to send recovery email to user {user.id}")
        except Exception as email_error:
            traceback.print_exc()
            logger.error(f"Email sending error for user {user.id}: {str(email_error)}")
        
        # Send SMS if phone number available
        if user.phone:
            try:
                sms_sent = send_password_reset_sms(user.phone, sms_verification_code)
                if not sms_sent:
                    logger.warning(f"Failed to send recovery SMS to {user.phone}")
            except Exception as sms_error:
                traceback.print_exc()
                logger.error(f"SMS sending error for user {user.id}: {str(sms_error)}")
        
        # Check if at least one method succeeded
        if not email_sent and not sms_sent:
            redis_service.delete_recovery_data(user.id)
            return error_response(
                'Unable to send recovery codes. Please try again later.',
                status_code=500
            )
        
        # Prepare response
        response_data = {
            'expires_in': '10 minutes',
            'next_step': 'Check your email or phone for recovery instructions',
        }
        
        logger.info(f"Password recovery initiated for user {user.id} via {username}")
        
        return success_response(
            'Recovery instructions have been sent to your email. Please check your inbox.',
            data=response_data
        )

    except ValidationError as ve:
        logger.warning(f"Invalid recovery request: {str(ve)}")
        return error_response(
            'Invalid request format. Please check your input.',
            status_code=400
        )
    
    except Exception as e:
        logger.error(f"Password recovery error: {str(e)}")
        traceback.print_exc()
        return error_response(
            'An unexpected error occurred. Please try again later.',
            status_code=500
        )

@user_bp.route("/users/verify-recovery-code", methods=['POST'])
@jwt_required(optional=True)
@expects_json(process_token_schema)
@limiter.limit("10 per minute")
def verify_recovery_code():
    """
    Verify recovery code and optionally complete password reset.
    
    Expected payload:
    {
        "token": "recovery_token",
        "verification_code": "ABC12",
        "new_password": "optional_new_password",
        "confirm_password": "optional_confirmation"
    }
    """
    try:
        data = request.get_json()
        token = data['token']
        verification_code = data.get('verification_code', '').upper()
        new_password = data.get('new_password')
        confirm_password = data.get('confirm_password')

        # Validate token
        valid_token = User.check_token(token)
        if not valid_token or valid_token.get("token_type") != 'recover_password':
            return error_response('Invalid or expired token.', status_code=400)

        # Find user
        email = valid_token.get('email')
        user = User.get_user(email)
        if not user:
            return error_response('User not found.', status_code=404)

        # Get recovery data from Redis
        recovery_data = redis_service.get_recovery_data(user.id)
        if not recovery_data:
            return error_response(
                'Recovery session expired. Please start the recovery process again.',
                status_code=400
            )

        # Verify code
        if not verification_code:
            return error_response('Verification code is required.', status_code=400)

        stored_code = recovery_data.get('verification_code')
        if stored_code != verification_code:
            logger.warning(f"Invalid recovery code attempt for user {user.id}")
            # return error_response(f'Invalid verification code. {stored_code, verification_code}', status_code=400)
            return error_response(f'Invalid verification code.', status_code=400)

        # If passwords provided, complete the reset
        if new_password and confirm_password:
            if new_password != confirm_password:
                return error_response('Passwords do not match.', status_code=400)
            
            # Update password
            user.set_password(new_password)
            user.save()
            
            # Clean up recovery data
            redis_service.delete_recovery_data(user.id)
            
            logger.info(f"Password successfully reset for user {user.id}")
            
            return success_response(
                'Password has been successfully reset. You can now sign in with your new password.',
                data={"redirect": url_for('auth.signin')}
            )
        
        # Just verification, return success for next step
        return success_response(
            'Verification code confirmed. You can now set your new password.',
            data={
                "verified": True,
                "token": token,
                "next_step": "Set your new password"
            }
        )

    except Exception as e:
        logger.error(f"Recovery verification error: {str(e)}")
        traceback.print_exc()
        return error_response(
            'An error occurred during verification. Please try again.',
            status_code=500
        )

@user_bp.route("/users/complete-password-reset", methods=['POST'])
@jwt_required(optional=True)
@expects_json(complete_password_reset_schema)
@limiter.limit("10 per minute")
def complete_password_reset():
    """Complete password reset after code verification."""
    try:
        data = request.get_json()
        token = data['token']
        verification_code = data['verification_code'].upper()
        new_password = data['new_password']
        confirm_password = data['confirm_password']

        # Validation
        if not all([token, verification_code, new_password, confirm_password]):
            return error_response('All fields are required.', status_code=400)

        # Password confirmation check
        if new_password != confirm_password:
            return error_response('Passwords do not match.', status_code=400)

        # Validate token
        valid_token = User.check_token(token)
        if not valid_token or valid_token.get("token_type") != 'recover_password':
            return error_response('Invalid or expired token.', status_code=400)

        # Find user
        email = valid_token.get('email')
        user = User.query.filter_by(email=email).first()
        if not user:
            return error_response('User not found.', status_code=404)

        # Get and verify recovery data
        recovery_data = redis_service.get_recovery_data(user.id)
        if not recovery_data:
            return error_response(
                'Recovery session expired. Please start over.',
                status_code=400
            )

        if recovery_data.get('verification_code') != verification_code:
            return error_response('Invalid verification code.', status_code=400)

        # Update password
        user.set_password(new_password)
        db.session.commit()
        
        # Clean up
        redis_service.delete_recovery_data(user.id)
        
        logger.info(f"Password reset completed for user {user.id}")
        

        return success_response(
            'Password successfully reset. You can now sign in with your new password.',
            data={"redirect": "/auth/signin"}
        )

    except Exception as e:
        logger.error(f"Password reset completion error: {str(e)}")
        traceback.print_exc()
        return error_response(
            'Failed to reset password. Please try again.',
            status_code=500
        )

# # Unified route to handle all token-related actions (reset password, email verification, etc.)
@user_bp.route("/users/process-token/<token>", methods=['GET', 'POST'])
@jwt_required(optional=True)
def process_token(token: str = None):
    try:
        # Ensure the token is provided
        if not token:
            return error_response('Invalid request. Token is missing.')

        # Gather and validate incoming data against the JSON schema
        data = request.json if request.is_json else {}
        
        # Include the token from the URL in the data if not present
        if 'token' not in data:
            data['token'] = token

        # Validate the incoming data against the schema
        try:
            validate(instance=data, schema=validTokenSchema)
        except ValidationError as e:
            return error_response(friendly_error(e))

        # Validate the token
        valid_token = User.check_token(data['token'])
        if not valid_token:
            return error_response('Invalid or expired token.')

        # Determine the type of token
        token_type = valid_token["token_type"]

        # Handle token types
        email = valid_token.get('email')
        user = User.query.filter_by(email=email).first()
        if not user:
            return error_response(f'User not found with this email address: {email}')

        if token_type == 'reset_password':
            verification_code = data.get('verification_code')
            if not verification_code:
                return error_response('Verification code is required.', status_code=400)

            # Validate the verification code from the session using the email as the key
            stored_code = session.get(email)
            if stored_code != verification_code:
                return error_response('Invalid verification code.', status_code=403)

            # Optionally clear the verification code from the session after use
            session.pop(email, None)

            return handle_reset_password(user, data)

        elif token_type == 'verify_email':
            return handle_verify_email(user)

        # If the token type is unknown, return an error
        return error_response('Unexpected error with token type.')

    except Exception as e:
        traceback.print_exc()
        return error_response(f'An error occurred: {str(e)}')


# ========================== VERIFICATION AUTH ====================

@user_bp.route("/users/initiate-signup", methods=['POST'])
@csrf.exempt
# @limiter.limit("10 per hour")
@limiter.exempt
@jwt_required(optional=True)
@enhanced_validation(signup_schema)
def initiate_signup():
    """
    Step 1: Validate user data and send verification codes
    Does NOT create user in database yet
    """
    try:
        user_identity = get_jwt_identity()
        if user_identity:
            return error_response("You're already signed in. Logout first to create new accounts.")
        
        if request.content_type != 'application/json':
            return error_response("Content-Type must be application/json")
        
        data = getattr(request, 'validated_json', request.get_json())
        
        # print(data)
        
        if not data: 
            return error_response("Invalid JSON data.")

        # Check for existing user details
        existing_username = db.session.scalar(sa.select(User).where(User.username == data['username']))
        if existing_username:
            return error_response("This username is already taken. Please choose a different one.")

        existing_email = db.session.scalar(sa.select(User).where(User.email == data['email']))
        if existing_email:
            if existing_email.oauth_providers and not existing_email.password:
                return error_response("An account with this email exists via social login. Please sign in with your social account first.")
            return error_response("An account with this email address already exists.")

        existing_phone = db.session.scalar(sa.select(User).where(User.phone == data['phone']))
        if existing_phone:
            return error_response("This phone number is already registered.")

        # Generate verification codes
        email_code = generate_secure_code(5)
        phone_code = generate_secure_code(5)
        
        # Generate temporary token for this signup session
        signup_token = secrets.token_urlsafe(32)
        
        # Store signup data in Redis (expires in 10 minutes)
        signup_data = {
            'username': data['username'],
            'email': data['email'],
            'phone': data['phone'],
            'name': data.get('name', ''),
            'password': data['password'],  # Store hashed in production
            'email_code': email_code,
            'phone_code': phone_code,
            'ip': user_ip(),
            'created_at': datetime.now(timezone.utc).isoformat()
        }
        
        redis_key = f'signup_pending:{signup_token}'
        redis_clients.setex(redis_key, 600, json.dumps(signup_data))  # 10 min expiry
        
        # Create temporary user object for email template
        temp_user = type('TempUser', (), {
            'email': data['email'],
            'phone': data['phone'],
            'name': data.get('name', data['username']),
            'username': data['username'],
            'email_verification_code': email_code,
            'phone_verification_code': phone_code
        })()
        
        
        # Send verification emails/SMS
        try:
            # Send email with verification code
            email_sent = emailer.send_verification_code_email(temp_user)
            if not email_sent:
                logger.error(f"Failed to send verification email to {data['email']}")
                return error_response("Unable to send verification email. Please try again.")
            
            # Send SMS with verification code (implement your SMS service)
            sms_sent = send_verification_sms(data['phone'], phone_code)
            if not sms_sent:
                logger.warning(f"Failed to send verification SMS to {data['phone']}")
                # Continue anyway - user can use email code
                
        except Exception as email_error:
            traceback.print_exc()
            logger.error(f"Verification sending error: {str(email_error)}")
            # Clean up Redis data
            redis_clients.delete(redis_key)
            return error_response("Unable to send verification codes. Please try again.")
        
        response_data = {
            'token': signup_token,
            'email': data['email'],
            'phone': data['phone'],
            'expires_in': '10 minutes',
            'next_step': 'Verify the codes sent to your email and phone'
        }
        
        logger.info(f"Signup initiated for {data['email']}")
        
        return success_response(
            "Verification codes sent! Please check your email and phone.",
            data=response_data
        )

    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return error_response(str(e))


@user_bp.route("/users/verify-signup", methods=['POST'])
@csrf.exempt
@limiter.limit("500 per minute")
@jwt_required(optional=True)
def verify_signup():
    """
    Step 2: Verify codes and create user account
    At least one of email or phone must be verified
    """
    try:
        user_identity = get_jwt_identity()
        if user_identity:
            return error_response("You're already signed in.")
        
        data = request.get_json()
        if not data:
            return error_response("Invalid JSON data.")
        
        token = data.get('token')
        email_code = data.get('email_code', '').strip().upper()
        phone_code = data.get('phone_code', '').strip().upper()
        
        if not token:
            return error_response("Verification token is required.")

        # If both email and phone are missing, reject
        if not email_code and not phone_code:
            return error_response("At least one of email or phone verification code is required.")
        
        # Rate limiting check
        client_ip = get_remote_address()
        attempts, allowed = redis_service.increment_rate_limit(
            f"verify_signup:{client_ip}", 
            window=300, 
            limit=10
        )
        
        if not allowed:
            return error_response("Too many verification attempts. Please try again later.", status_code=429)
        
        # Get signup data from Redis
        redis_key = f'signup_pending:{token}'
        signup_data_str = redis_clients.get(redis_key)
        
        if not signup_data_str:
            return error_response("Verification session expired. Please sign up again.", status_code=400)
        
        if isinstance(signup_data_str, bytes):
            signup_data_str = signup_data_str.decode('utf-8')
        
        signup_data = json.loads(signup_data_str)

        # Verification flags
        email_verified = False
        phone_verified = False
        
        # Verify email if provided
        if email_code:
            if signup_data['email_code'] != email_code:
                return error_response("Invalid email verification code.", status_code=400)
            email_verified = True
        
        # Verify phone if provided
        if phone_code:
            if signup_data['phone_code'] != phone_code:
                return error_response("Invalid phone verification code.", status_code=400)
            phone_verified = True
        
        # If neither verified successfully (should not happen)
        if not (email_verified or phone_verified):
            return error_response("At least one verification code must be correct.", status_code=400)
        
        # Create user
        role = get_or_create(db.session, Role, {'name': "user"}, name="user")[0]
        
        try:
            user = User(
                username=signup_data['username'],
                email=signup_data['email'],
                phone=signup_data['phone'],
                name=signup_data.get('name', ''),
                ip=signup_data['ip'],
                isvalid_email=email_verified,
                isvalid_phone=phone_verified,
            )
            user.roles.append(role)
            user.set_password(signup_data['password'])
            db.session.add(user)
            db.session.flush()
            db.session.commit()
            
            # Clean up Redis
            redis_clients.delete(redis_key)
            
            # Send welcome email (if email verified)
            if email_verified:
                try:
                    emailer.welcome_email(user)
                except Exception as e:
                    logger.error(f"Failed to send welcome email: {e}")
            
            response_data = user.get_summary()
            response_data.update({"redirect": "/auth/signin"})
            
            logger.info(f"User {user.username} successfully created after verification")
            
            return success_response(
                "Account created successfully! You can now sign in.",
                data=response_data
            )
            
        except sa.exc.IntegrityError as e:
            db.session.rollback()
            redis_clients.delete(redis_key)
            logger.error(f"IntegrityError during user creation: {str(e)}")
            return error_response("This account information is already in use.")
    
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return error_response(f"Verification failed: {str(e)}")


@user_bp.route("/users/resend-verification", methods=['POST'])
@csrf.exempt
@limiter.limit("5 per hour")
@jwt_required(optional=True)
def resend_verification():
    """
    Resend verification code for email or phone
    """
    try:
        data = request.get_json()
        if not data:
            return error_response("Invalid JSON data.")
        
        token = data.get('token')
        resend_type = data.get('type')  # 'email' or 'phone'
        
        if not token or resend_type not in ['email', 'phone']:
            return error_response("Invalid request parameters.")
        
        # Get signup data from Redis
        redis_key = f'signup_pending:{token}'
        signup_data_str = redis_clients.get(redis_key)
        
        if not signup_data_str:
            return error_response("Verification session expired. Please sign up again.", status_code=400)
        
        if isinstance(signup_data_str, bytes):
            signup_data_str = signup_data_str.decode('utf-8')
        
        signup_data = json.loads(signup_data_str)
        
        # Generate new code
        new_code = generate_secure_code(5)
        
        # Update the code in Redis
        if resend_type == 'email':
            signup_data['email_code'] = new_code
            
            # Create temp user for email
            temp_user = type('TempUser', (), {
                'email': signup_data['email'],
                'name': signup_data.get('name', signup_data['username']),
                'email_verification_code': new_code
            })()
            
            # Resend email
            email_sent = emailer.send_verification_code_email(temp_user)
            if not email_sent:
                return error_response("Failed to send verification email.")
                
        else:  # phone
            signup_data['phone_code'] = new_code
            
            # Resend SMS
            sms_sent = send_verification_sms(signup_data['phone'], new_code)
            if not sms_sent:
                return error_response("Failed to send verification SMS.")
        
        # Update Redis with new code (extend expiry)
        redis_clients.setex(redis_key, 600, json.dumps(signup_data))
        
        logger.info(f"Verification code resent for {resend_type}: {signup_data.get(resend_type)}")
        
        return success_response(f"New {resend_type} verification code sent successfully.")
    
    except Exception as e:
        traceback.print_exc()
        return error_response(f"Failed to resend code: {str(e)}")


# v3
@user_bp.route('/users', methods=['GET'])
@user_bp.route('/users/<identifier>', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_users(identifier=None):
    try:
        # Pagination for all users
        if identifier is None:
            page = request.args.get('page', 1, type=int)
            page_size = request.args.get('page_size', 5, type=int)

            paginated_users = User.query.order_by(desc(User.created_at)).paginate(page=page, per_page=page_size)
            data = PageSerializer(pagination_obj=paginated_users, resource_name="users").get_data()
            return success_response("Users fetched successfully", data=data)

        # First try to find as user
        user = None
        if identifier.isdigit():
            user = User.query.get(int(identifier))
        else:
            user = User.query.filter_by(username=identifier).first()

        # If not found as user, try to find as page
        page = None
        if not user:
            page = Page.query.filter_by(username=identifier).first()

        # If neither found, return 404
        if not user and not page:
            return error_response("Profile/Page not found.", status_code=404)

        # Determine the profile entity
        profile = user if user else page

        # Public data common to both users and pages
        public_data = { 
            "id": profile.id,
            "username": profile.username,
            "name": profile.name,
            "avatar": profile.avatar,
            "cover_image": profile.cover_image,
            "about_me": profile.about_me,
            "website": profile.website,
            "created_at": profile.created_at.isoformat(),
            "categories": [{"id": c.id, "name": c.name, "slug": c.slug} for c in profile.categories],
            "business_hours": profile.business_hours,
            "type": "user" if user else "page",
            "addresses": [address.get_summary() for address in profile.addresses],
            "is_following": current_user in user.followers if current_user and user else False,
            "is_own_profile": current_user == user if current_user else False,
        }
        
        # Add page-specific fields
        if page:
            public_data["slug"] = page.slug
        
        # Add stats to the main data object
        public_data["stats"] = {
            "products_count": profile.products.count(),
            "followers_count": profile.followers.count(),
            "rating": profile.get_average_rating()
        }
        
        # Check if current user is following this profile
        # public_data["is_following"] = False
        # if current_user:
        #     # Don't allow users to follow themselves
        #     if user and current_user.id != user.id:
        #         public_data["is_following"] = current_user in user.followers
        #     elif page and current_user.id != page.owner_id:
        #         public_data["is_following"] = current_user in page.followers
        
        # Add private info only for authorized owners/admins
        if current_user and hasattr(current_user, 'roles'):
            is_owner = False
            if user:
                is_owner = (str(current_user.id) == str(user.id) or 
                          current_user.email == user.email or 
                          current_user.username == user.username)
            elif page:
                is_owner = str(current_user.id) == str(page.owner_id)

            is_admin = any(role.name in ["admin", "dev", "user"] for role in current_user.roles)
            
            if is_owner or is_admin:
                private_data = {
                    "email": profile.email if hasattr(profile, 'email') else None,
                    "phone": profile.phone,
                    "address": profile.address if hasattr(profile, 'address') else None,
                }
                public_data.update(private_data)

        return success_response("Profile fetched successfully.", data=public_data)

    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", status_code=500)


@user_bp.route('/users/current', methods=['GET'])
@jwt_required()
@limiter.exempt
def get_current_user():
    try:
        user = User.get_user(current_user.id)
        if not user:
            return error_response("User not found.", status_code=404)

        data = user.get_summary(include_products=True, include_roles=True)
        return success_response("Current user fetched successfully.", data=data)

    except Exception as e:
        return error_response(f"An error occurred: {str(e)}", status_code=500)


# # Separate route for password changes (recommended)
@user_bp.route('/users/<user_id>', methods=['DELETE'])
@jwt_required()
@access_required('admin', 'editor', strict=False)  # Specify required roles
def delete_user(user_id=None):
    try:
        # return current_user.get_roles()
        if user_id is not None:
            # Check if the user_id is an integer
            if user_id.isdigit():
                # Query by user ID
                user = User.query.get(int(user_id))
            else:
                # Otherwise, treat it as a username and query by username
                user = User.query.filter_by(username=user_id).first()
                
            if not user:
                return error_response("User not found.", status_code=404)
            
            # Check if the current user is an admin or the user to be deleted
            if current_user.is_admin or current_user.id == user.id:
                # Delete the user
                db.session.delete(user)
                db.session.commit()
                return success_response("User deleted successfully.")
            else:
                return error_response("You do not have permission to delete this user.", status_code=403)
        
        return error_response(f"user cannot be none")
    
    except Exception as e:
        traceback.print_exc()
        return error_response(f"{str(e)}")
    

# NEW TODAY - 7/13/2025
@user_bp.route('/users/<string:user_id>/follow', methods=['POST'])
@jwt_required()
@limiter.exempt
def follow_user(user_id):
    try:
        # current_user_id = get_jwt_identity()
        user_to_follow = User.query.get(user_id)
        
        if not user_to_follow:
            return error_response("User not found", 404)
        
        # Ensure user is not trying to follow themselves
        if current_user == user_to_follow:
            return error_response("Cannot follow yourself", 400)
        
        # Check if already following
        if current_user in user_to_follow.followers:
            return success_response("Already following", data={"following": True})
        
        # Add to followers
        user_to_follow.followers.append(current_user)
        db.session.commit()
        
        return success_response("User followed", data={
            "following": True,
            "followers_count": user_to_follow.followers.count()
        })
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"{str(e)}")
    

@user_bp.route('/users/<string:user_id>/follow', methods=['DELETE'])
@jwt_required()
@limiter.exempt
def unfollow_user(user_id):
    try:
        # current_user_id = get_jwt_identity()
        user_to_unfollow = User.query.get(user_id)
        
        if not user_to_unfollow:
            return error_response("User not found", 404)
        
        # Remove from followers if exists
        if current_user in user_to_unfollow.followers:
            user_to_unfollow.followers.remove(current_user)
            db.session.commit()
        
        return success_response("User unfollowed", data={
            "following": False,
            "followers_count": user_to_unfollow.followers.count()
        })
    
    except Exception as e:
        traceback.print_exc()
        return error_response(f"{str(e)}")

