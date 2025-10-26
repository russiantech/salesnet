
# import web.apis.user
import sys
sys.stdout.write('[+] Registering routes for user ad others - coming from apis/__init__\n')

from flask import Blueprint

api_bp = Blueprint('apis', __name__)

# web/apis/models/__init__.py
from . import products
from . import offers
from . import search
from . import categories
# from . import pages
from . import users
from . import languages
from . import addresses
from . import baskets
from . import orders
from . import stores
from . import sales
# from . import comments
from . import reviews
from . import favorites
from . import compares
                       
from . import plans   
                
from . import dashboards                  

from web.apis.payments import verify

__all__ = [
    
    "users",
    "products",
    "basket",
    
    "addresses",
    "stores",
    "product",
    
    "Page",
    "products_pages",
    "users_pages",
    
    "User",
    "Basket",
    "Favorite",
    # "Comment",
    
    "FileUpload",
    "TagImage",
    "CategoryImage",
    "ProductImage",
    
    "Order",
    "OrderItem",
    
    "Role",
    "UserRole",
    "users_roles",
    
    "Tag",
    "ProductTag",
    "products_tags",
    
    "Chat",
    
    "Category",
    "products_categories",
    
    "Transaction",
    "dashboards",
    "verify"
    
]
