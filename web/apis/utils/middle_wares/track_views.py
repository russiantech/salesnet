from functools import wraps
from flask import request, g, session
from flask_jwt_extended import current_user
from datetime import datetime, timezone, timedelta
import uuid
import hashlib
import traceback

from web.apis.models.views import View

class AutoTracker:
    """
    Automatic tracking system for views and interactions
    """
    
    @staticmethod
    def get_or_create_session_id():
        """Get or create a session ID for tracking anonymous users"""
        if 'tracking_session_id' not in session:
            session['tracking_session_id'] = str(uuid.uuid4())
        return session['tracking_session_id']
    
    @staticmethod
    def extract_tracking_data():
        """Extract all available tracking data from the current request"""
        try:
            # Get user ID if authenticated
            user_id = current_user.id
            
            # Get or create session ID
            session_id = AutoTracker.get_or_create_session_id()
            
            # Get IP address (handle proxies)
            ip_address = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
            if ip_address:
                ip_address = ip_address.split(',')[0].strip()
            
            # Get user agent
            user_agent = request.headers.get('User-Agent')
            
            # Get referrer
            referrer = request.headers.get('Referer')
            
            # Get additional headers that might be useful
            accept_language = request.headers.get('Accept-Language')
            
            return {
                'user_id': user_id,
                'session_id': session_id,
                'ip_address': ip_address,
                'user_agent': user_agent,
                'referrer': referrer,
                'accept_language': accept_language,
                'method': request.method,
                'endpoint': request.endpoint,
                'url': request.url,
                'query_params': dict(request.args)
            }
        except Exception as e:
            print(f"Error extracting tracking data: {e}")
            return {}
    
    @staticmethod
    def should_track_view(entity_type, entity_id, tracking_data):
        """
        Check if we should track this view (avoid duplicates and bot traffic)
        """
        try:
            # Don't track if no proper identifiers
            if not tracking_data.get('session_id') and not tracking_data.get('user_id'):
                return False
            
            # Don't track obvious bots
            user_agent = tracking_data.get('user_agent', '').lower()
            bot_indicators = ['bot', 'crawler', 'spider', 'scraper', 'monitoring']
            if any(indicator in user_agent for indicator in bot_indicators):
                return False
            
            # Check for recent duplicate views (within 5 minutes)
            cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=5)
            
            duplicate_query = View.query.filter(
                View.entity_type == entity_type,
                View.entity_id == entity_id,
                View.viewed_at >= cutoff_time
            )
            
            # Filter by user or session
            if tracking_data.get('user_id'):
                duplicate_query = duplicate_query.filter(View.user_id == tracking_data['user_id'])
            else:
                duplicate_query = duplicate_query.filter(View.session_id == tracking_data['session_id'])
            
            return duplicate_query.first() is None
            
        except Exception as e:
            print(f"Error checking if should track view: {e}")
            return True  # Default to tracking if check fails

def track_view(entity_type, extract_id_func=None):
    """
    Decorator to automatically track views for any endpoint
    
    Args:
        entity_type (str): Type of entity being viewed ('product', 'user', 'page')
        extract_id_func (callable): Function to extract entity ID from route parameters
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Execute the original function first
                result = f(*args, **kwargs)
                
                # Only track on successful responses
                if hasattr(result, 'status_code') and result.status_code >= 400:
                    return result
                
                # Extract tracking data
                tracking_data = AutoTracker.extract_tracking_data()
                
                # Extract entity ID
                if extract_id_func:
                    entity_id = extract_id_func(*args, **kwargs)
                else:
                    # Default: try to get from route parameters
                    entity_id = (kwargs.get('product_id') or 
                               kwargs.get('user_id') or 
                               kwargs.get('page_id') or 
                               kwargs.get('id'))
                
                if entity_id and AutoTracker.should_track_view(entity_type, entity_id, tracking_data):
                    # Track the view asynchronously if possible, or sync if not
                    try:
                        View.track_view(
                            entity_type=entity_type,
                            entity_id=entity_id,
                            **tracking_data
                        )
                    except Exception as e:
                        print(f"Error tracking view in decorator: {e}")
                        # Don't let tracking errors break the main functionality
                
                return result
                
            except Exception as e:
                print(f"Error in track_view decorator: {e}")
                # Always return the original function result even if tracking fails
                return f(*args, **kwargs)
        
        return decorated_function
    return decorator

# # Updated Product model method with automatic defaults
# class Product(db.Model):
#     # ... existing code ...
    
#     def track_view(self, **kwargs):
#         """Track a view for this product with automatic defaults"""
#         try:
#             # Extract tracking data automatically if not provided
#             if not kwargs:
#                 kwargs = AutoTracker.extract_tracking_data()
            
#             # Fill in missing required fields with defaults from request context
#             tracking_data = {
#                 'user_id': kwargs.get('user_id'),
#                 'session_id': kwargs.get('session_id'),
#                 'ip_address': kwargs.get('ip_address'),
#                 'user_agent': kwargs.get('user_agent'),
#                 'referrer': kwargs.get('referrer'),
#                 'metadata': kwargs.get('metadata', {})
#             }
            
#             # Use the View model's track_view method with entity pattern
#             view = View.track_view(
#                 entity_type='product',
#                 entity_id=self.id,
#                 **tracking_data
#             )
            
#             return view
            
#         except Exception as e:
#             print(f"Error tracking product view: {e}")
#             return None

# # Example usage in your product endpoints
# @product_bp.route('/products/<int:product_id>', methods=['GET'])
# @jwt_required(optional=True)
# @track_view('product', extract_id_func=lambda *args, **kwargs: kwargs.get('product_id'))
# def get_product_detail(product_id):
#     """
#     Get product details - automatically tracks view
#     """
#     try:
#         product = Product.query.get_or_404(product_id)
        
#         # Your existing logic here...
#         product_data = product.get_summary(
#             include_user=True,
#             include_page=True,
#             description=True
#         )
        
#         return success_response("Product retrieved successfully.", data=product_data)
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"An error occurred: {str(e)}", 500)

# @product_bp.route('/products/<string:slug>', methods=['GET'])
# @jwt_required(optional=True)
# @track_view('product', extract_id_func=lambda *args, **kwargs: Product.query.filter_by(slug=kwargs.get('slug')).first().id if Product.query.filter_by(slug=kwargs.get('slug')).first() else None)
# def get_product_by_slug(slug):
#     """
#     Get product by slug - automatically tracks view
#     """
#     try:
#         product = Product.query.filter_by(slug=slug).first_or_404()
        
#         product_data = product.get_summary(
#             include_user=True,
#             include_page=True,
#             description=True
#         )
        
#         return success_response("Product retrieved successfully.", data=product_data)
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"An error occurred: {str(e)}", 500)

# # Alternative approach: Middleware-based tracking
# class ViewTrackingMiddleware:
#     """
#     Middleware to automatically track views based on route patterns
#     """
    
#     def __init__(self, app=None):
#         self.app = app
#         if app is not None:
#             self.init_app(app)
    
#     def init_app(self, app):
#         app.before_request(self.before_request)
#         app.after_request(self.after_request)
    
#     def before_request(self):
#         """Store tracking data in g for later use"""
#         g.tracking_data = AutoTracker.extract_tracking_data()
#         g.request_start_time = datetime.now(timezone.utc)
    
#     def after_request(self, response):
#         """Track views after successful requests"""
#         try:
#             # Only track GET requests with successful responses
#             if (request.method == 'GET' and 
#                 response.status_code < 400 and 
#                 hasattr(g, 'tracking_data')):
                
#                 self._auto_track_from_route(response)
                
#         except Exception as e:
#             print(f"Error in view tracking middleware: {e}")
        
#         return response
    
#     def _auto_track_from_route(self, response):
#         """Automatically determine what to track based on the route"""
#         try:
#             endpoint = request.endpoint
#             tracking_data = g.tracking_data
            
#             # Define route patterns and their tracking configurations
#             route_patterns = {
#                 # Product routes
#                 'product_bp.get_product_detail': {
#                     'entity_type': 'product',
#                     'id_extractor': lambda: request.view_args.get('product_id')
#                 },
#                 'product_bp.get_product_by_slug': {
#                     'entity_type': 'product',
#                     'id_extractor': lambda: Product.query.filter_by(
#                         slug=request.view_args.get('slug')
#                     ).first().id if Product.query.filter_by(
#                         slug=request.view_args.get('slug')
#                     ).first() else None
#                 },
#                 # User profile routes
#                 'user_bp.get_user_profile': {
#                     'entity_type': 'user',
#                     'id_extractor': lambda: request.view_args.get('user_id')
#                 },
#                 # Page routes
#                 'page_bp.get_page_detail': {
#                     'entity_type': 'page',
#                     'id_extractor': lambda: request.view_args.get('page_id')
#                 }
#             }
            
#             if endpoint in route_patterns:
#                 config = route_patterns[endpoint]
#                 entity_id = config['id_extractor']()
                
#                 if entity_id:
#                     # Calculate view duration
#                     if hasattr(g, 'request_start_time'):
#                         duration = (datetime.now(timezone.utc) - g.request_start_time).total_seconds()
#                         tracking_data['metadata'] = tracking_data.get('metadata', {})
#                         tracking_data['metadata']['response_time_seconds'] = duration
                    
#                     # Track the view
#                     if AutoTracker.should_track_view(config['entity_type'], entity_id, tracking_data):
#                         View.track_view(
#                             entity_type=config['entity_type'],
#                             entity_id=entity_id,
#                             **tracking_data
#                         )
                        
#         except Exception as e:
#             print(f"Error in auto track from route: {e}")

# Usage in your app initialization
# def create_app():
#     app = Flask(__name__)
    
#     # ... other initialization ...
    
#     # Register the view tracking middleware
#     view_tracking = ViewTrackingMiddleware(app)
    
#     return app

# Alternative: Flask-Login integration for better user tracking
# from flask_login import current_user

# def get_current_user_id():
#     """Get current user ID from various auth systems"""
#     # JWT
#     jwt_user = get_jwt_identity()
#     if jwt_user:
#         return jwt_user
    
#     # Flask-Login
#     if hasattr(current_user, 'id') and current_user.is_authenticated:
#         return current_user.id
    
#     return None

# # Enhanced tracking with better user detection
# class EnhancedAutoTracker(AutoTracker):
    """Enhanced version with better user detection"""
    
    @staticmethod
    def extract_tracking_data():
        """Enhanced tracking data extraction"""
        base_data = AutoTracker.extract_tracking_data()
        
        # Try multiple ways to get user ID
        base_data['user_id'] = get_current_user_id()
        
        # Add more context
        base_data['metadata'] = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'route': request.endpoint,
            'method': request.method,
            'is_mobile': 'Mobile' in request.headers.get('User-Agent', ''),
            'query_params': dict(request.args),
            'content_type': request.headers.get('Content-Type'),
        }
        
        return base_data