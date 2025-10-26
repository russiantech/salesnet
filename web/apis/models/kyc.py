
from web.extensions import db
from datetime import datetime

KYC_STATUS = ['pending', 'verified', 'failed', 'expired']

class KYC(db.Model):
    __tablename__ = 'kyc'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    document_type = db.Column(db.String(50), nullable=False)  # nin, bvn, cac, drivers_license
    document_number = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, verified, failed, expired
    verification_data = db.Column(db.JSON)  # Store verification response data
    verified_at = db.Column(db.DateTime)
    rejection_reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), server_onupdate=db.func.now(), nullable=False)
    
    # Relationships
    users = db.relationship('User', back_populates='kycs')
    
    def __repr__(self):
        return f'<KYC {self.user_id}: {self.status}>'