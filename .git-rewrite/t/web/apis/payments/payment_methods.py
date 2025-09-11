# Flask Backend Implementation (app.py)

import uuid
from flask import request, jsonify
from web.apis import api_bp as payment_methods_bp
from web.apis.models.payments import PaymentMethod
from web.extensions import db

# Error Handling Middleware
# @payment_methods_bp.errorhandler(400)
# def bad_request(error):
#     return jsonify({'error': 'Bad request', 'message': str(error)}), 400

# @payment_methods_bp.errorhandler(404)
# def not_found(error):
#     return jsonify({'error': 'Not found', 'message': str(error)}), 404

# @payment_methods_bp.errorhandler(500)
# def internal_error(error):
#     return jsonify({'error': 'Internal server error', 'message': str(error)}), 500

# Routes
@payment_methods_bp.route('/payment-methods', methods=['GET'])
def get_payment_methods():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'error': 'Missing user_id parameter'}), 400
    
    methods = PaymentMethod.query.filter_by(user_id=user_id).all()
    return jsonify([{
        'id': m.id,
        'type': m.type,
        'details': m.details,
        'is_primary': m.is_primary,
        'created_at': m.created_at.isoformat()
    } for m in methods])

@payment_methods_bp.route('/payment-methods', methods=['POST'])
def add_payment_method():
    data = request.get_json()
    if not data or 'user_id' not in data or 'type' not in data or 'details' not in data:
        return jsonify({'error': 'Missing required fields'}), 400
    
    # Create new payment method
    new_method = PaymentMethod(
        id=str(uuid.uuid4()),
        user_id=data['user_id'],
        type=data['type'],
        details=data['details'],
        is_primary=data.get('is_primary', False)
    )
    
    # If setting as primary, update others
    if new_method.is_primary:
        PaymentMethod.query.filter_by(user_id=data['user_id']).update({'is_primary': False})
    
    db.session.add(new_method)
    db.session.commit()
    
    return jsonify({
        'id': new_method.id,
        'type': new_method.type,
        'details': new_method.details,
        'is_primary': new_method.is_primary,
        'created_at': new_method.created_at.isoformat()
    }), 201

@payment_methods_bp.route('/payment-methods/<method_id>/primary', methods=['PATCH'])
def set_primary_method(method_id):
    data = request.get_json()
    if not data or 'user_id' not in data:
        return jsonify({'error': 'Missing user_id'}), 400
    
    method = PaymentMethod.query.filter_by(id=method_id, user_id=data['user_id']).first()
    if not method:
        return jsonify({'error': 'Payment method not found'}), 404
    
    # Update all methods for user
    PaymentMethod.query.filter_by(user_id=data['user_id']).update({'is_primary': False})
    method.is_primary = True
    
    db.session.commit()
    return jsonify({'message': 'Payment method set as primary'}), 200

@payment_methods_bp.route('/payment-methods/<method_id>', methods=['DELETE'])
def delete_payment_method(method_id):
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'error': 'Missing user_id parameter'}), 400
    
    method = PaymentMethod.query.filter_by(id=method_id, user_id=user_id).first()
    if not method:
        return jsonify({'error': 'Payment method not found'}), 404
    
    # If deleting primary, set another as primary if exists
    if method.is_primary:
        other_method = PaymentMethod.query.filter(
            PaymentMethod.user_id == user_id,
            PaymentMethod.id != method_id
        ).first()
        
        if other_method:
            other_method.is_primary = True
    
    db.session.delete(method)
    db.session.commit()
    return '', 204
