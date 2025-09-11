
from sqlalchemy import func
from web.extensions import db

class Review(db.Model):
    __tablename__ = 'reviews'

    id = db.Column(db.Integer, primary_key=True)
    comment = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, nullable=True)
    recommend = db.Column(db.Boolean(), nullable=False, index=True, default=True)
    sentiment_score = db.Column(db.Float, nullable=True)  # -1 to 1, calculated by NLP
    
    pages = db.relationship('Page', back_populates='reviews')
    page_id = db.Column(
        db.Integer,
        db.ForeignKey('pages.id', ondelete='CASCADE'),  # Database-level ON DELETE CASCADE
        nullable=True
    )
    
    # user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    users = db.relationship('User', back_populates='reviews')
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),  # Database-level ON DELETE CASCADE
        nullable=True
    )
    
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=True)
    products = db.relationship('Product', back_populates='reviews')

    is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not (self.page_id or self.user_id or self.product_id):
            raise ValueError("Review must be related to a page, user, or product")

    def get_summary(self, include_product=False, include_user=False, **kwargs):
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'recommend': self.recommend,
            'avatar': self.users.avatar,
            'name': self.users.name,
            'username': self.users.username,
            'comment': self.comment,
            'rating': self.rating,
            'created_at': self.created_at,
        }

        if kwargs.get('include_pages', True):
            # data.update({
            #     'order_count': self.order_items.count(),
            #     'view_count': self.views.count(),
            #     'favorite_count': self.favorites.count()
            # })
            data['pages'] = self.pages.get_summary() if self.pages else None
            
        if include_product and self.products:
            data['products'] = self.products.get_summary()
            # data['product'] = {
            #     'id': self.product.id,
            #     'slug': self.product.slug,
            #     'name': self.product.name
            # }

        if include_user and self.users:
            data['users'] = self.users.get_summary()
            # data['user'] = {
            #     'id': self.user_id,
            #     'username': self.user.username
            # }
        return data
