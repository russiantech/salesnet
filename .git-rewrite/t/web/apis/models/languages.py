from sqlalchemy.sql import func
# from database import db
from web.extensions import db 

# Association table for many-to-many relationship between users and languages
users_languages = db.Table('users_languages',
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('language_id', db.Integer, db.ForeignKey('languages.id'), primary_key=True),
    db.Column('created_at', db.DateTime(timezone=True), server_default=func.now())
)

class Language(db.Model):
    __tablename__ = 'languages'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    code = db.Column(db.String(10), nullable=False, unique=True)  # e.g., 'en', 'es', 'fr'
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    is_default = db.Column(db.Boolean, default=False, nullable=False)  # Only one language should be default
    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now())
    updated_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Many-to-many relationship with users
    users = db.relationship('User', secondary=users_languages, back_populates='languages', lazy='dynamic')
    
    def get_summary(self):
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'is_active': self.is_active,
            'is_default': self.is_default,
            'users_count': self.users.count() if hasattr(self, 'users') else 0,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Language {self.name} ({self.code})>'
