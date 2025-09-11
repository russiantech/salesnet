from sqlalchemy import func
from web.extensions import db

# Sales Metrics
class Sale(db.Model):
    __tablename__ = 'sales'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    price_at_sale = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=func.now())
    is_repeat_purchase = db.Column(db.Boolean, default=False)
    
    # Relationships
    products = db.relationship("Product", back_populates="sales")
    user = db.relationship("User", backref='sales')
    
    is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())