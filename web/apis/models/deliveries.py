from web.extensions import db
from datetime import datetime, timezone

class Delivery(db.Model):
    __tablename__ = 'deliveries'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False, unique=True)
    rider_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    # Delivery status
    status = db.Column(db.String(50), default='pending')  # pending, assigned, picked_up, in_transit, delivered, failed
    
    # Timestamps
    assigned_at = db.Column(db.DateTime, nullable=True)
    picked_up_at = db.Column(db.DateTime, nullable=True)
    in_transit_at = db.Column(db.DateTime, nullable=True)
    delivered_at = db.Column(db.DateTime, nullable=True)
    failed_at = db.Column(db.DateTime, nullable=True)
    
    # Location tracking
    pickup_location_lat = db.Column(db.Float, nullable=True)
    pickup_location_lng = db.Column(db.Float, nullable=True)
    delivery_location_lat = db.Column(db.Float, nullable=True)
    delivery_location_lng = db.Column(db.Float, nullable=True)
    
    # Delivery details
    estimated_delivery_time = db.Column(db.DateTime, nullable=True)
    actual_delivery_time = db.Column(db.DateTime, nullable=True)
    delivery_fee = db.Column(db.Numeric(10, 2), default=0.00)
    rider_commission = db.Column(db.Numeric(10, 2), default=0.00)
    
    # Notes and feedback
    rider_notes = db.Column(db.Text, nullable=True)
    customer_feedback = db.Column(db.Text, nullable=True)
    rating = db.Column(db.Integer, nullable=True)  # 1-5 stars
    
    # Proof of delivery
    delivery_photo_url = db.Column(db.String(500), nullable=True)
    signature_url = db.Column(db.String(500), nullable=True)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc))
    
    # Relationships
    order = db.relationship('Order', backref=db.backref('delivery', uselist=False))
    rider = db.relationship('User', backref='deliveries', foreign_keys=[rider_id])
    
    def get_summary(self):
        return {
            'id': self.id,
            'order_id': self.order_id,
            'rider_id': self.rider_id,
            'status': self.status,
            'assigned_at': self.assigned_at.isoformat() if self.assigned_at else None,
            'picked_up_at': self.picked_up_at.isoformat() if self.picked_up_at else None,
            'delivered_at': self.delivered_at.isoformat() if self.delivered_at else None,
            'estimated_delivery_time': self.estimated_delivery_time.isoformat() if self.estimated_delivery_time else None,
            'delivery_fee': float(self.delivery_fee) if self.delivery_fee else 0,
            'rider_commission': float(self.rider_commission) if self.rider_commission else 0,
            'rating': self.rating,
            'rider': self.rider.get_summary() if self.rider else None
        }
    
    def __repr__(self):
        return f'<Delivery {self.id} - Order {self.order_id}>'

