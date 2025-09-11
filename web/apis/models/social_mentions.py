from sqlalchemy import func
from web.extensions import db

# Social & Marketing Metrics
class SocialMention(db.Model):
    __tablename__ = 'social_mentions'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    platform = db.Column(db.String(100))  # Instagram, Twitter, etc.
    mention_type = db.Column(db.String(100))  # mention, share, hashtag
    influencer_id = db.Column(db.Integer, db.ForeignKey('influencers.id'), nullable=True)
    url = db.Column(db.Text, nullable=True)
    engagement_count = db.Column(db.Integer, default=0)  # likes, shares, etc.
    sentiment_score = db.Column(db.Float, nullable=True)
    # timestamp = db.Column(db.DateTime, default=func.now())
    
    # Relationships
    products = db.relationship("Product", back_populates="social_mentions")
    influencers = db.relationship("Influencer", back_populates="mentions")
    is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    
class Influencer(db.Model):
    __tablename__ = 'influencers'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    platform = db.Column(db.String(100))
    follower_count = db.Column(db.Integer)
    engagement_rate = db.Column(db.Float)
    
    # Relationships
    mentions = db.relationship("SocialMention", back_populates="influencers")
    
    is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())