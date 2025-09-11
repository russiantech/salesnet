# from sqlalchemy import func
# from web.extensions import db

# products_pages = \
#     db.Table(
#         "products_pages",
#         db.Column("page_id", db.Integer, db.ForeignKey("pages.id") ),
#         db.Column("product_id", db.Integer, db.ForeignKey("products.id") )
#         )

# users_pages = \
#     db.Table(
#         "users_pages",
#         db.Column("user_id", db.Integer, db.ForeignKey("users.id") ),
#         db.Column("page_id", db.Integer, db.ForeignKey("pages.id") )
#         )
# class Page(db.Model):
#     __tablename__ = 'pages'
#     __searchable__ = ['name', 'username', 'email', 'phone', 'description']

#     id = db.Column(db.Integer, primary_key=True)
#     address_id = db.Column(db.Integer, db.ForeignKey('addresses.id'))
#     name = db.Column(db.String(255), nullable=False)
#     username = db.Column(db.String(64), index=True, unique=True, nullable=False)
#     slug = db.Column(db.String(100), unique=True, nullable=False)
#     description = db.Column(db.Text, nullable=True)
#     avatar = db.Column(db.String(1000))
#     email = db.Column(db.String(120), index=True, unique=True, nullable=False)
#     valid_email = db.Column(db.Boolean(), index=True, nullable=False, default=False)
#     phone = db.Column(db.String(120), index=True, unique=True)
#     socials = db.Column(db.JSON, default=None)  # Socials: {'fb': '@chrisjsm', 'insta': '@chris', 'twit': '@chris', 'linkedin': '', 'whats': '@techa'}
#     address = db.Column(db.JSON)  # Location: {'region': 'USA', 'city': 'London', 'street': 'Beach House, 27 California', 'zipcode': '1099990'}
#     whats_app = db.Column(db.String(120), index=True, unique=True)
#     bank = db.Column(db.JSON)  # Bank accounts: {'opay': 702656127, 'fcmb': 5913408010}
#     password = db.Column(db.String(500), index=True, nullable=False)
#     reviews = db.Column(db.Integer)

#     is_published = db.Column(db.Boolean(), nullable=False, index=True, default=True)
#     is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
#     created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
#     updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

#     # Relationships
#     # user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
#     users = db.relationship('User', secondary=users_pages, lazy='dynamic', back_populates='pages')
#     products = db.relationship('Product', secondary=products_pages, lazy='dynamic', back_populates='pages')
#     promotions = db.relationship('Promotion', secondary='promotables',
#         back_populates='pages', lazy='dynamic')
#     addresses = db.relationship('Address', back_populates='pages')
#     stores = db.relationship('Store', back_populates='pages')
    
#     def get_summary(self, include_products=False, include_roles=False, include_pages=False):
#         """Generate a summary of the page instance."""
#         data = {
#             'id': self.id,
#             'name': self.name,
#             'avatar': self.avatar,
#             'email': self.email,
#             'phone': self.phone,
#             'description': self.description,
#             'created_at': self.created_at,
#             'updated_at': self.updated_at,
#         }
#         # Optionally include additional data based on flags (e.g., include products, roles, or pages)
#         if include_products:
#             data['products'] = [product.id for product in self.products]
#         if include_roles:
#             data['roles'] = [role.name for role in self.roles]
#         if include_pages:
#             data['pages'] = [page.id for page in self.pages]
#         return data


from sqlalchemy import JSON, func
from web.apis.models.reviews import Review
from web.extensions import db
# from sqlalchemy.dialects.postgresql import JSON
from web.apis.models.roles import pages_roles


# Association Tables
products_pages = db.Table(
    "products_pages",
    db.Column("page_id", db.Integer, db.ForeignKey("pages.id"), primary_key=True),
    db.Column("product_id", db.Integer, db.ForeignKey("products.id"), primary_key=True)
)

users_pages = db.Table(
    "users_pages",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id"), primary_key=True),
    db.Column("page_id", db.Integer, db.ForeignKey("pages.id"), primary_key=True)
)

pages_categories = db.Table(
    "pages_categories",
    db.Column("page_id", db.Integer, db.ForeignKey("pages.id"), primary_key=True),
    db.Column("category_id", db.Integer, db.ForeignKey("categories.id"), primary_key=True)
)

pages_followers = db.Table(
    'pages_followers',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('page_id', db.Integer, db.ForeignKey('pages.id'), primary_key=True)
)


class Page(db.Model):
    __tablename__ = 'pages'
    __searchable__ = ['name', 'username', 'email', 'phone', 'about_me']

    id = db.Column(db.Integer, primary_key=True)
    address_id = db.Column(db.Integer, db.ForeignKey('addresses.id'))
    
    # Basic Information
    name = db.Column(db.String(255), nullable=False)
    username = db.Column(db.String(64), index=True, unique=True, nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    about_me = db.Column(db.Text, nullable=True)
    
    # Media
    avatar = db.Column(db.String(1000))
    cover_image = db.Column(db.String(1000))  # Added missing attribute
    
    # Contact Information
    email = db.Column(db.String(120), index=True, unique=True, nullable=False)
    valid_email = db.Column(db.Boolean(), index=True, nullable=False, default=False)
    phone = db.Column(db.String(120), index=True, unique=True)
    website = db.Column(db.String(500))  # Added missing attribute
    
    # Location
    address = db.Column(JSON)  # Using JSON for better performance
    latitude = db.Column(db.Float)  # Added for geolocation
    longitude = db.Column(db.Float)  # Added for geolocation
    
    # Social & Financial
    socials = db.Column(JSON, default={})  # Default empty dict
    bank = db.Column(JSON, default={})  # Default empty dict
    whats_app = db.Column(db.String(120), index=True, unique=True)
    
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
    
    # Authentication
    password = db.Column(db.String(500), index=True, nullable=False)
    
    # Stats
    # reviews = db.Column(db.Integer, default=0)
    rating = db.Column(db.Float, default=0.0)  # Added for average rating
    
    # Status Flags
    is_published = db.Column(db.Boolean(), nullable=False, index=True, default=True)
    is_verified = db.Column(db.Boolean(), nullable=False, default=False)  # Added verification status
    is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    # Relationships
    views = db.relationship("View", back_populates="pages", lazy='dynamic')
    users = db.relationship('User', secondary=users_pages, lazy='dynamic', back_populates='pages')
    followers = db.relationship(
        'User',
        secondary=pages_followers,
        backref=db.backref('followed_pages', lazy='dynamic'),
        lazy='dynamic'
    )
    products = db.relationship('Product', secondary=products_pages, lazy='dynamic', back_populates='pages')
    promotions = db.relationship('Promotion', secondary='promotables',
        back_populates='pages', lazy='dynamic')
    addresses = db.relationship('Address', back_populates='pages')
    stores = db.relationship('Store', back_populates='pages')
    
    # Added missing categories relationship
    categories = db.relationship(
        'Category',
        secondary=pages_categories,
        backref=db.backref('pages', lazy='dynamic'),
        lazy='dynamic'
    )
    
    roles = db.relationship('Role', secondary=pages_roles, back_populates='pages')
    reviews = db.relationship('Review', back_populates='pages')
    
    def get_average_rating(self):
        """Calculate and cache average rating"""
        if not self.rating:  # Only calculate if not cached
            self.rating = db.session.query(
                func.coalesce(func.avg(Review.rating), 0.0)
            ).filter(
                Review.page_id == self.id
            ).scalar() or 0.0
            db.session.commit()
        return self.rating
    
    def get_roles(self):
        return [ r.name for r in self.roles ]

    def get_summary(self, include_products=False, include_roles=False, include_pages=False):
        """Generate a comprehensive summary of the page instance."""
        # Calculate stats if not already cached
        products_count = self.products.count()
        followers_count = self.followers.count()
        rating = self.get_average_rating()
        
        data = {
            'id': self.id,
            'name': self.name,
            'avatar': self.avatar,
            'email': self.email,
            'phone': self.phone,
            # 'description': self.description,
            'about_me': self.about_me,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'slug': self.slug,
            'cover_image': self.cover_image,
            'website': self.website,
            'addresses': [ address.get_summary() for address in self.addresses],
            'business_hours': self.business_hours,
            'socials': self.socials,
            # 'categories': [{"id": c.id, "name": c.name} for c in self.categories],
            'categories': [{'id': c.id, 'name': c.name, 'slug':c.slug } for c in self.categories],
            'type': 'page',
            'stats': {
                "products_count": products_count,
                "followers_count": followers_count,
                "rating": rating
            }
        }
        
        # Optionally include additional data
        if include_products:
            data['products'] = [product.get_summary() for product in self.products]
        
        if include_roles:
            data['roles'] = self.get_roles()
            
        # if include_pages:
        #     data['pages'] = [page.id for page in self.pages]
        

            
        return data