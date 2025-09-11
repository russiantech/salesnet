from web.extensions import db
from sqlalchemy import func, Index

class Compare(db.Model):
    __tablename__ = 'compares'
    
    __table_args__ = (
        Index('ix_compare_user_product', 'user_id', 'product_id', unique=True),
        Index('ix_compare_created_at', 'created_at'),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=func.now(), nullable=False)
    updated_at = db.Column(db.DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    users = db.relationship('User', back_populates='compares')
    products = db.relationship('Product', back_populates='compares')
    
    def __repr__(self):
        return f'<Compare user:{self.user_id} product:{self.product_id}>'
    
    def get_summary(self):
        return {
            'id': self.id,
            'product_id': self.product_id,
            'created_at': self.created_at.isoformat(),
            'products': self.products.get_summary() if self.product else None
        }