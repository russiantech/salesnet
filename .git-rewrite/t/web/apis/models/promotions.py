from web.apis.models.pages import Page
from web.apis.models.products import Product
from web.apis.models.users import User
from web.extensions import db
# from web.apis.models.products import products_users
# from web.apis.models.chats import user_group
# Association Tables
promotables = db.Table('promotables',
    db.Column('promotion_id', db.Integer, db.ForeignKey('promotions.id'), primary_key=True),
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),
    db.Column('page_id', db.Integer, db.ForeignKey('pages.id'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('custom_message', db.String(255)),
    db.Column('priority', db.Integer, default=1),
    db.Column('applicable_type', db.Enum('product', 'page', 'user', name='applicable_types'))
)
# 
# from sqlalchemy import Enum, ForeignKey  
# from sqlalchemy.orm import relationship  

# # Association table  
# promotables = db.Table('promotables',  
#     db.Column('promotion_id', db.Integer, db.ForeignKey('promotions.id'), primary_key=True),  
#     db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),  
#     db.Column('page_id', db.Integer, db.ForeignKey('pages.id'), primary_key=True),  
#     db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),  
#     db.Column('custom_message', db.String(255)),  
#     db.Column('priority', db.Integer, default=1),  
#     db.Column('applicable_type', Enum('product', 'page', 'user', name='applicable_types'))  
# )  

# class Promotion(db.Model):  
#     __tablename__ = 'promotions'  
#     id = db.Column(db.Integer, primary_key=True)  
#     promotables = relationship("Promotable", back_populates="promotion")  

# class Product(db.Model):  
#     __tablename__ = 'products'  
#     id = db.Column(db.Integer, primary_key=True)  
#     promotions = relationship("Promotable", back_populates="product")  

# class Page(db.Model):  
#     __tablename__ = 'pages'  
#     id = db.Column(db.Integer, primary_key=True)  
#     promotions = relationship("Promotable", back_populates="page")  

# class User(db.Model):  
#     __tablename__ = 'users'  
#     id = db.Column(db.Integer, primary_key=True)  
#     promotions = relationship("Promotable", back_populates="user")  

# class Promotable(db.Model):  
#     __tablename__ = 'promotables'  
#     promotion_id = db.Column(db.Integer, db.ForeignKey('promotions.id'), primary_key=True)  
#     product_id = db.Column(db.Integer, db.ForeignKey('products.id'), primary_key=True, nullable=True)  
#     page_id = db.Column(db.Integer, db.ForeignKey('pages.id'), primary_key=True, nullable=True)  
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True, nullable=True)  
#     custom_message = db.Column(db.String(255))  
#     priority = db.Column(db.Integer, default=1)  
#     applicable_type = db.Column(Enum('product', 'page', 'user', name='applicable_types'))  

#     # Relationships for referential integrity  
#     promotion = relationship("Promotion", back_populates="promotables")  
#     product = relationship("Product", back_populates="promotions")  
#     page = relationship("Page", back_populates="promotions")  
#     user = relationship("User", back_populates="promotions")  
    
# Promotion Model
class Promotion(db.Model):
    __tablename__ = 'promotions'
    __table_args__ = (
        db.Index('ix_promotion_dates', 'start_date', 'end_date'),
        db.Index('ix_promotion_scope', 'scope'),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.Enum('percentage', 'fixed', 'bundle', name='promo_types'), nullable=False)
    value = db.Column(db.Numeric(10,2))
    scope = db.Column(db.Enum('global', 'product', 'page', 'user', name='promotion_scopes'), default='global')
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime, nullable=False)
    max_usage = db.Column(db.Integer)
    current_usage = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)

    # Relationships using association proxy
    # products = db.relationship('Product', secondary=promotables,
    #     back_populates='promotions', lazy='dynamic')
    pages = db.relationship('Page', secondary=promotables,
        back_populates='promotions', lazy='dynamic', overlaps="pages,products,promotions")
    # users = db.relationship('User', secondary=promotables,
    #     back_populates='promotions', lazy='dynamic')

    users = db.relationship(
        'User',
        secondary='promotables',
        back_populates='promotions',
        overlaps="pages,products,promotions"  # Add this
    )
    
    products = db.relationship(
        'Product',
        secondary='promotables',
        back_populates='promotions',
        overlaps="users,pages,promotions"  # Add this
    )
    
    # Hybrid properties
    @property
    def all_applicables(self):
        return self.products + self.pages + self.users

    def add_applicable(self, applicable, message=None, priority=1):
        if isinstance(applicable, Product):
            self.products.append(applicable)
        elif isinstance(applicable, Page):
            self.pages.append(applicable)
        elif isinstance(applicable, User):
            self.users.append(applicable)
        else:
            raise ValueError("Invalid applicable type")
        
        # Add association attributes
        db.session.execute(
            promotables.update()
            .where(promotables.c.promotion_id == self.id)
            .where(
                (promotables.c.product_id == applicable.id if isinstance(applicable, Product) else False) |
                (promotables.c.page_id == applicable.id if isinstance(applicable, Page) else False) |
                (promotables.c.user_id == applicable.id if isinstance(applicable, User) else False)
            )
            .values(custom_message=message, priority=priority)
        )
        
# class Promotion(db.Model):
#     __tablename__ = 'promotions'
#     __table_args__ = (
#         db.Index('ix_promotion_dates', 'start_date', 'end_date'),  # Date range index
#     )
#     id = db.Column(db.Integer, primary_key=True)
#     name = db.Column(db.String(100), nullable=False)
#     type = db.Column(db.Enum('percentage', 'fixed', 'bundle', name='promo_types'), nullable=False)
#     value = db.Column(db.Numeric(10,2))
#     start_date = db.Column(db.DateTime, nullable=False)
#     end_date = db.Column(db.DateTime, nullable=False)
#     max_usage = db.Column(db.Integer)
#     current_usage = db.Column(db.Integer, default=0)
#     is_active = db.Column(db.Boolean, default=True)

# class ProductPromotion(db.Model):
#     __tablename__ = 'product_promotions'
    
#     id = db.Column(db.Integer, primary_key=True)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
#     promotion_id = db.Column(db.Integer, db.ForeignKey('promotions.id'), nullable=False)
#     custom_message = db.Column(db.String(255))
#     priority = db.Column(db.Integer, default=1)
    
#     product = db.relationship('Product', back_populates='promotions')
#     promotion = db.relationship('Promotion', back_populates='product_associations')