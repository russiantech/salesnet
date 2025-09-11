# Fixed Payment Model

from sqlalchemy import func, or_
from sqlalchemy.orm import relationship
from web.extensions import db

PAYMENT_STATUS = ['failed', 'succeeded', 'pending', 'cancelled', 'refunded']

class Payment(db.Model):
    __tablename__ = 'payments'

    # Primary Key
    id = db.Column(db.Integer, primary_key=True)

    # Foreign Keys
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=True)
    subscription_id = db.Column(db.Integer, db.ForeignKey('subscriptions.id'), nullable=True)  # Add this if missing
    payment_method_id = db.Column(db.String(36), db.ForeignKey('payment_methods.id'), nullable=True)

    # Payment Details
    amount = db.Column(db.Numeric(12, 2), nullable=False)  # Supports fractional currency values
    currency = db.Column(db.String(3), nullable=False, default='NGN')  # ISO 4217 currency code
    channel = db.Column(db.String(50))  # e.g., card, bank_transfer, etc.
    gateway = db.Column(db.String(50), nullable=False)  # e.g., Stripe, PayPal, Flutterwave
    reference_id = db.Column(db.String(255), nullable=True)  # Gateway payment ID
    transaction_id = db.Column(db.String(255), nullable=True)  # Gateway transaction ID
    meta_data = db.Column(db.JSON, nullable=True)  # Raw response or additional info

    is_locked = db.Column(db.Boolean, default=False, nullable=False)
    lock_reason = db.Column(db.String(255), nullable=True)
    
    # Status Tracking (using integer codes)
    status = db.Column(db.Integer, default=2)  # 0=failed, 1=succeeded, 2=pending, 3=cancelled, 4=refunded

    # Timestamps
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=func.now(),
        onupdate=func.now()
    )

    # Relationships
    users = db.relationship('User', back_populates='payments')
    orders = db.relationship('Order', back_populates='payments')
    payment_methods = relationship('PaymentMethod', back_populates='payments')
    subscriptions = db.relationship('Subscription', back_populates='payments', lazy=True)

    def __repr__(self):
        return f"<Payment #{self.id} | Order #{self.order_id} | {self.amount} {self.currency} | {PAYMENT_STATUS[self.status]}>"
    
    @staticmethod
    def get_payment(reference: str):
        """
        Static method to fetch a payment from the database by reference or payment ID.
        Args:
            reference (str): The reference or payment ID to search for.

        Returns:
            Payment: The payment object if found, otherwise None.
        
        Raises:
            ValueError: If the reference is empty.
        """
        if not reference:
            raise ValueError("Reference cannot be empty")
        
        payment = db.session.query(Payment).filter(
            or_(
                Payment.reference_id == reference, 
                Payment.id == reference,
                Payment.transaction_id == reference
            )
        ).first()
        
        return payment
        
    def get_summary(self) -> dict:
        """
        Returns a structured summary of the payment record.
        """ 
        data = {
            'id': self.id,
            'order_id': self.order_id,
            'subscription_id': getattr(self, 'subscription_id', None),
            'amount': float(self.amount),  # Convert Decimal to float for JSON-compatibility
            'currency': self.currency,
            'channel': self.channel,
            'gateway': self.gateway,  # Fixed: use actual field name
            'status': self.status,
            'status_text': PAYMENT_STATUS[self.status] if 0 <= self.status < len(PAYMENT_STATUS) else 'unknown',
            'reference_id': self.reference_id,
            'transaction_id': self.transaction_id,
            'meta_data': self.meta_data,  # Fixed: use actual field name
            'is_locked': self.is_locked,
            'lock_reason': self.lock_reason,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        return data


# Payment Method Model
class PaymentMethod(db.Model):
    __tablename__ = 'payment_methods'

    id = db.Column(db.String(36), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    type = db.Column(db.String(20), nullable=False)  # e.g., 'card', 'paypal'
    details = db.Column(db.JSON, nullable=False)
    is_primary = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=func.now())
    updated_at = db.Column(db.DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    users = relationship('User', back_populates='payment_methods')
    payments = relationship('Payment', back_populates='payment_methods')

    # Unique constraint to ensure only one primary method per user
    __table_args__ = (
        db.UniqueConstraint('user_id', 'is_primary', name='unique_primary_payment_method'),
    )
    
    def __repr__(self):
        return f"<PaymentMethod {self.type} for User {self.user_id}>"

