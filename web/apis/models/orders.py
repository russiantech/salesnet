'''
import enum
from apis.shared.columns import ColIntEnum

# https://www.michaelcho.me/product/using-python-enums-in-sqlalchemy-models
class OrderStatus(enum.IntEnum):
    processed = 1
    image = 2
    audio = 3
    reply = 4
    unknown = 5
'''
from datetime import datetime
import uuid
from sqlalchemy import func
from sqlalchemy.orm import relationship
from web.extensions import db

# ORDER_STATUS = ['processed', 'shipped', 'in transit', 'delivered'] #pending, processing, shipped, delivered, canceled, returned
ORDER_STATUS = ['pending', 'processing', 'shipped', 'delivered', 'canceled', 'returned', 'confirmed', 'failed'] # pending, processing, shipped, delivered, canceled, returned

# class Order(db.Model):
#     __tablename__ = 'orders'

#     id = db.Column(db.Integer, primary_key=True)
#     # order_status = db.Column(ColIntEnum(OrderStatus), default=OrderStatus.text)
#     order_status = db.Column(db.Integer)
#     tracking_number = db.Column(db.String(140))

#     address_id = db.Column(db.Integer, db.ForeignKey('addresses.id'), nullable=False)
#     address = db.relationship('Address', backref='orders', lazy=False)

#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
#     user = db.relationship('User', backref='orders')

#     is_deleted = db.Column(db.Boolean(), nullable=False, default=False)
#     created_at = db.Column(db.DateTime, nullable=False, default=func.now())
#     updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

    # def get_summary(self, include_order_items=False, include_users=False):
    #     dto = {
    #         'id': self.id,
    #         'user_id': self.user_id or None,
    #         'order_status': ORDER_STATUS[self.order_status],
    #         'tracking_number': self.tracking_number,
    #         'order_items_count': len(self.order_items) if self.order_items else 0,
    #         # Please notice how we retrieve the count, through len(), instead of count()
    #         # as we did in Product.get_summary() for comments, why? we declared the association in different places
    #         'address_id': self.address_id,
    #         'address': self.address.get_summary()
    #     }

    #     if include_order_items and self.order_items:
    #         dto['order_items'] = [oi.get_summary() for oi in self.order_items]
            
    #     if include_users and self.user:
    #         # dto['users'] = [user.get_summary() for user in self.user ]
    #         if isinstance(self.user, list):  # Check if self.user is a list (or other iterable)
    #             dto['users'] = [user.get_summary() for user in self.user]
    #         else:  # If it's a single user object
    #             dto['users'] = [self.user.get_summary()]


    #     return dto
    # 
    # def get_summary(self, **kwargs):
    #     """
    #     Safe order serialization with null checks
    #     Supported kwargs:
    #     - include_order_items (bool)
    #     - include_address (bool)
    #     - include_user (bool)
    #     - address_include_city (bool)
    #     - address_include_state (bool)
    #     - address_include_country (bool)
    #     """
    #     data = {
    #         'id': self.id,
    #         'tracking_number': self.tracking_number,
    #         'order_status': self.order_status,
    #         'total_amount': float(self.total_amount) if self.total_amount else 0.0,
    #         'created_at': self.created_at.isoformat() if self.created_at else None,
    #         'updated_at': self.updated_at.isoformat() if self.updated_at else None
    #     }

    #     # Handle order items
    #     if kwargs.get('include_order_items', False):
    #         data['items'] = [item.get_summary() for item in self.order_items]

    #     # Handle address with nested options
    #     if kwargs.get('include_address', False) and self.address:
    #         address_kwargs = {
    #             'include_city': kwargs.get('address_include_city', True),
    #             'include_state': kwargs.get('address_include_state', False),
    #             'include_country': kwargs.get('address_include_country', False)
    #         }
    #         data['address'] = self.address.get_summary(**address_kwargs)

    #     # Handle user relationship
    #     if kwargs.get('include_user', False):
    #         data['user'] = {
    #             'id': self.user_id,
    #             'username': self.user.username if self.user else None
    #         }

    #     return data

# 

class Order(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    address_id = db.Column(db.Integer, db.ForeignKey('addresses.id'), nullable=False)
    tracking_number = db.Column(db.String(50), unique=True, nullable=False)
    # status = db.Column(db.String(20), nullable=False, default='pending')  # pending, processing, shipped, delivered, canceled
    status = db.Column(db.Integer, default=1)
    tax_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    shipping_cost = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    notes = db.Column(db.Text, nullable=True)
    
    # Delivery info
    delivery_date = db.Column(db.Date)
    delivery_time_slot = db.Column(db.String(50))
    delivery_option = db.Column(db.String(20), default='delivery')
    
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

    # Relationships
    users = db.relationship('User', back_populates='orders')
    addresses = db.relationship('Address', back_populates='orders')
    order_items = db.relationship('OrderItem', back_populates='orders', cascade='all, delete-orphan')
    payments = db.relationship('Payment', back_populates='orders')

    def __init__(self, **kwargs):
        super(Order, self).__init__(**kwargs)
        
        # 
        self.subtotal = self.subtotal or 0
        self.tax_amount = self.tax_amount or 0
        self.shipping_cost = self.shipping_cost or 0
        # self.calculate_totals()
        # # 
        self.tracking_number = self._generate_tracking_number()
        self.calculate_totals()

    def _generate_tracking_number(self):
        return f"ORD-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"

    def calculate_totals(self):
        """Calculate order totals based on items"""
        self.subtotal = sum(item.price * item.quantity for item in self.order_items)
        # self.total_amount = self.subtotal + self.tax_amount + self.shipping_cost
        self.total_amount = (self.subtotal or 0) + (self.tax_amount or 0) + (self.shipping_cost or 0)

    def get_summary(self, **kwargs):
        """Safe order serialization with null checks"""
        data = {
            'id': self.id,
            'tracking_number': self.tracking_number,
            # 'status': self.status,
            'status': ORDER_STATUS[self.status],
            # 'order_status': ORDER_STATUS[self.order_status],
            'subtotal': float(self.subtotal) if self.subtotal else 0.0,
            'tax_amount': float(self.tax_amount) if self.tax_amount else 0.0,
            'shipping_cost': float(self.shipping_cost) if self.shipping_cost else 0.0,
            'total_amount': float(self.total_amount) if self.total_amount and self.total_amount >= 0 else self.calculate_totals(),
            # 'delivery_date': self.delivery_date.isoformat() if self.created_at else None,
            'delivery_date': self.delivery_date.isoformat() if self.delivery_date else None,
            'delivery_time_slot': self.delivery_time_slot,
            'delivery_option': self.delivery_option,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'item_count': len(self.order_items)
        }

        payment = self.payments[0] if self.payments else None
        tender_details = {
            'method': (
                f"{payment.channel}({payment.gateway})"
                if payment and hasattr(payment, 'channel') and hasattr(payment, 'gateway')
                else "Not specified"
            ),
            'status': (
                payment.status
                if payment and hasattr(payment, 'status')
                else "unknown"
            )
        } if payment else None
        data['payment'] = tender_details
        
        if kwargs.get('include_order_items', False):
            data['items'] = [item.get_summary() for item in self.order_items]

        # Handle address with nested options
        # if kwargs.get('include_address', False) and self.address:
        #     address_kwargs = {
        #         'include_city': kwargs.get('address_include_city', True),
        #         'include_state': kwargs.get('address_include_state', False),
        #         'include_country': kwargs.get('address_include_country', False)
        #     }
        #     data['address'] = self.address.get_summary(**address_kwargs)

        if kwargs.get('include_address', False) and self.addresses:
            data['addresses'] = self.addresses.get_summary(
                include_city=kwargs.get('address_include_city', True),
                include_state=kwargs.get('address_include_state', False),
                include_country=kwargs.get('address_include_country', False)
            )

        if kwargs.get('include_user', False):
            data['user'] = {
                'id': self.user_id,
                'username': self.user.username if self.user else None,
                'email': self.user.email if self.user else None
            }

        return data


# class OrderItem(db.Model):
#     __tablename__ = 'order_items'
    
#     id = db.Column(db.Integer, primary_key=True)
#     order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
#     quantity = db.Column(db.Integer, nullable=False, default=1)
#     price = db.Column(db.Numeric(10, 2), nullable=False)
#     name = db.Column(db.String(255), nullable=False)
#     created_at = db.Column(db.DateTime, nullable=False, default=func.now())

#     # Relationships
#     product = db.relationship('Product', backref='order_items')
#     user = db.relationship('User', backref='order_items')

#     def get_summary(self, **kwargs):
#         data = {
#             'id': self.id,
#             'product_id': self.product_id,
#             'name': self.name,
#             'price': float(self.price) if self.price else 0.0,
#             'quantity': self.quantity,
#             'total': float(self.price * self.quantity) if self.price else 0.0,
#             'created_at': self.created_at.isoformat() if self.created_at else None
#         }

#         if kwargs.get('include_product', False) and self.product:
#             data['product'] = {
#                 'id': self.product.id,
#                 'name': self.product.name,
#                 'slug': self.product.slug,
#                 'image': self.product.image_url,
#                 'price': float(self.product.price) if self.product.price else 0.0
#             }

#         return data



class OrderItem(db.Model):
    __tablename__ = 'order_items'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(140), index=True, nullable=False)
    slug = db.Column(db.String(140))
    price = db.Column(db.Integer, index=True, nullable=False)
    quantity = db.Column(db.Integer, index=True, nullable=False)
    image_url = db.Column(db.String(500))
    
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    orders = db.relationship('Order', back_populates='order_items')

    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, index=True)
    products = db.relationship('Product', back_populates='order_items')

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    users = db.relationship('User', backref='order_items')

    is_deleted = db.Column(db.Boolean(), nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    # def get_summary(self):
    #     return {
    #         'name': self.name, 
    #         'slug': self.slug,
    #         'product_id': self.product_id,
    #         'price': self.price, 
    #         'quantity': self.quantity
    #     }
    # 

    def get_summary(self, **kwargs):
        """
        Safe order item serialization
        Supported kwargs:
        - include_product (bool)
        """
        data = {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'price': float(self.price) if self.price else 0.0,
            'quantity': self.quantity,
            'total': float(self.price * self.quantity) if self.price else 0.0,
            'image_url': self.image_url 
        }

        if kwargs.get('include_product', False) and self.product:
            data['products'] = {
                'id': self.product.id,
                'name': self.product.name,
                'slug': self.product.slug,
                'image': self.product.image_url
            }

        return data