# apis/stores.py
import traceback
from flask import request
from flask_jwt_extended import jwt_required
from web.extensions import db, limiter
from web.apis.models import Store, Address, City, State, Country
from web.apis.schemas.stores import store_schema
from web.apis.utils.serializers import success_response, error_response, PageSerializer
from jsonschema import validate, ValidationError

from web.apis import api_bp as store_bp

# // Sample store data (replace with actual API integration)
stores = [
{
    "id": 1,
    "name": "Lekki free trade zone",
    "address": "8270 Delta Shores Cir S, Sacramento, CA 95832",
    "hours": "07:00 - 22:00"
},
{
    "id": 2,
    "name": "West Sacramento Supercenter",
    "address": "755 Riverpoint Ct, West Sacramento, CA 95605",
    "hours": "07:00 - 21:00"
},
{
    "id": 3,
    "name": "Rancho Cordova Supercenter",
    "address": "10655 Folsom Blvd, Rancho Cordova, CA 95670",
    "hours": "08:00 - 23:00"
}
]

@store_bp.route('/stores', methods=['GET'])
@jwt_required(optional=True)
# @limiter.limit("10/second")
# @access_required('dev', 'user', 'admin')
# @store_bp.route('/stores', methods=['GET'])
@limiter.exempt
def list_stores():
    try:
        # Extract query parameters
        status = request.args.get('status', 'active')
        country = request.args.get('country')
        state = request.args.get('state')
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        
        # Build base query
        query = Store.query.join(Address).join(City).join(State)
        # query = Store.query
        
        # Apply filters
        if status:
            query = query.filter(Store.status == status)
        if country:
            query = query.join(Country).filter(Country.name.ilike(f'%{country}%'))
        if state:
            query = query.filter(State.name.ilike(f'%{state}%'))
        
        # Apply pagination
        stores_paginated = query.order_by(Store.created_at.desc()).paginate(
            page=page, 
            per_page=page_size,
            error_out=False
        )
        
        # Serialize response
        data = PageSerializer(
            pagination_obj=stores_paginated,
            resource_name="stores",
            # summary_func=Store.get_summary,
            include_address=True,
            include_city=True,
            include_state=True,
            include_country=True
        ).get_data()
        
        if not data['stores']:
            data['stores'] = stores
        
        return success_response("Stores fetched successfully", data=data)

    except Exception as e:
        traceback.print_exc()
        return error_response(f"Failed to fetch stores: {str(e)}", status_code=500)

@store_bp.route('/stores1/', methods=['GET'])
def get_stores():
    stores = Store.query.all()
    return success_response(
        'Stores fetched successfully',
        data= [store.get_summary() for store in stores]
        )
    
@store_bp.route('/stores', methods=['POST'])
@jwt_required()
def create_store():
    try:
        data = request.json
        validate(instance=data, schema=store_schema)
        
        # Handle address - either link existing or create new
        address_id = data.get('address_id')
        address_data = data.pop('address', None)
        
        if address_id:
            # Validate existing address
            address = Address.query.get(address_id)
            if not address:
                return error_response("Specified address not found", status_code=404)
        elif address_data:
            # Create new address
            address = Address(
                street_address=address_data['street_address'],
                zip_code=address_data['zip_code'],
                city_id=address_data['city_id'],
                type='store'
            )
            db.session.add(address)
            db.session.flush()  # Get address ID
        else:
            return error_response("Either address_id or address details are required", status_code=400)
        
        # Create store
        store = Store(
            name=data['name'],
            status=data.get('status', 'active'),
            address_id=address.id,
            **{k: v for k, v in data.items() if k != 'address_id'}
        )
        db.session.add(store)
        db.session.commit()
        
        return success_response(
            "Store created successfully", 
            data=store.get_summary(include_address=True),
            status_code=201
        )

    except ValidationError as e:
        return error_response(f"Validation error: {e.message}", status_code=400)
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return error_response(f"Failed to create store: {str(e)}", status_code=500)

@store_bp.route('/stores/<int:store_id>', methods=['PUT'])
@jwt_required()
def update_store(store_id):
    try:
        store = Store.query.get(store_id)
        if not store:
            return error_response("Store not found", status_code=404)
            
        data = request.json
        validate(instance=data, schema=store_schema)
        
        # Handle address updates
        address_id = data.get('address_id')
        address_data = data.pop('address', None)
        
        if address_id:
            # Validate and link existing address
            address = Address.query.get(address_id)
            if not address:
                return error_response("Specified address not found", status_code=404)
            store.address_id = address_id
        elif address_data:
            # Update existing address or create new
            if store.address:
                # Update existing address
                store.address.street_address = address_data['street_address']
                store.address.zip_code = address_data['zip_code']
                store.address.city_id = address_data['city_id']
            else:
                # Create new address
                address = Address(
                    street_address=address_data['street_address'],
                    zip_code=address_data['zip_code'],
                    city_id=address_data['city_id'],
                    type='store'
                )
                db.session.add(address)
                db.session.flush()
                store.address_id = address.id
        
        # Update store fields
        for key, value in data.items():
            if hasattr(store, key):
                setattr(store, key, value)
                
        db.session.commit()
        
        return success_response(
            "Store updated successfully", 
            data=store.get_summary(include_address=True)
        )

    except ValidationError as e:
        return error_response(f"Validation error: {e.message}", status_code=400)
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return error_response(f"Failed to update store: {str(e)}", status_code=500)

@store_bp.route('/stores/<int:store_id>', methods=['DELETE'])
@jwt_required()
def delete_store(store_id):
    try:
        store = Store.query.get(store_id)
        if not store:
            return error_response("Store not found", status_code=404)
            
        # Soft delete
        store.status = 'inactive'
        db.session.commit()
        
        return success_response("Store deactivated successfully")

    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return error_response(f"Failed to deactivate store: {str(e)}", status_code=500)