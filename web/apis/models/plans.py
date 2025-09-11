# from sqlalchemy import func, or_
# from sqlalchemy import func, event
# from web.extensions import db

# # class Plan(db.Model):
# #     __tablename__ = 'plans'
# #     id = db.Column(db.Integer, primary_key=True)
# #     name = db.Column(db.String(50), nullable=False, unique=True)
# #     amount = db.Column(db.Float, nullable=False, default=0.00)
# #     units = db.Column(db.Integer, nullable=False, default=0)
# #     description = db.Column(db.String(80), unique=True)
# #     is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
    
# #     subscriptions = db.relationship('Subscription', back_populates='plan', lazy=True)

# #     created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
# #     updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

# #     @staticmethod
# #     def get_plan(plan_id: str):
# #         """
# #         Static method to fetch a user from the database by plan_id or user ID.
        
# #         Args:
# #             plan_id (str): The plan_id or user ID to search for.
        
# #         Returns:
# #             Plan: The user object if found, otherwise None.
        
# #         Raises:
# #             ValueError: If the plan_id is empty.
# #         """
# #         if not plan_id:
# #             raise ValueError("Plan name/id cannot be empty")
        
# #         # Attempt to fetch the user by either plan_id or user ID
# #         plan = db.session.query(Plan).filter(or_(Plan.id == plan_id, Plan.name == plan_id)).first()
        
# #         return plan
    
# #     def get_summary(self):
# #         return {
# #             'id': self.id,
# #             'name': self.name,
# #             'amount': self.amount,
# #             'units': self.units,
# #             'description': self.description,
# #             'created_at': self.created_at,
# #             'updated_at': self.updated_at,
# #         }

# # class Subscription(db.Model):
# #     __tablename__ = 'subscriptions'
# #     id = db.Column(db.Integer, primary_key=True)
# #     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
# #     plan_id = db.Column(db.Integer, db.ForeignKey('plans.id'), nullable=False)
# #     total_units = db.Column(db.Integer, nullable=False)
# #     status = db.Column(db.String(20), default='active')
    
# #     user = db.relationship('User', back_populates='subscriptions')
# #     plan = db.relationship('Plan', back_populates='subscriptions')
# #     usage = db.relationship('Usage', back_populates='subscriptions', lazy=True)
    
# #     is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
# #     created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
# #     updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

# #     @property
# #     def used_units(self):
# #         """Calculate the total units used based on Usage records."""
# #         return sum(usage.units_used for usage in self.usage)
    
# #     def update_status(self):
# #         """Update the status based on the remaining units. Only update status if it's running."""
# #         if self.total_units <= 0:
# #             if self.status != 'completed':  # Check to prevent unnecessary updates
# #                 self.status = 'completed'

# #     def get_summary(self, include_plan=False, include_user=False):
# #         """Generate a summary of the subscription instance."""

# #         data = {
# #             'id': self.id,
# #             'user_id': self.user_id,
# #             'plan_id': self.plan_id,
# #             "total_units": self.total_units,
# #             "status": self.status,
# #             "used_units": self.used_units,  # Call the dynamic method
# #             'created_at': self.created_at,
# #             'updated_at': self.updated_at,
# #         }

# #         if include_user:
# #             data['user'] = self.user.get_summary()
            
# #         if include_plan:
# #             data['plan'] = self.plan.get_summary()
        
# #         return data

# # class Usage(db.Model):
# #     __tablename__ = 'usage'
# #     id = db.Column(db.Integer, primary_key=True)
# #     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
# #     subscription_id = db.Column(db.Integer, db.ForeignKey('subscriptions.id'))
    
# #     units_used = db.Column(db.Integer, nullable=False)
# #     total_units = db.Column(db.Integer, nullable=False)
# #     remaining_units = db.Column(db.Integer, nullable=False)
# #     status = db.Column(db.String(20), default='active')
    
# #     subscriptions = db.relationship('Subscription', back_populates='usage', lazy=True)
# #     user = db.relationship('User', back_populates='usage')
    
# #     is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
# #     created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
# #     updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

# #     def update_status(self):
# #         """Update the status based on the remaining units."""
# #         if self.remaining_units <= 0:
# #             self.status = 'completed'

# #     def calculate_usage_percentage(self):
# #         """Calculate the percentage of units used."""
# #         if self.total_units > 0:
# #             return (self.units_used / self.total_units) * 100
# #         return 0
    
# #     def get_summary(self, include_user=False):
# #         """Generate a summary of the usage instance."""
# #         data = {
# #             'id': self.id,
# #             'user_id': self.user_id,
# #             'user': self.user.get_summary(),
# #             'subscription_id': self.subscription_id,
# #             'units_used': self.units_used,
# #             'remaining_units': self.remaining_units,
# #             "total_units": self.total_units,
# #             "available_units": self.subscriptions.total_units,
# #             "status": self.status,
# #             'usage_percentage': self.calculate_usage_percentage(),
# #             'is_deleted': self.is_deleted,
# #             'created_at': self.created_at,
# #         }

# #         if self.user and include_user:
# #             data['user'] = self.user.get_summary()
        
# #         return data

# # @event.listens_for(Usage.status, 'set')
# # def receive_set(target, value, oldvalue, initiator):
# #     target.status = "finished" if target.subscriptions.total_units <= 0 else "active"
    
# # @event.listens_for(Tag.name, 'set')
# # def receive_set(target, value, oldvalue, initiator):
# #     target.slug = slugify(str(value))

# # 
# class PromotionPlan(db.Model):
#     __tablename__ = 'promotion_plans'
    
#     id = db.Column(db.String(50), primary_key=True)
#     name = db.Column(db.String(100), nullable=False)
#     price = db.Column(db.Numeric(10, 2), nullable=False)
#     description = db.Column(db.Text, nullable=True)
#     currency = db.Column(db.String(3), default='NGN')
#     duration_days = db.Column(db.Integer, nullable=False)
#     features = db.Column(db.JSON, nullable=True)
#     is_active = db.Column(db.Boolean, default=True)
    
#     # Plan configuration
#     priority_level = db.Column(db.Integer, default=1)
#     max_boost_count = db.Column(db.Integer)
#     analytics_enabled = db.Column(db.Boolean, default=False)
#     support_level = db.Column(db.String(50), default='standard')
#     social_media_promotion = db.Column(db.Boolean, default=False)

#     subscriptions = db.relationship('Subscription', back_populates='promotion_plans', lazy='dynamic')

#     is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
#     created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
#     updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

#     def get_summary(self):
#         data = {
#             "id": self.id,
#             "name": self.name,
#             "price": self.price,
#             "description": self.description,
#             "currency": self.currency,
#             "duration_days": self.duration_days,
#             "features": self.features,
#             "is_active": self.is_active,
#             "priority_level": self.priority_level,
#             "max_boost_count": self.max_boost_count,
#             "analytics_enabled": self.analytics_enabled,
#             "support_level": self.support_level,
#             "social_media_promotion": self.social_media_promotion,
#             # Calculate total subscriptions for the plan
#             "total_subscriptions": self.subscriptions.count(), 
#             "is_deleted": self.is_deleted,
#             "created_at": self.created_at,
#             "updated_at": self.updated_at,
#         }
#         return data


# class Subscription(db.Model):
#     __tablename__ = 'subscriptions'

#     id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)    
#     payment_id = db.Column(db.Integer, db.ForeignKey('payments.id'))
#     promotion_plan_id = db.Column(db.String(50), db.ForeignKey('promotion_plans.id'), nullable=False)
    
#     entity_type = db.Column(db.String(20), nullable=False)  # 'product', 'user', 'page'
#     entity_id = db.Column(db.Integer, nullable=False)
#     start_date = db.Column(db.DateTime, default=func.now())
#     end_date = db.Column(db.DateTime)
#     status = db.Column(db.String(20), default='active')  # active, expired, canceled
    
#     # Relationships
#     users = db.relationship('User', back_populates='subscriptions')
#     promotion_plans = db.relationship('PromotionPlan', back_populates='subscriptions')
#     payments = db.relationship('Payment', back_populates='subscriptions', lazy='dynamic')
    
#     is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
#     created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
#     updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
#     @staticmethod
#     def get_subscription(subscription_id: str):
#         return Subscription.query.filter_by(id=subscription_id).first()

#     def get_summary(self):
#         data = {
#             "id": self.id,
#             "user_id": self.user_id,
#             "entity_type": self.entity_type,
#             "entity_id": self.entity_id,
#             "promotion_plan_id": self.promotion_plan_id,
#             "start_date": self.start_date,
#             "end_date": self.end_date,
#             "status": self.status,
#             "is_active": self.is_active,
#             "days_remaining": self.days_remaining,
#             "total_amount": float(self.promotion_plans.price) if self.promotion_plans else None,
#             "created_at": self.created_at,
#             "updated_at": self.updated_at,
#         }
#         return data

#     @property
#     def is_active(self):
#         return self.end_date > func.now() and self.status == 'active'

#     @property
#     def days_remaining(self):
#         if self.end_date > func.now():
#             return (self.end_date - func.now()).days
#         return 0
    
#     def __repr__(self):
#         return f"<Subscription #{self.id} | User #{self.user_id} | Entity {self.entity_type} #{self.entity_id} | Status: {self.status}>"

#     def __str__(self):
#         return f"Subscription #{self.id} for User #{self.user_id} on {self.start_date.strftime('%Y-%m-%d')} - {self.end_date.strftime('%Y-%m-%d')}"



# from sqlalchemy import func, or_, event
# from web.extensions import db
# from datetime import datetime, timedelta

# class PromotionPlan(db.Model):
#     __tablename__ = 'promotion_plans'
    
#     id = db.Column(db.String(50), primary_key=True)
#     name = db.Column(db.String(100), nullable=False)
#     price = db.Column(db.Numeric(10, 2), nullable=False)
#     description = db.Column(db.Text, nullable=True)
#     currency = db.Column(db.String(3), default='NGN')
#     duration_days = db.Column(db.Integer, nullable=False)
#     features = db.Column(db.JSON, nullable=True, default=list)
#     is_active = db.Column(db.Boolean, default=True)
    
#     # Plan configuration
#     priority_level = db.Column(db.Integer, default=1)
#     max_boost_count = db.Column(db.Integer)
#     analytics_enabled = db.Column(db.Boolean, default=False)
#     support_level = db.Column(db.String(50), default='standard')
#     social_media_promotion = db.Column(db.Boolean, default=False)

#     # Relationships
#     subscriptions = db.relationship('Subscription', back_populates='promotion_plans', lazy='dynamic')

#     # Audit fields
#     is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
#     created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
#     updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

#     @staticmethod
#     def get_plan(plan_id: str):
#         """Get a plan by ID"""
#         if not plan_id:
#             raise ValueError("Plan ID cannot be empty")
        
#         return PromotionPlan.query.filter_by(id=plan_id, is_deleted=False).first()

#     @staticmethod
#     def get_active_plans():
#         """Get all active plans"""
#         return PromotionPlan.query.filter_by(is_deleted=False, is_active=True).all()

#     def get_summary(self):
#         """Get plan summary with formatted features"""
#         # Ensure features is a list
#         features = self.features if isinstance(self.features, list) else []
        
#         data = {
#             "id": self.id,
#             "name": self.name,
#             "price": float(self.price),
#             "formatted_price": f"₦{self.price:,.2f}",
#             "description": self.description,
#             "currency": self.currency,
#             "duration_days": self.duration_days,
#             "duration_text": self._format_duration(),
#             "features": features,
#             "is_active": self.is_active,
#             "priority_level": self.priority_level,
#             "max_boost_count": self.max_boost_count,
#             "analytics_enabled": self.analytics_enabled,
#             "support_level": self.support_level,
#             "social_media_promotion": self.social_media_promotion,
#             "total_subscriptions": self.subscriptions.count(),
#             "is_deleted": self.is_deleted,
#             "created_at": self.created_at.isoformat() if self.created_at else None,
#             "updated_at": self.updated_at.isoformat() if self.updated_at else None,
#         }
#         return data

#     def _format_duration(self):
#         """Format duration in human readable form"""
#         if self.duration_days == 1:
#             return "1 day"
#         elif self.duration_days == 7:
#             return "1 week"
#         elif self.duration_days == 30:
#             return "1 month"
#         elif self.duration_days < 7:
#             return f"{self.duration_days} days"
#         elif self.duration_days < 30:
#             weeks = self.duration_days // 7
#             remaining_days = self.duration_days % 7
#             if remaining_days == 0:
#                 return f"{weeks} {'week' if weeks == 1 else 'weeks'}"
#             else:
#                 return f"{weeks} {'week' if weeks == 1 else 'weeks'} {remaining_days} {'day' if remaining_days == 1 else 'days'}"
#         else:
#             months = self.duration_days // 30
#             remaining_days = self.duration_days % 30
#             if remaining_days == 0:
#                 return f"{months} {'month' if months == 1 else 'months'}"
#             else:
#                 return f"{months} {'month' if months == 1 else 'months'} {remaining_days} {'day' if remaining_days == 1 else 'days'}"

#     def __repr__(self):
#         return f"<PromotionPlan {self.id}: {self.name} - ₦{self.price}>"

# from sqlalchemy import func
# from web.extensions import db
# from datetime import datetime
# from decimal import Decimal
# 
from datetime import timedelta
from sqlalchemy import func, or_
from sqlalchemy import func, event
from web.extensions import db

class PromotionPlan(db.Model):
    __tablename__ = 'promotion_plans'
    # id = db.Column(db.String(50), primary_key=True)
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, nullable=False)
    # id = db.Column(db.String(50), primary_key=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)  # Added slug
    price = db.Column(db.Numeric(10, 2), nullable=False)
    description = db.Column(db.Text, nullable=True)
    currency = db.Column(db.String(3), default='NGN')
    duration_days = db.Column(db.Integer, nullable=False)
    features = db.Column(db.JSON, nullable=True, default=list)
    is_active = db.Column(db.Boolean, default=True)

    # Badge and icon metadata
    badge = db.Column(db.String(50), nullable=True)         # Added badge
    badge_color = db.Column(db.String(50), nullable=True)   # Added badge_color
    icon = db.Column(db.String(50), nullable=True)          # Added icon

    # Plan configuration
    priority_level = db.Column(db.Integer, default=1)
    max_boost_count = db.Column(db.Integer, nullable=True)
    analytics_enabled = db.Column(db.Boolean, default=False)
    support_level = db.Column(db.String(50), default='standard')
    social_media_promotion = db.Column(db.Boolean, default=False)

    # Relationships
    subscriptions = db.relationship('Subscription', back_populates='promotion_plans', lazy='dynamic')

    # Audit fields
    is_deleted = db.Column(db.Boolean, nullable=False, index=True, default=False)
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

    @staticmethod
    def get_plan(plan_id: str):
        if not plan_id:
            raise ValueError("Plan ID cannot be empty")
        return PromotionPlan.query.filter_by(id=plan_id, is_deleted=False).first()

    @staticmethod
    def get_active_plans():
        return PromotionPlan.query.filter_by(is_deleted=False, is_active=True).all()

    def get_summary(self):
        features = self.features if isinstance(self.features, list) else []
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "price": float(self.price),
            "formatted_price": f"₦{self.price:,.2f}",
            "description": self.description,
            "currency": self.currency,
            "duration_days": self.duration_days,
            "duration_text": self._format_duration(),
            "features": features,
            "is_active": self.is_active,
            "badge": self.badge,
            "badge_color": self.badge_color,
            "icon": self.icon,
            "priority_level": self.priority_level,
            "max_boost_count": self.max_boost_count,
            "analytics_enabled": self.analytics_enabled,
            "support_level": self.support_level,
            "social_media_promotion": self.social_media_promotion,
            "total_subscriptions": self.subscriptions.count(),
            "is_deleted": self.is_deleted,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def _format_duration(self):
        if self.duration_days == 1:
            return "1 day"
        elif self.duration_days == 7:
            return "1 week"
        elif self.duration_days == 30:
            return "1 month"
        elif self.duration_days < 7:
            return f"{self.duration_days} days"
        elif self.duration_days < 30:
            weeks = self.duration_days // 7
            remaining_days = self.duration_days % 7
            return f"{weeks} {'week' if weeks == 1 else 'weeks'}" + \
                   (f" {remaining_days} {'day' if remaining_days == 1 else 'days'}" if remaining_days else "")
        else:
            months = self.duration_days // 30
            remaining_days = self.duration_days % 30
            return f"{months} {'month' if months == 1 else 'months'}" + \
                   (f" {remaining_days} {'day' if remaining_days == 1 else 'days'}" if remaining_days else "")

    def __repr__(self):
        return f"<PromotionPlan {self.id or self.slug}: {self.name} - ₦{self.price}>"


class Subscription(db.Model):
    __tablename__ = 'subscriptions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)    
    # payment_id = db.Column(db.Integer, db.ForeignKey('payments.id'), nullable=True)
    promotion_plan_id = db.Column(db.Integer, db.ForeignKey('promotion_plans.id'), nullable=False)
    # promotion_plan_id = db.Column(db.String(50), db.ForeignKey('promotion_plans.id'), nullable=False)
    
    entity_type = db.Column(db.String(20), nullable=False)  # 'product', 'listing', 'page'
    entity_id = db.Column(db.Integer, nullable=False)
    
    # start_date = db.Column(db.DateTime, default=func.now())
    # end_date = db.Column(db.DateTime)
    
    # 
    start_date = db.Column(db.DateTime(timezone=True), nullable=False, default=func.now())
    end_date = db.Column(db.DateTime(timezone=True), nullable=False)
    # 
    
    status = db.Column(db.String(20), default='pending')  # pending, active, expired, canceled
    
    # Relationships
    users = db.relationship('User', back_populates='subscriptions')
    promotion_plans = db.relationship('PromotionPlan', back_populates='subscriptions')
    payments = db.relationship('Payment', back_populates='subscriptions', uselist=False)
    
    # Audit fields
    is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    @staticmethod
    def get_subscription(subscription_id: int):
        """Get subscription by ID"""
        return Subscription.query.filter_by(id=subscription_id, is_deleted=False).first()

    @staticmethod
    def get_user_active_subscriptions(user_id: int):
        """Get all active subscriptions for a user"""
        return Subscription.query.filter_by(
            user_id=user_id,
            status='active',
            is_deleted=False
        ).filter(Subscription.end_date > func.now()).all()

    @staticmethod
    def get_entity_subscription(entity_type: str, entity_id: int):
        """Get active subscription for a specific entity"""
        return Subscription.query.filter_by(
            entity_type=entity_type,
            entity_id=entity_id,
            status='active',
            is_deleted=False
        ).filter(Subscription.end_date > func.now()).first()

    # def get_summary(self, **kwargs, include_plan=False, include_user=False):
    def get_summary(self, **kwargs):
        """Get subscription summary"""
        
        include_payment = kwargs.get('include_payment', False)
        include_plan = kwargs.get('include_plan', True)
        include_user = kwargs.get('include_user', False)
        
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "promotion_plan_id": self.promotion_plan_id,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "status": self.status,
            "is_active": self.is_active,
            "days_remaining": self.days_remaining,
            "hours_remaining": self.hours_remaining,
            "total_amount": float(self.promotion_plans.price) if self.promotion_plans else None,
            # "payment_id": self.payment_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

        if include_plan and self.promotion_plans:
            data['plan'] = self.promotion_plans.get_summary()

        # if include_plan and self.promotion_plans:
        #     # Use consistent key name
        #     data['plan'] = self.promotion_plans.get_summary()
            
        if include_user and self.users:
            data['users'] = [user.get_summary() for user in self.users]

        if self.payments and include_payment:
            # data['payments'] = [payment.get_summary() for payment in self.payments]
            # data['payments'] = self.payments.get_summary()
            data['payments'] = [self.payments.get_summary()] if self.payments else []


        return data
    
    from datetime import datetime, timezone, timedelta

    @property
    def is_active(self):
        """Check if subscription is currently active"""
        if self.status != 'active':
            return False
        if not self.end_date:
            return False
            
        current_time = datetime.now(timezone.utc)
        end_date = self.end_date
        if end_date.tzinfo is None:
            end_date = end_date.replace(tzinfo=timezone.utc)
            
        return current_time < end_date

    @property
    def days_remaining(self):
        if not self.is_active:  # Uses fixed is_active property
            return 0
            
        current_time = datetime.now(timezone.utc)
        end_date = self.end_date
        if end_date.tzinfo is None:
            end_date = end_date.replace(tzinfo=timezone.utc)
            
        return max(0, (end_date - current_time).days)

    @property
    def hours_remaining(self):
        if not self.is_active:
            return 0
            
        current_time = datetime.now(timezone.utc)
        end_date = self.end_date
        if end_date.tzinfo is None:
            end_date = end_date.replace(tzinfo=timezone.utc)
            
        return max(0, int((end_date - current_time).total_seconds() / 3600))

    @property
    def is_expired(self):
        current_time = datetime.now(timezone.utc)
        if not self.end_date:
            return False
            
        end_date = self.end_date
        if end_date.tzinfo is None:
            end_date = end_date.replace(tzinfo=timezone.utc)
            
        return current_time >= end_date

        def activate(self):
            """Activate the subscription"""
            if self.status == 'pending':
                self.status = 'active'
                self.start_date = func.now()
                if self.promotion_plans:
                    self.end_date = (self.start_date + timedelta(days=self.promotion_plans.duration_days)).replace(tzinfo=timezone.utc)

        def expire(self):
            """Mark subscription as expired"""
            if self.is_expired and self.status == 'active':
                self.status = 'expired'

        def cancel(self):
            """Cancel the subscription"""
            if self.status in ['pending', 'active']:
                self.status = 'canceled'

        def __repr__(self):
            return f"<Subscription #{self.id} | User #{self.user_id} | Entity {self.entity_type} #{self.entity_id} | Status: {self.status}>"

        def __str__(self):
            start_str = self.start_date.strftime('%Y-%m-%d') if self.start_date else 'N/A'
            end_str = self.end_date.strftime('%Y-%m-%d') if self.end_date else 'N/A'
            return f"Subscription #{self.id} for User #{self.user_id} ({start_str} - {end_str})"

    def activate(self):
        if self.status == 'pending':
            self.status = 'active'
            current_time = datetime.now(timezone.utc)
            self.start_date = current_time
            if self.promotion_plans:
                self.end_date = current_time + timedelta(days=self.promotion_plans.duration_days)

# # Event listeners to automatically update subscription status
# @event.listens_for(Subscription, 'before_insert')
# @event.listens_for(Subscription, 'before_update')
# def update_subscription_status(mapper, connection, target):
#     """Automatically update subscription status based on dates"""
#     # from datetime import datetime, timezone
#     # # if target.end_date and func.now() >= target.end_date and target.status == 'active':
#     # if target.end_date and datetime.now(timezone.utc) >= target.end_date and target.status == 'active':
#     #     target.status = 'expired'
    
#     from datetime import datetime, timezone
#     end_date = getattr(target, 'end_date', None)
#     status = getattr(target, 'status', None)
#     # if end_date is not None and datetime.now(timezone.utc) >= end_date and status == 'active':
#     #     target.status = 'expired'
#     # Skip if end_date is None or status isn't 'active'
#     if end_date is None or status != 'active':
#         return
    
#     # Compare using Python values
#     current_time = datetime.now(timezone.utc)
#     if current_time >= end_date:
#         target.status = 'expired'

# V2
from datetime import datetime, timezone

@event.listens_for(Subscription, 'before_insert')
@event.listens_for(Subscription, 'before_update')
def update_subscription_status(mapper, connection, target):
    """Automatically update subscription status based on dates"""
    end_date = getattr(target, 'end_date', None)
    status = getattr(target, 'status', None)
    
    if end_date is None or status != 'active':
        return
    
    # Make both datetimes timezone-aware (UTC)
    current_time = datetime.now(timezone.utc)
    
    # If end_date is naive, make it UTC-aware
    if end_date.tzinfo is None:
        end_date = end_date.replace(tzinfo=timezone.utc)
    
    if current_time >= end_date:
        target.status = 'expired'

# from datetime import datetime, timezone

# @event.listens_for(Subscription, 'before_insert')
# @event.listens_for(Subscription, 'before_update')
# def update_subscription_status(mapper, connection, target):
#     """Automatically update subscription status based on dates"""
#     end_date = getattr(target, 'end_date', None)
#     status = getattr(target, 'status', None)
    
#     if end_date is None or status != 'active':
#         return
    
#     # Make both datetimes timezone-aware (UTC)
#     current_time = datetime.now(timezone.utc)
    
#     # If end_date is naive, make it UTC-aware
#     if end_date.tzinfo is None:
#         end_date = end_date.replace(tzinfo=timezone.utc)
    
#     if current_time >= end_date:
#         target.status = 'expired'