from decimal import Decimal
import traceback, logging
from flask import request
from flask_jwt_extended import jwt_required, current_user
from jsonschema import validate
from sqlalchemy import desc, func
from web.apis.models.users import User
from web.apis.utils.decorators import access_required, role_required
from web.extensions import db, limiter
from web.apis.utils.serializers import PageSerializer
from web.apis.utils.serializers import success_response, error_response
from sqlalchemy.exc import IntegrityError
from web.apis.models.plans import PromotionPlan, Subscription
from web.apis import api_bp as plans_bp
from datetime import datetime, timedelta, timezone


# Database initialization
# @plans_bp.before_app_request
# def create_tables():
#     db.create_all()
    
#     # Seed default plans if they don't exist
#     if not PromotionPlan.query.first():
#         default_plans = [
#             {
#                 'name': 'Easy Start',
#                 'slug': 'easy-start',
#                 'description': 'Perfect for getting started with basic promotion',
#                 'price': Decimal('3000.00'),
#                 'duration_days': 7,
#                 'badge': 'Popular',
#                 'badge_color': 'info',
#                 'icon': 'zap',
#                 'features': [
#                     {'text': '7-Day Ad Visibility', 'tooltip': 'Your ad will be prominently displayed for a full week'},
#                     {'text': 'Basic Engagement Metrics', 'tooltip': 'Track views, clicks, and basic interaction data'},
#                     {'text': 'Standard Placement', 'tooltip': 'Appears in category listings and search results'}
#                 ]
#             },
#             {
#                 'name': 'Fast Sale',
#                 'slug': 'fast-sale',
#                 'description': 'Enhanced visibility for faster sales',
#                 'price': Decimal('6500.00'),
#                 'duration_days': 14,
#                 'badge': 'Recommended',
#                 'badge_color': 'warning',
#                 'icon': 'cloud-lightning',
#                 'features': [
#                     {'text': '14-Day Priority Visibility', 'tooltip': 'Extended visibility with priority placement in listings'},
#                     {'text': 'Enhanced Analytics Dashboard', 'tooltip': 'Detailed insights into viewer demographics and behavior'},
#                     {'text': 'Email Notification Alerts', 'tooltip': 'Get notified when users show interest in your listing'},
#                     {'text': 'Dedicated Support', 'tooltip': 'Priority access to our customer support team'}
#                 ]
#             },
#             {
#                 'name': 'Turbo Boost',
#                 'slug': 'turbo-boost',
#                 'description': 'Maximum exposure for premium results',
#                 'price': Decimal('12000.00'),
#                 'duration_days': 30,
#                 'badge': 'Premium',
#                 'badge_color': 'danger',
#                 'icon': 'rocket',
#                 'features': [
#                     {'text': '30-Day Premium Placement', 'tooltip': 'Top positioning in search results and category pages'},
#                     {'text': 'Maximum visibility in all listings', 'tooltip': 'Featured across all relevant sections'},
#                     {'text': '24/7 priority support', 'tooltip': 'Round-the-clock dedicated assistance'},
#                     {'text': 'Advanced Performance Analytics', 'tooltip': 'In-depth reports with conversion tracking and ROI metrics'},
#                     {'text': 'Social Media Cross-Promotion', 'tooltip': 'Featured in our social media channels and newsletters'},
#                     {'text': 'Personal Account Manager', 'tooltip': 'Dedicated expert to optimize your listing performance'},
#                     {'text': 'Urgent Sale Badge', 'tooltip': 'Special badge to highlight your listing as a hot deal'}
#                 ]
#             }
#         ]
        
#         for plan_data in default_plans:
#             plan = PromotionPlan(**plan_data)
#             db.session.add(plan)
        
#         db.session.commit()
        
#         return success_response("Default subscription plans created successfully", status_code=201)

# from decimal import Decimal
# @plans_bp.before_app_request
# def seed_default_plans():
#     if not PromotionPlan.query.first():
#         default_plans = [
#             {
#                 # 'id': 'easy-start',
#                 'name': 'Easy Start',
#                 'slug': 'easy-start',
#                 'description': 'Perfect for getting started with basic promotion',
#                 'price': Decimal('3000.00'),
#                 'duration_days': 7,
#                 'badge': 'Popular',
#                 'badge_color': 'info',
#                 'icon': 'zap',
#                 'features': [
#                     {'text': '7-Day Ad Visibility', 'tooltip': 'Your ad will be prominently displayed for a full week'},
#                     {'text': 'Basic Engagement Metrics', 'tooltip': 'Track views, clicks, and basic interaction data'},
#                     {'text': 'Standard Placement', 'tooltip': 'Appears in category listings and search results'}
#                 ],
#                 'social_media_promotion': False,
#                 'analytics_enabled': False,
#                 'support_level': 'standard',
#                 'max_boost_count': 1,
#             },
#             {
#                 # 'id': 'fast-sale',
#                 'name': 'Fast Sale',
#                 'slug': 'fast-sale',
#                 'description': 'Enhanced visibility for faster sales',
#                 'price': Decimal('6500.00'),
#                 'duration_days': 14,
#                 'badge': 'Recommended',
#                 'badge_color': 'warning',
#                 'icon': 'cloud-lightning',
#                 'features': [
#                     {'text': '14-Day Priority Visibility', 'tooltip': 'Extended visibility with priority placement in listings'},
#                     {'text': 'Enhanced Analytics Dashboard', 'tooltip': 'Detailed insights into viewer demographics and behavior'},
#                     {'text': 'Email Notification Alerts', 'tooltip': 'Get notified when users show interest in your listing'},
#                     {'text': 'Dedicated Support', 'tooltip': 'Priority access to our customer support team'}
#                 ],
#                 'social_media_promotion': False,
#                 'analytics_enabled': True,
#                 'support_level': 'standard',
#                 'max_boost_count': 3,
#             },
#             {
#                 # 'id': 'turbo-boost',
#                 'name': 'Turbo Boost',
#                 'slug': 'turbo-boost',
#                 'description': 'Maximum exposure for premium results',
#                 'price': Decimal('12000.00'),
#                 'duration_days': 30,
#                 'badge': 'Premium',
#                 'badge_color': 'danger',
#                 'icon': 'rocket',
#                 'features': [
#                     {'text': '30-Day Premium Placement', 'tooltip': 'Top positioning in search results and category pages'},
#                     {'text': 'Maximum visibility in all listings', 'tooltip': 'Featured across all relevant sections'},
#                     {'text': '24/7 priority support', 'tooltip': 'Round-the-clock dedicated assistance'},
#                     {'text': 'Advanced Performance Analytics', 'tooltip': 'In-depth reports with conversion tracking and ROI metrics'},
#                     {'text': 'Social Media Cross-Promotion', 'tooltip': 'Featured in our social media channels and newsletters'},
#                     {'text': 'Personal Account Manager', 'tooltip': 'Dedicated expert to optimize your listing performance'},
#                     {'text': 'Urgent Sale Badge', 'tooltip': 'Special badge to highlight your listing as a hot deal'}
#                 ],
#                 'social_media_promotion': True,
#                 'analytics_enabled': True,
#                 'support_level': 'premium',
#                 'max_boost_count': 5,
                
#             }
#         ]

#         for plan_data in default_plans:
#             plan = PromotionPlan(**plan_data)
#             db.session.add(plan)

#         db.session.commit()
#         return {"message": "Default subscription plans created successfully"}, 201
#     return {"message": "Default plans already exist"}, 200

# Get all plans
@plans_bp.route('/promotion-plans', methods=['GET'])
@jwt_required(optional=True)
@limiter.exempt
def get_plans():
    try:
        plans = PromotionPlan.query.filter_by(is_deleted=False, is_active=True).all()
        plans = PageSerializer(items=plans, resource_name="plans").get_data()
        return success_response("Promotional plans fetched successfully", data=plans)
    except Exception as e:
        logging.error(f"Error fetching plans: {str(e)}")
        return error_response(str(e))

# @plans_bp.route('/promotion-plans', methods=['POST'])
# @role_required('admin', 'dev')
# def create_plan():
#     try:
#         data = request.json
        
#         # Validate required fields
#         required_fields = ['name', 'price', 'duration_days']
#         if not all(key in data for key in required_fields):
#             return error_response('Must provide plan name, price, and duration_days')

#         # Validate field values
#         if not data['name'] or not data['price'] or not data['duration_days']:
#             return error_response('Name, price & duration_days must not be empty or zero.')

#         try:
#             price = float(data['price']) if data['price'] else 0
#             duration_days = int(data['duration_days']) if data['duration_days'] else 0

#             if price <= 0 or duration_days <= 0:
#                 return error_response('Price and duration_days must be greater than zero.')
            
#         except ValueError:
#             return error_response('Invalid input for price or duration_days, must be numeric.')

#         # Generate unique ID for the plan
#         import uuid
#         plan_id = str(uuid.uuid4())[:8]  # Short unique ID

#         # Create new plan
#         new_plan = PromotionPlan(
#             id=plan_id,
#             name=data['name'],
#             price=price,
#             duration_days=duration_days,
#             description=data.get('description', f"Subscription for {data['name']} plan at ₦{price}"),
#             currency=data.get('currency', 'NGN'),
#             features=data.get('features', []),
#             priority_level=data.get('priority_level', 1),
#             max_boost_count=data.get('max_boost_count'),
#             analytics_enabled=data.get('analytics_enabled', False),
#             support_level=data.get('support_level', 'standard'),
#             social_media_promotion=data.get('social_media_promotion', False),
#             is_active=True,
#             is_deleted=False
#         )
        
#         db.session.add(new_plan)
#         db.session.commit()
        
#         return success_response("Promotion plan created successfully", data=new_plan.get_summary(), status_code=201)
    
#     except IntegrityError as e:
#         db.session.rollback()
#         logging.error(f"Integrity error while creating plan: {str(e)}")
#         return error_response("Plan already exists, duplicates are not allowed.")
    
#     except Exception as e:
#         db.session.rollback()
#         logging.error(f"Unexpected error: {str(e)}")
#         traceback.print_exc()
#         return error_response(f"An error occurred: {str(e)}")

# # Update a plan
# @plans_bp.route('/promotion-plans/<string:plan_id>', methods=['PUT'])
# @jwt_required()
# @access_required('admin', 'dev')
# def update_plan(plan_id):
#     try:
#         plan = PromotionPlan.query.filter_by(id=plan_id, is_deleted=False).first()
#         if not plan:
#             return error_response("Promotion plan not found", 404)

#         data = request.json
#         plan.name = data.get('name', plan.name)
#         plan.price = data.get('price', plan.price)
#         plan.duration_days = data.get('duration_days', plan.duration_days)
#         plan.description = data.get('description', plan.description)
#         plan.features = data.get('features', plan.features)
#         plan.priority_level = data.get('priority_level', plan.priority_level)
#         plan.is_active = data.get('is_active', plan.is_active)
        
#         db.session.commit()
#         return success_response("Promotion plan updated successfully", data=plan.get_summary())
    
#     except Exception as e:
#         db.session.rollback()
#         logging.error(f"Error updating plan: {str(e)}")
#         return error_response(str(e))

@plans_bp.route('/promotion-plans', methods=['POST'])
@role_required('admin', 'dev')
@limiter.exempt
def create_plan():
    try:
        data = request.json or {}

        # Required fields validation
        required_fields = ['name', 'price', 'duration_days']
        missing = [field for field in required_fields if not data.get(field)]
        if missing:
            return error_response(f"Missing or invalid fields: {', '.join(missing)}")

        try:
            price = float(data['price'])
            duration_days = int(data['duration_days'])

            if price <= 0 or duration_days <= 0:
                return error_response("Price and duration_days must be greater than zero.")
        except (ValueError, TypeError):
            return error_response("Price and duration_days must be valid numeric values.")

        # # Generate short unique ID
        # import uuid
        # plan_id = str(uuid.uuid4())[:8]

        # Create the plan instance
        new_plan = PromotionPlan(
            # id=plan_id,
            name=data['name'],
            price=price,
            duration_days=duration_days,
            description=data.get('description') or f"Subscription for {data['name']} plan at ₦{price}",
            currency=data.get('currency', 'NGN'),
            features=data.get('features', []),
            priority_level=data.get('priority_level', 1),
            max_boost_count=data.get('max_boost_count'),
            analytics_enabled=bool(data.get('analytics_enabled', False)),
            support_level=data.get('support_level', 'standard'),
            social_media_promotion=bool(data.get('social_media_promotion', False)),
            is_active=True,
            is_deleted=False
        )

        db.session.add(new_plan)
        db.session.commit()

        return success_response("Promotion plan created successfully", data=new_plan.get_summary(), status_code=201)

    except IntegrityError as e:
        db.session.rollback()
        logging.error(f"IntegrityError: {str(e)}")
        return error_response("A plan with similar details already exists. Duplicates are not allowed.")

    except Exception as e:
        db.session.rollback()
        logging.exception("Unexpected error during plan creation")
        return error_response(f"An unexpected error occurred: {str(e)}")


@plans_bp.route('/promotion-plans/<string:plan_id>', methods=['PUT'])
@jwt_required()
@access_required('admin', 'dev')
@limiter.exempt
def update_plan(plan_id):
    try:
        plan = PromotionPlan.query.filter_by(id=plan_id, is_deleted=False).first()
        if not plan:
            return error_response("Promotion plan not found", 404)

        data = request.json or {}

        # Update only the fields provided in the request
        if 'name' in data:
            plan.name = data['name']
        if 'price' in data:
            try:
                plan.price = float(data['price'])
            except ValueError:
                return error_response("Price must be a valid number.")
        if 'duration_days' in data:
            try:
                plan.duration_days = int(data['duration_days'])
            except ValueError:
                return error_response("Duration must be an integer.")
        if 'description' in data:
            plan.description = data['description']
        if 'features' in data:
            plan.features = data['features']
        if 'priority_level' in data:
            plan.priority_level = data['priority_level']
        if 'is_active' in data:
            plan.is_active = bool(data['is_active'])

        db.session.commit()
        return success_response("Promotion plan updated successfully", data=plan.get_summary())

    except Exception as e:
        db.session.rollback()
        logging.exception("Error updating promotion plan")
        return error_response(f"An error occurred while updating the plan: {str(e)}")

# Delete a plan (soft delete)
@plans_bp.route('/promotion-plans/<string:plan_id>', methods=['DELETE'])
@jwt_required()
@access_required('admin', 'dev')
@limiter.exempt
def delete_plan(plan_id):
    try:
        plan = PromotionPlan.query.filter_by(id=plan_id, is_deleted=False).first()
        if not plan:
            return error_response("Promotion plan not found", 404)

        plan.is_deleted = True
        db.session.commit()
        return success_response("Promotion plan deleted successfully")
    
    except Exception as e:
        db.session.rollback()
        return error_response(str(e))

# ====================================== SUBSCRIPTION RESOURCE ===========================

# Get all subscriptions (admin only)
@plans_bp.route('/subscriptions', methods=['GET'])
@jwt_required()
@access_required('admin', 'dev')
@limiter.exempt
def get_subscriptions():
    try:
        subscriptions = Subscription.query.filter_by(is_deleted=False).all()
        subscriptions = PageSerializer(items=subscriptions, resource_name="subscriptions").get_data()
        return success_response("Subscriptions fetched successfully", data=subscriptions)
    except Exception as e:
        logging.error(f"Error fetching subscriptions: {str(e)}")
        return error_response(str(e))

# Get subscriptions for the current user
@plans_bp.route('/user/subscriptions', methods=['GET'])
@jwt_required()
@limiter.exempt
def get_user_subscriptions():
    try:
        user_subscriptions = Subscription.query.filter_by(
            user_id=current_user.id, 
            is_deleted=False
        ).all()
        
        subscriptions = PageSerializer(items=user_subscriptions, resource_name="user_subscriptions").get_data()
        return success_response("User subscriptions fetched successfully", data=subscriptions)
    
    except Exception as e:
        logging.error(f"Error fetching user subscriptions: {str(e)}")
        return error_response(str(e))

# # Create a new subscription (with payment integration)
# @plans_bp.route('/subscriptions', methods=['POST'])
# @jwt_required(optional=True)
# @limiter.exempt
# # @access_required('user', 'admin', 'dev')
# def create_subscription():
#     try:
#         data = request.json
#         print(data)
        
#         # # Ensure user is authenticated
#         # if current_user is not None and not current_user.is_authenticated:
#         #     return error_response("User must be logged in to create a subscription", 401)
        
#         # Validate required fields
#         required_fields = ['promotion_plan_id', 'entity_type', 'entity_id']
#         if not all(key in data for key in required_fields):
#             return error_response('Must provide promotion_plan_id, entity_type, and entity_id')

#         # Verify the plan exists
#         plan = PromotionPlan.query.filter_by(
#             id=data.get('plan_id') or data['promotion_plan_id'], 
#             is_deleted=False, 
#             is_active=True
#         ).first()
        
#         if not plan:
#             return error_response("Invalid or inactive promotion plan", 404)

#         # Check for existing active subscription for the same entity
#         existing_subscription = Subscription.query.filter_by(
#             user_id=current_user.id,
#             entity_type=data['entity_type'],
#             entity_id=data['entity_id'],
#             status='active',
#             is_deleted=False
#         ).first()

#         if existing_subscription:
#             return error_response("Active subscription already exists for this entity", 409)

#         # Calculate end date
#         start_date = func.now()
#         end_date = start_date + timedelta(days=plan.duration_days)

#         # Create subscription
#         new_subscription = Subscription(
#             user_id=current_user.id,
#             promotion_plan_id=data['promotion_plan_id'] or data.get('plan_id'),
#             entity_type=data['entity_type'],
#             entity_id=data['entity_id'],
#             start_date=start_date,
#             end_date=end_date,
#             status='pending',  # Will be activated after payment
#             payment_id=data.get('payment_id'),  # Link to payment if provided
#             # is_active=False,
#             is_deleted=False
#         )
        
#         db.session.add(new_subscription)
#         db.session.commit()
        
#         return success_response(
#             "Subscription created successfully", 
#             data=new_subscription.get_summary(), 
#             status_code=201
#         )
    
#     except IntegrityError as e:
#         db.session.rollback()
#         traceback.print_exc()
#         logging.error(f"Integrity error creating subscription: {str(e)}")
#         return error_response("Subscription creation failed due to data conflict")
    
#     except Exception as e:
#         db.session.rollback()
#         logging.error(f"Error creating subscription: {str(e)}")
#         traceback.print_exc()
#         return error_response(str(e))
# 
# Create a new subscription (with payment integration)
@plans_bp.route('/subscriptions', methods=['POST'])
@jwt_required(optional=False)
@limiter.exempt
def create_subscription():
    try:
        data = request.json
        print(data)
        
        # Validate required fields
        required_fields = ['promotion_plan_id', 'entity_type', 'entity_id']
        if not all(key in data for key in required_fields):
            return error_response('Must provide promotion_plan_id, entity_type, and entity_id')

        # Verify the plan exists
        plan_id = data.get('plan_id') or data['promotion_plan_id']
        plan = PromotionPlan.query.filter_by(
            id=plan_id, 
            is_deleted=False, 
            is_active=True
        ).first()
        
        if not plan:
            return error_response("Invalid or inactive promotion plan", 404)

        # Check for existing active subscription
        existing_subscription = Subscription.query.filter_by(
            # user_id=current_user.id,
            user_id=current_user.id if current_user or hasattr(current_user, "id") else None,
            entity_type=data['entity_type'],
            entity_id=data['entity_id'],
            status='active',
            is_deleted=False
        ).first()

        if existing_subscription:
            # return error_response("Active subscription already exists for this entity", 409)
            pass

        # Calculate dates in Python
        current_time = datetime.now(timezone.utc)
        start_date = current_time
        end_date = current_time + timedelta(days=plan.duration_days)

        # Create subscription
        new_subscription = Subscription(
            # user_id=current_user.id,
             user_id=current_user.id if current_user or hasattr(current_user, "id") else None,
            promotion_plan_id=plan_id,
            entity_type=data['entity_type'],
            entity_id=data['entity_id'],
            start_date=start_date,
            end_date=end_date,
            status='pending',
            # payment_id=data.get('payment_id'),
            is_deleted=False,
            created_at=current_time,
            updated_at=current_time
        )   
        
        db.session.add(new_subscription)
        db.session.commit()
        
        # data = PageSerializer(items=new_subscription, resource_name='subscriptions')
        data = data=new_subscription.get_summary()
        return success_response("Subscription created successfully", data=data)
    
    except IntegrityError as e:
        db.session.rollback()
        traceback.print_exception(e)
        logging.error(f"Integrity error creating subscription: {str(e)}")
        return error_response("Subscription creation failed due to data conflict")
    
    except Exception as e:
        db.session.rollback()
        traceback.print_exception(e)
        logging.error(f"Error creating subscription: {str(e)}")
        return error_response(str(e))



# Activate subscription after successful payment
@plans_bp.route('/subscriptions/<int:subscription_id>/activate', methods=['POST'])
@jwt_required()
@limiter.exempt
def activate_subscription(subscription_id):
    try:
        subscription = Subscription.query.filter_by(
            id=subscription_id,
            user_id=current_user.id,
            is_deleted=False
        ).first()
        
        if not subscription:
            return error_response("Subscription not found", 404)
            
        if subscription.status == 'active':
            return error_response("Subscription is already active", 400)

        # Activate the subscription
        subscription.status = 'active'
        subscription.start_date = func.now()
        subscription.end_date = subscription.start_date + timedelta(
            days=subscription.promotion_plans.duration_days
        )
        
        db.session.commit()
        
        return success_response(
            "Subscription activated successfully", 
            data=subscription.get_summary()
        )
        
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error activating subscription: {str(e)}")
        return error_response(str(e))

# Update a subscription
@plans_bp.route('/subscriptions/<int:subscription_id>', methods=['PUT'])
@jwt_required()
@access_required('admin', 'dev')
def update_subscription(subscription_id):
    try:
        subscription = Subscription.query.filter_by(id=subscription_id, is_deleted=False).first()
        if not subscription:
            return error_response("Subscription not found", 404)

        data = request.json
        subscription.promotion_plan_id = data.get('promotion_plan_id', subscription.promotion_plan_id)
        subscription.entity_type = data.get('entity_type', subscription.entity_type)
        subscription.entity_id = data.get('entity_id', subscription.entity_id)
        subscription.status = data.get('status', subscription.status)
        
        db.session.commit()
        return success_response("Subscription updated successfully", data=subscription.get_summary())
    
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error updating subscription: {str(e)}")
        return error_response(str(e))

# Cancel a subscription
@plans_bp.route('/subscriptions/<int:subscription_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_subscription(subscription_id):
    try:
        subscription = Subscription.query.filter_by(
            id=subscription_id,
            user_id=current_user.id,
            is_deleted=False
        ).first()
        
        if not subscription:
            return error_response("Subscription not found", 404)

        subscription.status = 'canceled'
        db.session.commit()
        
        return success_response("Subscription canceled successfully", data=subscription.get_summary())
        
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error canceling subscription: {str(e)}")
        return error_response(str(e))

# Delete a subscription (soft delete)
@plans_bp.route('/subscriptions/<int:subscription_id>', methods=['DELETE'])
@jwt_required()
@access_required('admin', 'dev')
def delete_subscription(subscription_id):
    try:
        subscription = Subscription.query.filter_by(id=subscription_id, is_deleted=False).first()
        if not subscription:
            return error_response("Subscription not found", 404)

        subscription.is_deleted = True
        db.session.commit()
        return success_response("Subscription deleted successfully")
        
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error deleting subscription: {str(e)}")
        return error_response(str(e))