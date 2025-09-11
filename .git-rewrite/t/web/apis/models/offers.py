# web/apis/models/offers.py
from datetime import datetime
from slugify import slugify
from sqlalchemy import event, func
from web.extensions import db

class Offer(db.Model):
    __tablename__ = 'offers'
    
    __table_args__ = (
        db.Index('ix_offer_dates', 'start_date', 'end_date'),
        db.Index('ix_offer_status', 'status'),
        # db.Index('ix_offer_products', 'products'),
        # db.Index('ix_offer_categories', 'categories'),
        db.Index('ix_offer_discount', 'discount_type', 'discount_value'),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    slug = db.Column(db.String(255), unique=True, index=True)
    description = db.Column(db.Text)
    
    # Offer Configuration
    discount_type = db.Column(db.Enum(
        'percentage', 
        'fixed_amount', 
        'buy_x_get_y',
        name='discount_types'
    ), nullable=False)
    
    discount_value = db.Column(db.Numeric(10,2), nullable=False)
    # promo_code = db.Column(db.String(50), unique=True)
    promo_code = db.Column(db.String(50), unique=True, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    is_featured = db.Column(db.Boolean, default=False)
    
    # Scheduling
    start_date = db.Column(db.DateTime, nullable=False, default=func.now())
    end_date = db.Column(db.DateTime, nullable=False)
    
    # Visual Presentation
    banner_image = db.Column(db.String(255))
    background_gradient = db.Column(db.String(100))
    text_color = db.Column(db.String(50), default='#ffffff')
    
    # Relationships
    products = db.relationship(
        'Product',
        secondary='offers_products',
        back_populates='offers'
    )
    
    images = db.relationship(
        'OfferImage',
        back_populates='offers',
        lazy='dynamic',
        cascade='all, delete-orphan',
        order_by='OfferImage.created_at'
    )
    
    categories = db.relationship(
        'Category',
        secondary='offers_categories',
        back_populates='offers'
    )
    
    # Status Tracking
    status = db.Column(db.Enum(
        'draft',
        'active',
        'scheduled',
        'expired',
        name='offer_statuses'
    ), default='draft')
    
    created_at = db.Column(db.DateTime, default=func.now())
    updated_at = db.Column(db.DateTime, default=func.now(), onupdate=func.now())

#     def __init__(self, **kwargs):
#         # super(Offer, self).__init__(**kwargs)
#         # 
#         super().__init__(**kwargs)
#         if 'name' in kwargs and kwargs['name']:
#             self.generate_slug()

# # 
#         if not self.end_date:
#             self.end_date = datetime.now() + timedelta(days=7)
#         if not self.slug and self.name:
#             # self.generate_slug()
#             pass

    def generate_slug(self):
        if not self.name:
            raise ValueError("Offer name is required to generate a slug.")
        # base_slug = slugify(str(self.name))  # Avoid passing None
        base_slug = slugify(self.name)
        unique_slug = base_slug
        counter = 1
        
        while Offer.query.filter(Offer.slug == unique_slug).first():
            unique_slug = f"{base_slug}-{counter}"
            counter += 1
            
        self.slug = unique_slug

    def calculate_discounted_price(self, product_price):
        if self.discount_type == 'percentage':
            return product_price * (1 - (self.discount_value / 100))
        elif self.discount_type == 'fixed_amount':
            return max(0, product_price - self.discount_value)
        return product_price

    @property
    def time_left(self):
        now = datetime.now()
        if now > self.end_date:
            return {'days': 0, 'hours': 0, 'minutes': 0, 'seconds': 0}
        
        delta = self.end_date - now
        return {
            'days': delta.days,
            'hours': delta.seconds // 3600,
            'minutes': (delta.seconds % 3600) // 60,
            'seconds': delta.seconds % 60
        }

    @property
    def is_live(self):
        now = datetime.now()
        return self.is_active and self.start_date <= now <= self.end_date

    # def get_summary(self, include_product=False):
    #     data = {
    #         'id': self.id,
    #         'name': self.name,
    #         'slug': self.slug,
    #         'discount': {
    #             'type': self.discount_type,
    #             'value': float(self.discount_value),
    #             'code': self.promo_code
    #         },
    #         'dates': {
    #             'start': self.start_date.isoformat(),
    #             'end': self.end_date.isoformat()
    #         },
    #         'time_left': self.time_left,
    #         'is_live': self.is_live,
    #         'banner_image': self.banner_image,
    #         'background': self.background_gradient,
    #         'text_color': self.text_color
    #     }
    #     if include_product and self.products:
    #         # Ensure products is a list
    #         products = self.products if isinstance(self.products, list) else [self.products]
            
    #         # Get images if the object has an 'images' attribute
    #         images = [img.file_path.replace('\\', '/') for img in self.images] if hasattr(self, 'images') else []

    #         # Prepare the product data
    #         data['products'] = [{
    #             'id': p.id,
    #             'name': p.name,
    #             'slug': p.slug,
    #             'price': p.price,
    #             'image': p.images[0].file_path.replace('\\', '/') if p.images else None
    #         } for p in products]

    #     if hasattr(self, 'images'):
    #         # Format media information from the OfferImage relationship
    #         # data['media'] = [img.serialize() for img in self.images if not img.is_deleted]
            
    #         # Get the first image URL, if available
    #         first_image = self.images[0].file_path.replace('\\', '/') if self.images and not self.images[0].is_deleted else None
    #         data['images'] = first_image
            
    #     return data


    # def get_summary(self, include_product=False):
    #     """Get a summary representation of the offer.
        
    #     Args:
    #         include_product (bool): Whether to include product details
            
    #     Returns:
    #         dict: Offer summary with essential information
    #     """
    #     data = {
    #         'id': self.id,
    #         'name': self.name,
    #         'slug': self.slug,
    #         'discount': {
    #             'type': self.discount_type,
    #             'value': float(self.discount_value),
    #             'code': self.promo_code
    #         },
    #         'dates': {
    #             'start': self.start_date.isoformat(),
    #             'end': self.end_date.isoformat()
    #         },
    #         'time_left': self.time_left,
    #         'is_live': self.is_live,
    #         'banner_image': self.banner_image,
    #         'background': self.background_gradient,
    #         'text_color': self.text_color
    #     }

    #     if include_product and hasattr(self, 'products') and self.products:
    #         # Ensure products is a list
    #         products = self.products if isinstance(self.products, list) else [self.products]
            
    #         data['products'] = []
    #         for p in products:
    #             product_data = {
    #                 'id': p.id,
    #                 'name': p.name,
    #                 'slug': p.slug,
    #                 'price': p.price,
    #                 'image': None
    #             }
                
    #             # Safely get product image if available
    #             if hasattr(p, 'images') and p.images:
    #                 try:
    #                     if isinstance(p.images, (list, tuple)) and p.images:
    #                         first_image = p.images[0]
    #                         if (hasattr(first_image, 'file_path') and 
    #                             (not hasattr(first_image, 'is_deleted') or not first_image.is_deleted)):
    #                             product_data['image'] = first_image.file_path.replace('\\', '/')
    #                 except (IndexError, AttributeError):
    #                     pass
                
    #             data['products'].append(product_data)

    #     # Handle offer images
    #     if hasattr(self, 'images'):
    #         try:
    #             if isinstance(self.images, (list, tuple)) and self.images:
    #                 # Get all non-deleted images
    #                 valid_images = [
    #                     img.file_path.replace('\\', '/') 
    #                     for img in self.images 
    #                     if hasattr(img, 'file_path') and 
    #                     (not hasattr(img, 'is_deleted')) or not img.is_deleted
    #                 ]
                    
    #                 if valid_images:
    #                     data['images'] = valid_images[0]  # Just the first image
    #                     # Alternatively, to include all images:
    #                     # data['images'] = valid_images
    #         except (IndexError, AttributeError):
    #             pass

    #     return data
    
    
    def get_summary(self, include_product=False):
        """Get a summary representation of the offer.
        
        Args:
            include_product (bool): Whether to include product details
            
        Returns:
            dict: Offer summary with essential information
        """
        # Initialize with basic offer data
        data = {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'discount': {
                'type': self.discount_type,
                'value': float(self.discount_value),
                'code': self.promo_code
            },
            'dates': {
                'start': self.start_date.isoformat(),
                'end': self.end_date.isoformat()
            },
            'time_left': self.time_left,
            'is_live': self.is_live,
            'background': self.background_gradient,
            'text_color': self.text_color
        }

        # Handle banner image with fallback to first product image
        banner_image = None
        
        # 1. Try to get banner_image if it exists and is not empty
        if hasattr(self, 'banner_image') and self.banner_image:
            banner_image = self.banner_image
        
        # 2. Fallback to first product image if no banner_image
        if not banner_image and include_product and hasattr(self, 'products') and self.products:
            products = self.products if isinstance(self.products, list) else [self.products]
            for product in products:
                if hasattr(product, 'images') and product.images:
                    try:
                        first_product_image = product.images[0]
                        if (hasattr(first_product_image, 'file_path') and 
                            (not hasattr(first_product_image, 'is_deleted') or 
                            not first_product_image.is_deleted)):
                            banner_image = first_product_image.file_path.replace('\\', '/')
                            break
                    except (IndexError, AttributeError):
                        continue
        
        data['banner_image'] = banner_image

        # Include product details if requested
        if include_product and hasattr(self, 'products') and self.products:
            products = self.products if isinstance(self.products, list) else [self.products]
            
            data['products'] = []
            for product in products:
                product_data = {
                    'id': product.id,
                    'name': product.name,
                    'slug': product.slug,
                    'price': product.price,
                    'image': None
                }
                
                # Get first valid product image
                if hasattr(product, 'images') and product.images:
                    try:
                        first_image = product.images[0]
                        if (hasattr(first_image, 'file_path') and 
                            (not hasattr(first_image, 'is_deleted') or 
                            not first_image.is_deleted)):
                            product_data['image'] = first_image.file_path.replace('\\', '/')
                    except (IndexError, AttributeError):
                        pass
                
                data['products'].append(product_data)

        return data

    # @classmethod
    # def get_active_offers(cls, limit=None):
    #     now = datetime.now()
    #     query = cls.query.filter(
    #         cls.is_active == True,
    #         cls.start_date <= now,
    #         cls.end_date >= now
    #     ).order_by(
    #         cls.is_featured.desc(),
    #         cls.end_date.asc()
    #     )
        
    #     if limit:
    #         query = query.limit(limit)
            
    #     return query.all()
    
    # @classmethod
    # def get_featured_offers(cls, limit=3):
    #     return cls.get_active_offers().filter(
    #         cls.is_featured == True
    #     ).limit(limit).all()
    
    # @classmethod
    # def get_active_offers(cls, limit=None):
    #     now = datetime.now()
    #     query = cls.query.filter(
    #         cls.is_active == True,
    #         cls.start_date <= now,
    #         cls.end_date >= now
    #     ).order_by(
    #         cls.is_featured.desc(),
    #         cls.end_date.asc()
    #     )
        
    #     if limit:
    #         query = query.limit(limit)
            
    #     return query  # Return query object instead of executing it

    # @classmethod
    # def get_featured_offers(cls, limit=3):
    #     return cls.get_active_offers().filter(
    #         cls.is_featured == True
    #     ).limit(limit).all()  # Now this will work since we're operating on the query object

    # @classmethod
    # def get_featured_offers(cls, limit=5, page=1):
    #     """
    #     Fetch featured offers with pagination.

    #     :param limit: Number of offers to return per page.
    #     :param page: The current page number.
    #     :return: A paginated QueryPagination object.
    #     """
    #     # return cls.query.filter_by(isfeatured=True).paginate(page, limit, False)
    #     return cls.get_active_offers().filter(
    #             cls.is_featured == True
    #         ).limit(limit).all()  # Now this will work since we're operating on the query object
        
    # @property
    # def for_banner(self):
    #     """Format data specifically for banner display"""
    #     return {
    #         'id': self.id,
    #         'name': self.name,
    #         'discount': self.discount_value if self.discount_type == 'percentage' else None,
    #         'promo_code': self.promo_code,
    #         'image': self.banner_image or self.product.images[0].file_path,
    #         'gradient': self.background_gradient,
    #         'link': f"/offers/{self.slug}"
    #     }
    
    
    @classmethod
    def get_active_offers(cls, limit=None):
        now = datetime.now()
        query = cls.query.filter(
            cls.is_active == True,
            cls.start_date <= now,
            cls.end_date >= now
        ).order_by(
            cls.is_featured.desc(),
            cls.end_date.desc()
        )
        
        if limit:
            query = query.limit(limit)
        
        return query  # Return query object instead of executing it

    @classmethod
    def get_featured_offers(cls, limit=5, page=1):
        """
        Fetch featured offers with pagination.

        :param limit: Number of offers to return per page.
        :param page: The current page number.
        :return: A paginated QueryPagination object.
        """
        # Get active offers and filter by featured status
        query = cls.get_active_offers().filter(cls.is_featured == True)

        # Paginate the results
        return query.paginate(page=page, per_page=limit, error_out=False)   # Now returns a QueryPagination object

    # @property
    # def for_banner(self):
    #     """Format data specifically for banner display."""
    #     # Note: Using the banner_image directly avoids multiple joins, simplifying data retrieval.
        
    #     # Initialize product_image as None
    #     product_image = None
    #     if self.products:  # Check if there are any products
    #         for product in self.products:
    #             if hasattr(product, 'images') and product.images:
    #                 product_image = product.images[0].file_path
    #                 break

    #     # Prepare data dictionary
    #     data = {
    #         'id': self.id,
    #         'name': self.name,
    #         'discount': self.discount_value if self.discount_type == 'percentage' else None,
    #         'promo_code': self.promo_code,
    #         'image': self.banner_image,  # Start with banner_image
    #         'gradient': self.background_gradient,
    #         'link': f"/offers/{self.slug}"
    #     }
        
    #     # Check if the banner_image is None and update with product_image if necessary
    #     if data['image'] is None:
    #         data['image'] = product_image

    #     # Update image with the first available image from self.images if applicable
    #     if hasattr(self, 'images') and self.images is not None:
    #         first_image = self.images[0].file_path.replace('\\', '/') if self.images and not self.images[0].is_deleted else None
    #         if first_image is not None :
    #             data['image'] = first_image
                    
    #     return data

        
    #     # @property
    #     # def for_banner(self):
    #     #     """Format data specifically for banner display"""
    #     #     """ I could've used/link to images model but it's okay like this cos I won't have to join many but just banner_image gives me what I want. """
    #     #     # Get first product image if no banner image exists
    #     #     product_image = None
    #     #     if self.products:  # Check if there are any products
    #     #         for product in self.products:
    #     #             if hasattr(product, 'images') and product.images:
    #     #                 product_image = product.images[0].file_path
    #     #                 break
            
    #     #     data = {
    #     #         'id': self.id,
    #     #         'name': self.name,
    #     #         'discount': self.discount_value if self.discount_type == 'percentage' else None,
    #     #         'promo_code': self.promo_code,
    #     #         # 'image': self.banner_image or product_image,
    #     #         'image': self.banner_image or product_image,
    #     #         'gradient': self.background_gradient,
    #     #         'link': f"/offers/{self.slug}"
    #     #     }
            
    #     #     if hasattr(self, 'images') and self.images !== None:
    #     #         # Format media information from the OfferImage relationship
    #     #         # data['media'] = [img.serialize() for img in self.images if not img.is_deleted]
                
    #     #         # Get the first image URL, if available
    #     #         first_image = self.images[0].file_path.replace('\\', '/') if self.images and not self.images[0].is_deleted else None
    #     #         data['image'] = first_image
                    
    #     #     return data
        
    #     # @property
    #     # def for_products(self):
    #     #     """Format data for grid display"""
    #     #     return {
    #     #         'id': self.id,
    #     #         'name': self.products.name,
    #     #         'price': self.products.price,
    #     #         'slug': self.products.slug,
    #     #         'calculated_price': self.calculate_discounted_price(self.products.price),
    #     #         'average_rating': self.products.average_rating,
    #     #         'comments_count': self.products.comments.count(),
    #     #         'image': self.products.images[0].file_path if self.products.images else '/assets/img/placholders/0.png',
    #     #         'stock': self.products.stock,
    #     #         'promo_code': self.promo_code,
    #     #         'discount': {
    #     #             'type': self.discount_type,
    #     #             'value': self.discount_value,
    #     #         },
    #     #         'link': f"/offers/{self.slug}",
    #     #         # 'stock_percentage': self.products.stock_percentage,
    #     #     }

    #     @property
    #     def for_products(self):
    #         """Format data for grid display"""
    #         if not self.products:
    #             return None  # or return a default structure
            
    #         # Assuming you want data from the first product
    #         product = self.products[0]
            
    #         return {
    #             'id': self.id,
    #             'name': product.name if hasattr(product, 'name') else '',
    #             'price': product.price if hasattr(product, 'price') else 0,
    #             'slug': product.slug if hasattr(product, 'slug') else '',
    #             'calculated_price': self.calculate_discounted_price(product.price) if hasattr(product, 'price') else 0,
    #             'average_rating': product.average_rating if hasattr(product, 'average_rating') else 0,
    #             'reviews_count': product.reviews.count() if hasattr(product, 'reviews') else 0,
    #             'image': product.images[0].file_path if hasattr(product, 'images') and product.images else '/assets/img/placholders/0.png',
    #             'stock': product.stock if hasattr(product, 'stock') else 0,
    #             'promo_code': self.promo_code,
    #             'discount': {
    #                 'type': self.discount_type,
    #                 'value': self.discount_value,
    #             },
    #             'link': f"/offers/{self.slug}",
    #         }
            
    
    # @property
    # def for_banner(self):
    #     """Format data specifically for banner display.
        
    #     Returns:
    #         dict: Banner data containing id, name, discount, promo_code, image, 
    #             gradient, and link. The image is selected in this priority:
    #             1. First image from self.images (if exists and not deleted)
    #             2. The banner_image
    #             3. First image from associated products (if exists)
    #     """
    #     def get_first_valid_image(images):
    #         """Helper to get first valid image path from a list of images."""
    #         if images and not images[0].is_deleted:
    #             return images[0].file_path.replace('\\', '/')
    #         return None

    #     # Try to get first product image
    #     product_image = None
    #     if self.products:
    #         for product in self.products:
    #             if hasattr(product, 'images') and product.images:
    #                 product_image = get_first_valid_image(product.images)
    #                 if product_image:
    #                     break

    #     # Build base data structure
    #     data = {
    #         'id': self.id,
    #         'name': self.name,
    #         'discount': self.discount_value if self.discount_type == 'percentage' else None,
    #         'promo_code': self.promo_code,
    #         'gradient': self.background_gradient,
    #         'link': f"/offers/{self.slug}",
    #         'image': None  # Will be set below
    #     }

    #     # Set image following priority order
    #     if hasattr(self, 'images') and self.images:
    #         data['image'] = get_first_valid_image(self.images)
        
    #     if not data['image'] and self.banner_image:
    #         data['image'] = self.banner_image
        
    #     if not data['image']:
    #         data['image'] = product_image

    #     return data

    # @property
    # def for_banner(self):
    #     """Format data specifically for banner display.
        
    #     Returns:
    #         dict: Banner data containing id, name, discount, promo_code, image, 
    #             gradient, and link. The image is selected in this priority:
    #             1. First valid image from self.images (if exists and not deleted)
    #             2. The banner_image
    #             3. First valid image from associated products (if exists)
    #     """
    #     def get_first_valid_image(images):
    #         """Helper to get first valid image path from a list of images."""
    #         try:
    #             if images and hasattr(images[0], 'is_deleted') and not images[0].is_deleted:
    #                 return images[0].file_path.replace('\\', '/')
    #         except (IndexError, AttributeError):
    #             pass
    #         return None

    #     # Build base data structure
    #     data = {
    #         'id': self.id,
    #         'name': self.name,
    #         'discount': self.discount_value if self.discount_type == 'percentage' else self.calculate_discounted_price(product.price) if hasattr(product, 'price') else 0,
    #         'promo_code': self.promo_code,
    #         'gradient': self.background_gradient,
    #         'link': f"/offers/{self.slug}",
    #         'image': None  # Will be set below
    #     }

    #     # Try to get first valid image from self.images
    #     if hasattr(self, 'images'):
    #         data['image'] = get_first_valid_image(self.images)
        
    #     # Fall back to banner_image if no image from self.images
    #     if not data['image'] and hasattr(self, 'banner_image'):
    #         data['image'] = self.banner_image
        
    #     # Finally try to get image from products if still no image
    #     if not data['image'] and hasattr(self, 'products') and self.products:
    #         for product in self.products:
    #             if hasattr(product, 'images'):
    #                 product_image = get_first_valid_image(product.images)
    #                 if product_image:
    #                     data['image'] = product_image
    #                     break

    #     return data

    @property
    def for_banner(self):
        """Format data specifically for banner display.
        
        Returns:
            dict: Banner data containing id, name, discount, is_percentage, promo_code, 
                image, gradient, and link. The image is selected in this priority:
                1. First valid image from self.images (if exists and not deleted)
                2. The banner_image
                3. First valid image from associated products (if exists)
        """
        def get_first_valid_image(images):
            """Helper to get first valid image path from a list of images."""
            try:
                if images and hasattr(images[0], 'is_deleted') and not images[0].is_deleted:
                    return images[0].file_path.replace('\\', '/')
            except (IndexError, AttributeError):
                pass
            return None

        # Get a sample product price if needed for fixed amount discounts
        sample_product_price = None
        if hasattr(self, 'products') and self.products:
            for product in self.products:
                if hasattr(product, 'price') and product.price:
                    sample_product_price = product.price
                    break

        # Build base data structure
        data = {
            'id': self.id,
            'name': self.name,
            'discount': str(self.discount_value),
            'is_percentage': self.discount_type == 'percentage',
            'currency_symbol': '$',  # Default, can be configured
            'promo_code': self.promo_code,
            'gradient': self.background_gradient,
            'link': f"/offers/{self.slug}",
            'image_urls': [ image.file_path.replace('\\', '/') for image in self.images ] if self.images else None,
            'image': None  # Will be set below
        }

        # For fixed amount discounts, calculate the actual discount value
        if not data['is_percentage'] and sample_product_price:
            data['discount'] = str(min(self.discount_value, sample_product_price))

        # Try to get first valid image from self.images
        if hasattr(self, 'images'):
            data['image'] = get_first_valid_image(self.images)
        
        # Fall back to banner_image if no image from self.images
        if not data['image'] and hasattr(self, 'banner_image'):
            data['image'] = self.banner_image
        
        # Finally try to get image from products if still no image
        if not data['image'] and hasattr(self, 'products') and self.products:
            for product in self.products:
                if hasattr(product, 'images'):
                    product_image = get_first_valid_image(product.images)
                    if product_image:
                        data['image'] = product_image
                        break

        return data
        
    @property
    def for_products(self):
            """Format product data for grid display.
            
            Returns:
                dict: Product data with pricing, ratings, and other details. 
                    Returns None if no products are available.
            """
            if not self.products:
                return None

            product = self.products[0]  # Using first product
            
            # Safely get product attributes with defaults
            def safe_get(attr, default=None):
                return getattr(product, attr, default) if hasattr(product, attr) else default

            return {
                'id': self.id,
                'name': safe_get('name', ''),
                'price': safe_get('price', 0),
                'slug': safe_get('slug', ''),
                'calculated_price': self.calculate_discounted_price(safe_get('price', 0)),
                'average_rating': safe_get('average_rating', 0),
                'reviews_count': product.reviews.count() if hasattr(product, 'reviews') else 0,
                'image': (product.images[0].file_path 
                        if hasattr(product, 'images') and product.images 
                        else '/assets/img/placholders/0.png'),
                'stock': safe_get('stock', 0),
                'promo_code': self.promo_code,
                'discount': {
                    'type': self.discount_type,
                    'value': self.discount_value,
                },
                'link': f"/offers/{self.slug}",
            }
            
            
# Association table for offer categories
offers_categories = db.Table(
    'offers_categories',
    db.Column('offer_id', db.Integer, db.ForeignKey('offers.id'), primary_key=True),
    db.Column('category_id', db.Integer, db.ForeignKey('categories.id'), primary_key=True),
    db.Index('ix_offer_category', 'offer_id', 'category_id')
)

# Association table for offer products
offers_products = db.Table(
    'offers_products',
    db.Column('offer_id', db.Integer, db.ForeignKey('offers.id'), primary_key=True),
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),
    db.Index('ix_offer_product', 'offer_id', 'product_id')
)


@event.listens_for(Offer.name, 'set')
def generate_offer_slug(target, value, oldvalue, initiator):
    if value and (not target.slug or value != oldvalue):
        base_slug = slugify(value)
        unique_slug = base_slug
        counter = 1
        
        # Ensure slug uniqueness
        while Offer.query.filter(Offer.slug == unique_slug).first():
            unique_slug = f"{base_slug}-{counter}"
            counter += 1
            
        target.slug = unique_slug
        
        # 
@event.listens_for(Offer, 'before_update')
def update_offer_status(mapper, connection, target):
    now = datetime.now()
    if target.end_date < now:
        target.status = 'expired'
    elif target.start_date > now:
        target.status = 'scheduled'
    else:
        target.status = 'active'