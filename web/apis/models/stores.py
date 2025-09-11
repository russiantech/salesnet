from sqlalchemy import func
from web.extensions import db

class Store(db.Model):
    __tablename__ = 'stores'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    page_id = db.Column(db.Integer, db.ForeignKey('pages.id'))
    # store_type = db.Column(db.Enum('user', 'store', name='address_type'), nullable=False, default='user')
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    phone = db.Column(db.String(100))
    email = db.Column(db.String(100))
    manager = db.Column(db.String(100))
    hours = db.Column(db.String(100))
    status = db.Column( db.Enum(
        'active', 'inactive', 
        name='store_status'), 
        default='active'
    )
    address_id = db.Column(db.Integer, db.ForeignKey('addresses.id'), nullable=False)

    # Relationships
    users = db.relationship('User', back_populates='stores')
    pages = db.relationship('Page', back_populates='stores')
    addresses = db.relationship('Address', back_populates='stores')
    
    is_deleted = db.Column(db.Boolean(), nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    def get_summary(self, **kwargs):
        data = {
            "id": self.id ,
            "name": self.name,
            'address': self.addresses.get_summary() if self.addresses else None,
            # 'hours': self.hours,
        }
        _ = {
            'id': self.id,
            'address_id': self.address_id,
            'user_id': self.user_id,
            'page_id': self.page_id,
            'name': self.name,
            'description': self.description,
            'phone': self.phone,
            'email': self.email,
            'manager': self.manager,
            'hours': self.hours,
            'status': self.status,
            'address': self.addresses.get_summary() if self.addresses else None
        }
        return data