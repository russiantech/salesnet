from sqlalchemy import func
from web.extensions import db

class Basket(db.Model):
    __tablename__ = 'baskets'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    is_deleted = db.Column(db.Boolean(), nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

    users = db.relationship('User', back_populates='baskets')
    basket_items = db.relationship('BasketItem', backref='basket', lazy=True)

class BasketItem(db.Model):
    __tablename__ = 'basket_items'

    id = db.Column(db.Integer, primary_key=True)
    basket_id = db.Column(db.Integer, db.ForeignKey('baskets.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)

    product = db.relationship('Product', backref='basket_items')
    
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    # # def get_summary2(self):
    # #     return {
    # #         'id': self.id,
    # #         'product_id': self.product_id,
    # #         'quantity': self.quantity,
    # #         # 'image': self.product.images[0],
    # #         'image': self.product.images[0].url if self.product and self.product.images else None,
    # #         'name': self.product.name,
    # #         'price': self.product.price,
    # #         'created_at': self.created_at,
    # #         'updated_at': self.updated_at,
    # #     }

    # def get_summary(self):
    #     # Get the first image safely, or provide a default
    #     image_url = None
    #     if self.product and self.product.images:
    #         # Assuming images is a list/relationship
    #         if isinstance(self.product.images, list) and len(self.product.images) > 0:
    #             image_url = self.product.images[0].url if hasattr(self.product.images[0], 'url') else self.product.images[0]
    #         elif hasattr(self.product.images, 'first'):
    #             # If it's a SQLAlchemy relationship
    #             first_image = self.product.images.first()
    #             image_url = first_image.url if first_image and hasattr(first_image, 'url') else first_image
        
    #     return {
    #         'id': self.id,
    #         'product_id': self.product_id,
    #         'quantity': self.quantity,
    #         'image': image_url,  # Include image safely
    #         'name': self.product.name if self.product else None,
    #         'price': self.product.price if self.product else None,
    #         'created_at': self.created_at,
    #         'updated_at': self.updated_at,
    #     }
    
    def get_summary(self):
        # Get the first image safely following the same pattern as product summary
        image_url = None
        if self.product and self.product.images:
            # Get first image and normalize path like in product summary
            first_image = self.product.images[0] if isinstance(self.product.images, list) else self.product.images.first()
            if first_image:
                image_url = first_image.file_path.replace('\\', '/') if hasattr(first_image, 'file_path') else None
        
        return {
            'id': self.id,
            'product_id': self.product_id,
            'quantity': self.quantity,
            'image': image_url,  # Now matches product summary pattern
            'name': self.product.name if self.product else None,
            'slug': self.product.slug if self.product else None,
            'price': self.product.price if self.product else None,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
        }