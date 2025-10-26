from datetime import datetime, timedelta, timezone
import traceback
from flask_jwt_extended import create_access_token, create_refresh_token, decode_token
from sqlalchemy import JSON, CheckConstraint, func, or_
from werkzeug.security import generate_password_hash, check_password_hash
from web.apis.models.languages import Language
from web.apis.models.reviews import Review
from web.apis.utils.serializers import error_response
from web.extensions import db, jwt
from web.apis.models.roles import users_roles
# from web.apis.models.products import products_users
from web.apis.models.pages import users_pages
# from web.apis.models.chats import user_group

# products_users = \
#     db.Table(
#         "products_users",
#         db.Column("user_id", db.Integer, db.ForeignKey("users.id")),
#         db.Column("product_id", db.Integer, db.ForeignKey("products.id"))
#         )

# # Example using SQLAlchemy (models.py)
products_users = db.Table('products_users',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True)
)

# 4 followers
users_followers = db.Table(
    'users_followers',
    db.Column('follower_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('followed_id', db.Integer, db.ForeignKey('users.id'), primary_key=True)
)

users_categories = db.Table(
    "users_categories",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id"), primary_key=True),
    db.Column("category_id", db.Integer, db.ForeignKey("categories.id"), primary_key=True)
)

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(300))
    username = db.Column(db.String(64), index=True, unique=True, nullable=False)
    email = db.Column(db.String(120), index=True, unique=True, nullable=False)
    phone = db.Column(db.String(120), index=True, unique=True, nullable=False)
    password = db.Column(db.String(512), nullable=False)
    about_me = db.Column(db.Text, nullable=True)
    dob = db.Column(db.Date, nullable=True)

    # Verification
    isvalid_email = db.Column(db.Boolean(), index=True, nullable=False, default=False)
    isvalid_phone = db.Column(db.Boolean, default=False, nullable=False)
    email_verified_at = db.Column(db.DateTime, nullable=True)
    phone_verified_at = db.Column(db.DateTime, nullable=True)
    
    # Contact Details
    phone = db.Column(db.String(120), index=True, unique=True)
    password = db.Column(db.String(512), nullable=False)
    about_me = db.Column(db.Text, nullable=True)
    dob = db.Column(db.Date, nullable=True)
    
    # Media
    avatar = db.Column(db.String(1000))
    cover_image = db.Column(db.String(1000))  # Added missing attribute
    
    # Contact Information
    # is_verified = db.Column(db.Boolean(), index=True, nullable=False, default=False)
    website = db.Column(db.String(500))  # Added missing attribute
    
    # Location
    address = db.Column(JSON)  # Using JSON for better performance
    latitude = db.Column(db.Float)  # Added for geolocation - should update always for riders
    longitude = db.Column(db.Float)  # Added for geolocation - should update always for riders
    
    # Business Information
    business_hours = db.Column(JSON, default=[  # Added missing attribute 
        {"day": "Monday", "opening": "09:00", "closing": "17:00", "closed": False},
        {"day": "Tuesday", "opening": "09:00", "closing": "17:00", "closed": False},
        {"day": "Wednesday", "opening": "09:00", "closing": "17:00", "closed": False},
        {"day": "Thursday", "opening": "09:00", "closing": "17:00", "closed": False},
        {"day": "Friday", "opening": "09:00", "closing": "17:00", "closed": False},
        {"day": "Saturday", "opening": "", "closing": "", "closed": True},
        {"day": "Sunday", "opening": "", "closing": "", "closed": True}
    ])
    page_name = db.Column(db.String(200), nullable=True)
    page_verified = db.Column(db.Boolean, default=False)
    
    oauth_providers = db.Column(db.String(300)) # google, github, email etc.
    provider_id = db.Column(db.String(50), nullable=True)
    ip = db.Column(db.String(50), nullable=True)
    last_seen = db.Column(db.DateTime, nullable=True)
    is_guest = db.Column(db.Boolean, default=False)
    online_status = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean(), nullable=False, default=True)
    
    
    # Rider-specific fields
    vehicle_type = db.Column(db.String(50), nullable=True)  # bike, car, van
    license_number = db.Column(db.String(100), nullable=True)
    is_available = db.Column(db.Boolean, default=False)  # For riders
    # current_location_lat = db.Column(db.Float, nullable=True)
    # current_location_lng = db.Column(db.Float, nullable=True)
    rating = db.Column(db.Float, default=0.0)
    total_deliveries = db.Column(db.Integer, default=0)
    

    is_deleted = db.Column(db.Boolean(), nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    
    # Many-to-many relationship with languages
    
    languages = db.relationship('Language', secondary="users_languages", back_populates='users')
    views = db.relationship("View", back_populates="users", lazy='dynamic')
    followers = db.relationship(
        'User',
        secondary='users_followers',
        primaryjoin='User.id == users_followers.c.followed_id',
        secondaryjoin='User.id == users_followers.c.follower_id',
        backref=db.backref('following', lazy='dynamic'),
        lazy='dynamic'
    )
    
    chats = db.relationship('Chat', back_populates='users')
    groups = db.relationship('Group', secondary='user_group', back_populates='users')
    
    compares = db.relationship(
        'Compare',
        back_populates='users',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )
    
    categories = db.relationship(
        'Category',
        secondary=users_categories,
        backref=db.backref('users', lazy='dynamic'),
        lazy='dynamic'
    )
    
    # comments = db.relationship('Comment', foreign_keys='Comment.user_id', back_populates='user', lazy='dynamic')
    reviews = db.relationship(
        'Review',
        foreign_keys='Review.user_id',
        back_populates='users',
        lazy='dynamic', 
        cascade='all, delete-orphan',  # SQLAlchemy cascades
        passive_deletes=True           # Enable database-level ON DELETE CASCADE
    )
    
    roles = db.relationship('Role', secondary=users_roles, back_populates='users')
    
    subscriptions = db.relationship('Subscription', back_populates='users', lazy=True)
    # usage = db.relationship('Usage', back_populates='user', lazy=True)
    
    favorites = db.relationship('Favorite', back_populates='users', lazy='dynamic')
    favorite_lists = db.relationship('FavoriteList', back_populates='users', lazy='dynamic')

    orders = db.relationship('Order', back_populates='users') #// orders already has a backref on user but now changed to back_populates.
    baskets = db.relationship('Basket', back_populates='users')
    addresses = db.relationship('Address', back_populates='users')
    stores = db.relationship('Store', back_populates='users') # delivery-stores-4-pickup-delivery
    pages = db.relationship('Page', secondary=users_pages, lazy='dynamic', back_populates='users')
    products = db.relationship('Product', secondary=products_users, lazy='dynamic', back_populates='users')
    promotions = db.relationship(
        'Promotion',
        secondary='promotables',
        back_populates='users',
        overlaps='promotions'
    )
    
    # promotions = relationship("Promotion", back_populates="users", overlaps="promotions")  
    # transactions = db.relationship('Transaction', foreign_keys='Comment.user_id', back_populates='user', lazy='dynamic')
    # transactions = db.relationship('Transaction', back_populates='user', lazy='dynamic') # // transaction has been removed
    payments = db.relationship('Payment', back_populates='users', lazy='dynamic')
    payment_methods = db.relationship('PaymentMethod', back_populates='users', lazy='dynamic')

    # Add database-level constraints
    __table_args__ = (
        CheckConstraint(
            "email ~ '^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$'",
            name='valid_email_format'
        ),
        CheckConstraint(
            "phone ~ '^[0-9]{10,15}$'",
            name='valid_phone_format'
        ),
        CheckConstraint(
            "username ~ '^[a-zA-Z0-9_]{3,30}$'",
            name='valid_username_format'
        ),
        CheckConstraint(
            "length(password) >= 60",  # Hashed passwords should be at least 60 chars
            name='hashed_password_length'
        ),
        CheckConstraint(
            "name IS NULL OR (name ~ '^[a-zA-Z\\s''\\-]{2,100}$' AND length(trim(name)) >= 2)",
            name='valid_name_format'
        ),
    )
    
    @staticmethod
    def get_user(username: str):
        """
        Static method to fetch a user from the database by username or user ID.
        
        Args:
            username (str): The username or user ID to search for.
        
        Returns:
            User: The user object if found, otherwise None.
        
        Raises:
            ValueError: If the username is empty.
        """
        if not username:
            raise ValueError("Username cannot be empty")
        
        # Attempt to fetch the user by either username or user ID
        user = db.session.query(User).filter(or_(User.username == username, User.email == username, User.phone == username, User.id == username)).first()
        
        return user

    def set_password(self, password: str) -> None:
        """Hashes the password using bcrypt/scrypt and stores it."""
        if not password:
            raise ValueError("Password cannot be empty")
        self.password = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Checks the hashed password using bcrypt."""
        if self.password is None:
            # return False
            raise ValueError(f"Password not set for this user [{self.username}].")
        return check_password_hash(self.password, password)

    def is_admin(self):
        return 'admin' in [r.name for r in self.roles]

    def is_not_admin(self):
        return not self.is_admin()

    def __repr__(self):
        return '<User {}>'.format(self.username)

    def get_roles(self):
        return [ r.name for r in self.roles ]

    def make_token(self, token_type: str = "access") -> str:
        """
        Generate a JWT token for the specified token type (e.g., access or refresh).
        - The access token expires in 15 minutes.
        - The refresh token expires in 30 days.

        Args:
            token_type (str): The type of token to create ("access" or "refresh").
        
        Returns:
            str: The generated JWT token.
        """
        try:
            # Prepare the additional claims (user summary data)
            # additional_claims = self.get_summary(include_roles=True) # TOO LARGE FOR A COOKIE AND BROWSERS MAY IGNORE.
            additional_claims = self.get_summary_mini(include_roles=True)

            # Add the token type to the claims
            additional_claims["token_type"] = token_type

            # Set expiration based on token type
            if token_type == "access":
                # expiration_time = timedelta(minutes=15)  # Access token expires in 15 minutes
                # expiration_time = timedelta(hours=3)  # Corrected here
                expiration_time = timedelta(days=10)  # Access token expires in 10 days
            elif token_type == "refresh":
                expiration_time = timedelta(days=30)  # Refresh token expires in 30 days
            elif token_type in ("reset_password", "recover_password", "verify_email"):
                expiration_time = timedelta(days=7)  # this token expires in 7 days
            else:
                raise ValueError(f"Invalid token type: {token_type}")

            # Add expiration claim to additional claims
            additional_claims["exp"] = datetime.now(timezone.utc) + expiration_time

            # Use the user's email as the 'sub' claim (subject)
            additional_claims['sub'] = str(self.email)  # Ensure 'sub' is a string

            if token_type == "access":
                # Create the access token with the provided claims
                token = create_access_token(identity=str(self.email), additional_claims=additional_claims)
            elif token_type == "refresh":
                # Create the refresh token with a longer expiration time
                token = create_refresh_token(identity=str(self.email), additional_claims=additional_claims)
            elif token_type in ("reset_password", "recover_password", "verify_email"):
                # create reset/verify token for passwords using jwt.
                token = create_access_token(identity=str(self.email), additional_claims=additional_claims)
            else:
                token = None
                
            # Inspect and print token contents
            # decoded_token = self.check_token(token)  # Disable signature verification
            # print(f"Generated {token_type} token: {decoded_token}")
            # logging.info(f"Generated {token_type} token: {decoded_token}")
            # decoded_token = decode(token, options={"verify_signature": False})  # Disable signature verification
            # logging.info(f"Generated {token_type} token: {decoded_token}")

            return token

        except Exception as e:
            # Log the exception (optional)
            traceback.print_exc()
            return None  # Return None in case of any error

    @staticmethod
    def check_token(token: str) -> dict:
        """
            Verifies and decodes a JWT token using the Flask app's SECRET_KEY.
            Returns the decoded token if valid, or an error message if invalid or expired.
        """
        try:
            
            # Decode the token using the app's SECRET_KEY (from flask_jwt_extended)
            token = decode_token(token)
            # print("decoded-token - ", token)
            return token

        except Exception:
            traceback.print_exc()
            return None

    def update_last_seen(self, user_id):
        user = self.query.get(user_id)
        if user:
            self.last_seen = func.now()
            db.session.commit()
    
    def get_average_rating(self):
        return db.session.query(
            func.coalesce(func.avg(Review.rating), 0.0)
        ).filter(
        Review.user_id == self.id 
        ).scalar()
    
    # language settings
    def get_default_language(self):
        """Get user's default language or system default (English)"""
        if self.languages:
            # Return first language if user has any
            return self.languages[0]
        else:
            # Return system default language (English)
            return Language.query.filter_by(is_default=True).first()
    
    # language settings
    def add_language(self, language):
        """Add a language to user's language list"""
        if language not in self.languages:
            self.languages.append(language)
    
    def remove_language(self, language):
        """Remove a language from user's language list"""
        if language in self.languages:
            self.languages.remove(language)
    
    def has_language(self, language):
        """Check if user has a specific language"""
        return language in self.languages
    
    
    def get_summary(self, include_products=False, include_roles=False, include_pages=False):
        default_lang = self.get_default_language()
        data = {
            'id': self.id,
            'name': self.name,
            'username': self.username,
            'email': self.email,
            'phone': self.phone,
            'about_me': self.about_me,
        
            "avatar": self.avatar,
            "cover_image": self.cover_image,
            
            "website": self.website,
            # "address": self.address,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "categories": [{"id": c.id, "name": c.name} for c in self.categories],
            "addresses": [ address.get_summary() for address in self.addresses],
            "type": 'user',
            "business_hours": self.business_hours,
            "stats": {
                "products_count": self.products.count(),
                "followers_count": self.followers.count(),
                "rating": self.get_average_rating()
            },
            "dob": self.dob.isoformat() if self.dob else None,
            "languages": [{'id': lang.id, 'name': lang.name, 'code': lang.code} for lang in self.languages],
            'default_language': {
            'id': default_lang.id,
            'name': default_lang.name,
            'code': default_lang.code
            } if default_lang else None
            #
            # "languages": [lang.get_summary() for lang in self.languages],
            # 'languages': [{'id': lang.id, 'name': lang.name, 'code': lang.code, 'is_default': lang.is_default} for lang in self.languages],
            # 'default_language': {
            #     'id': default_lang.id,
            #     'name': default_lang.name,
            #     'code': default_lang.code
            # } if default_lang else None,
        }
        
        if include_pages:
            data['pages'] = [ page.get_summary() for page in self.pages ]
            
        if include_roles:
            data['roles'] = self.get_roles()
            
        if include_products:
            # data['products'] = self.products.get_summary() // causees AttributeError: 'AppenderQuery' object has no attribute 'get_summary'
            data['products'] = [ product.get_summary() for product in self.products]
            # data['products'] = [
            #     {
            #         'id': product.id,
            #         'name': product.name,
            #     } for product in self.products
            # ]

        return data


    def get_summary_mini(self, **kwargs):
        data = {
            'id': self.id,
            'name': self.name,
            'username': self.username,
            'email': self.email,
            'phone': self.phone,
            'about_me': self.about_me,
        
            "avatar": self.avatar,
            "cover_image": self.cover_image,
            
            "website": self.website, "dob": self.dob.isoformat() if self.dob else None,
            "languages": [{'id': lang.id, 'name': lang.name, 'code': lang.code} for lang in self.languages],

            # "address": self.address,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

        if kwargs.get('include_roles', True):
            data['roles'] = self.get_roles() if self.roles else None
            
        return data

# Register a callback function that takes whatever object is passed in as the
# identity when creating JWTs and converts it to a JSON serializable format.
@jwt.user_identity_loader
def user_identity_lookup(user): 
    try:
        user = user.get('email', user['id'])
        return user.get('email', user)
    except Exception:
        return None

# Register a callback function that loads a user from your database whenever
# a protected route is accessed. This should return any python object on a
# successful lookup, or None if the lookup failed for any reason (for example
# if the user has been deleted from the database).
@jwt.user_lookup_loader
def user_lookup_callback(_jwt_header, jwt_data):
    identity = jwt_data["sub"]
    # return User.query.filter_by(or_(email=identity, id=identity)).one_or_none()
    return User.query.filter(
        or_(User.email == identity, User.id == identity)
    ).one_or_none()

# Callback function to check if a JWT exists in the database blocklist
from web.extensions import redis as r
@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload: dict) -> bool:
    jti = jwt_payload["jti"]
    # token = db.session.query(TokenBlocklist.id).filter_by(jti=jti).scalar() // db-way-of-doing-it
    # return token is not None  // db-way-of-doing-it
    return r.sismember("blacklist", jti) #  // redis-way-of-doing-it

# 
# Custom error response for missing token
@jwt.unauthorized_loader
def unauthorized_callback(error):
    try:
        messages = 'You should sign into Salesnet first to continue, kindly..'
        # messages = ['You should sign into Salesnet first to continue, kindly..', str(error), ]
        return error_response(messages=messages, status_code=401)
        # return error_response(f'valid token required - {error}', status_code=401)
    except Exception as e:
        return error_response(str(error), status_code=401)
    
# Custom error response for expired token
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return error_response('token has expired', status_code=401)

# Custom error response for fresh token requirement
@jwt.needs_fresh_token_loader
def fresh_token_required_response():
    return error_response('fresh token required', status_code=401)

@jwt.invalid_token_loader
def invalid_token_callback(error):
    return error_response(f'{error} Invalid token. Signature verification failed.', status_code=401)