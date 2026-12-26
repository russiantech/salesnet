
# web/scripts/seed_db.py
from web.extensions import db
from web.apis.models.products import Product
from web.apis.models.categories import Category
from web.apis.models.offers import Offer
from datetime import datetime, timedelta
import random

def seed_initial_data():
    try:
        # Clear existing offers
        db.session.query(Offer).delete()
        db.session.commit()

        # Ensure categories and products exist
        categories = db.session.query(Category).all()
        products = db.session.query(Product).all()

        # Create sample categories if none exist
        if not categories:
            categories = [
                Category(name="Electronics", slug="electronics"),
                Category(name="Clothing", slug="clothing"),
                Category(name="Home & Garden", slug="home-garden"),
                Category(name="Sports", slug="sports"),
                Category(name="Books", slug="books")
            ]
            db.session.add_all(categories)
            db.session.commit()

        # Create sample products if none exist
        if not products:
            products = []
            for i in range(1, 21):
                product = Product(
                    name=f"Product {i}",
                    slug=f"product-{i}",
                    description=f"Description for Product {i}",
                    price=random.uniform(10, 1000),
                    stock=random.randint(5, 100),
                    categories=[random.choice(categories)]
                )
                products.append(product)
            db.session.add_all(products)
            db.session.commit()

        # Create offers with proper validation
        offer_types = ['percentage', 'fixed_amount']
        for i, product in enumerate(products[:10]):
            name = f"Special Offer {i+1}"  # Ensure name is never None
            # print(name)
            discount_type = random.choice(offer_types)
            discount_value = random.uniform(5, 50) if discount_type == 'percentage' else random.uniform(5, 100)

            if product.categories:
                categories=[product.categories[0]]
            else:
                categories=[]
                
            offer = Offer(
                name=name,
                product_id=product.id,
                discount_type=discount_type,
                discount_value=discount_value,
                promo_code=f"OFFER{i+1}",
                start_date=datetime.now(),
                end_date=datetime.now() + timedelta(days=random.randint(1, 30)),
                is_featured=random.choice([True, False]),
                banner_image=f"/assets/img/offers/offer-{i+1}.jpg",
                background_gradient=random.choice([
                    "linear-gradient(90deg, #accbee 0%, #e7f0fd 100%)",
                    "linear-gradient(90deg, #f6d365 0%, #fda085 100%)",
                    "linear-gradient(90deg, #84fab0 0%, #8fd3f4 100%)"
                ]),
                
                categories=categories
            )
            db.session.add(offer)

        db.session.commit()
        print("Successfully seeded initial data!")
        
    except Exception as e:
        db.session.rollback()
        print(f"Error seeding data: {str(e)}")
        raise

if __name__ == '__main__':
    from app import app
    with app.app_context():
        seed_initial_data()