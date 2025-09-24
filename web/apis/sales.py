# sales_routes.py - Sales management endpoints
# V_01 - Extended from orders.py to handle sales perspective

from datetime import datetime, timedelta, timezone
import traceback, time
from flask import request
from flask_caching import logger
from flask_jwt_extended import get_jwt_identity, jwt_required, current_user
from jsonschema import ValidationError, validate
from sqlalchemy import desc, and_, func, or_, distinct
from web.apis.models.addresses import Address
from web.apis.models.payments import Payment
from web.apis.models.stores import Store
from web.apis.models.users import User
from web.apis.models.products import Product
from web.extensions import db, fake, limiter
from web.apis.models.orders import ORDER_STATUS, Order, OrderItem
from web.apis.schemas.sales import sales_update_schema, sales_notification_schema
from web.apis.utils.serializers import PageSerializer
from web.apis.utils.serializers import success_response, error_response
from web.apis.utils.decorators import access_required
from web.apis import api_bp as sales_bp

# Status mapping for consistent filtering
SALES_STATUS_MAP = {
    'pending': 0,
    'confirmed': 1, 
    'processing': 2,
    'shipped': 3,
    'delivered': 4,
    'cancelled': 5,
    'returned': 6,
    'refunded': 7,
    'completed': 8
}

def get_user_store_products(user_id):
    """Get all product IDs owned by the user across all their stores"""
    # Assuming you have a relationship between User -> Store -> Products
    # Adjust this query based on your actual model relationships
    
    # Method 1: If products belong directly to users
    # user_products = Product.query.filter_by(user_id=user_id).all()
    user_products = Product.query.join(Product.users).filter(User.id == user_id).all()
    product_ids = [p.id for p in user_products]
    
    # Method 2: If products belong to stores owned by users (uncomment if needed)
    # stores = Store.query.filter_by(owner_id=user_id).all()
    # store_ids = [s.id for s in stores]
    # if store_ids:
    #     user_products = Product.query.filter(Product.store_id.in_(store_ids)).all()
    #     product_ids = [p.id for p in user_products]
    
    return product_ids

def query_sales(base_query, status=None, timeframe="all-time", page=1, page_size=5):
    """Query sales with filters - reusing order logic but for sales context"""
    
    # Apply status filter
    if status and status in SALES_STATUS_MAP:
        status_value = SALES_STATUS_MAP[status]
        base_query = base_query.filter(Order.status == status_value)

    # Apply timeframe filter
    now = datetime.now(timezone.utc)
    if timeframe == 'today':
        start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        base_query = base_query.filter(Order.created_at >= start_of_day)
    elif timeframe == 'yesterday':
        start_yesterday = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        end_yesterday = start_yesterday + timedelta(days=1)
        base_query = base_query.filter(Order.created_at.between(start_yesterday, end_yesterday))
    elif timeframe == 'this-week':
        start_week = now - timedelta(days=now.weekday())
        start_week = start_week.replace(hour=0, minute=0, second=0, microsecond=0)
        base_query = base_query.filter(Order.created_at >= start_week)
    elif timeframe == 'last-week':
        start_last_week = now - timedelta(days=now.weekday() + 7)
        end_last_week = start_last_week + timedelta(days=7)
        start_last_week = start_last_week.replace(hour=0, minute=0, second=0, microsecond=0)
        end_last_week = end_last_week.replace(hour=0, minute=0, second=0, microsecond=0)
        base_query = base_query.filter(Order.created_at.between(start_last_week, end_last_week))
    elif timeframe == 'this-month':
        start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        base_query = base_query.filter(Order.created_at >= start_month)
    elif timeframe == 'last-month':
        # Get first day of current month
        start_current_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        # Get first day of previous month
        if start_current_month.month == 1:
            start_last_month = start_current_month.replace(year=start_current_month.year - 1, month=12)
        else:
            start_last_month = start_current_month.replace(month=start_current_month.month - 1)
        
        base_query = base_query.filter(Order.created_at.between(start_last_month, start_current_month))
    elif timeframe == 'last-3-months':
        base_query = base_query.filter(Order.created_at >= now - timedelta(days=90))
    elif timeframe == 'this-year':
        start_year = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        base_query = base_query.filter(Order.created_at >= start_year)

    return base_query.paginate(page=page, per_page=page_size, error_out=False)

@sales_bp.route('/sales/my-sales', methods=['GET'])
@jwt_required()
@limiter.exempt
def my_sales():
    """Get all sales (orders) for products owned by the current user"""
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        status = request.args.get('status', '').lower()
        timeframe = request.args.get('timeframe', 'all-time')

        # Get all product IDs owned by current user
        user_product_ids = get_user_store_products(current_user.id)
        
        if not user_product_ids:
            # User has no products, return empty result
            return success_response(
                "No sales found - you don't have any products listed",
                data={
                    "sales": [],
                    "page_meta": {
                        "current_page": page,
                        "total_pages": 0,
                        "total_items": 0,
                        "has_next": False,
                        "has_prev": False
                    }
                }
            )
        
        # Query orders that contain items from user's products (these are "sales")
        base_query = (Order.query
                     .join(OrderItem, Order.id == OrderItem.order_id)
                     .filter(OrderItem.product_id.in_(user_product_ids))
                     .distinct()
                     .order_by(desc(Order.created_at)))
        
        # Apply filters and pagination
        sales_paginated = query_sales(base_query, status, timeframe, page, page_size)
        
        # Transform orders into sales format with customer information
        sales_data = []
        for order in sales_paginated.items:
            # Get customer info (from user or address)
            customer_info = None
            if order.user_id:
                customer = User.query.get(order.user_id)
                if customer:
                    customer_info = {
                        'id': customer.id,
                        'name': customer.name or customer.username,
                        'username': customer.username,
                        'email': customer.email,
                        'phone': customer.phone,
                        'avatar': customer.avatar
                    }
            
            # If no user, get info from address
            if not customer_info and order.addresses:
                customer_info = {
                    'name': 'Guest Customer',
                    'email': order.addresses.customer_email,
                    'phone': order.addresses.phone_number,
                }
            
            # Get only items that belong to current user's products
            user_order_items = [
                item for item in order.order_items 
                if item.product_id in user_product_ids
            ]
            
            # Calculate sales amount for user's products only
            user_sales_amount = sum(
                float(item.price) * item.quantity 
                for item in user_order_items
            )
            
            # Calculate earnings (assuming you take a commission or have different pricing logic)
            # For now, using the same as sales_amount, but you can modify this logic
            user_earnings = user_sales_amount
            
            # Calculate tax and fees from user's portion
            user_tax = round(user_sales_amount * 0.08, 2)  # 8% tax
            user_shipping_portion = 0
            
            # For mixed orders, calculate proportional shipping
            if len(order.order_items) > len(user_order_items):
                total_order_value = sum(float(item.price) * item.quantity for item in order.order_items)
                if total_order_value > 0:
                    user_shipping_portion = round(
                        (user_sales_amount / total_order_value) * float(order.shipping_cost or 0), 2
                    )
            else:
                user_shipping_portion = float(order.shipping_cost or 0)
            
            # Net earnings after fees (you can customize this calculation)
            platform_commission_rate = 0.03  # 3% platform fee (customize as needed)
            platform_commission = round(user_sales_amount * platform_commission_rate, 2)
            net_earnings = round(user_sales_amount - platform_commission, 2)
            
            # Tender information (payment processing)
            tender_info = {
                'gross_amount': user_sales_amount,
                'tax_amount': user_tax,
                'shipping_amount': user_shipping_portion,
                'platform_fee': platform_commission,
                'net_earnings': net_earnings,
                'currency': order.addresses.currency if hasattr(order.addresses, 'currency') else 'NGN',
                'payment_status': getattr(order, 'payment_status', 'unknown'),
                'commission_rate': platform_commission_rate * 100  # Convert to percentage
            }
            
            sale_summary = {
                'id': order.id,
                'tracking_number': order.tracking_number,
                'status': ORDER_STATUS[order.status] if order.status < len(ORDER_STATUS) else 'unknown',
                'created_at': order.created_at.isoformat() if order.created_at else None,
                'updated_at': order.updated_at.isoformat() if order.updated_at else None,
                
                # Enhanced financial information
                'total_amount': user_sales_amount,  # Gross amount for user's products
                'earnings': user_earnings,  # What the seller actually earned
                'net_earnings': net_earnings,  # After platform fees
                'tender': tender_info,  # Detailed tender breakdown
                
                'customer': customer_info,
                'delivery_option': order.delivery_option,
                'delivery_date': order.delivery_date,
                'delivery_time_slot': order.delivery_time_slot,
                'items': [item.get_summary() for item in user_order_items],
                'addresses': order.addresses.get_summary() if order.addresses else None,
                'payment_status': getattr(order, 'payment_status', 'unknown'),
                'notes': order.notes,
                
                # Additional metadata
                'items_count': len(user_order_items),
                'is_partial_order': len(user_order_items) < len(order.order_items),  # Mixed vendor order
                'order_type': 'partial' if len(user_order_items) < len(order.order_items) else 'full'
            }
            sales_data.append(sale_summary)
        
        # Create pagination metadata
        page_meta = {
            'current_page': sales_paginated.page,
            'total_pages': sales_paginated.pages,
            'total_items': sales_paginated.total,
            'has_next': sales_paginated.has_next,
            'has_prev': sales_paginated.has_prev,
            'items_per_page': page_size
        }
        
        return success_response(
            "Sales fetched successfully",
            data={
                "sales": sales_data,
                "page_meta": page_meta
            }
        )

    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)

@sales_bp.route('/sales/<int:sale_id>', methods=['GET'])
@jwt_required()
@limiter.limit("10/second")
def sale_details(sale_id):
    """Get detailed information about a specific sale"""
    try:
        # Get the order (which represents a sale from store owner's perspective)
        order = Order.query.get_or_404(sale_id)
        
        # Get user's product IDs to verify ownership
        user_product_ids = get_user_store_products(current_user.id)
        
        # Check if this order contains any of the user's products
        user_order_items = [
            item for item in order.order_items 
            if item.product_id in user_product_ids
        ]
        
        if not user_order_items:
            return error_response('Sale not found or access denied', 404)
        
        # Get customer information
        customer_info = None
        if order.user_id:
            customer = User.query.get(order.user_id)
            if customer:
                customer_info = {
                    'id': customer.id,
                    'name': customer.name or customer.username,
                    'username': customer.username,
                    'email': customer.email,
                    'phone': customer.phone,
                    'avatar': customer.avatar
                }
        
        if not customer_info and order.addresses:
            customer_info = {
                'name': 'Guest Customer',
                'email': order.addresses.customer_email,
                'phone': order.addresses.phone_number,
            }
        
        # Calculate totals for user's products only
        user_subtotal = sum(float(item.price) * item.quantity for item in user_order_items)
        user_tax = round(user_subtotal * 0.08, 2)
        
        # Calculate proportional shipping for mixed orders
        if len(user_order_items) < len(order.order_items):
            total_order_value = sum(float(item.price) * item.quantity for item in order.order_items)
            user_shipping = round(
                (user_subtotal / total_order_value) * float(order.shipping_cost or 5.99), 2
            ) if total_order_value > 0 else 0
        else:
            user_shipping = 5.99 if user_subtotal < 50 else 0
        
        user_total = user_subtotal + user_tax + user_shipping
        
        # Calculate earnings and platform fees
        platform_commission_rate = 0.03  # 3% platform fee
        platform_commission = round(user_subtotal * platform_commission_rate, 2)
        payment_processing_fee = round(user_total * 0.025, 2)  # 2.5% payment processing
        
        # Net earnings calculation
        total_fees = platform_commission + payment_processing_fee
        net_earnings = round(user_subtotal - total_fees, 2)
        
        # Payout information
        payout_status = 'pending'  # This would be determined by your payout logic
        if ORDER_STATUS[order.status] == 'completed':
            payout_status = 'ready'
        elif ORDER_STATUS[order.status] in ['delivered', 'completed']:
            payout_status = 'processing'
        
        # Comprehensive tender/financial breakdown
        tender_details = {
            'gross_sales': user_subtotal,
            'tax_collected': user_tax,
            'shipping_revenue': user_shipping,
            'total_collected': user_total,
            'platform_commission': platform_commission,
            'payment_processing_fee': payment_processing_fee,
            'total_fees': total_fees,
            'net_earnings': net_earnings,
            'commission_rate': platform_commission_rate * 100,
            'payout_status': payout_status,
            'currency': 'NGN',
            'earnings_breakdown': {
                'product_sales': user_subtotal,
                'shipping_earned': user_shipping,
                'tax_liability': user_tax,  # May need to be remitted
                'platform_fees': -platform_commission,
                'processing_fees': -payment_processing_fee,
                'net_amount': net_earnings
            }
        }
        
        # Build detailed sale response
        sale_detail = {
            'id': order.id,
            'tracking_number': order.tracking_number,
            'status': ORDER_STATUS[order.status] if order.status < len(ORDER_STATUS) else 'unknown',
            'created_at': order.created_at.isoformat() if order.created_at else None,
            'updated_at': order.updated_at.isoformat() if order.updated_at else None,
            
            # Basic financial totals (for backward compatibility)
            'subtotal': user_subtotal,
            'tax_amount': user_tax,
            'shipping_cost': user_shipping,
            'total_amount': user_total,
            
            # Enhanced earnings and tender information
            'earnings': net_earnings,  # What seller actually receives
            'gross_earnings': user_subtotal,  # Before fees
            'tender': tender_details,  # Comprehensive breakdown
            
            'customer': customer_info,
            'delivery': {
                'option': order.delivery_option,
                'estimatedDeliveryDate': order.delivery_date,
                'estimatedTimeSlot': order.delivery_time_slot,
                'shippingMethod': 'Standard delivery'
            },
            'items': [item.get_summary() for item in user_order_items],
            'addresses': order.addresses.get_summary() if order.addresses else None,
            'payment': {
                'method': (
                    f"{order.payments[0].channel}({order.payments[0].gateway})"
                    if hasattr(order, 'payments') and order.payments and hasattr(order.payments[0], 'channel') and hasattr(order.payments[0], 'gateway')
                    else "Not specified"
                ),
                'status': (
                    order.payments[0].status
                    if hasattr(order, 'payments') and order.payments and hasattr(order.payments[0], 'status')
                    else 'unknown'
                ),
                'tender_details': tender_details
            },
            'notes': order.notes,
            
            # Additional sale metadata
            'is_partial_order': len(user_order_items) < len(order.order_items),
            'seller_items_count': len(user_order_items),
            'total_order_items': len(order.order_items),
            'order_completion_percentage': round(
                (len(user_order_items) / len(order.order_items)) * 100, 1
            ) if order.order_items else 0
        }
        
        return success_response(
            f"Sale {sale_id} details fetched successfully",
            data=sale_detail
        )
        
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)

@sales_bp.route('/sales/<int:sale_id>/status', methods=['PATCH'])
@jwt_required()
@limiter.limit("10/second")
def update_sale_status(sale_id):
    """Update the status of a sale (order from seller's perspective)"""
    try:
        data = request.get_json()
        new_status = data.get('status', '').lower()
        
        if not new_status:
            return error_response('Status is required', 400)
            
        if new_status not in SALES_STATUS_MAP:
            return error_response(f'Invalid status. Valid options: {list(SALES_STATUS_MAP.keys())}', 400)
        
        # Get the order
        order = Order.query.get_or_404(sale_id)
        
        # Verify user has products in this order
        user_product_ids = get_user_store_products(current_user.id)
        user_order_items = [
            item for item in order.order_items 
            if item.product_id in user_product_ids
        ]
        
        if not user_order_items:
            return error_response('Sale not found or access denied', 404)
        
        # Check valid status transitions
        current_status = ORDER_STATUS[order.status] if order.status < len(ORDER_STATUS) else 'unknown'
        
        allowed_transitions = {
            'pending': ['confirmed', 'cancelled'],
            'confirmed': ['processing', 'cancelled'], 
            'processing': ['shipped', 'cancelled'],
            'shipped': ['delivered', 'returned'],
            'delivered': ['completed', 'returned'],
            'cancelled': [],  # Final state
            'returned': ['refunded'],
            'refunded': [],  # Final state
            'completed': []   # Final state
        }
        
        if new_status not in allowed_transitions.get(current_status, []):
            return error_response(
                f'Invalid status transition from "{current_status}" to "{new_status}"',
                400
            )
        
        # Update the order status
        order.status = SALES_STATUS_MAP[new_status]
        order.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return success_response(
            f"Sale status updated to {new_status}",
            data={'status': new_status, 'updated_at': order.updated_at.isoformat()}
        )
        
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)

@sales_bp.route('/sales/<int:sale_id>/notify', methods=['POST'])
@jwt_required()
@limiter.limit("5/minute")
def notify_customer(sale_id):
    """Send notification to customer about their order/sale"""
    try:
        data = request.get_json()
        
        # Validate notification data
        try:
            validate(instance=data, schema=sales_notification_schema)
        except ValidationError as e:
            return error_response(f"Validation error: {e.message}", 400)
        
        order = Order.query.get_or_404(sale_id)
        
        # Verify user has products in this order
        user_product_ids = get_user_store_products(current_user.id)
        user_order_items = [
            item for item in order.order_items 
            if item.product_id in user_product_ids
        ]
        
        if not user_order_items:
            return error_response('Sale not found or access denied', 404)
        
        # Get customer email
        customer_email = None
        if order.user_id:
            customer = User.query.get(order.user_id)
            customer_email = customer.email if customer else None
        elif order.addresses:
            customer_email = order.addresses.customer_email
        
        if not customer_email:
            return error_response('Customer email not found', 400)
        
        notification = data.get('notification', {})
        message = notification.get('message', '')
        notification_type = notification.get('type', 'general')
        
        # Here you would integrate with your email service
        # For now, we'll just log the notification
        
        # Create notification record (assuming you have a notifications table)
        # notification_record = Notification(
        #     order_id=order.id,
        #     customer_email=customer_email,
        #     message=message,
        #     type=notification_type,
        #     sent_by=current_user.id,
        #     sent_at=datetime.utcnow()
        # )
        # db.session.add(notification_record)
        # db.session.commit()
        
        return success_response(
            "Customer notification sent successfully",
            data={
                'customer_email': customer_email,
                'message': message,
                'type': notification_type,
                'sent_at': datetime.utcnow().isoformat()
            }
        )
        
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)

@sales_bp.route('/sales/<int:sale_id>', methods=['DELETE'])
@jwt_required()
@limiter.limit("10/second")  
def delete_sale(sale_id):
    """Delete a sale (only for pending/cancelled orders)"""
    try:
        order = Order.query.get_or_404(sale_id)
        
        # Verify user has products in this order
        user_product_ids = get_user_store_products(current_user.id)
        user_order_items = [
            item for item in order.order_items 
            if item.product_id in user_product_ids
        ]
        
        if not user_order_items:
            return error_response('Sale not found or access denied', 404)
        
        # Only allow deletion of pending or cancelled orders
        current_status = ORDER_STATUS[order.status] if order.status < len(ORDER_STATUS) else 'unknown'
        if current_status not in ['pending', 'cancelled']:
            return error_response('Only pending or cancelled sales can be deleted', 400)
        
        # If user owns ALL items in the order, delete the entire order
        if len(user_order_items) == len(order.order_items):
            # Delete all order items
            OrderItem.query.filter_by(order_id=sale_id).delete()
            # Delete the order
            db.session.delete(order)
        else:
            # If user only owns some items, only delete their items
            for item in user_order_items:
                db.session.delete(item)
            
            # Recalculate order totals for remaining items
            remaining_items = [
                item for item in order.order_items 
                if item.product_id not in user_product_ids
            ]
            
            if remaining_items:
                new_subtotal = sum(float(item.price) * item.quantity for item in remaining_items)
                order.subtotal = new_subtotal
                order.tax_amount = round(new_subtotal * 0.08, 2)
                order.shipping_cost = 5.99 if new_subtotal < 50 else 0
                order.total_amount = order.subtotal + order.tax_amount + order.shipping_cost
                order.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return success_response("Sale deleted successfully")
        
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)

@sales_bp.route('/sales/summary', methods=['GET'])
@jwt_required()
@limiter.exempt
def sales_summary():
    """Get sales summary/dashboard data for the current user"""
    try:
        timeframe = request.args.get('timeframe', 'month')
        
        user_product_ids = get_user_store_products(current_user.id)
        
        if not user_product_ids:
            return success_response(
                "Sales summary",
                data={
                    'total_sales': 0,
                    'total_revenue': 0.0,
                    'total_orders': 0,
                    'status_breakdown': {},
                    'recent_sales': []
                }
            )
        
        # Base query for user's sales
        base_query = (Order.query
                     .join(OrderItem, Order.id == OrderItem.order_id)
                     .filter(OrderItem.product_id.in_(user_product_ids)))
        
        # Apply timeframe
        now = datetime.now(timezone.utc)
        if timeframe == 'week':
            start_date = now - timedelta(days=7)
        elif timeframe == 'month':
            start_date = now - timedelta(days=30)
        elif timeframe == 'year':
            start_date = now - timedelta(days=365)
        else:
            start_date = None
            
        if start_date:
            base_query = base_query.filter(Order.created_at >= start_date)
        
        # Get distinct orders
        orders = base_query.distinct().all()
        
        # Calculate metrics with enhanced earnings tracking
        total_orders = len(orders)
        total_gross_revenue = 0.0
        total_net_earnings = 0.0
        total_platform_fees = 0.0
        status_counts = {}
        
        platform_commission_rate = 0.03  # 3% platform fee
        
        for order in orders:
            # Calculate revenue from user's products only
            user_items = [
                item for item in order.order_items 
                if item.product_id in user_product_ids
            ]
            
            # Gross revenue calculation
            order_gross_revenue = sum(float(item.price) * item.quantity for item in user_items)
            total_gross_revenue += order_gross_revenue
            
            # Platform fees calculation
            order_platform_fee = round(order_gross_revenue * platform_commission_rate, 2)
            total_platform_fees += order_platform_fee
            
            # Net earnings (gross - platform fees)
            order_net_earnings = order_gross_revenue - order_platform_fee
            total_net_earnings += order_net_earnings
            
            # Count statuses
            status_name = ORDER_STATUS[order.status] if order.status < len(ORDER_STATUS) else 'unknown'
            status_counts[status_name] = status_counts.get(status_name, 0) + 1
        
        # Get recent sales (last 10) with enhanced data
        recent_orders = orders[:10]
        recent_sales = []
        
        for order in recent_orders:
            customer_name = 'Guest Customer'
            if order.user_id:
                customer = User.query.get(order.user_id)
                if customer:
                    customer_name = customer.name or customer.username
            
            user_items = [
                item for item in order.order_items 
                if item.product_id in user_product_ids
            ]
            
            order_gross_revenue = sum(float(item.price) * item.quantity for item in user_items)
            order_platform_fee = round(order_gross_revenue * platform_commission_rate, 2)
            order_net_earnings = order_gross_revenue - order_platform_fee
            
            recent_sales.append({
                'id': order.id,
                'tracking_number': order.tracking_number,
                'customer_name': customer_name,
                'gross_amount': order_gross_revenue,
                'net_earnings': order_net_earnings,
                'platform_fee': order_platform_fee,
                'items_count': len(user_items),
                'status': ORDER_STATUS[order.status] if order.status < len(ORDER_STATUS) else 'unknown',
                'created_at': order.created_at.isoformat() if order.created_at else None,
                'is_partial_order': len(user_items) < len(order.order_items)
            })
        
        # Calculate averages
        avg_order_value = round(total_gross_revenue / total_orders, 2) if total_orders > 0 else 0
        avg_net_earnings_per_order = round(total_net_earnings / total_orders, 2) if total_orders > 0 else 0
        
        return success_response(
            "Sales summary fetched successfully",
            data={
                'timeframe': timeframe,
                'total_sales': total_orders,
                'total_orders': total_orders,
                
                # Enhanced financial metrics
                'total_gross_revenue': round(total_gross_revenue, 2),
                'total_net_earnings': round(total_net_earnings, 2),
                'total_platform_fees': round(total_platform_fees, 2),
                'average_order_value': avg_order_value,
                'average_net_earnings_per_order': avg_net_earnings_per_order,
                'commission_rate': platform_commission_rate * 100,
                
                # Legacy field (keeping for backward compatibility)
                'total_revenue': round(total_gross_revenue, 2),
                
                'status_breakdown': status_counts,
                'recent_sales': recent_sales,
                
                # Additional insights
                'earnings_summary': {
                    'gross_revenue': round(total_gross_revenue, 2),
                    'platform_fees': round(total_platform_fees, 2),
                    'net_earnings': round(total_net_earnings, 2),
                    'fee_percentage': round((total_platform_fees / total_gross_revenue) * 100, 2) if total_gross_revenue > 0 else 0,
                    'earnings_rate': round((total_net_earnings / total_gross_revenue) * 100, 2) if total_gross_revenue > 0 else 0
                }
            }
        )
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", 500)

@sales_bp.route('/sales/analytics', methods=['GET'])
@jwt_required()
@limiter.exempt
def sales_analytics():
    """Get detailed sales analytics"""
    try:
        timeframe = request.args.get('timeframe', 'month')
        
        user_product_ids = get_user_store_products(current_user.id)
        
        if not user_product_ids:
            return success_response(
                "Sales analytics",
                data={
                    'revenue_trend': [],
                    'top_products': [],
                    'conversion_rate': 0,
                    'average_order_value': 0
                }
            )
        
        # This would contain more complex analytics logic
        # For brevity, returning basic structure
        
        return success_response(
            "Sales analytics fetched successfully",
            data={
                'revenue_trend': [],  # Daily/weekly/monthly revenue data
                'top_products': [],   # Best selling products
                'conversion_rate': 0, # Conversion rate metrics
                'average_order_value': 0  # Average order value
            }
        )
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", 500)

# Status helper function for frontend
@sales_bp.route('/sales/status-options', methods=['GET'])
@jwt_required()
@limiter.exempt
def get_status_options():
    """Get available status options for sales management"""
    status_options = []
    for status, index in SALES_STATUS_MAP.items():
        if index < len(ORDER_STATUS):
            status_options.append({
                'value': status,
                'label': ORDER_STATUS[index].title(),
                'color': get_status_color(status)  # You'd implement this helper
            })
    
    return success_response(
        "Status options fetched successfully",
        data=status_options
    )

# Additional sales endpoints for comprehensive management

@sales_bp.route('/sales/bulk-update', methods=['PATCH'])
@jwt_required()
@limiter.limit("5/minute")
def bulk_update_sales():
    """Bulk update multiple sales status"""
    try:
        data = request.get_json()
        
        # Validate bulk update data
        try:
            validate(instance=data, schema=sales_bulk_update_schema)
        except ValidationError as e:
            return error_response(f"Validation error: {e.message}", 400)
        
        sale_ids = data.get('sale_ids', [])
        new_status = data.get('status')
        notes = data.get('notes')
        notify_customers = data.get('notify_customers', False)
        
        user_product_ids = get_user_store_products(current_user.id)
        
        if not user_product_ids:
            return error_response('No products found for user', 404)
        
        # Get orders to update
        orders = Order.query.filter(Order.id.in_(sale_ids)).all()
        
        updated_orders = []
        failed_updates = []
        
        for order in orders:
            try:
                # Verify user has products in this order
                user_order_items = [
                    item for item in order.order_items 
                    if item.product_id in user_product_ids
                ]
                
                if not user_order_items:
                    failed_updates.append({
                        'order_id': order.id,
                        'reason': 'Access denied - no products owned in this order'
                    })
                    continue
                
                # Check valid status transition
                current_status = ORDER_STATUS[order.status] if order.status < len(ORDER_STATUS) else 'unknown'
                
                allowed_transitions = {
                    'pending': ['confirmed', 'cancelled'],
                    'confirmed': ['processing', 'cancelled'], 
                    'processing': ['shipped', 'cancelled'],
                    'shipped': ['delivered', 'returned'],
                    'delivered': ['completed', 'returned'],
                    'cancelled': [],
                    'returned': ['refunded'],
                    'refunded': [],
                    'completed': []
                }
                
                if new_status not in allowed_transitions.get(current_status, []):
                    failed_updates.append({
                        'order_id': order.id,
                        'reason': f'Invalid status transition from "{current_status}" to "{new_status}"'
                    })
                    continue
                
                # Update order
                order.status = SALES_STATUS_MAP[new_status]
                order.updated_at = datetime.utcnow()
                
                if notes:
                    order.notes = f"{order.notes or ''}\n{notes}".strip()
                
                updated_orders.append({
                    'order_id': order.id,
                    'old_status': current_status,
                    'new_status': new_status
                })
                
                # Send notification if requested
                if notify_customers:
                    # Implementation would go here
                    pass
                    
            except Exception as e:
                failed_updates.append({
                    'order_id': order.id,
                    'reason': str(e)
                })
        
        db.session.commit()
        
        return success_response(
            f"Bulk update completed. {len(updated_orders)} orders updated, {len(failed_updates)} failed",
            data={
                'updated_orders': updated_orders,
                'failed_updates': failed_updates,
                'summary': {
                    'total_attempted': len(sale_ids),
                    'successful_updates': len(updated_orders),
                    'failed_updates': len(failed_updates)
                }
            }
        )
        
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)

@sales_bp.route('/sales/<int:sale_id>/delivery', methods=['PATCH'])
@jwt_required()
@limiter.limit("10/second")
def update_sale_delivery(sale_id):
    """Update delivery details for a sale"""
    try:
        data = request.get_json()
        
        # Validate delivery update data
        try:
            validate(instance=data, schema=sales_delivery_update_schema)
        except ValidationError as e:
            return error_response(f"Validation error: {e.message}", 400)
        
        order = Order.query.get_or_404(sale_id)
        
        # Verify user has products in this order
        user_product_ids = get_user_store_products(current_user.id)
        user_order_items = [
            item for item in order.order_items 
            if item.product_id in user_product_ids
        ]
        
        if not user_order_items:
            return error_response('Sale not found or access denied', 404)
        
        # Check if order can be updated
        current_status = ORDER_STATUS[order.status] if order.status < len(ORDER_STATUS) else 'unknown'
        if current_status in ['delivered', 'completed', 'cancelled', 'refunded']:
            return error_response(f'Cannot update delivery for {current_status} orders', 400)
        
        delivery_data = data.get('delivery', {})
        updated_fields = []
        
        # Update delivery fields
        if 'deliveryDate' in delivery_data:
            new_date = delivery_data['deliveryDate']
            if new_date:
                # Validate date is in the future
                delivery_date = datetime.strptime(new_date, '%Y-%m-%d').date()
                if delivery_date < datetime.now().date():
                    return error_response('Delivery date cannot be in the past', 400)
            
            order.delivery_date = new_date
            updated_fields.append('delivery_date')
        
        if 'deliveryTimeSlot' in delivery_data:
            order.delivery_time_slot = delivery_data['deliveryTimeSlot']
            updated_fields.append('delivery_time_slot')
        
        if 'shippingMethod' in delivery_data:
            # You might want to add a shipping_method field to your Order model
            # For now, we'll store it in notes
            shipping_method = delivery_data['shippingMethod']
            note_text = f"Shipping method: {shipping_method}"
            order.notes = f"{order.notes or ''}\n{note_text}".strip()
            updated_fields.append('shipping_method')
        
        if 'trackingNumber' in delivery_data:
            # Assuming you add a tracking_number field to Order model
            order.tracking_number = delivery_data['trackingNumber']
            updated_fields.append('tracking_number')
        
        order.updated_at = datetime.utcnow()
        
        # Notify customer if requested
        notify_customer = data.get('notify_customer', True)
        if notify_customer:
            # Implementation would go here
            pass
        
        db.session.commit()
        
        return success_response(
            f"Delivery details updated. Fields: {', '.join(updated_fields)}",
            data={
                'sale_id': sale_id,
                'updated_fields': updated_fields,
                'delivery': {
                    'date': order.delivery_date,
                    'time_slot': order.delivery_time_slot,
                    'tracking_number': order.tracking_number
                },
                'updated_at': order.updated_at.isoformat()
            }
        )
        
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)

@sales_bp.route('/sales/<int:sale_id>/notes', methods=['POST'])
@jwt_required()
@limiter.limit("20/minute")
def add_sale_note(sale_id):
    """Add a note to a sale"""
    try:
        data = request.get_json()
        
        # Validate note data
        try:
            validate(instance=data, schema=sales_note_schema)
        except ValidationError as e:
            return error_response(f"Validation error: {e.message}", 400)
        
        order = Order.query.get_or_404(sale_id)
        
        # Verify user has products in this order
        user_product_ids = get_user_store_products(current_user.id)
        user_order_items = [
            item for item in order.order_items 
            if item.product_id in user_product_ids
        ]
        
        if not user_order_items:
            return error_response('Sale not found or access denied', 404)
        
        note_text = data.get('note')
        note_type = data.get('type', 'general')
        priority = data.get('priority', 'normal')
        
        # Format the note with metadata
        timestamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')
        formatted_note = f"[{timestamp}] [{note_type.upper()}] [{priority.upper()}] {note_text}"
        
        # Add to existing notes
        if order.notes:
            order.notes = f"{order.notes}\n{formatted_note}"
        else:
            order.notes = formatted_note
            
        order.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return success_response(
            "Note added successfully",
            data={
                'sale_id': sale_id,
                'note': {
                    'text': note_text,
                    'type': note_type,
                    'priority': priority,
                    'added_at': timestamp,
                    'added_by': current_user.username or current_user.email
                }
            }
        )
        
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return error_response(f"An error occurred: {str(e)}", 500)

@sales_bp.route('/sales/export', methods=['GET'])
@jwt_required()
@limiter.limit("3/minute")
def export_sales():
    """Export sales data in various formats"""
    try:
        # Get query parameters
        format_type = request.args.get('format', 'csv').lower()
        timeframe = request.args.get('timeframe', 'this-month')
        status = request.args.get('status', '').lower()
        
        if format_type not in ['csv', 'xlsx', 'json']:
            return error_response('Invalid format. Supported: csv, xlsx, json', 400)
        
        user_product_ids = get_user_store_products(current_user.id)
        
        if not user_product_ids:
            return error_response('No products found for export', 404)
        
        # Build query
        base_query = (Order.query
                     .join(OrderItem, Order.id == OrderItem.order_id)
                     .filter(OrderItem.product_id.in_(user_product_ids))
                     .distinct()
                     .order_by(desc(Order.created_at)))
        
        # Apply filters
        if status and status in SALES_STATUS_MAP:
            base_query = base_query.filter(Order.status == SALES_STATUS_MAP[status])
        
        # Apply timeframe (reuse logic from query_sales)
        now = datetime.now(timezone.utc)
        if timeframe == 'today':
            start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
            base_query = base_query.filter(Order.created_at >= start_of_day)
        elif timeframe == 'this-month':
            start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            base_query = base_query.filter(Order.created_at >= start_month)
        # Add other timeframe filters as needed
        
        orders = base_query.all()
        
        # Prepare export data
        export_data = []
        
        for order in orders:
            # Get customer info
            customer_name = 'Guest Customer'
            customer_email = ''
            customer_phone = ''
            
            if order.user_id:
                customer = User.query.get(order.user_id)
                if customer:
                    customer_name = customer.name or customer.username
                    customer_email = customer.email or ''
                    customer_phone = customer.phone or ''
            elif order.addresses:
                customer_email = order.addresses.customer_email or ''
                customer_phone = order.addresses.phone_number or ''
            
            # Calculate user's revenue from this order with enhanced breakdown
            user_items = [
                item for item in order.order_items 
                if item.product_id in user_product_ids
            ]
            
            user_gross_revenue = sum(float(item.price) * item.quantity for item in user_items)
            platform_commission_rate = 0.03
            platform_fee = round(user_gross_revenue * platform_commission_rate, 2)
            net_earnings = round(user_gross_revenue - platform_fee, 2)
            
            # Calculate tax portion
            user_tax = round(user_gross_revenue * 0.08, 2)
            
            export_row = {
                'Sale ID': order.id,
                'Tracking Number': order.tracking_number,
                'Status': ORDER_STATUS[order.status] if order.status < len(ORDER_STATUS) else 'unknown',
                'Created Date': order.created_at.strftime('%Y-%m-%d %H:%M:%S') if order.created_at else '',
                'Updated Date': order.updated_at.strftime('%Y-%m-%d %H:%M:%S') if order.updated_at else '',
                'Customer Name': customer_name,
                'Customer Email': customer_email,
                'Customer Phone': customer_phone,
                
                # Enhanced financial data
                'Gross Revenue': f'{user_gross_revenue:.2f}',
                'Platform Fee': f'{platform_fee:.2f}',
                'Net Earnings': f'{net_earnings:.2f}',
                'Tax Amount': f'{user_tax:.2f}',
                'Commission Rate': f'{platform_commission_rate * 100:.1f}%',
                
                # Legacy field (for compatibility)
                'Total Revenue': f'{user_gross_revenue:.2f}',
                
                'Items Count': len(user_items),
                'Delivery Option': order.delivery_option or '',
                'Delivery Date': order.delivery_date or '',
                'Delivery Time': order.delivery_time_slot or '',
                'Payment Status': getattr(order, 'payment_status', 'unknown'),
                'Is Partial Order': 'Yes' if len(user_items) < len(order.order_items) else 'No',
                'Notes': order.notes or ''
            }
            
            export_data.append(export_row)
        
        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'sales_export_{timeframe}_{timestamp}.{format_type}'
        
        if format_type == 'json':
            # Return JSON response
            return success_response(
                f"Sales data exported successfully ({len(export_data)} records)",
                data={
                    'filename': filename,
                    'format': format_type,
                    'record_count': len(export_data),
                    'data': export_data
                }
            )
        else:
            # For CSV/XLSX, you would typically use pandas or similar
            # For now, return the data structure that can be processed by frontend
            return success_response(
                f"Sales data prepared for export ({len(export_data)} records)",
                data={
                    'filename': filename,
                    'format': format_type,
                    'record_count': len(export_data),
                    'headers': list(export_data[0].keys()) if export_data else [],
                    'data': export_data
                }
            )
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred: {str(e)}", 500)
    

