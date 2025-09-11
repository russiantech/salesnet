import random
from datetime import UTC, datetime, timedelta
import sys
import os
import traceback

# Add the backend directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from web import create_app
from web.extensions import db, fake
from web.apis.models.orders import Order, OrderItem
from web.apis.models.addresses import Address, City, State, Country
from web.apis.models.products import Product
from web.apis.models.users import User

def seed_orders_for_user(user_id, num_orders=5):
    """Seed sample orders for a user"""
    try:
        print(f"Seeding {num_orders} orders for user {user_id}...")
        
        # Verify user exists
        # user = User.query.get(user_id)
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found")

        # Get or create a complete address with all relationships
        address = Address.query.filter_by(user_id=user_id).first()
        if not address:
            # First ensure we have a country, state, and city
            country = Country.query.filter_by(code='US').first()
            if not country:
                country = Country(
                    name='United States',
                    code='US',
                    currency='USD'
                )
                db.session.add(country)
                db.session.flush()

            # state = State.query.filter_by(country_id=country.id, code='CA').first()
            state = State.query.filter_by(country_id=country.id).first()
            if not state:
                state = State(
                    name='California',
                    # code='CA',
                    country_id=country.id
                )
                db.session.add(state)
                db.session.flush()

            city = City.query.filter_by(state_id=state.id, name='San Francisco').first()
            if not city:
                city = City(
                    name='San Francisco',
                    state_id=state.id
                )
                db.session.add(city)
                db.session.flush()

            # Now create the address
            address = Address(
                first_name=fake.first_name(),
                last_name=fake.last_name(),
                street_address=fake.street_address(),
                city_id=city.id,
                zip_code=fake.zipcode(),
                phone_number=fake.phone_number(),
                user_id=user_id,
                is_primary=True
            )
            db.session.add(address)
            db.session.flush()

        # Get random products (ensure we have some)
        products = Product.query.all()
        if not products:
            raise ValueError("No products found in database - seed products first")

        # statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']
        STATUS_CODES = {
            "pending": 0,
            "shipped": 1,
            "delivered": 2,
            "cancelled": 3,
            "returned": 4,
        }

        status = random.choice(["pending", "shipped", "delivered", "cancelled"])
        for i in range(num_orders):
            order = Order(
                user_id=user_id,
                # status=random.choice(statuses),
                status=STATUS_CODES[status],
                address_id=address.id,
                # created_at=datetime.utcnow() - timedelta(days=random.randint(1, 30))
                created_at=datetime.now(UTC) - timedelta(days=random.randint(1, 30))
                 
            )
            # Add 1-4 items per order
            items_count = random.randint(1, 4)
            subtotal = 0
            
            
            # for _ in range(items_count):
            #     product = random.choice(products)
            #     quantity = random.randint(1, 3)
            #     price = float(product.price) if product.price else 10.0

            #     # Extract first image file path, replacing backslashes for web compatibility
            #     image_url = product.images[0].file_path.replace('\\', '/') if product.images else None

            #     order_item = OrderItem(
            #         name=product.name,
            #         price=price,
            #         product_id=product.id,
            #         quantity=quantity,
            #         user_id=user_id,
            #         image_url=image_url,
            #     )
            #     order.order_items.append(order_item)
            #     subtotal += price * quantity

            # # Calculate totals
            # order.subtotal = subtotal
            # order.tax_amount = round(subtotal * 0.08, 2)
            # order.shipping_cost = 5.99 if subtotal < 50 else 0
            # order.total_amount = order.subtotal + order.tax_amount + order.shipping_cost

            # db.session.add(order)
            
            for _ in range(items_count):
                product = random.choice(products)
                quantity = random.randint(1, 3)
                price = float(product.price) if product.price else 10.0

                summary = product.get_summary()
                image_url = summary['image_urls'][0] if summary.get('image_urls') else None

                order_item = OrderItem(
                    name=product.name,
                    price=price,
                    product_id=product.id,
                    slug=product.slug,
                    quantity=quantity,
                    user_id=user_id,
                    image_url=image_url,
                )
                order.order_items.append(order_item)
                subtotal += price * quantity

            # Calculate totals
            order.subtotal = subtotal
            order.tax_amount = round(subtotal * 0.08, 2)
            order.shipping_cost = 5.99 if subtotal < 50 else 0
            order.total_amount = order.subtotal + order.tax_amount + order.shipping_cost

            db.session.add(order)


        db.session.commit()
        print(f"Successfully created {num_orders} orders for user {user_id}")
        
    except Exception as e:
        db.session.rollback()
        traceback.print_exception(e)
        print(f"Error seeding orders: {str(e)}")
        raise

if __name__ == '__main__':
    try:
        # Initialize Flask app with proper config
        app = create_app('development')
        
        with app.app_context():
            # Ensure all tables exist
            db.create_all()
            
            # Seed for user 62
            seed_orders_for_user(62)
            
    except Exception as e:
        print(f"Error initializing app: {str(e)}")