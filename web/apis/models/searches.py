# Track popular searches
from sqlalchemy import func
from web.extensions import db

class Search(db.Model):
    __tablename__ = 'searches'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Can be anonymous
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    query = db.Column(db.String(255), nullable=False) #search_teerm
    results_count = db.Column(db.Integer, nullable=False)
    search_type = db.Column(db.String(50), default='product')  # product/page/user
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    position = db.Column(db.Integer, nullable=False)  # Position in search results
    clicked = db.Column(db.Boolean, default=False)

    users = db.relationship('User', backref='searches')
    products = db.relationship("Product", back_populates="searches")
    
    is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    

# class SearchQuery(db.Model):
#     __tablename__ = 'search_queries'
#     id = db.Column(db.Integer, primary_key=True)
#     query = db.Column(db.String(255), nullable=False)
#     results_count = db.Column(db.Integer, nullable=False)
#     created_at = db.Column(db.DateTime, default=datetime.utcnow)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
#     user = db.relationship('User', backref='search_queries')


# class SearchResult(Base):
#     __tablename__ = 'search_results'
    
#     id = db.Column(db.Integer, primary_key=True)
#     search_event_id = db.Column(db.Integer, ForeignKey('search_events.id'), nullable=False)
#     product_id = db.Column(db.Integer, ForeignKey('products.id'), nullable=False)
#     position = db.Column(db.Integer, nullable=False)  # Position in search results
#     clicked = db.Column(db.Boolean, default=False)
#     timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
#     # Relationships
#     search_event = relationship("SearchEvent", back_populates="search_results")
#     product = relationship("Product", back_populates="search_results")