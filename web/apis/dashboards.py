# # web/apis/dashboard/routes.py
# from datetime import datetime, timedelta, timezone
# import traceback
# from flask import request
# from flask_jwt_extended import jwt_required, current_user
# from sqlalchemy import desc, func, and_, or_
# from web.extensions import db, limiter
# from web.apis import api_bp as dashboard_bp
# from web.apis.models.orders import ORDER_STATUS, Order, OrderItem
# from web.apis.models.products import Product
# from web.apis.models.users import User
# from web.apis.models.payments import Payment
# from web.apis.models.stores import Store
# from web.apis.utils.decorators import access_required
# from web.apis.utils.serializers import success_response, error_response

# # Helper function to get date range based on period
# def get_date_range(period='current'):
#     now = datetime.now(timezone.utc)
    
#     if period == 'current':
#         start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
#     elif period == 'last-month':
#         first_day = now.replace(day=1)
#         start_date = (first_day - timedelta(days=1)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
#         end_date = first_day - timedelta(microseconds=1)
#         return start_date, end_date
#     elif period == 'last-3-months':
#         start_date = now - timedelta(days=90)
#     elif period == 'last-6-months':
#         start_date = now - timedelta(days=180)
#     elif period == 'last-year':
#         start_date = now - timedelta(days=365)
#     else:
#         start_date = None
    
#     return start_date, now

# # ==================== BUYER DASHBOARD ====================
# @dashboard_bp.route('/dashboard/buyer', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def buyer_dashboard():
#     """Get buyer dashboard statistics and recent activity"""
#     try:
#         period = request.args.get('period', 'current')
#         start_date, end_date = get_date_range(period)
        
#         # Base query for user's orders
#         orders_query = Order.query.filter_by(user_id=current_user.id)
        
#         if start_date:
#             orders_query = orders_query.filter(Order.created_at >= start_date)
#         if period == 'last-month':
#             orders_query = orders_query.filter(Order.created_at <= end_date)
        
#         # Get order statistics
#         total_orders = orders_query.count()
#         pending_orders = orders_query.filter(Order.status == 0).count()
#         completed_orders = orders_query.filter(Order.status == 4).count()
        
#         # Calculate total spent
#         total_spent = db.session.query(
#             func.sum(Order.total_amount)
#         ).filter(
#             Order.user_id == current_user.id,
#             Order.status.in_([1, 2, 3, 4])  # Confirmed to delivered
#         )
        
#         if start_date:
#             total_spent = total_spent.filter(Order.created_at >= start_date)
#         if period == 'last-month':
#             total_spent = total_spent.filter(Order.created_at <= end_date)
            
#         total_spent = total_spent.scalar() or 0
        
#         # Get recent orders (last 5)
#         recent_orders = Order.query.filter_by(
#             user_id=current_user.id
#         ).order_by(
#             desc(Order.created_at)
#         ).limit(5).all()
        
#         # Get order history for chart (last 15 days)
#         chart_data = []
#         for i in range(14, -1, -1):
#             date = (datetime.now(timezone.utc) - timedelta(days=i)).date()
#             day_orders = Order.query.filter(
#                 Order.user_id == current_user.id,
#                 func.date(Order.created_at) == date
#             ).count()
            
#             chart_data.append({
#                 'date': date.strftime('%d %b'),
#                 'orders': day_orders
#             })
        
#         # Get favorite products (most ordered)
#         favorite_products = db.session.query(
#             Product.id,
#             Product.name,
#             Product.slug,
#             func.count(OrderItem.id).label('order_count')
#         ).join(
#             OrderItem, Product.id == OrderItem.product_id
#         ).filter(
#             OrderItem.user_id == current_user.id
#         ).group_by(
#             Product.id
#         ).order_by(
#             desc('order_count')
#         ).limit(5).all()
        
#         return success_response(
#             'Buyer dashboard data retrieved successfully',
#             data={
#                 'statistics': {
#                     'total_orders': total_orders,
#                     'pending_orders': pending_orders,
#                     'completed_orders': completed_orders,
#                     'total_spent': float(total_spent),
#                     'period': period
#                 },
#                 'recent_orders': [order.get_summary(include_order_items=True) for order in recent_orders],
#                 'order_history_chart': chart_data,
#                 'favorite_products': [
#                     {
#                         'id': p.id,
#                         'name': p.name,
#                         'slug': p.slug,
#                         'times_ordered': p.order_count
#                     } for p in favorite_products
#                 ]
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Failed to retrieve dashboard data: {str(e)}', 500)

# # ==================== VENDOR DASHBOARD ====================
# @dashboard_bp.route('/dashboard/vendor', methods=['GET'])
# @jwt_required()
# @access_required('vendor', 'admin', 'dev')
# @limiter.exempt
# def vendor_dashboard():
#     """Get vendor dashboard statistics and sales data"""
#     try:
#         period = request.args.get('period', 'current')
#         start_date, end_date = get_date_range(period)
        
#         # Get vendor's store
#         store = Store.query.filter_by(user_id=current_user.id).first()
#         if not store:
#             return error_response('Vendor store not found', 404)
        
#         # Get vendor's products
#         product_ids = [p.id for p in store.products]
        
#         if not product_ids:
#             return success_response(
#                 'Vendor dashboard data retrieved successfully',
#                 data={
#                     'statistics': {
#                         'total_sales': 0,
#                         'pending_orders': 0,
#                         'completed_orders': 0,
#                         'total_earnings': 0,
#                         'products_listed': 0,
#                         'period': period
#                     },
#                     'recent_sales': [],
#                     'earnings_history': [],
#                     'top_products': []
#                 }
#             )
        
#         # Base query for orders containing vendor's products
#         orders_query = db.session.query(Order).join(
#             OrderItem, Order.id == OrderItem.order_id
#         ).filter(
#             OrderItem.product_id.in_(product_ids)
#         ).distinct()
        
#         if start_date:
#             orders_query = orders_query.filter(Order.created_at >= start_date)
#         if period == 'last-month':
#             orders_query = orders_query.filter(Order.created_at <= end_date)
        
#         # Get order statistics
#         total_sales = orders_query.count()
#         pending_orders = orders_query.filter(Order.status == 0).count()
#         completed_orders = orders_query.filter(Order.status == 4).count()
        
#         # Calculate total earnings (from completed orders only)
#         total_earnings = db.session.query(
#             func.sum(OrderItem.price * OrderItem.quantity)
#         ).join(
#             Order, OrderItem.order_id == Order.id
#         ).filter(
#             OrderItem.product_id.in_(product_ids),
#             Order.status == 4
#         )
        
#         if start_date:
#             total_earnings = total_earnings.filter(Order.created_at >= start_date)
#         if period == 'last-month':
#             total_earnings = total_earnings.filter(Order.created_at <= end_date)
            
#         total_earnings = total_earnings.scalar() or 0
        
#         # Get recent sales (last 10)
#         recent_sales = db.session.query(OrderItem).join(
#             Order, OrderItem.order_id == Order.id
#         ).filter(
#             OrderItem.product_id.in_(product_ids)
#         ).order_by(
#             desc(Order.created_at)
#         ).limit(10).all()
        
#         # Get earnings history for chart (last 15 days)
#         earnings_history = []
#         for i in range(14, -1, -1):
#             date = (datetime.now(timezone.utc) - timedelta(days=i)).date()
#             day_earnings = db.session.query(
#                 func.sum(OrderItem.price * OrderItem.quantity)
#             ).join(
#                 Order, OrderItem.order_id == Order.id
#             ).filter(
#                 OrderItem.product_id.in_(product_ids),
#                 func.date(Order.created_at) == date,
#                 Order.status.in_([3, 4])  # Shipped or delivered
#             ).scalar() or 0
            
#             earnings_history.append({
#                 'date': date.strftime('%d %b'),
#                 'earnings': float(day_earnings)
#             })
        
#         # Get top selling products
#         top_products = db.session.query(
#             Product.id,
#             Product.name,
#             Product.slug,
#             func.count(OrderItem.id).label('sales_count'),
#             func.sum(OrderItem.price * OrderItem.quantity).label('revenue')
#         ).join(
#             OrderItem, Product.id == OrderItem.product_id
#         ).filter(
#             Product.id.in_(product_ids)
#         ).group_by(
#             Product.id
#         ).order_by(
#             desc('sales_count')
#         ).limit(5).all()
        
#         return success_response(
#             'Vendor dashboard data retrieved successfully',
#             data={
#                 'statistics': {
#                     'total_sales': total_sales,
#                     'pending_orders': pending_orders,
#                     'completed_orders': completed_orders,
#                     'total_earnings': float(total_earnings),
#                     'products_listed': len(product_ids),
#                     'period': period
#                 },
#                 'recent_sales': [
#                     {
#                         'id': item.id,
#                         'product_name': item.name,
#                         'quantity': item.quantity,
#                         'price': float(item.price),
#                         'total': float(item.price * item.quantity),
#                         'order_id': item.order_id,
#                         'status': ORDER_STATUS[item.orders.status],
#                         'date': item.orders.created_at.isoformat(),
#                         'image_url': item.image_url
#                     } for item in recent_sales
#                 ],
#                 'earnings_history': earnings_history,
#                 'top_products': [
#                     {
#                         'id': p.id,
#                         'name': p.name,
#                         'slug': p.slug,
#                         'sales_count': p.sales_count,
#                         'revenue': float(p.revenue or 0)
#                     } for p in top_products
#                 ]
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Failed to retrieve dashboard data: {str(e)}', 500)

# # ==================== RIDER DASHBOARD ====================
# @dashboard_bp.route('/dashboard/rider', methods=['GET'])
# @jwt_required()
# @access_required('rider', 'admin', 'dev')
# @limiter.exempt
# def rider_dashboard():
#     """Get rider dashboard statistics and delivery data"""
#     try:
#         period = request.args.get('period', 'current')
#         start_date, end_date = get_date_range(period)
        
#         # For now, using a simple relationship assumption
#         # In production, you'd have a proper Delivery model linking riders to orders
#         # This is a placeholder implementation
        
#         # Base query for deliveries assigned to rider
#         # Assuming orders have a rider_id field (you'd add this to your Order model)
#         deliveries_query = Order.query.filter_by(
#             rider_id=current_user.id
#         ) if hasattr(Order, 'rider_id') else Order.query.filter_by(id=0)
        
#         if start_date:
#             deliveries_query = deliveries_query.filter(Order.created_at >= start_date)
#         if period == 'last-month':
#             deliveries_query = deliveries_query.filter(Order.created_at <= end_date)
        
#         # Get delivery statistics
#         total_deliveries = deliveries_query.count()
#         pending_deliveries = deliveries_query.filter(Order.status.in_([1, 2])).count()
#         completed_deliveries = deliveries_query.filter(Order.status == 4).count()
        
#         # Calculate earnings (assuming commission-based)
#         # You'd implement proper commission calculation based on your business logic
#         commission_rate = 0.15  # 15% commission
#         total_earnings = db.session.query(
#             func.sum(Order.shipping_cost)
#         ).filter(
#             Order.rider_id == current_user.id if hasattr(Order, 'rider_id') else False,
#             Order.status == 4
#         )
        
#         if start_date:
#             total_earnings = total_earnings.filter(Order.created_at >= start_date)
#         if period == 'last-month':
#             total_earnings = total_earnings.filter(Order.created_at <= end_date)
            
#         total_earnings = (total_earnings.scalar() or 0) * commission_rate
        
#         # Get recent deliveries
#         recent_deliveries = deliveries_query.order_by(
#             desc(Order.created_at)
#         ).limit(10).all()
        
#         # Get delivery history for chart
#         delivery_history = []
#         for i in range(14, -1, -1):
#             date = (datetime.now(timezone.utc) - timedelta(days=i)).date()
#             day_deliveries = Order.query.filter(
#                 Order.rider_id == current_user.id if hasattr(Order, 'rider_id') else False,
#                 func.date(Order.created_at) == date
#             ).count()
            
#             delivery_history.append({
#                 'date': date.strftime('%d %b'),
#                 'deliveries': day_deliveries
#             })
        
#         return success_response(
#             'Rider dashboard data retrieved successfully',
#             data={
#                 'statistics': {
#                     'total_deliveries': total_deliveries,
#                     'pending_deliveries': pending_deliveries,
#                     'completed_deliveries': completed_deliveries,
#                     'total_earnings': float(total_earnings),
#                     'average_rating': 4.7,  # Placeholder - implement rating system
#                     'period': period
#                 },
#                 'recent_deliveries': [order.get_summary() for order in recent_deliveries],
#                 'delivery_history': delivery_history,
#                 'performance_metrics': {
#                     'on_time_rate': 95.5,  # Placeholder
#                     'completion_rate': 98.2,  # Placeholder
#                     'customer_satisfaction': 4.7  # Placeholder
#                 }
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Failed to retrieve dashboard data: {str(e)}', 500)

# # ==================== ADMIN DASHBOARD ====================
# @dashboard_bp.route('/dashboard/admin', methods=['GET'])
# @jwt_required()
# @access_required('admin', 'dev')
# @limiter.exempt
# def admin_dashboard():
#     """Get admin dashboard with platform-wide statistics"""
#     try:
#         period = request.args.get('period', 'current')
#         start_date, end_date = get_date_range(period)
        
#         # Total users by role
#         total_buyers = User.query.filter_by(role='user').count()
#         total_vendors = User.query.filter_by(role='vendor').count()
#         total_riders = User.query.filter_by(role='rider').count()
        
#         # Order statistics
#         orders_query = Order.query
#         if start_date:
#             orders_query = orders_query.filter(Order.created_at >= start_date)
#         if period == 'last-month':
#             orders_query = orders_query.filter(Order.created_at <= end_date)
        
#         total_orders = orders_query.count()
#         pending_orders = orders_query.filter(Order.status == 0).count()
#         completed_orders = orders_query.filter(Order.status == 4).count()
        
#         # Revenue statistics
#         total_revenue = db.session.query(
#             func.sum(Order.total_amount)
#         ).filter(
#             Order.status.in_([3, 4])
#         )
        
#         if start_date:
#             total_revenue = total_revenue.filter(Order.created_at >= start_date)
#         if period == 'last-month':
#             total_revenue = total_revenue.filter(Order.created_at <= end_date)
            
#         total_revenue = total_revenue.scalar() or 0
        
#         # Product statistics
#         total_products = Product.query.count()
#         active_stores = Store.query.filter_by(is_active=True).count()
        
#         # Revenue history chart
#         revenue_history = []
#         for i in range(14, -1, -1):
#             date = (datetime.now(timezone.utc) - timedelta(days=i)).date()
#             day_revenue = db.session.query(
#                 func.sum(Order.total_amount)
#             ).filter(
#                 func.date(Order.created_at) == date,
#                 Order.status.in_([3, 4])
#             ).scalar() or 0
            
#             revenue_history.append({
#                 'date': date.strftime('%d %b'),
#                 'revenue': float(day_revenue)
#             })
        
#         # Recent activities (last 10 orders)
#         recent_orders = Order.query.order_by(
#             desc(Order.created_at)
#         ).limit(10).all()
        
#         return success_response(
#             'Admin dashboard data retrieved successfully',
#             data={
#                 'statistics': {
#                     'total_users': total_buyers + total_vendors + total_riders,
#                     'total_buyers': total_buyers,
#                     'total_vendors': total_vendors,
#                     'total_riders': total_riders,
#                     'total_orders': total_orders,
#                     'pending_orders': pending_orders,
#                     'completed_orders': completed_orders,
#                     'total_revenue': float(total_revenue),
#                     'total_products': total_products,
#                     'active_stores': active_stores,
#                     'period': period
#                 },
#                 'revenue_history': revenue_history,
#                 'recent_orders': [order.get_summary(include_users=True) for order in recent_orders],
#                 'top_vendors': []  # Implement if needed
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f'Failed to retrieve dashboard data: {str(e)}', 500)


# # v2

# # apis/dashboard.py
# # V_01 - Comprehensive vendor dashboard analytics and statistics

# from datetime import datetime, timedelta, timezone
# import traceback
# from flask import request
# from flask_jwt_extended import jwt_required, current_user
# from sqlalchemy import desc, func, case, and_, or_
# from web.apis.models.users import User
# from web.apis.models.products import Product
# from web.apis.models.orders import Order, OrderItem, ORDER_STATUS
# from web.apis.models.payments import Payment
# from web.apis.models.reviews import Review
# from web.extensions import db, limiter
# from web.apis.utils.serializers import success_response, error_response
# from web.apis.utils.decorators import access_required
# from web.apis import api_bp as vendor_bp

# def get_date_range(timeframe):
#     """Get start and end date based on timeframe"""
#     now = datetime.now(timezone.utc)
    
#     if timeframe == 'today':
#         start = now.replace(hour=0, minute=0, second=0, microsecond=0)
#         return start, now
#     elif timeframe == 'yesterday':
#         start = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
#         end = start + timedelta(days=1)
#         return start, end
#     elif timeframe == 'this-week':
#         start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
#         return start, now
#     elif timeframe == 'last-week':
#         start = (now - timedelta(days=now.weekday() + 7)).replace(hour=0, minute=0, second=0, microsecond=0)
#         end = start + timedelta(days=7)
#         return start, end
#     elif timeframe == 'this-month':
#         start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
#         return start, now
#     elif timeframe == 'last-month':
#         if now.month == 1:
#             start = now.replace(year=now.year - 1, month=12, day=1, hour=0, minute=0, second=0, microsecond=0)
#         else:
#             start = now.replace(month=now.month - 1, day=1, hour=0, minute=0, second=0, microsecond=0)
#         end = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
#         return start, end
#     elif timeframe == 'last-3-months':
#         start = now - timedelta(days=90)
#         return start, now
#     elif timeframe == 'this-year':
#         start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
#         return start, now
#     else:  # all-time
#         return None, now

# def get_user_product_ids(user_id):
#     """Get all product IDs for a user"""
#     products = Product.query.join(Product.users).filter(User.id == user_id).all()
#     return [p.id for p in products]

# @vendor_bp.route('/vendors/dashboard/overview2', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def vendor_dashboard_overview2():
#     """Get comprehensive vendor dashboard overview"""
#     try:
#         timeframe = request.args.get('timeframe', 'this-month')
#         compare_previous = request.args.get('compare_previous', 'true').lower() == 'true'
        
#         # Get user's products
#         user_product_ids = get_user_product_ids(current_user.id)
        
#         if not user_product_ids:
#             return success_response(
#                 "Dashboard overview",
#                 data={
#                     'summary_cards': {},
#                     'earnings_history': [],
#                     'recent_sales': [],
#                     'top_products': [],
#                     'sales_by_status': {}
#                 }
#             )
        
#         # Get date range
#         start_date, end_date = get_date_range(timeframe)
        
#         # Get comparison period if requested
#         comparison_data = None
#         if compare_previous and start_date:
#             period_length = end_date - start_date
#             comparison_start = start_date - period_length
#             comparison_end = start_date
#             comparison_data = _get_period_stats(user_product_ids, comparison_start, comparison_end)
        
#         # Current period stats
#         current_stats = _get_period_stats(user_product_ids, start_date, end_date)
        
#         # Calculate percentage changes
#         summary_cards = _build_summary_cards(current_stats, comparison_data)
        
#         # Earnings history (daily breakdown for charts)
#         earnings_history = _get_earnings_history(user_product_ids, start_date, end_date, timeframe)
        
#         # Recent sales (last 10)
#         recent_sales = _get_recent_sales(user_product_ids, limit=10)
        
#         # Top products
#         top_products = _get_top_products(user_product_ids, start_date, end_date, limit=5)
        
#         # Sales by status
#         sales_by_status = _get_sales_by_status(user_product_ids, start_date, end_date)
        
#         return success_response(
#             "Dashboard overview fetched successfully",
#             data={
#                 'timeframe': timeframe,
#                 'summary_cards': summary_cards,
#                 'earnings_history': earnings_history,
#                 'recent_sales': recent_sales,
#                 'top_products': top_products,
#                 'sales_by_status': sales_by_status,
#                 'has_comparison': comparison_data is not None
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"An error occurred: {str(e)}", 500)

# def _get_period_stats(product_ids, start_date, end_date):
#     """Get statistics for a specific period"""
#     # Base query for orders with user's products
#     query = (db.session.query(Order)
#              .join(OrderItem, Order.id == OrderItem.order_id)
#              .filter(OrderItem.product_id.in_(product_ids)))
    
#     if start_date:
#         query = query.filter(Order.created_at >= start_date)
#     if end_date:
#         query = query.filter(Order.created_at <= end_date)
    
#     orders = query.distinct().all()
    
#     # Calculate metrics
#     total_orders = len(orders)
#     total_gross = 0.0
#     total_platform_fees = 0.0
#     total_items_sold = 0
    
#     platform_commission_rate = 0.03
    
#     for order in orders:
#         user_items = [item for item in order.order_items if item.product_id in product_ids]
#         total_items_sold += sum(item.quantity for item in user_items)
        
#         gross = sum(float(item.price) * item.quantity for item in user_items)
#         total_gross += gross
#         total_platform_fees += round(gross * platform_commission_rate, 2)
    
#     total_net = round(total_gross - total_platform_fees, 2)
#     avg_order_value = round(total_gross / total_orders, 2) if total_orders > 0 else 0
    
#     return {
#         'total_orders': total_orders,
#         'total_gross': total_gross,
#         'total_net': total_net,
#         'total_platform_fees': total_platform_fees,
#         'total_items_sold': total_items_sold,
#         'avg_order_value': avg_order_value
#     }

# def _build_summary_cards(current, previous):
#     """Build summary cards with percentage changes"""
#     cards = {
#         'earnings': {
#             'gross': round(current['total_gross'], 2),
#             'net': round(current['total_net'], 2),
#             'platform_fees': round(current['total_platform_fees'], 2),
#             'currency': 'NGN'
#         },
#         'orders': {
#             'total': current['total_orders'],
#             'average_value': current['avg_order_value']
#         },
#         'products': {
#             'items_sold': current['total_items_sold']
#         }
#     }
    
#     # Add percentage changes if comparison data exists
#     if previous:
#         cards['earnings']['change_percent'] = _calculate_change(
#             current['total_net'], previous['total_net']
#         )
#         cards['orders']['change_percent'] = _calculate_change(
#             current['total_orders'], previous['total_orders']
#         )
#         cards['products']['change_percent'] = _calculate_change(
#             current['total_items_sold'], previous['total_items_sold']
#         )
    
#     return cards

# def _calculate_change(current, previous):
#     """Calculate percentage change"""
#     if previous == 0:
#         return 100.0 if current > 0 else 0.0
#     return round(((current - previous) / previous) * 100, 1)

# def _get_earnings_history(product_ids, start_date, end_date, timeframe):
#     """Get daily/weekly/monthly earnings breakdown for charts"""
#     query = (db.session.query(
#                 func.date(Order.created_at).label('date'),
#                 func.count(Order.id).label('order_count'),
#                 func.sum(OrderItem.price * OrderItem.quantity).label('gross_revenue')
#              )
#              .join(OrderItem, Order.id == OrderItem.order_id)
#              .filter(OrderItem.product_id.in_(product_ids)))
    
#     if start_date:
#         query = query.filter(Order.created_at >= start_date)
#     if end_date:
#         query = query.filter(Order.created_at <= end_date)
    
#     results = query.group_by(func.date(Order.created_at)).order_by('date').all()
    
#     platform_commission_rate = 0.03
#     history = []
    
#     for result in results:
#         gross = float(result.gross_revenue or 0)
#         platform_fee = round(gross * platform_commission_rate, 2)
#         net = round(gross - platform_fee, 2)
        
#         history.append({
#             'date': result.date.isoformat() if result.date else None,
#             'gross_revenue': round(gross, 2),
#             'net_earnings': net,
#             'platform_fee': platform_fee,
#             'order_count': result.order_count
#         })
    
#     return history

# def _get_recent_sales(product_ids, limit=10):
#     """Get recent sales with customer info"""
#     orders = (Order.query
#               .join(OrderItem, Order.id == OrderItem.order_id)
#               .filter(OrderItem.product_id.in_(product_ids))
#               .distinct()
#               .order_by(desc(Order.created_at))
#               .limit(limit)
#               .all())
    
#     sales = []
#     platform_commission_rate = 0.03
    
#     for order in orders:
#         # Get customer info
#         customer = None
#         if order.user_id:
#             customer = User.query.get(order.user_id)
        
#         user_items = [item for item in order.order_items if item.product_id in product_ids]
#         gross = sum(float(item.price) * item.quantity for item in user_items)
#         platform_fee = round(gross * platform_commission_rate, 2)
#         net = round(gross - platform_fee, 2)
        
#         sales.append({
#             'id': order.id,
#             'tracking_number': order.tracking_number,
#             'customer': {
#                 'name': customer.name or customer.username if customer else 'Guest',
#                 'avatar': customer.avatar if customer else None
#             },
#             'status': ORDER_STATUS[order.status] if order.status < len(ORDER_STATUS) else 'unknown',
#             'gross_amount': round(gross, 2),
#             'net_earnings': net,
#             'items_count': len(user_items),
#             'created_at': order.created_at.isoformat() if order.created_at else None
#         })
    
#     return sales

# def _get_top_products(product_ids, start_date, end_date, limit=5):
#     """Get top selling products"""
#     query = (db.session.query(
#                 Product.id,
#                 Product.name,
#                 Product.slug,
#                 func.sum(OrderItem.quantity).label('total_sold'),
#                 func.sum(OrderItem.price * OrderItem.quantity).label('total_revenue')
#              )
#              .join(OrderItem, Product.id == OrderItem.product_id)
#              .join(Order, OrderItem.order_id == Order.id)
#              .filter(Product.id.in_(product_ids)))
    
#     if start_date:
#         query = query.filter(Order.created_at >= start_date)
#     if end_date:
#         query = query.filter(Order.created_at <= end_date)
    
#     results = query.group_by(Product.id).order_by(desc('total_sold')).limit(limit).all()
    
#     top_products = []
#     for result in results:
#         product = Product.query.get(result.id)
#         summary = product.get_summary()
        
#         top_products.append({
#             'id': result.id,
#             'name': result.name,
#             'slug': result.slug,
#             'image': summary['image_urls'][0] if summary.get('image_urls') else None,
#             'total_sold': result.total_sold,
#             'total_revenue': round(float(result.total_revenue or 0), 2)
#         })
    
#     return top_products

# def _get_sales_by_status(product_ids, start_date, end_date):
#     """Get sales breakdown by status"""
#     query = (db.session.query(
#                 Order.status,
#                 func.count(Order.id).label('count'),
#                 func.sum(OrderItem.price * OrderItem.quantity).label('total')
#              )
#              .join(OrderItem, Order.id == OrderItem.order_id)
#              .filter(OrderItem.product_id.in_(product_ids)))
    
#     if start_date:
#         query = query.filter(Order.created_at >= start_date)
#     if end_date:
#         query = query.filter(Order.created_at <= end_date)
    
#     results = query.group_by(Order.status).all()
    
#     status_data = {}
#     for result in results:
#         status_name = ORDER_STATUS[result.status] if result.status < len(ORDER_STATUS) else 'unknown'
#         status_data[status_name] = {
#             'count': result.count,
#             'total': round(float(result.total or 0), 2)
#         }
    
#     return status_data

# @vendor_bp.route('/vendors/dashboard/analytics', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def vendor_analytics():
#     """Get detailed vendor analytics"""
#     try:
#         timeframe = request.args.get('timeframe', 'this-month')
        
#         user_product_ids = get_user_product_ids(current_user.id)
        
#         if not user_product_ids:
#             return success_response("Analytics data", data={})
        
#         start_date, end_date = get_date_range(timeframe)
        
#         # Sales trends
#         sales_trend = _get_sales_trend(user_product_ids, start_date, end_date)
        
#         # Customer insights
#         customer_insights = _get_customer_insights(user_product_ids, start_date, end_date)
        
#         # Product performance
#         product_performance = _get_product_performance(user_product_ids, start_date, end_date)
        
#         # Revenue breakdown
#         revenue_breakdown = _get_revenue_breakdown(user_product_ids, start_date, end_date)
        
#         return success_response(
#             "Analytics fetched successfully",
#             data={
#                 'timeframe': timeframe,
#                 'sales_trend': sales_trend,
#                 'customer_insights': customer_insights,
#                 'product_performance': product_performance,
#                 'revenue_breakdown': revenue_breakdown
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"An error occurred: {str(e)}", 500)

# def _get_sales_trend(product_ids, start_date, end_date):
#     """Get sales trend data"""
#     # Implementation for trend analysis
#     return {
#         'growth_rate': 0.0,
#         'trend': 'stable',  # up, down, stable
#         'forecast': []
#     }

# def _get_customer_insights(product_ids, start_date, end_date):
#     """Get customer insights"""
#     # Get unique customers
#     query = (db.session.query(func.count(func.distinct(Order.user_id)))
#              .join(OrderItem, Order.id == OrderItem.order_id)
#              .filter(OrderItem.product_id.in_(product_ids)))
    
#     if start_date:
#         query = query.filter(Order.created_at >= start_date)
#     if end_date:
#         query = query.filter(Order.created_at <= end_date)
    
#     unique_customers = query.scalar() or 0
    
#     # Get repeat customers
#     repeat_query = (db.session.query(Order.user_id)
#                     .join(OrderItem, Order.id == OrderItem.order_id)
#                     .filter(OrderItem.product_id.in_(product_ids)))
    
#     if start_date:
#         repeat_query = repeat_query.filter(Order.created_at >= start_date)
#     if end_date:
#         repeat_query = repeat_query.filter(Order.created_at <= end_date)
    
#     customer_orders = repeat_query.group_by(Order.user_id).having(func.count(Order.id) > 1).all()
#     repeat_customers = len(customer_orders)
    
#     return {
#         'total_customers': unique_customers,
#         'repeat_customers': repeat_customers,
#         'repeat_rate': round((repeat_customers / unique_customers * 100), 1) if unique_customers > 0 else 0
#     }

# def _get_product_performance(product_ids, start_date, end_date):
#     """Get product performance metrics"""
#     total_products = len(product_ids)
    
#     # Get products with sales
#     query = (db.session.query(func.count(func.distinct(OrderItem.product_id)))
#              .join(Order, OrderItem.order_id == Order.id)
#              .filter(OrderItem.product_id.in_(product_ids)))
    
#     if start_date:
#         query = query.filter(Order.created_at >= start_date)
#     if end_date:
#         query = query.filter(Order.created_at <= end_date)
    
#     products_with_sales = query.scalar() or 0
    
#     return {
#         'total_products': total_products,
#         'products_sold': products_with_sales,
#         'sell_through_rate': round((products_with_sales / total_products * 100), 1) if total_products > 0 else 0
#     }

# def _get_revenue_breakdown(product_ids, start_date, end_date):
#     """Get detailed revenue breakdown"""
#     stats = _get_period_stats(product_ids, start_date, end_date)
    
#     return {
#         'gross_revenue': round(stats['total_gross'], 2),
#         'platform_fees': round(stats['total_platform_fees'], 2),
#         'net_earnings': round(stats['total_net'], 2),
#         'commission_rate': 3.0,
#         'earnings_rate': round((stats['total_net'] / stats['total_gross'] * 100), 1) if stats['total_gross'] > 0 else 0
#     }

# @vendor_bp.route('/vendors/dashboard/products-stats', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def vendor_products_stats():
#     """Get vendor products statistics"""
#     try:
#         user_product_ids = get_user_product_ids(current_user.id)
        
#         total_products = len(user_product_ids)
        
#         # Get products with different statuses
#         active_products = Product.query.filter(
#             Product.id.in_(user_product_ids),
#             Product.is_active == True
#         ).count()
        
#         # Get low stock products (assuming you have a stock field)
#         low_stock = Product.query.filter(
#             Product.id.in_(user_product_ids),
#             Product.stock < 5  # threshold for low stock
#         ).count()
        
#         return success_response(
#             "Products statistics fetched successfully",
#             data={
#                 'total_products': total_products,
#                 'active_products': active_products,
#                 'inactive_products': total_products - active_products,
#                 'low_stock': low_stock
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"An error occurred: {str(e)}", 500)


# # v2
# # apis/dashboard.py
# # V_02 - Comprehensive vendor dashboard analytics with proper error handling

# from datetime import datetime, timedelta, timezone
# import traceback
# from flask import request
# from flask_jwt_extended import jwt_required, current_user
# from sqlalchemy import desc, func
# from web.apis.models.users import User
# from web.apis.models.products import Product
# from web.apis.models.orders import Order, OrderItem, ORDER_STATUS
# from web.extensions import db, limiter
# from web.apis.utils.serializers import success_response, error_response
# from web.apis import api_bp as vendor_bp

# # Constants
# PLATFORM_COMMISSION_RATE = 0.03

# def get_date_range(timeframe):
#     """Get start and end date based on timeframe"""
#     now = datetime.now(timezone.utc)
    
#     timeframe_map = {
#         'today': (now.replace(hour=0, minute=0, second=0, microsecond=0), now),
#         'yesterday': (
#             (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0),
#             (now - timedelta(days=1)).replace(hour=23, minute=59, second=59, microsecond=999999)
#         ),
#         'this-week': (
#             (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0),
#             now
#         ),
#         'last-week': (
#             (now - timedelta(days=now.weekday() + 7)).replace(hour=0, minute=0, second=0, microsecond=0),
#             (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
#         ),
#         'this-month': (
#             now.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
#             now
#         ),
#         'last-month': (
#             (now.replace(day=1) - timedelta(days=1)).replace(day=1, hour=0, minute=0, second=0, microsecond=0),
#             now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
#         ),
#         'last-3-months': (
#             now - timedelta(days=90),
#             now
#         ),
#         'this-year': (
#             now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0),
#             now
#         ),
#         'all-time': (None, now)
#     }
    
#     return timeframe_map.get(timeframe, timeframe_map['this-month'])

# def get_user_product_ids(user_id):
#     """Get all product IDs for a user"""
#     try:
#         products = db.session.query(Product.id).join(
#             Product.users
#         ).filter(User.id == user_id).all()
#         return [p.id for p in products]
#     except Exception as e:
#         print(f"Error getting user products: {str(e)}")
#         return []

# @vendor_bp.route('/vendors/dashboard/overview', methods=['GET'])
# @jwt_required()
# @limiter.exempt
# def vendor_dashboard_overview():
#     """Get comprehensive vendor dashboard overview"""
#     try:
#         timeframe = request.args.get('timeframe', 'this-month')
#         compare_previous = request.args.get('compare_previous', 'true').lower() == 'true'
        
#         # Get user's products
#         user_product_ids = get_user_product_ids(current_user.id)
        
#         if not user_product_ids:
#             return success_response(
#                 "Dashboard overview - No products yet",
#                 data={
#                     'timeframe': timeframe,
#                     'summary_cards': {
#                         'earnings': {
#                             'gross': 0.0,
#                             'net': 0.0,
#                             'platform_fees': 0.0,
#                             'currency': 'NGN',
#                             'change_percent': 0.0
#                         },
#                         'orders': {
#                             'total': 0,
#                             'average_value': 0.0,
#                             'change_percent': 0.0
#                         },
#                         'products': {
#                             'items_sold': 0,
#                             'change_percent': 0.0
#                         }
#                     },
#                     'earnings_history': [],
#                     'recent_sales': [],
#                     'top_products': [],
#                     'sales_by_status': {},
#                     'has_comparison': False
#                 }
#             )
        
#         # Get date range
#         start_date, end_date = get_date_range(timeframe)
        
#         # Get comparison period if requested
#         comparison_data = None
#         if compare_previous and start_date:
#             period_length = end_date - start_date
#             comparison_start = start_date - period_length
#             comparison_end = start_date
#             comparison_data = _get_period_stats(user_product_ids, comparison_start, comparison_end)
        
#         # Current period stats
#         current_stats = _get_period_stats(user_product_ids, start_date, end_date)
        
#         # Calculate percentage changes
#         summary_cards = _build_summary_cards(current_stats, comparison_data)
        
#         # Earnings history (daily breakdown for charts)
#         earnings_history = _get_earnings_history(user_product_ids, start_date, end_date, timeframe)
        
#         # Recent sales (last 10)
#         recent_sales = _get_recent_sales(user_product_ids, limit=10)
        
#         # Top products
#         top_products = _get_top_products(user_product_ids, start_date, end_date, limit=5)
        
#         # Sales by status
#         sales_by_status = _get_sales_by_status(user_product_ids, start_date, end_date)
        
#         return success_response(
#             "Dashboard overview fetched successfully",
#             data={
#                 'timeframe': timeframe,
#                 'summary_cards': summary_cards,
#                 'earnings_history': earnings_history,
#                 'recent_sales': recent_sales,
#                 'top_products': top_products,
#                 'sales_by_status': sales_by_status,
#                 'has_comparison': comparison_data is not None
#             }
#         )
        
#     except Exception as e:
#         traceback.print_exc()
#         return error_response(f"An error occurred while fetching dashboard data: {str(e)}", 500)

# def _get_period_stats(product_ids, start_date, end_date):
#     """Get statistics for a specific period"""
#     try:
#         # Base query for orders with user's products
#         query = (db.session.query(Order)
#                 .join(OrderItem, Order


# v3
# apis/dashboard.py
# V_03 - Comprehensive vendor dashboard analytics with proper error handling

from datetime import datetime, timedelta, timezone
import traceback
from flask import request
from flask_jwt_extended import jwt_required, current_user
from sqlalchemy import desc, func
from web.apis.models.users import User
from web.apis.models.products import Product
from web.apis.models.orders import Order, OrderItem, ORDER_STATUS
from web.extensions import db, limiter
from web.apis.utils.serializers import success_response, error_response
from web.apis import api_bp as vendor_bp

# Constants
PLATFORM_COMMISSION_RATE = 0.03

def get_date_range(timeframe):
    """Get start and end date based on timeframe"""
    now = datetime.now(timezone.utc)
    
    timeframe_map = {
        'today': (now.replace(hour=0, minute=0, second=0, microsecond=0), now),
        'yesterday': (
            (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0),
            (now - timedelta(days=1)).replace(hour=23, minute=59, second=59, microsecond=999999)
        ),
        'this-week': (
            (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0),
            now
        ),
        'last-week': (
            (now - timedelta(days=now.weekday() + 7)).replace(hour=0, minute=0, second=0, microsecond=0),
            (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        ),
        'this-month': (
            now.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
            now
        ),
        'last-month': (
            (now.replace(day=1) - timedelta(days=1)).replace(day=1, hour=0, minute=0, second=0, microsecond=0),
            now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        ),
        'last-3-months': (
            now - timedelta(days=90),
            now
        ),
        'this-year': (
            now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0),
            now
        ),
        'all-time': (None, now)
    }
    
    return timeframe_map.get(timeframe, timeframe_map['this-month'])

def get_user_product_ids(user_id):
    """Get all product IDs for a user"""
    try:
        products = db.session.query(Product.id).join(
            Product.users
        ).filter(User.id == user_id).all()
        return [p.id for p in products]
    except Exception as e:
        print(f"Error getting user products: {str(e)}")
        return []

@vendor_bp.route('/vendors/dashboard/overview', methods=['GET'])
@jwt_required()
@limiter.exempt
def vendor_dashboard_overview():
    """Get comprehensive vendor dashboard overview"""
    try:
        timeframe = request.args.get('timeframe', 'this-month')
        compare_previous = request.args.get('compare_previous', 'true').lower() == 'true'
        
        # Get user's products
        user_product_ids = get_user_product_ids(current_user.id)
        
        if not user_product_ids:
            return success_response(
                "Dashboard overview - No products yet",
                data={
                    'timeframe': timeframe,
                    'summary_cards': {
                        'earnings': {
                            'gross': 0.0,
                            'net': 0.0,
                            'platform_fees': 0.0,
                            'currency': 'NGN',
                            'change_percent': 0.0
                        },
                        'orders': {
                            'total': 0,
                            'average_value': 0.0,
                            'change_percent': 0.0
                        },
                        'products': {
                            'items_sold': 0,
                            'change_percent': 0.0
                        }
                    },
                    'earnings_history': [],
                    'recent_sales': [],
                    'top_products': [],
                    'sales_by_status': {},
                    'has_comparison': False
                }
            )
        
        # Get date range
        start_date, end_date = get_date_range(timeframe)
        
        # Get comparison period if requested
        comparison_data = None
        if compare_previous and start_date:
            period_length = end_date - start_date
            comparison_start = start_date - period_length
            comparison_end = start_date
            comparison_data = _get_period_stats(user_product_ids, comparison_start, comparison_end)
        
        # Current period stats
        current_stats = _get_period_stats(user_product_ids, start_date, end_date)
        
        # Calculate percentage changes
        summary_cards = _build_summary_cards(current_stats, comparison_data)
        
        # Earnings history (daily breakdown for charts)
        earnings_history = _get_earnings_history(user_product_ids, start_date, end_date, timeframe)
        
        # Recent sales (last 10)
        recent_sales = _get_recent_sales(user_product_ids, limit=10)
        
        # Top products
        top_products = _get_top_products(user_product_ids, start_date, end_date, limit=5)
        
        # Sales by status
        sales_by_status = _get_sales_by_status(user_product_ids, start_date, end_date)
        
        data={
            'timeframe': timeframe,
            'summary_cards': summary_cards,
            'earnings_history': earnings_history,
            'recent_sales': recent_sales,
            'top_products': top_products,
            'sales_by_status': sales_by_status,
            'has_comparison': comparison_data is not None
        }
        
        print(timeframe, summary_cards)
        
        return success_response(
            "Dashboard overview fetched successfully",
            data = data
        )
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred while fetching dashboard data: {str(e)}", 500)

def _get_period_stats(product_ids, start_date, end_date):
    """Get statistics for a specific period"""
    try:
        if not product_ids:
            return {
                'total_orders': 0,
                'total_gross': 0.0,
                'total_net': 0.0,
                'total_platform_fees': 0.0,
                'total_items_sold': 0,
                'avg_order_value': 0.0
            }
        
        # Base query for orders with user's products
        query = (db.session.query(Order)
                .join(OrderItem, Order.id == OrderItem.order_id)
                .filter(OrderItem.product_id.in_(product_ids)))
        
        if start_date:
            query = query.filter(Order.created_at >= start_date)
        if end_date:
            query = query.filter(Order.created_at <= end_date)
        
        orders = query.distinct().all()
        
        # Calculate metrics
        total_orders = len(orders)
        total_gross = 0.0
        total_platform_fees = 0.0
        total_items_sold = 0
        
        for order in orders:
            user_items = [item for item in order.order_items if item.product_id in product_ids]
            total_items_sold += sum(item.quantity for item in user_items)
            
            gross = sum(float(item.price) * item.quantity for item in user_items)
            total_gross += gross
            total_platform_fees += round(gross * PLATFORM_COMMISSION_RATE, 2)
        
        total_net = round(total_gross - total_platform_fees, 2)
        avg_order_value = round(total_gross / total_orders, 2) if total_orders > 0 else 0.0
        
        return {
            'total_orders': total_orders,
            'total_gross': round(total_gross, 2),
            'total_net': total_net,
            'total_platform_fees': round(total_platform_fees, 2),
            'total_items_sold': total_items_sold,
            'avg_order_value': avg_order_value
        }
    except Exception as e:
        print(f"Error in _get_period_stats: {str(e)}")
        traceback.print_exc()
        return {
            'total_orders': 0,
            'total_gross': 0.0,
            'total_net': 0.0,
            'total_platform_fees': 0.0,
            'total_items_sold': 0,
            'avg_order_value': 0.0
        }

def _build_summary_cards(current, previous):
    """Build summary cards with percentage changes"""
    cards = {
        'earnings': {
            'gross': round(current['total_gross'], 2),
            'net': round(current['total_net'], 2),
            'platform_fees': round(current['total_platform_fees'], 2),
            'currency': 'NGN'
        },
        'orders': {
            'total': current['total_orders'],
            'average_value': current['avg_order_value']
        },
        'products': {
            'items_sold': current['total_items_sold']
        }
    }
    
    # Add percentage changes if comparison data exists
    if previous:
        cards['earnings']['change_percent'] = _calculate_change(
            current['total_net'], previous['total_net']
        )
        cards['orders']['change_percent'] = _calculate_change(
            current['total_orders'], previous['total_orders']
        )
        cards['products']['change_percent'] = _calculate_change(
            current['total_items_sold'], previous['total_items_sold']
        )
    
    return cards

def _calculate_change(current, previous):
    """Calculate percentage change"""
    if previous == 0:
        return 100.0 if current > 0 else 0.0
    return round(((current - previous) / previous) * 100, 1)

def _get_earnings_history(product_ids, start_date, end_date, timeframe):
    """Get daily/weekly/monthly earnings breakdown for charts"""
    try:
        if not product_ids:
            return []
        
        query = (db.session.query(
                    func.date(Order.created_at).label('date'),
                    func.count(func.distinct(Order.id)).label('order_count'),
                    func.sum(OrderItem.price * OrderItem.quantity).label('gross_revenue')
                 )
                 .join(OrderItem, Order.id == OrderItem.order_id)
                 .filter(OrderItem.product_id.in_(product_ids)))
        
        if start_date:
            query = query.filter(Order.created_at >= start_date)
        if end_date:
            query = query.filter(Order.created_at <= end_date)
        
        results = query.group_by(func.date(Order.created_at)).order_by('date').all()
        
        history = []
        for result in results:
            gross = float(result.gross_revenue or 0)
            platform_fee = round(gross * PLATFORM_COMMISSION_RATE, 2)
            net = round(gross - platform_fee, 2)
            
            history.append({
                'date': result.date.isoformat() if result.date else None,
                'gross_revenue': round(gross, 2),
                'net_earnings': net,
                'platform_fee': platform_fee,
                'order_count': result.order_count or 0
            })
        
        return history
    except Exception as e:
        print(f"Error in _get_earnings_history: {str(e)}")
        traceback.print_exc()
        return []

def _get_recent_sales(product_ids, limit=10):
    """Get recent sales with customer info"""
    try:
        if not product_ids:
            return []
        
        orders = (Order.query
                  .join(OrderItem, Order.id == OrderItem.order_id)
                  .filter(OrderItem.product_id.in_(product_ids))
                  .distinct()
                  .order_by(desc(Order.created_at))
                  .limit(limit)
                  .all())
        
        sales = []
        
        for order in orders:
            # Get customer info
            customer = None
            if order.user_id:
                customer = User.query.get(order.user_id)
            
            user_items = [item for item in order.order_items if item.product_id in product_ids]
            gross = sum(float(item.price) * item.quantity for item in user_items)
            platform_fee = round(gross * PLATFORM_COMMISSION_RATE, 2)
            net = round(gross - platform_fee, 2)
            
            # Get status name
            status_name = 'unknown'
            if order.status is not None and 0 <= order.status < len(ORDER_STATUS):
                status_name = ORDER_STATUS[order.status]
            
            sales.append({
                'id': order.id,
                'tracking_number': order.tracking_number or f'ORD-{order.id}',
                'customer': {
                    'name': (customer.name or customer.username) if customer else 'Guest',
                    'avatar': customer.avatar if customer else None
                },
                'status': status_name,
                'gross_amount': round(gross, 2),
                'net_earnings': net,
                'items_count': len(user_items),
                'created_at': order.created_at.isoformat() if order.created_at else None
            })
        
        return sales
    except Exception as e:
        print(f"Error in _get_recent_sales: {str(e)}")
        traceback.print_exc()
        return []

def _get_top_products(product_ids, start_date, end_date, limit=5):
    """Get top selling products"""
    try:
        if not product_ids:
            return []
        
        query = (db.session.query(
                    Product.id,
                    Product.name,
                    Product.slug,
                    func.sum(OrderItem.quantity).label('total_sold'),
                    func.sum(OrderItem.price * OrderItem.quantity).label('total_revenue')
                 )
                 .join(OrderItem, Product.id == OrderItem.product_id)
                 .join(Order, OrderItem.order_id == Order.id)
                 .filter(Product.id.in_(product_ids)))
        
        if start_date:
            query = query.filter(Order.created_at >= start_date)
        if end_date:
            query = query.filter(Order.created_at <= end_date)
        
        results = query.group_by(Product.id, Product.name, Product.slug).order_by(desc('total_sold')).limit(limit).all()
        
        top_products = []
        for result in results:
            product = Product.query.get(result.id)
            image_url = None
            
            if product:
                try:
                    summary = product.get_summary()
                    if summary and summary.get('image_urls'):
                        image_url = summary['image_urls'][0]
                except Exception:
                    pass
            
            top_products.append({
                'id': result.id,
                'name': result.name,
                'slug': result.slug,
                'image': image_url,
                'total_sold': int(result.total_sold or 0),
                'total_revenue': round(float(result.total_revenue or 0), 2)
            })
        
        return top_products
    except Exception as e:
        print(f"Error in _get_top_products: {str(e)}")
        traceback.print_exc()
        return []

def _get_sales_by_status(product_ids, start_date, end_date):
    """Get sales breakdown by status"""
    try:
        if not product_ids:
            return {}
        
        query = (db.session.query(
                    Order.status,
                    func.count(func.distinct(Order.id)).label('count'),
                    func.sum(OrderItem.price * OrderItem.quantity).label('total')
                 )
                 .join(OrderItem, Order.id == OrderItem.order_id)
                 .filter(OrderItem.product_id.in_(product_ids)))
        
        if start_date:
            query = query.filter(Order.created_at >= start_date)
        if end_date:
            query = query.filter(Order.created_at <= end_date)
        
        results = query.group_by(Order.status).all()
        
        status_data = {}
        for result in results:
            status_name = 'unknown'
            if result.status is not None and 0 <= result.status < len(ORDER_STATUS):
                status_name = ORDER_STATUS[result.status]
            
            status_data[status_name] = {
                'count': result.count or 0,
                'total': round(float(result.total or 0), 2)
            }
        
        return status_data
    except Exception as e:
        print(f"Error in _get_sales_by_status: {str(e)}")
        traceback.print_exc()
        return {}

@vendor_bp.route('/vendors/dashboard/analytics', methods=['GET'])
@jwt_required()
@limiter.exempt
def vendor_analytics():
    """Get detailed vendor analytics"""
    try:
        timeframe = request.args.get('timeframe', 'this-month')
        
        user_product_ids = get_user_product_ids(current_user.id)
        
        if not user_product_ids:
            return success_response(
                "Analytics data - No products yet",
                data={
                    'timeframe': timeframe,
                    'sales_trend': {'growth_rate': 0.0, 'trend': 'stable', 'forecast': []},
                    'customer_insights': {'total_customers': 0, 'repeat_customers': 0, 'repeat_rate': 0.0},
                    'product_performance': {'total_products': 0, 'products_sold': 0, 'sell_through_rate': 0.0},
                    'revenue_breakdown': {
                        'gross_revenue': 0.0,
                        'platform_fees': 0.0,
                        'net_earnings': 0.0,
                        'commission_rate': 3.0,
                        'earnings_rate': 0.0
                    }
                }
            )
        
        start_date, end_date = get_date_range(timeframe)
        
        # Sales trends
        sales_trend = _get_sales_trend(user_product_ids, start_date, end_date)
        
        # Customer insights
        customer_insights = _get_customer_insights(user_product_ids, start_date, end_date)
        
        # Product performance
        product_performance = _get_product_performance(user_product_ids, start_date, end_date)
        
        # Revenue breakdown
        revenue_breakdown = _get_revenue_breakdown(user_product_ids, start_date, end_date)
        
        return success_response(
            "Analytics fetched successfully",
            data={
                'timeframe': timeframe,
                'sales_trend': sales_trend,
                'customer_insights': customer_insights,
                'product_performance': product_performance,
                'revenue_breakdown': revenue_breakdown
            }
        )
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred while fetching analytics: {str(e)}", 500)

def _get_sales_trend(product_ids, start_date, end_date):
    """Get sales trend data"""
    try:
        # Get current period stats
        current = _get_period_stats(product_ids, start_date, end_date)
        
        # Get previous period for comparison
        if start_date:
            period_length = end_date - start_date
            prev_start = start_date - period_length
            prev_end = start_date
            previous = _get_period_stats(product_ids, prev_start, prev_end)
            
            growth_rate = _calculate_change(current['total_gross'], previous['total_gross'])
            
            if growth_rate > 5:
                trend = 'up'
            elif growth_rate < -5:
                trend = 'down'
            else:
                trend = 'stable'
        else:
            growth_rate = 0.0
            trend = 'stable'
        
        return {
            'growth_rate': growth_rate,
            'trend': trend,
            'forecast': []
        }
    except Exception as e:
        print(f"Error in _get_sales_trend: {str(e)}")
        return {'growth_rate': 0.0, 'trend': 'stable', 'forecast': []}

def _get_customer_insights(product_ids, start_date, end_date):
    """Get customer insights"""
    try:
        if not product_ids:
            return {'total_customers': 0, 'repeat_customers': 0, 'repeat_rate': 0.0}
        
        # Get unique customers
        query = (db.session.query(func.count(func.distinct(Order.user_id)))
                 .join(OrderItem, Order.id == OrderItem.order_id)
                 .filter(OrderItem.product_id.in_(product_ids))
                 .filter(Order.user_id.isnot(None)))
        
        if start_date:
            query = query.filter(Order.created_at >= start_date)
        if end_date:
            query = query.filter(Order.created_at <= end_date)
        
        unique_customers = query.scalar() or 0
        
        # Get repeat customers
        repeat_query = (db.session.query(Order.user_id)
                        .join(OrderItem, Order.id == OrderItem.order_id)
                        .filter(OrderItem.product_id.in_(product_ids))
                        .filter(Order.user_id.isnot(None)))
        
        if start_date:
            repeat_query = repeat_query.filter(Order.created_at >= start_date)
        if end_date:
            repeat_query = repeat_query.filter(Order.created_at <= end_date)
        
        customer_orders = (repeat_query.group_by(Order.user_id)
                          .having(func.count(Order.id) > 1).all())
        repeat_customers = len(customer_orders)
        
        repeat_rate = round((repeat_customers / unique_customers * 100), 1) if unique_customers > 0 else 0.0
        
        return {
            'total_customers': unique_customers,
            'repeat_customers': repeat_customers,
            'repeat_rate': repeat_rate
        }
    except Exception as e:
        print(f"Error in _get_customer_insights: {str(e)}")
        return {'total_customers': 0, 'repeat_customers': 0, 'repeat_rate': 0.0}

def _get_product_performance(product_ids, start_date, end_date):
    """Get product performance metrics"""
    try:
        total_products = len(product_ids) if product_ids else 0
        
        if not product_ids:
            return {'total_products': 0, 'products_sold': 0, 'sell_through_rate': 0.0}
        
        # Get products with sales
        query = (db.session.query(func.count(func.distinct(OrderItem.product_id)))
                 .join(Order, OrderItem.order_id == Order.id)
                 .filter(OrderItem.product_id.in_(product_ids)))
        
        if start_date:
            query = query.filter(Order.created_at >= start_date)
        if end_date:
            query = query.filter(Order.created_at <= end_date)
        
        products_with_sales = query.scalar() or 0
        
        sell_through_rate = round((products_with_sales / total_products * 100), 1) if total_products > 0 else 0.0
        
        return {
            'total_products': total_products,
            'products_sold': products_with_sales,
            'sell_through_rate': sell_through_rate
        }
    except Exception as e:
        print(f"Error in _get_product_performance: {str(e)}")
        return {'total_products': 0, 'products_sold': 0, 'sell_through_rate': 0.0}

def _get_revenue_breakdown(product_ids, start_date, end_date):
    """Get detailed revenue breakdown"""
    try:
        stats = _get_period_stats(product_ids, start_date, end_date)
        
        earnings_rate = round((stats['total_net'] / stats['total_gross'] * 100), 1) if stats['total_gross'] > 0 else 0.0
        
        return {
            'gross_revenue': round(stats['total_gross'], 2),
            'platform_fees': round(stats['total_platform_fees'], 2),
            'net_earnings': round(stats['total_net'], 2),
            'commission_rate': PLATFORM_COMMISSION_RATE * 100,
            'earnings_rate': earnings_rate
        }
    except Exception as e:
        print(f"Error in _get_revenue_breakdown: {str(e)}")
        return {
            'gross_revenue': 0.0,
            'platform_fees': 0.0,
            'net_earnings': 0.0,
            'commission_rate': 3.0,
            'earnings_rate': 0.0
        }

@vendor_bp.route('/vendors/dashboard/products-stats', methods=['GET'])
@jwt_required()
@limiter.exempt
def vendor_products_stats():
    """Get vendor products statistics"""
    try:
        user_product_ids = get_user_product_ids(current_user.id)
        
        total_products = len(user_product_ids) if user_product_ids else 0
        
        if not user_product_ids:
            return success_response(
                "Products statistics - No products yet",
                data={
                    'total_products': 0,
                    'active_products': 0,
                    'inactive_products': 0,
                    'low_stock': 0
                }
            )
        
        # Get products with different statuses
        active_products = Product.query.filter(
            Product.id.in_(user_product_ids),
            Product.is_active == True
        ).count()
        
        # Get low stock products (if stock field exists)
        try:
            low_stock = Product.query.filter(
                Product.id.in_(user_product_ids),
                Product.stock < 5
            ).count()
        except Exception:
            low_stock = 0
        
        return success_response(
            "Products statistics fetched successfully",
            data={
                'total_products': total_products,
                'active_products': active_products,
                'inactive_products': total_products - active_products,
                'low_stock': low_stock
            }
        )
        
    except Exception as e:
        traceback.print_exc()
        return error_response(f"An error occurred while fetching product stats: {str(e)}", 500)

