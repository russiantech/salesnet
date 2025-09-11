

# from flask import Blueprint
# transact_bp = Blueprint('transactions', __name__)

import traceback
from sqlalchemy import func
from web.apis.models.categories import Category
from web.apis.models.orders import ORDER_STATUS, Order
from web.apis.models.products import Product
from web.apis.utils.serializers import success_response, error_response
from web.apis.models.payments import PAYMENT_STATUS, Payment
from web.extensions import db
from sqlalchemy.exc import SQLAlchemyError

def save_payment(
    user_id, order_id, 
    product_id, amount, 
    currency, payment_method, 
    refference, 
    status="pending", 
    description=None
    ):
    try:
        # Create the payment
        payment = Payment(
            user_id=user_id,
            order_id=order_id,
            product_id=product_id,
            amount=amount,
            currency=currency,
            payment_method=payment_method,
            status = status,
            refference=refference,
            description=description  # Optional description
        )
        db.session.add(payment)
        db.session.commit()
        return success_response("Payment saved successfully", data=payment.get_summary()) # Return the created payment for confirmation
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback the session in case of error
        print(f"Error saving payment: {e}")  # Log the error (consider using a logging framework)
        return None  # Return None or raise an exception as needed
        # return error_response(f"error: {str(e)}", status_code=500)


def get_success_page_data(order: Order, payment: Payment) -> dict:
    """Prepare complete success page data structure"""
    # Get order delivery details
    address = order.addresses
    delivery_details = {
        'address': f"{address.street_address}, {address.city.name}, {address.city.state.name}",
        'time': f"{order.delivery_date} | {order.delivery_time_slot}"
    }
    
    # Get recommended products
    recommended_products = get_recommended_products(order)
    
    # Format payment method
    payment_method = f"{payment.channel} ({payment.gateway})" if payment.channel else payment.gateway
    
    return {
        'order': {
            'id': order.id,
            'tracking_number': order.tracking_number,
            'status': ORDER_STATUS[order.status],
            'total_amount': float(order.total_amount),
            'currency': order.payments[0].currency,
            'delivery_option': order.delivery_option,
            'delivery_details': delivery_details,
            'created_at': order.created_at.isoformat(),
            'items': [{
                'id': item.id,
                'name': item.name,
                'price': float(item.price),
                'quantity': item.quantity,
                'image_url': item.image_url
            } for item in order.order_items]
        },
        'payment': {
            'id': payment.id,
            'reference': payment.reference_id,
            'status': PAYMENT_STATUS[payment.status],
            'amount': float(payment.amount),
            'currency': payment.currency,
            'method': payment_method,
            'gateway_data': payment.meta_data
        },
        'recommended_products': recommended_products
    }

def get_recommended_products(order: Order, limit: int = 4) -> list:
    """Get recommended products based on order items with proper serialization"""
    try:
        # Get unique category IDs from ordered products
        category_ids = []
        
        for item in order.order_items:
            if item.products and item.products.categories:
                # category_ids.append(item.products.category_id)
                category_ids.extend([c.id for c in item.products.categories])
        
        if not category_ids:
            # Fallback to popular categories if no categories found
            popular_categories = Category.query.order_by(func.random()).limit(2).all()
            category_ids = [c.id for c in popular_categories]
        
        # Remove duplicates
        category_ids = list(set(category_ids))

        # Get recommended products from these categories
        recommended = Product.query.join(Product.categories).filter(
            Category.id.in_(category_ids),
            Product.id.notin_([item.product_id for item in order.order_items])
        ).order_by(func.random()).limit(limit).all()

        # recommended = Product.query.filter(
        #     Product.categories.id.in_(category_ids),
        #     Product.id.notin_([item.product_id for item in order.order_items])
        # ).order_by(func.random()).limit(limit).all()
        
        # Convert to serializable format
        return [p.get_summary() for p in recommended]
        
    except Exception as e:
        traceback.print_exception(e)
        print(f"⚠️ Recommendation failed: {str(e)}")
        # Fallback: get featured products
        # fallback = Product.query.filter_by(is_featured=True).limit(limit).all()
        # return [p.get_summary() for p in fallback]
        print(f"⚠️ Recommendation failed: {e}")
        # Fallback: featured or random
        if hasattr(Product, 'is_featured'):
            random_prod = Product.query.filter_by(is_featured=True).limit(limit).all()
            return [p.get_summary() for p in random_prod]
        else:
            random_prod = Product.query.order_by(func.random()).limit(limit).all()
            return [p.get_summary() for p in random_prod]

# def product_to_dict(product: Product) -> dict:
#     """Convert Product object to serializable dictionary"""
#     return {
#         'id': product.id,
#         'name': product.name,
#         'slug': product.slug,
#         'price': float(product.price) if product.price else 0.0,
#         'discount': product.discount_percent or 0,
#         'image_url': product.main_image or '/assets/img/placeholder.png',
#         'rating': product.average_rating or 4.5,
#         'review_count': product.review_count or 0,
#         'currency': product.currency or 'USD'
#     }
    
# def get_recommended_products(order: Order, limit: int = 4) -> list:
#     """Get recommended products based on order items"""
#     try:
#         # Get categories from ordered products
#         category_ids = [item.products.categories[0].id for item in order.order_items if item.products and item.products[0].categories.id]
        
#         if not category_ids:
#             raise ValueError("No categories found")

#         # Recommend other products from the same categories
#         return Product.query.filter(
#             Product.category_id.in_(category_ids),
#             Product.id.notin_([item.product_id for item in order.order_items])
#         ).order_by(func.random()).limit(limit).all()

#     except Exception as e:
#         print(f"⚠️ Recommendation failed: {e}")
#         # Fallback: featured or random
#         if hasattr(Product, 'is_featured'):
#             return Product.query.filter_by(is_featured=True).limit(limit).all()
#         else:
#             return Product.query.order_by(func.random()).limit(limit).all()

# def get_recommended_products(order: Order, limit: int = 4) -> list:
#     """Get recommended products based on order items"""
#     try:
#         # Get categories from ordered products
#         category_ids = [item.product.category_id for item in order.order_items]
        
#         if not category_ids:
#             return []
            
#         # Get top products from these categories
#         return Product.query.filter(
#             Product.category_id.in_(category_ids),
#             Product.id.notin_([item.product_id for item in order.order_items])
#         ).order_by(func.random()).limit(limit).all()
        
#     except Exception:
#         # Fallback to featured products if recommendation fails
#         return Product.query.filter_by(is_featured=True).limit(limit).all()
    

# from . import flutterwave
# from . import paystack
from . import verify
__all__ = [
    "verify",
    # "paystack"
]
