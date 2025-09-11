import uuid
from sqlalchemy import func
from web.extensions import db

# class Favorite(db.Model):
#     __tablename__ = 'favorites'
    
#     id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)

#     users = db.relationship('User', back_populates='favorites')
#     products = db.relationship('Product', back_populates='favorites', lazy=True)

#     is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
#     created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
#     updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

#     def get_summary(self):
        
#         data = {
#             "id": self.id,
#             "user_id": self.user_id,
#             "product_id": self.product_id,
#             "created_at": self.created_at,
#             "updated_at": self.updated_at,
#             "is_deleted": self.is_deleted,
#         }
        
#         if self.products:
#             # data['products'] = [ product.get_summary() for product in self.products ]
#             data['products'] = self.products.get_summary() 
        
#         return data
    
# 
from sqlalchemy import func, text
class Favorite(db.Model):
    __tablename__ = 'favorites'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    list_id = db.Column(db.String(36), db.ForeignKey('favorite_lists.id'), nullable=True)

    users = db.relationship('User', back_populates='favorites')
    products = db.relationship('Product', back_populates='favorites', lazy=True)

    favorite_lists = db.relationship('FavoriteList', back_populates='favorites')

    is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

    def get_summary(self, include_products=True, **kwargs):
        """Return a dictionary representation of the favorite item.
        
        Args:
            include_products (bool): Whether to include associated products in the output.
            **kwargs: Other optional flags for future extensions.
        """
        # Base data
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "product_id": self.product_id,
            "list_id": getattr(self, 'list_id', None),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "is_deleted": self.is_deleted,
            "product": getattr(self, 'product', None) and self.product.get_summary()
        }

        # Optionally include associated products list
        if include_products and getattr(self, 'products', None):
            products = self.products
            if isinstance(products, (list, tuple)):
                data['products'] = [p.get_summary() for p in products]
            else:
                data['products'] = products.get_summary()

        return data

class FavoriteList(db.Model):
    __tablename__ = 'favorite_lists'
    
    id = db.Column(db.String(36), primary_key=True, nullable=False, default=lambda: str(uuid.uuid4()) ) 
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    privacy = db.Column(db.String(20), default='private', nullable=False)
    is_default = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    users = db.relationship('User', back_populates='favorite_lists')
    favorites = db.relationship('Favorite', back_populates='favorite_lists', lazy='dynamic', cascade='all, delete-orphan')

    def get_summary(self):
        """Return a dictionary representation of the favorite list."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "privacy": self.privacy,
            "is_default": self.is_default,
            "favorites_count": self.favorites.count(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def ensure_default_list_exists(cls, user_id):
        """Ensure the user has a default favorite list."""
        default_list = cls.query.filter_by(user_id=user_id, is_default=True).first()
        if not default_list:
            default_list = cls(
                user_id=user_id,
                name="My Favorites",
                description="Default favorite list",
                privacy="private",
                is_default=True
            )
            db.session.add(default_list)
            db.session.commit()
        return default_list