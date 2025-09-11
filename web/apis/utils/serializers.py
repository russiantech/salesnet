from flask import request, jsonify, url_for
from flask_sqlalchemy.pagination import QueryPagination

class PageSerializer_0:
    def __init__(self, pagination_obj=None, items=None, resource_name=None, summary_func=None, context_id=None, **kwargs):
        """
        Initialize PageSerializer to handle paginated or non-paginated data.

        :param pagination_obj: 
            QueryPagination object for paginated results. This is used when you want to serialize a 
            set of results that are split across multiple pages.

        :param items: 
            Non-paginated list of items to serialize. This is used when you want to serialize a 
            single set of results without pagination.

        :param resource_name: 
            Name of the resource being serialized (e.g., 'users', 'products', 'addresses'). This 
            is used in the final output to identify the type of items being returned.

        :param summary_func: 
            Function to extract a summary from each resource (defaults to `.get_summary`). This 
            allows customization of how each item is represented in the serialized output.

        :param context_id: 
            Optional ID for URL construction (can be category_id, user_id, etc.). This ID is 
            included in pagination URLs to maintain context when navigating through results.

        :param kwargs: 
            Additional arguments for the summary function. These can be used to pass extra data 
            needed by the summary function during serialization.
        """
        self.data = {}
        self.resource_name = resource_name or "items"  # Default name for resource
        self.summary_func = summary_func or (lambda item, **kw: item.get_summary(**kw))
        # self.summary_func = summary_func or (lambda item, **kw: item)  # Default to return the item as-is
        self.context_id = context_id  # Store context_id for URL construction
        
        if pagination_obj:
            self._serialize_pagination(pagination_obj, **kwargs)
        elif items is not None:
            self._serialize_items(items, **kwargs)
        else:
            raise ValueError("Either `pagination_obj` or `items` must be provided.")

    def _serialize_pagination(self, pagination_obj, **kwargs):
        """
        Serialize paginated results into a structured format.

        :param pagination_obj: 
            The pagination object containing the current page of items and pagination metadata.
        
        :raises TypeError: 
            If the provided pagination_obj is not an instance of QueryPagination.
        """
        if not isinstance(pagination_obj, QueryPagination):
            raise TypeError(f"Expected Pagination object of {QueryPagination}, got {type(pagination_obj)}")
        
        self.items = [self.summary_func(resource, **kwargs) for resource in pagination_obj.items]
        self.data['total_items_count'] = pagination_obj.total
        self.data['offset'] = (pagination_obj.page - 1) * pagination_obj.per_page
        self.data['requested_page_size'] = pagination_obj.per_page
        self.data['current_page_number'] = pagination_obj.page
        self.data['total_pages_count'] = pagination_obj.pages
        self.data['has_next_page'] = pagination_obj.has_next
        self.data['has_prev_page'] = pagination_obj.has_prev

        # Construct URLs dynamically, including context_id if provided
        base_url = request.path
        self.data['next_page_url'] = (
            url_for(request.endpoint, page=pagination_obj.next_num, page_size=pagination_obj.per_page, context_id=self.context_id)
            if pagination_obj.has_next else None
        )
        
        self.data['prev_page_url'] = (
            url_for(request.endpoint, page=pagination_obj.prev_num, page_size=pagination_obj.per_page, context_id=self.context_id)
            if pagination_obj.has_prev else None
        )

    def _serialize_items(self, items, **kwargs):
        """
        Serialize non-paginated items into a structured format.

        :param items: 
            A list of items to serialize.
        """
        self.items = [self.summary_func(resource, **kwargs) for resource in items]
        self.data['total_items_count'] = len(items)
        self.data['offset'] = 0
        self.data['requested_page_size'] = len(items)
        self.data['current_page_number'] = 1
        self.data['total_pages_count'] = 1
        self.data['has_next_page'] = False
        self.data['has_prev_page'] = False
        self.data['next_page_url'] = None
        self.data['prev_page_url'] = None

    def get_data(self):
        """
        Return the serialized data in a structured format.

        :return: 
            A dictionary containing success status, pagination metadata, and the serialized items.
        """
        return {
            'success': True,
            'page_meta': self.data,
            self.resource_name: self.items,
        }

class PageSerializer:
    def __init__(
        self, pagination_obj=None, items=None, resource_name=None, 
        summary_func=None, context_key=None, context_id=None, **kwargs):
        """
        Initialize PageSerializer to handle paginated or non-paginated data.

        :param pagination_obj: 
            QueryPagination object for paginated results. Used to serialize a paginated set of results.

        :param items: 
            Non-paginated list of items to serialize.

        :param resource_name: 
            The name of the resource being serialized (e.g., 'users', 'products').

        :param summary_func: 
            Function to extract a summary from each resource (defaults to .get_summary).

        :param context_key: 
            The key used for context-based routing in URL construction (e.g., 'category_id').

        :param context_id: 
            The ID associated with the context_key (e.g., category_id=3).

        :param kwargs: 
            Additional arguments passed to the summary function.
        """
        self.data = {}
        self.resource_name = resource_name or "items"
        self.summary_func = summary_func or (lambda item, **kw: item.get_summary(**kw))
        self.context_key = context_key
        self.context_id = context_id

        if pagination_obj:
            self._serialize_pagination(pagination_obj, **kwargs)
        elif items is not None:
            self._serialize_items(items, **kwargs)
        else:
            raise ValueError("Either `pagination_obj` or `items` must be provided.")

    def _serialize_pagination(self, pagination_obj, **kwargs):
        """
        Serialize paginated results into a structured format.

        :param pagination_obj: 
            The pagination object containing the current page of items and pagination metadata.
        """
        if not isinstance(pagination_obj, QueryPagination):
            raise TypeError(f"Expected Pagination object of {QueryPagination}, got {type(pagination_obj)}")

        self.items = [self.summary_func(resource, **kwargs) for resource in pagination_obj.items]

        self.data.update({
            'total_items_count': pagination_obj.total,
            'offset': (pagination_obj.page - 1) * pagination_obj.per_page,
            'requested_page_size': pagination_obj.per_page,
            'current_page_number': pagination_obj.page,
            'total_pages_count': pagination_obj.pages,
            'has_next_page': pagination_obj.has_next,
            'has_prev_page': pagination_obj.has_prev,
        })

        # Dynamically build parameters for pagination URLs
        base_params = {
            'page_size': pagination_obj.per_page
        }
        
        base_params = {
        'page_size': pagination_obj.per_page,
        **(request.view_args or {})  # 👈 automatically merge path variables like `username` so I won't have to manually do it
        }

        if self.context_key and self.context_id:
            base_params[self.context_key] = self.context_id

        if pagination_obj.has_next:
            base_params['page'] = pagination_obj.next_num
            self.data['next_page_url'] = url_for(request.endpoint, **base_params)
        
        if pagination_obj.has_prev:
            base_params['page'] = pagination_obj.prev_num
            self.data['prev_page_url'] = url_for(request.endpoint, **base_params)
        else:
            self.data['prev_page_url'] = None

        if not pagination_obj.has_next:
            self.data['next_page_url'] = None

    def _serialize_items(self, items, **kwargs):
        """
        Serialize non-paginated items into a structured format.

        :param items: 
            A list of items to serialize.
        """
        self.items = [self.summary_func(resource, **kwargs) for resource in items]

        self.data.update({
            'total_items_count': len(items),
            'offset': 0,
            'requested_page_size': len(items),
            'current_page_number': 1,
            'total_pages_count': 1,
            'has_next_page': False,
            'has_prev_page': False,
            'next_page_url': None,
            'prev_page_url': None,
        })

    def get_data(self):
        """
        Return the serialized data in a structured format.

        :return: 
            A dictionary containing success status, pagination metadata, and the serialized items.
        """
        return {
            'success': True,
            'page_meta': self.data,
            self.resource_name: self.items,
        }


def success_response(messages, data=None, status_code=200):
    # Also allows a list of messages
    # msgs = messages if not isinstance(messages, list) else [messages]
    response = {
        'success': True,
        'message': messages
    }
    if data:
        response.update(data)
    return jsonify(response), status_code

# def success_response(messages, data=None, status_code=200):
#     # Initialize the response dictionary
#     response = {
#         'success': True,
#         'message': messages
#     }
#     print('dict data is', data)
#     if data:
#         # Check if data is a dictionary
#         if isinstance(data, dict):
#             response.update(data)
#         # If data is a list of tuples, convert it to a dictionary
#         elif isinstance(data, list):
#             try:
#                 response.update(dict(data))
#             except ValueError:
#                 raise ValueError("List must contain tuples of length 2.")
#         else:
#             raise ValueError("Data must be a dictionary or a list of tuples.")
    
#     return jsonify(response), status_code


def error_response(messages, status_code=400):
    # Also allows a list of messages/errors
    # msgs = messages if not isinstance(messages, list) else [messages]
    return jsonify({
        'success': False,
        'error': messages
    }), status_code
    

# 
class FavoriteSerializer:
    @staticmethod
    def serialize(favorite):
        return favorite.get_summary()

class FavoriteListSerializer:
    @staticmethod
    def serialize(favorite_list):
        data = favorite_list.get_summary()
        # Include items if needed
        if hasattr(favorite_list, 'products'):
            data['products'] = [FavoriteSerializer.serialize(item) for item in favorite_list.products]
        return data