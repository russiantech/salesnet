import sys
import os
import traceback

from web.apis.models.stores import Store

# Add the backend directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from web import create_app
from web.extensions import db, fake
from web.apis.models.addresses import Address
from web.apis.models.users import User


def seed_stores_for_user(user_id, num_stores=3):
    """Seed sample stores for a user"""
    try:
        print(f"Seeding {num_stores} store(s) for user {user_id}...")

        # Verify user exists
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found")

        # Ensure at least one address exists for the user
        address = Address.query.filter_by(user_id=user_id).first()
        if not address:
            raise ValueError("User must have at least one address before adding a store")

        for _ in range(num_stores):
            store = Store(
                user_id=user_id,
                page_id=None,  # Optional: you can assign a real page ID if needed
                name=fake.company(),
                description=fake.catch_phrase(),
                phone=fake.phone_number(),
                email=fake.company_email(),
                manager=fake.name(),
                hours="Mon-Sat 9am-6pm",
                status="active",
                address_id=address.id,
                is_deleted=False
            )
            db.session.add(store)

        db.session.commit()
        print(f"Successfully created {num_stores} store(s) for user {user_id}")

    except Exception as e:
        db.session.rollback()
        traceback.print_exception(e)
        print(f"Error seeding stores: {str(e)}")
        raise

if __name__ == '__main__':
    try:
        app = create_app('development')
        with app.app_context():
            db.create_all()
            seed_stores_for_user(62, num_stores=9)
            # seed_orders_for_user(62, num_orders=5)
    except Exception as e:
        print(f"Error initializing app: {str(e)}")
