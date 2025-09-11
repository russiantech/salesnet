
# Updated address creation with all fields
from web.apis.models.addresses import Address
from web.extensions import db

def create_address(data, user):
    """Create a new address from provided data"""
    address = Address(
        first_name=data.get('first_name', user.first_name if user else None),
        last_name=data.get('last_name', user.last_name if user else None),
        street_address=data['street_address'],
        city=data['city'],
        state=data['state'],
        country=data['country'],
        zip_code=data['zip_code'],
        phone_number=data['phone_number'],
        user_id=user.id if user else None
    )
    db.session.add(address)
    db.session.flush()
    return address