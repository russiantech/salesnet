from web.extensions import db
from sqlalchemy import func

class BaseModel(db.Model):
    id = db.Column(db.Integer, index=True, primary_key=True)
    is_deleted = db.Column(db.Boolean(), nullable=False, default=False)
    created_at = db.Column(db.DateTime, index=True, nullable=False, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())

    def get_or_default(self, ident, default=None):
        return self.get(ident) or default

# from web.models.* import *
# web/apis/models/__init__.py
from .addresses import Address, Country, State, City
from .stores import Store
from .products import Product
from .offers import Offer, offers_categories, offers_products
from .pages import Page, products_pages, users_pages
from .users import User
from .languages import Language, users_languages

from .chats import Chat, user_group, Group
from .baskets import Basket
from .favorites import Favorite
from .compares import Compare

# from .comments import Comment
from .file_uploads import FileUpload, TagImage, CategoryImage, ProductImage
from .orders import Order, OrderItem
from .payments import Payment, PaymentMethod
from .roles import Role, users_roles #, UserRole
from .tags import Tag, ProductTag, products_tags
from .categories import Category, products_categories
# from .transactions import Transaction
from .plans import PromotionPlan, Subscription
from .promotions import promotables, Promotion

from .reviews import Review
from .searches import Search
from .sales import Sale
from .social_mentions import SocialMention, Influencer
from .views import View
from .inventories import Inventory

from .deliveries import Delivery


__all__ = [
    "BaseModel",
    "Address",
    "Store",
    "Product",
    
    "PromotionPlan",
    "Subscription",
    
    "Pages",
    "Subscription",
    "Usage",
    
    "User",
    "Basket",
    "Favorite",
    # "Comment",
    "Review",
    
    "FileUpload",
    "TagImage",
    "CategoryImage",
    "ProductImage",
    
    "Order",
    "OrderItem",
    "Payment",
    "PaymentMethod",

    "Role",
    # "UserRole",
    "users_roles",
    
    "Tag",
    "ProductTag",
    "products_tags",
    
    "Chat",  "user_group", "Group",
    
    "Category",
    "products_categories",
    
    "Transaction",
    
    "promotables", "Promotion",
    
    'SearchQuery',
]



# web/models/__init__.py
# import importlib
# import os

# # def load_models():
# #     package = os.path.dirname(__file__)
# #     for module in os.listdir(package):
# #         if module.endswith('.py') and module != '__init__.py':
# #             importlib.import_module(f"web.models.{module[:-3]}")


# # def load_models():
# #     package = os.path.dirname(__file__)
# #     for module in os.listdir(package):
# #         if module.endswith('.py') and module != '__init__.py':
# #             try:
# #                 importlib.import_module(f"web.models.{module[:-3]}")
# #             except Exception as e:
# #                 print(f"Error importing {module}: {e}")

# # load_models()