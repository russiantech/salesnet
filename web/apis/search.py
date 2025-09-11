# search.py
from datetime import datetime, timedelta
import traceback
from flask import current_app, request
from flask_jwt_extended import current_user, jwt_required
from sqlalchemy import or_, and_, func
from web.apis.models.categories import Category
from web.apis.models.pages import Page
from web.apis.models.products import Product
from web.apis.models.searches import Search
from web.apis.models.users import User
from web.apis.utils.serializers import error_response, success_response
from web.extensions import db, cache, limiter

from web.apis import api_bp as search_bp

@search_bp.route('/search/products', methods=['GET'])
@cache.cached(timeout=60, query_string=True)  # Cache for 1 minute
@jwt_required(optional=True)
@limiter.exempt
def search_products():
    try:
        # Get query parameters
        query = request.args.get('q', '').strip()
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('page_size', 10, type=int), 100)
        category_id = request.args.get('category_id', type=int)
        min_price = request.args.get('min_price', type=float)
        max_price = request.args.get('max_price', type=float)
        sort_by = request.args.get('sort_by', 'relevance')
        
        # Base query
        base_query = Product.query.filter(Product.is_deleted == False)
        # base_query = Product.query.filter(
        #     db.text("MATCH(name, description) AGAINST (:q IN BOOLEAN MODE)")
        # ).params(q=query)

        # print(base_query)
        
        # Text search (using full-text search if available, otherwise ILIKE)
        if query:
            search_terms = query.split()
            
            # For PostgreSQL full-text search:
            # from sqlalchemy import func
            # search_tsquery = func.to_tsquery('english', ' & '.join(search_terms))
            # base_query = base_query.filter(
            #     func.to_tsvector('english', Product.name).match(search_tsquery)
            
            # For standard SQL databases:
            conditions = []
            for term in search_terms:
                conditions.append(Product.name.ilike(f'%{term}%'))
                conditions.append(Product.description.ilike(f'%{term}%'))
            base_query = base_query.filter(or_(*conditions))
        
        # Filters
        if category_id:
            base_query = base_query.join(Product.categories).filter(
                Category.id == category_id)
        
        if min_price is not None:
            base_query = base_query.filter(Product.price >= min_price)
        
        if max_price is not None:
            base_query = base_query.filter(Product.price <= max_price)
        
        # Sorting
        if sort_by == 'price_asc':
            base_query = base_query.order_by(Product.price.asc())
        elif sort_by == 'price_desc':
            base_query = base_query.order_by(Product.price.desc())
        elif sort_by == 'newest':
            base_query = base_query.order_by(Product.created_at.desc())
        elif sort_by == 'rating':
            base_query = base_query.order_by(Product.average_rating.desc())
        else:  # relevance
            if query:
                # For PostgreSQL:
                # base_query = base_query.order_by(
                #     func.ts_rank(
                #         func.to_tsvector('english', Product.name),
                #         search_tsquery
                #     ).desc())
                pass
        
        # Pagination
        paginated_results = base_query.paginate(
            page=page, 
            per_page=per_page,
            error_out=False
        )
        
        # if query and len(query) > 2:
        #     search_query = Search(
        #         query=query,
        #         results_count=paginated_results.total,
        #         user_id=current_user.id if current_user else None
        #     )
        #     db.session.add(search_query)
        #     db.session.commit()
        
        # Log search
        if query and len(query) > 2:
            log_search_query(query, paginated_results.total, 'products')
            
        # Serialize results
        results = {
            'products': [product.get_summary() for product in paginated_results.items],
            'total': paginated_results.total,
            'pages': paginated_results.pages,
            'current_page': paginated_results.page
        }
        
        return success_response("Search results fetched.", data=results)
    
    except Exception as e:
        return error_response(f"Search error: {str(e)}")

@search_bp.route('/search/suggestions', methods=['GET'])
@limiter.limit("20 per second")
def get_suggestions():
    """Get autocomplete suggestions for search terms"""
    try:
        query = request.args.get('q', '').strip()
        limit = min(request.args.get('limit', 5, type=int), 10)
        search_type = request.args.get('type', 'product')
        
        if len(query) < 2:
            return success_response("Suggestions fetched.", data={'suggestions': []})
        
        results = []
        
        # Product suggestions
        if search_type in ['product', 'all']:
            products = Product.query.filter(
                and_(
                    Product.is_deleted == False,
                    or_(
                        Product.name.ilike(f'%{query}%'),
                        Product.description.ilike(f'%{query}%')
                    )
                )
            ).limit(limit).all()
            
            for p in products:
                image_url = None
                if p.images.count() > 0:
                    first_image = p.images.first()
                    image_url = first_image.file_path.replace('\\', '/') if first_image else None
                
                results.append({
                    'id': p.id,
                    'type': 'product',
                    'name': p.name,
                    'slug': p.slug,
                    'price': float(p.price),
                    'image': image_url
                })
        
        # Page suggestions
        if search_type in ['page', 'all'] and len(results) < limit:
            pages = Page.query.filter(
                and_(
                    Page.is_published == True,
                    or_(
                        Page.name.ilike(f'%{query}%'),
                        Page.description.ilike(f'%{query}%')
                    )
                )
            ).limit(limit - len(results)).all()
            
            results.extend([{
                'id': p.id,
                'type': 'page',
                'name': p.name,
                'slug': p.slug,
                'description': p.description
            } for p in pages])
        
        # User suggestions
        if search_type in ['user', 'all'] and len(results) < limit:
            users = User.query.filter(
                and_(
                    User.is_active == True,
                    or_(
                        User.username.ilike(f'%{query}%'),
                        User.name.ilike(f'%{query}%')
                    )
                )
            ).limit(limit - len(results)).all()
            
            results.extend([{
                'id': u.id,
                'type': 'user',
                'name': u.name or u.username,
                'username': u.username,
                'avatar': u.avatar
            } for u in users])
        
        return success_response("Suggestions fetched.", data={'suggestions': results[:limit]})
    
    except Exception as e:
        current_app.logger.error(f"Suggestions error: {str(e)}", exc_info=True)
        return error_response("Error fetching suggestions")

@search_bp.route('/search/products1', methods=['GET'])
@cache.cached(timeout=60, query_string=True)
@jwt_required(optional=True)
def search_products1():
    """Search products with advanced filters"""
    try:
        # Parse parameters
        query = request.args.get('q', '').strip()
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 12, type=int), 100)
        category_id = request.args.get('category_id', type=int)
        min_price = request.args.get('min_price', type=float)
        max_price = request.args.get('max_price', type=float)
        sort_by = request.args.get('sort_by', 'relevance')
        in_stock = request.args.get('in_stock', default='false').lower() == 'true'

        # Build base query
        query_obj = Product.query.filter(Product.is_deleted == False)
        
        # Apply text search
        if query:
            terms = [f'%{term}%' for term in query.split()]
            query_obj = query_obj.filter(or_(
                *[Product.name.ilike(term) for term in terms],
                *[Product.description.ilike(term) for term in terms],
                *[Product.tags.ilike(term) for term in terms]
            ))
        
        # Apply filters
        if category_id:
            query_obj = query_obj.join(Product.categories).filter(Category.id == category_id)
        
        if min_price is not None:
            query_obj = query_obj.filter(Product.price >= min_price)
        
        if max_price is not None:
            query_obj = query_obj.filter(Product.price <= max_price)
        
        if in_stock:
            query_obj = query_obj.filter(Product.stock_quantity > 0)
        
        # Apply sorting
        sort_options = {
            'price_asc': Product.price.asc(),
            'price_desc': Product.price.desc(),
            'newest': Product.created_at.desc(),
            'rating': Product.average_rating.desc(),
            'popular': Product.view_count.desc(),
            'relevance': Product.created_at.desc()
        }
        query_obj = query_obj.order_by(sort_options.get(sort_by, Product.created_at.desc()))
        
        # Paginate results
        paginated = query_obj.paginate(page=page, per_page=per_page, error_out=False)
        
        # Log search
        if query and len(query) > 2:
            log_search_query(query, paginated.total, 'products')
        
        # Get price range for filters
        price_min = float(query_obj.with_entities(func.min(Product.price)).scalar() or 0)
        price_max = float(query_obj.with_entities(func.max(Product.price)).scalar() or 0)
        
        response_data = {
            'items': [p.get_summary() for p in paginated.items],
            'meta': {
                'total': paginated.total,
                'pages': paginated.pages,
                'current_page': paginated.page,
                'per_page': per_page
            },
            'filters': {
                'price_range': {
                    'min': price_min,
                    'max': price_max
                }
            }
        }
        
        return success_response("Products fetched.", data=response_data)
    
    except Exception as e:
        current_app.logger.error(f"Product search error: {str(e)}", exc_info=True)
        return error_response("Error searching products")

def log_search_query(query: str, results_count: int, search_type: str = None):
    """Helper function to log search queries"""
    try:
        search_query = Search(
            query=query,
            results_count=results_count,
            search_type=search_type,
            user_id=current_user.id if current_user and current_user.is_authenticated else None,
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string
        )
        db.session.add(search_query)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error logging search query: {str(e)}")