from sqlalchemy import func
from web.extensions import db

# Inventory & Supply Metrics
class Inventory(db.Model):
    __tablename__ = 'inventories'
    
    id = db.Column(db.Integer, primary_key=True)
    # product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    event_type = db.Column(db.String(50))  # restock, stockout, adjustment
    quantity_change = db.Column(db.Integer, nullable=False)
    current_quantity = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=func.now())
    
    # Relationships
    users = db.relationship("User", backref="inventories")
    products = db.relationship("Product", back_populates="inventories")
    
    is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())