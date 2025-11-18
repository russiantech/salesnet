from datetime import datetime, timedelta, timezone
from flask import url_for
from slugify import slugify
from sqlalchemy import event, func, or_, case, and_
from sqlalchemy.ext.hybrid import hybrid_property, hybrid_method

# from web.apis.models.comments import Comment
from web.apis.models.favorites import Favorite
from web.apis.models.plans import Subscription
from web.apis.models.reviews import Review
from web.apis.models.views import View
from web.extensions import db
from web.apis.models.users import products_users
from web.apis.models.categories import products_categories
from web.apis.models.tags import products_tags
from web.apis.models.pages import products_pages
from web.apis.models.orders import OrderItem, Order

import traceback

class Product(db.Model):
    __tablename__ = 'products'
    
    __table_args__ = (
        db.Index('ix_product_name', 'name'),
        db.Index('ix_product_slug', 'slug'),
        db.Index('ix_product_price', 'price'),
        db.Index('ix_product_description', 'description', mysql_length=255),
        db.Index('ix_product_status', 'status'),
        db.Index('ix_product_created_at', 'created_at'),    
        db.Index('ix_product_status_created', 'status', 'created_at'),
        db.Index('ix_product_price_status', 'price', 'status'),
        # Additional indexes for metrics
        db.Index('ix_product_is_active', 'is_active'),
        db.Index('ix_product_is_deleted', 'is_deleted'),
        db.Index('ix_product_listing_type', 'listing_type'),
    )

    id = db.Column(db.Integer, primary_key=True) 
    name = db.Column(db.String(255), nullable=False)
    slug = db.Column(db.String(255), unique=True, index=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    version = db.Column(db.Integer, default=0)
    
    condition = db.Column(db.Enum(
        'new', 'used', 'fair', 'good', name='product_condition'
    ), default='new', nullable=True)
    
    status = db.Column(db.Enum(
        'draft', 'published', 'archived', name='product_status'
    ), default='draft', nullable=False)
    
    listing_type = db.Column(db.Enum(
        'product', 'service', 'rental', 'property', 'vehicle', name='listing_types'
    ), default='product', nullable=True)
    
    # Pricing & Inventory
    # price = db.Column(db.Numeric(10,2), nullable=False)
    price = db.Column(db.Numeric(20, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False)
    average_rating = db.Column(db.Numeric(3,2), default=0, nullable=True)
    currency = db.Column(db.String(3), default='USD')
    deposit_amount = db.Column(db.Numeric(10,2))
    security_deposit = db.Column(db.Numeric(10,2))

    # Type-Specific Fields
    type_specific = db.Column(db.JSON)
    
    # Temporal Fields
    available_from = db.Column(db.DateTime)
    available_to = db.Column(db.DateTime)
    publish_on = db.Column(db.DateTime, index=True, default=func.now())
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    is_deleted = db.Column(db.Boolean(), nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

    # Relationships (keeping your existing ones)
    sales = db.relationship("Sale", back_populates="products")
    views = db.relationship("View", back_populates="products", lazy='dynamic')
    inventories = db.relationship("Inventory", back_populates="products")
    social_mentions = db.relationship("SocialMention", back_populates="products")
    searches = db.relationship("Search", back_populates="products")
    
    compares = db.relationship('Compare', back_populates='products', lazy='dynamic', cascade='all, delete-orphan')
    order_items = db.relationship('OrderItem', back_populates='products', lazy='dynamic')
    favorites = db.relationship('Favorite', back_populates='products', lazy='dynamic')
    offers = db.relationship(
        'Offer',
        secondary='offers_products',
        back_populates='products'
    )
    attributes = db.relationship('ProductAttribute', back_populates='products', cascade='all, delete-orphan', lazy='dynamic')
    
    promotions = db.relationship('Promotion', secondary='promotables', back_populates='products', lazy='dynamic', cascade='save-update, merge', overlaps="promotions")
    
    contact_info = db.relationship('ContactInfo', uselist=False, back_populates='product', cascade='all, delete-orphan')
    location = db.relationship('Location', uselist=False, back_populates='product', cascade='all, delete-orphan')
    
    users = db.relationship('User', secondary=products_users, back_populates='products', lazy='dynamic', cascade='save-update, merge')
    pages = db.relationship('Page', secondary=products_pages, back_populates='products', lazy='dynamic', cascade='save-update, merge')
    tags = db.relationship('Tag', secondary=products_tags, back_populates='products', cascade='save-update, merge')
    categories = db.relationship('Category', secondary=products_categories, back_populates='products', cascade='save-update, merge')
    
    reviews = db.relationship('Review', back_populates='products', lazy='dynamic', cascade='all, delete-orphan')
    images = db.relationship('ProductImage', back_populates='product', lazy='dynamic', cascade='all, delete-orphan', order_by='ProductImage.created_at')

    subscriptions = db.relationship(
        'Subscription',
        primaryjoin="and_(Product.id == Subscription.entity_id, Subscription.entity_type == 'product')",
        foreign_keys='Subscription.entity_id',
        lazy='dynamic',
        cascade='all, delete-orphan',
        viewonly=False
    )

    # ==================== HYBRID PROPERTIES FOR METRICS ====================
    
    @hybrid_property
    def sales_count(self):
        """Count of completed sales for this product"""
        return db.session.query(func.count(OrderItem.id)).filter(
            OrderItem.product_id == self.id,
            OrderItem.orders.has(Order.status == 'completed')
        ).scalar() or 0
    
    @sales_count.expression
    def sales_count(cls):
        """SQL expression for sales count - works in queries"""
        return (
            db.session.query(func.count(OrderItem.id))
            .filter(
                OrderItem.product_id == cls.id,
                OrderItem.orders.has(Order.status == 'completed')
            )
            .correlate(cls)
            .as_scalar()
        )
    
    @hybrid_property
    def earnings(self):
        """Total earnings from completed sales"""
        result = db.session.query(
            func.coalesce(
                func.sum(OrderItem.quantity * OrderItem.price), 0
            )
        ).filter(
            OrderItem.product_id == self.id,
            OrderItem.orders.has(Order.status == 'completed')
        ).scalar()
        return float(result) if result else 0.0
    
    @earnings.expression
    def earnings(cls):
        """SQL expression for earnings - works in queries"""
        return (
            db.session.query(
                func.coalesce(
                    func.sum(OrderItem.quantity * OrderItem.price), 0
                )
            )
            .filter(
                OrderItem.product_id == cls.id,
                OrderItem.orders.has(Order.status == 'completed')
            )
            .correlate(cls)
            .as_scalar()
        )
    
    @hybrid_property
    def views_count(self):
        """Count of all views for this product"""
        return self.views.count()
    
    @views_count.expression
    def views_count(cls):
        """SQL expression for views count"""
        return (
            db.session.query(func.count(View.id))
            .filter(View.product_id == cls.id)
            .correlate(cls)
            .as_scalar()
        )
    
    @hybrid_property
    def favorites_count(self):
        """Count of favorites for this product"""
        return self.favorites.count()
    
    @favorites_count.expression
    def favorites_count(cls):
        """SQL expression for favorites count"""
        return (
            db.session.query(func.count(Favorite.id))
            .filter(Favorite.product_id == cls.id)
            .correlate(cls)
            .as_scalar()
        )
    
    @hybrid_property
    def reviews_count(self):
        """Count of reviews for this product"""
        return self.reviews.count()
    
    @reviews_count.expression
    def reviews_count(cls):
        """SQL expression for reviews count"""
        return (
            db.session.query(func.count(Review.id))
            .filter(Review.product_id == cls.id)
            .correlate(cls)
            .as_scalar()
        )

    # ==================== METHODS ====================
    
    def __repr__(self):
        return f'<Product {self.name}>'
    
    @staticmethod
    def get_product(identifier: str):
        """Fetch a product by ID or slug"""
        if not identifier:
            raise ValueError("Identifier cannot be empty. Must be product Id or slug")
        # print(identifier)
        return db.session.query(Product).filter(
            or_(Product.id == identifier, Product.slug == identifier)
        ).first()
    
    # def track_view(self, user_id=None, session_id=None, ip_address=None, user_agent=None, referrer=None):
    #     """Track a view for this product with comprehensive metrics"""
    #     try:
    #         view = View(
    #             product_id=self.id,
    #             user_id=user_id,
    #             session_id=session_id,
    #             ip_address=ip_address,
    #             user_agent=user_agent,
    #             referrer=referrer,
    #             viewed_at=datetime.now(timezone.utc)
    #         )
    #         db.session.add(view)
    #         db.session.commit()
    #         return view
    #     except Exception as e:
    #         print(f"Error tracking view: {e}")
    #         db.session.rollback()
    #         return None
        
    def track_view(self, **kwargs):
        """Track a view for this product with automatic defaults"""
        try:
            # Use the enhanced View.track_view which auto-fills missing data
            view = View.track_view(
                entity_type='product',
                entity_id=self.id,
                **kwargs  # Any explicit parameters will override auto-detected ones
            )
            return view
        except Exception as e:
            print(f"Error tracking product view: {e}")
            return None

    # def track_view(self, **kwargs):
    #     """Track a view for this product with automatic defaults"""
    #     try:
    #         # Extract tracking data automatically if not provided
    #         if not kwargs:
    #             kwargs = AutoTracker.extract_tracking_data()
            
    #         # Fill in missing required fields with defaults from request context
    #         tracking_data = {
    #             'user_id': kwargs.get('user_id'),
    #             'session_id': kwargs.get('session_id'),
    #             'ip_address': kwargs.get('ip_address'),
    #             'user_agent': kwargs.get('user_agent'),
    #             'referrer': kwargs.get('referrer'),
    #             'metadata': kwargs.get('metadata', {})
    #         }
            
    #         # Use the View model's track_view method with entity pattern
    #         view = View.track_view(
    #             entity_type='product',
    #             entity_id=self.id,
    #             **tracking_data
    #         )
            
    #         return view
            
    #     except Exception as e:
    #         print(f"Error tracking product view: {e}")
    #         return None


    def get_metrics_summary(self, period_days=30):
        """Get comprehensive metrics summary for the product"""
        try:
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=period_days)
            
            # Recent views
            recent_views = self.views.filter(View.viewed_at >= cutoff_date).count()
            
            # Recent favorites
            recent_favorites = self.favorites.filter(Favorite.created_at >= cutoff_date).count()
            
            # Recent sales
            recent_sales = db.session.query(func.count(OrderItem.id)).filter(
                OrderItem.product_id == self.id,
                OrderItem.created_at >= cutoff_date,
                OrderItem.orders.has(Order.status == 'completed')
            ).scalar() or 0
            
            # Recent earnings
            recent_earnings = db.session.query(
                func.coalesce(func.sum(OrderItem.quantity * OrderItem.price), 0)
            ).filter(
                OrderItem.product_id == self.id,
                OrderItem.created_at >= cutoff_date,
                OrderItem.orders.has(Order.status == 'completed')
            ).scalar() or 0
            
            return {
                'total_views': self.views_count,
                'total_favorites': self.favorites_count,
                'total_sales': self.sales_count,
                'total_earnings': self.earnings,
                'recent_views': recent_views,
                'recent_favorites': recent_favorites,
                'recent_sales': recent_sales,
                'recent_earnings': float(recent_earnings),
                'period_days': period_days,
                'average_rating': float(self.average_rating) if self.average_rating else 0.0,
                'reviews_count': self.reviews_count
            }
        except Exception as e:
            print(f"Error getting metrics summary: {e}")
            return {}
    
    def calculate_discounted_price(self):
        """Calculate the discounted price for this product"""
        best_price = self.price
        
        for offer in self.offers:
            if offer.is_live:
                offer_price = self._apply_discount(
                    original_price=self.price,
                    discount_type=offer.discount_type,
                    discount_value=offer.discount_value
                )
                if offer_price < best_price:
                    best_price = offer_price
                    
        return best_price

    def _apply_discount(self, original_price, discount_type, discount_value):
        """Apply a single discount calculation"""
        if discount_type == 'percentage':
            return original_price * (1 - (discount_value / 100))
        elif discount_type == 'fixed_amount':
            return max(0, original_price - discount_value)
        return original_price

    @property
    def discounted_price(self):
        """Property accessor for the discounted price"""
        return self.calculate_discounted_price()

    @property
    def discount_percentage(self):
        """Calculate the discount percentage if any"""
        if self.price > 0 and self.discounted_price < self.price:
            return round((self.price - self.discounted_price) / self.price * 100)
        return 0

    @property
    def primary_image_url(self):
        """Get the primary image URL"""
        if self.images:
            first_image = self.images.first()
            if first_image and hasattr(first_image, 'file_path'):
                return str(first_image.file_path).replace('\\', '/')
        return "/static/images/placeholder.png"

    def get_current_discount(self):
        """Returns information about the best current discount"""
        best_discount = None
        best_price = self.price
        
        for offer in self.offers:
            if offer.is_live:
                offer_price = self._apply_discount(
                    self.price,
                    offer.discount_type,
                    offer.discount_value
                )
                if offer_price < best_price:
                    best_price = offer_price
                    best_discount = {
                        'type': 'offer',
                        'name': offer.name,
                        'discount_type': offer.discount_type,
                        'discount_value': float(offer.discount_value),
                        'end_date': offer.end_date.isoformat(),
                        'calculated_price': float(offer_price)
                    }
                    
        return best_discount

    def get_stock_status(self):
        """Get stock status"""
        if self.stock <= 0:
            return 'out_of_stock'
        elif self.stock < 10:
            return 'low_stock'
        return 'in_stock'

    def get_trending_badges(self):
        """Get trending badges for the product"""
        badges = []
        if datetime.now(timezone.utc) - self.created_at < timedelta(days=7):
            badges.append('new')
        if self.discount_percentage >= 20:
            badges.append('hot')
        if self.sales_count > 50:
            badges.append('best_seller')
        return badges

    def update_average_rating(self):
        """Update the average rating from reviews"""
        self.average_rating = db.session.query(
            func.coalesce(func.avg(Review.rating), 0)
        ).filter(
            Review.product_id == self.id,
            Review.rating.isnot(None)
        ).scalar()
        db.session.commit()

    # Subscription properties (keeping your existing code)
    @property
    def has_active_subscription(self):
        """Check if product has any active subscription"""
        try:
            current_time = datetime.now(timezone.utc)
            active_sub = self.subscriptions.filter(
                Subscription.status == 'active',
                Subscription.end_date > current_time
            ).first()
            return active_sub is not None
        except Exception as e:
            print(f"Error checking active subscription: {e}")
            return False

    @property
    def current_subscription(self):
        """Get the current active subscription"""
        try:
            current_time = datetime.now(timezone.utc)
            return self.subscriptions.filter(
                Subscription.status == 'active',
                Subscription.end_date > current_time
            ).first()
        except Exception as e:
            print(f"Error getting current subscription: {e}")
            return None

    @property
    def subscription_plan(self):
        """Get the current subscription plan details"""
        try:
            current_sub = self.current_subscription
            if current_sub and hasattr(current_sub, 'promotion_plans') and current_sub.promotion_plans:
                plan_data = current_sub.get_summary()
                if isinstance(plan_data, dict):
                    return plan_data
            return None
        except Exception as e:
            print(f"Error getting subscription plan: {e}")
            return None

    @property
    def subscription_status(self):
        """Get detailed subscription status - JSON serializable"""
        try:
            current_sub = self.current_subscription
            if not current_sub:
                return {
                    'is_subscribed': False,
                    'status': 'none',
                    'plan': None,
                    'expires_at': None,
                    'days_remaining': None
                }
            
            current_time = datetime.now(timezone.utc)
            end_date = current_sub.end_date
            
            if end_date and end_date.tzinfo is None:
                end_date = end_date.replace(tzinfo=timezone.utc)
            
            days_remaining = 0
            expires_at = None
            
            if end_date:
                days_remaining = (end_date - current_time).days
                expires_at = end_date.isoformat()
            
            subscription_plan = self.subscription_plan
            
            return {
                'is_subscribed': True,
                'status': str(current_sub.status) if current_sub.status else 'unknown',
                'plans': subscription_plan,
                'expires_at': expires_at,
                'days_remaining': max(0, days_remaining),
                'is_expiring_soon': days_remaining <= 7 and days_remaining > 0
            }
        except Exception as e:
            print(f"Error getting subscription status: {e}")
            return {
                'is_subscribed': False,
                'status': 'error',
                'plan': None,
                'expires_at': None,
                'days_remaining': None
            }

    def get_summary(self, **kwargs):
        """Enhanced summary with all required fields for frontend - JSON safe"""
        try:
            include_user = kwargs.get('include_user', False)
            include_page = kwargs.get('include_page', False) 
            include_reviews = kwargs.get('include_reviews', False)
            include_subscription = kwargs.get('include_subscription', True)
            include_description = kwargs.get('description', False)
            
            current_discount = self.get_current_discount()
            product_type = "page" if self.pages.first() else "user"
            
            # Helper functions for safe conversion
            def safe_float(value, default=0.0):
                try:
                    return float(value) if value is not None else default
                except (ValueError, TypeError):
                    return default
            
            def safe_int(value, default=0):
                try:
                    return int(value) if value is not None else default
                except (ValueError, TypeError):
                    return default
            
            # Check promotion status
            is_promoted = False
            promotion_expires_at = None
            try:
                if self.has_active_subscription:
                    is_promoted = True
                    current_sub = self.current_subscription
                    if current_sub and current_sub.end_date:
                        promotion_expires_at = current_sub.end_date.isoformat()
            except Exception as e:
                print(f"Error checking promotion status: {e}")
            
            # Build comprehensive data dictionary
            data = {
                # Core identification
                'id': str(self.id) if self.id else None,
                'name': str(self.name) if self.name else None,
                'slug': str(self.slug) if self.slug else None,
                'version': int(self.version) if self.version else 0,
                
                # Pricing information
                'price': safe_float(self.discounted_price, self.price),
                'original_price': safe_float(self.price),
                'discount': safe_float(self.discount_percentage),
                'discounted_price': safe_float(self.discounted_price),
                'has_discount': bool(self.discounted_price < self.price) if self.price and self.discounted_price else False,
                'discount_info': current_discount,
                
                # Visual and status
                'image_url': self.primary_image_url,
                'status': str(self.status) if hasattr(self, 'status') and self.status else 'draft',
                
                # Metrics and analytics - using hybrid properties
                'sales_count': self.sales_count,
                'earnings': self.earnings,
                'views_count': self.views_count,
                'favorites_count': self.favorites_count,
                'comments_count': self.reviews_count,
                'calls_count': 0,  # Implement actual call tracking
                'order_count': self.sales_count,
                'view_count': self.views_count,
                
                # Inventory and ratings
                'stock': safe_int(self.stock),
                'average_rating': safe_float(self.average_rating, 1.0),
                'reviews_count': self.reviews_count,
                
                # Timestamps
                'created_at': self.created_at.isoformat() if self.created_at else None,
                'updated_at': self.updated_at.isoformat() if self.updated_at else None,
                
                # Promotion information
                'is_promoted': is_promoted,
                'promotion_expires_at': promotion_expires_at,
                
                # Product classification
                'type': product_type,
                'listing_type': str(self.listing_type) if self.listing_type else 'product',
                'condition': str(self.condition) if self.condition else 'new',
                'currency': str(self.currency) if self.currency else 'USD',
                
                # Relationships data
                'user_id': safe_int(self.users.first().id) if self.users.first() else None,
                'page_id': safe_int(self.pages.first().id) if self.pages.first() else None,
                
                # Complex relationship arrays
                'tags': [
                    {'id': safe_int(t.id), 'name': str(t.name)} 
                    for t in self.tags
                ] if hasattr(self, 'tags') and self.tags else [],
                
                'categories': [
                    {'id': safe_int(c.id), 'name': str(c.name), 'slug': str(c.slug)} 
                    for c in self.categories
                ] if hasattr(self, 'categories') and self.categories else [],
                
                # for legacy.
                'image_urls': [
                    str(image.file_path).replace('\\', '/') 
                    for image in self.images
                ] if hasattr(self, 'images') and self.images else [],
                
                'images': [
                    {'id': img.id, 'url': str(img.file_path).replace('\\', '/') }
                    for img in self.images
                ] if hasattr(self, 'images') and self.images else [],
                
                'attributes': [
                    {'key': str(a.key), 'value': str(a.value)} 
                    for a in self.attributes
                ] if hasattr(self, 'attributes') and self.attributes else [],
            }
            
            # Add description if requested
            if include_description and hasattr(self, 'description') and self.description:
                data['description'] = str(self.description)
            
            # Add subscription information
            if include_subscription:
                try:
                    subscription_info = self.subscription_status
                    if subscription_info and isinstance(subscription_info, dict):
                        data.update({
                            'has_subscription': bool(subscription_info.get('is_subscribed', False)),
                            'subscription': subscription_info if subscription_info.get('is_subscribed', False) else None
                        })
                    else:
                        data.update({
                            'has_subscription': False,
                            'subscription': None
                        })
                except Exception as e:
                    print(f"Error adding subscription info: {e}")
                    data.update({
                        'has_subscription': False,
                        'subscription': None
                    })
            
            # Add related entities if requested
            if include_user and hasattr(self, 'users'):
                try:
                    users = self.users.all()
                    data['users'] = [
                        user.get_summary() for user in users 
                        if hasattr(user, 'get_summary') and callable(getattr(user, 'get_summary', None))
                    ]
                except Exception as e:
                    print(f"Error adding users: {e}")
                    data['users'] = []
                    
            if include_page and hasattr(self, 'pages'):
                try:
                    pages = self.pages.all()
                    data['pages'] = [
                        page.get_summary() for page in pages 
                        if hasattr(page, 'get_summary') and callable(getattr(page, 'get_summary', None))
                    ]
                except Exception as e:
                    print(f"Error adding pages: {e}")
                    data['pages'] = []
                    
            if include_reviews and hasattr(self, 'reviews'):
                try:
                    reviews = self.reviews.all()
                    data['reviews'] = [
                        review.get_summary() for review in reviews 
                        if hasattr(review, 'get_summary') and callable(getattr(review, 'get_summary', None))
                    ]
                except Exception as e:
                    print(f"Error adding reviews: {e}")
                    data['reviews'] = []
            
            return data
            
        except Exception as e:
            print(f"Error in get_summary: {e}")
            traceback.print_exc()
            
            # Return minimal safe data
            return {
                'id': str(getattr(self, 'id', None)) if getattr(self, 'id', None) else None,
                'name': str(getattr(self, 'name', 'Unknown')),
                'slug': str(getattr(self, 'slug', '')),
                'price': 0.0,
                'original_price': 0.0,
                'discount': 0.0,
                'image_url': "/static/images/placeholder.png",
                'status': 'draft',
                'sales_count': 0,
                'earnings': 0.0,
                'views_count': 0,
                'favorites_count': 0,
                'comments_count': 0,
                'calls_count': 0,
                'created_at': None,
                'updated_at': None,
                'is_promoted': False,
                'promotion_expires_at': None,
                'error': 'Serialization error occurred'
            }



@event.listens_for(Product.name, 'set')
def generate_product_slug(target, value, oldvalue, initiator):
    if value and (not target.slug or value != oldvalue):
        base_slug = slugify(value)
        unique_slug = base_slug
        counter = 1
        
        # Ensure slug uniqueness
        while Product.query.filter(Product.slug == unique_slug).first():
            unique_slug = f"{base_slug}-{counter}"
            counter += 1
            
        target.slug = unique_slug
        

class ProductAttribute(db.Model):
    __tablename__ = 'product_attributes'
    __table_args__ = (
        db.Index('ix_attributes_key', 'key'),  # Index on key column
    )
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    key = db.Column(db.String(50), nullable=False)
    value = db.Column(db.Text, nullable=False)
    display_order = db.Column(db.Integer, default=0)
    
    products = db.relationship('Product', back_populates='attributes')

