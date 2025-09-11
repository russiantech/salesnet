from sqlalchemy import func
from web.extensions import db

# User Engagement Metrics
# class View(db.Model):
#     __tablename__ = 'views'
    
#     id = db.Column(db.Integer, primary_key=True)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, index=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Can be anonymous
#     view_duration = db.Column(db.Integer)  # in seconds
#     timestamp = db.Column(db.DateTime, default=func.now())
#     source = db.Column(db.String(100))  # where the view came from (direct, search, etc.)
    
#     # Relationships
#     products = db.relationship("Product", back_populates="views")
#     users = db.relationship("User", backref="views")
    
#     is_deleted = db.Column(db.Boolean(), nullable=False, index=True, default=False)
#     created_at = db.Column(db.DateTime, nullable=False, index=True, default=func.now())
#     updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())


from sqlalchemy import func, Index
from datetime import datetime, timezone
import json

class View(db.Model):
    __tablename__ = 'views'
    
    __table_args__ = (
        # Indexes for efficient querying
        Index('ix_view_product_id', 'product_id'),
        Index('ix_view_user_id', 'user_id'),
        Index('ix_view_page_id', 'page_id'),
        Index('ix_view_ip_address', 'ip_address'),
        Index('ix_view_viewed_at', 'viewed_at'),
        Index('ix_view_session_id', 'session_id'),
        Index('ix_view_entity_type', 'entity_type'),
        Index('ix_view_entity_id', 'entity_id'),
        # Composite indexes for common queries
        Index('ix_view_product_user', 'product_id', 'user_id'),
        Index('ix_view_product_date', 'product_id', 'viewed_at'),
        Index('ix_view_ip_date', 'ip_address', 'viewed_at'),
        Index('ix_view_entity_date', 'entity_type', 'entity_id', 'viewed_at'),
    )
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Entity being viewed (polymorphic approach)
    entity_type = db.Column(db.Enum(
        'product', 'user', 'page', 'post', 'service', 'category',
        name='view_entity_types'
    ), nullable=False, default='product')
    entity_id = db.Column(db.Integer, nullable=False)
    
    # Legacy specific relationships (for backward compatibility)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Viewer
    page_id = db.Column(db.Integer, db.ForeignKey('pages.id'), nullable=True)
    
    # Tracking information
    session_id = db.Column(db.String(255), nullable=True, index=True)
    ip_address = db.Column(db.String(45), nullable=True)  # IPv6 compatible
    user_agent = db.Column(db.Text, nullable=True)
    referrer = db.Column(db.Text, nullable=True)
    
    # Geographic information (optional)
    country = db.Column(db.String(2), nullable=True)  # ISO country code
    region = db.Column(db.String(100), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    
    # Device information
    device_type = db.Column(db.Enum(
        'desktop', 'mobile', 'tablet', 'bot', 'unknown',
        name='device_types'
    ), nullable=True, default='unknown')
    browser = db.Column(db.String(100), nullable=True)
    os = db.Column(db.String(100), nullable=True)
    
    # Interaction metrics
    duration_seconds = db.Column(db.Integer, nullable=True)  # How long they stayed
    scroll_percentage = db.Column(db.Integer, nullable=True)  # How much they scrolled
    interactions_count = db.Column(db.Integer, default=0)  # Clicks, hovers
    
    # Additional metadata
    meta_data = db.Column(db.JSON, nullable=True)  # Store additional custom data
    
    # Timestamps
    viewed_at = db.Column(db.DateTime, nullable=False, default=func.now())
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())
    
    # Relationships
    products = db.relationship('Product', back_populates='views', foreign_keys=[product_id])
    users = db.relationship('User', back_populates='views', foreign_keys=[user_id])
    pages = db.relationship('Page', back_populates='views', foreign_keys=[page_id])
    
    def __repr__(self):
        return f'<View {self.entity_type}:{self.entity_id} by {self.user_id or "Anonymous"}>'
    
    @staticmethod
    def track_view(entity_type, entity_id, **kwargs):
        """
        Professional view tracking with comprehensive metrics
        
        Args:
            entity_type (str): Type of entity being viewed
            entity_id (int): ID of the entity
            **kwargs: Additional tracking parameters
        """
        try:
            # Extract parameters
            user_id = kwargs.get('user_id')
            session_id = kwargs.get('session_id')
            ip_address = kwargs.get('ip_address')
            user_agent = kwargs.get('user_agent')
            referrer = kwargs.get('referrer')
            
            # Parse user agent for device info (you can use a library like user-agents)
            device_info = View._parse_user_agent(user_agent)
            
            # Get geographic info from IP (you can use a service like GeoIP)
            geo_info = View._get_geo_info(ip_address)
            
            # Create view record
            view = View(
                entity_type=entity_type,
                entity_id=entity_id,
                product_id=entity_id if entity_type == 'product' else None,
                user_id=user_id,
                page_id=entity_id if entity_type == 'page' else None,
                session_id=session_id,
                ip_address=ip_address,
                user_agent=user_agent,
                referrer=referrer,
                device_type=device_info.get('device_type', 'unknown'),
                browser=device_info.get('browser'),
                os=device_info.get('os'),
                country=geo_info.get('country'),
                region=geo_info.get('region'),
                city=geo_info.get('city'),
                metadata=kwargs.get('metadata'),
                viewed_at=datetime.now(timezone.utc)
            )
            
            db.session.add(view)
            db.session.commit()
            
            return view
            
        except Exception as e:
            print(f"Error tracking view: {e}")
            db.session.rollback()
            return None
    
    @staticmethod
    def _parse_user_agent(user_agent):
        """Parse user agent to extract device, browser, and OS info"""
        if not user_agent:
            return {'device_type': 'unknown', 'browser': None, 'os': None}
        
        # Simple parsing - you can use a library like user-agents for better parsing
        user_agent_lower = user_agent.lower()
        
        # Device type detection
        if 'mobile' in user_agent_lower or 'android' in user_agent_lower:
            device_type = 'mobile'
        elif 'tablet' in user_agent_lower or 'ipad' in user_agent_lower:
            device_type = 'tablet'
        elif 'bot' in user_agent_lower or 'crawler' in user_agent_lower:
            device_type = 'bot'
        else:
            device_type = 'desktop'
        
        # Browser detection
        browser = None
        if 'chrome' in user_agent_lower:
            browser = 'Chrome'
        elif 'firefox' in user_agent_lower:
            browser = 'Firefox'
        elif 'safari' in user_agent_lower:
            browser = 'Safari'
        elif 'edge' in user_agent_lower:
            browser = 'Edge'
        
        # OS detection
        os = None
        if 'windows' in user_agent_lower:
            os = 'Windows'
        elif 'mac' in user_agent_lower:
            os = 'macOS'
        elif 'linux' in user_agent_lower:
            os = 'Linux'
        elif 'android' in user_agent_lower:
            os = 'Android'
        elif 'ios' in user_agent_lower:
            os = 'iOS'
        
        return {
            'device_type': device_type,
            'browser': browser,
            'os': os
        }
    
    @staticmethod
    def _get_geo_info(ip_address):
        """Get geographic information from IP address"""
        if not ip_address or ip_address in ['127.0.0.1', 'localhost', '::1']:
            return {'country': None, 'region': None, 'city': None}
        
        # Placeholder - integrate with a GeoIP service like MaxMind or IPStack
        # For now, return empty data
        return {'country': None, 'region': None, 'city': None}
    
    def update_interaction_metrics(self, duration_seconds=None, scroll_percentage=None, interactions_count=None):
        """Update interaction metrics for this view"""
        try:
            if duration_seconds is not None:
                self.duration_seconds = duration_seconds
            if scroll_percentage is not None:
                self.scroll_percentage = max(0, min(100, scroll_percentage))
            if interactions_count is not None:
                self.interactions_count = interactions_count
            
            db.session.commit()
            return True
        except Exception as e:
            print(f"Error updating interaction metrics: {e}")
            db.session.rollback()
            return False
    
    @staticmethod
    def get_analytics(entity_type, entity_id, period_days=30):
        """Get comprehensive analytics for an entity"""
        try:
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=period_days)
            
            base_query = View.query.filter(
                View.entity_type == entity_type,
                View.entity_id == entity_id,
                View.viewed_at >= cutoff_date
            )
            
            # Basic metrics
            total_views = base_query.count()
            unique_users = base_query.filter(View.user_id.isnot(None)).distinct(View.user_id).count()
            unique_sessions = base_query.filter(View.session_id.isnot(None)).distinct(View.session_id).count()
            unique_ips = base_query.filter(View.ip_address.isnot(None)).distinct(View.ip_address).count()
            
            # Device breakdown
            device_stats = db.session.query(
                View.device_type,
                func.count(View.id)
            ).filter(
                View.entity_type == entity_type,
                View.entity_id == entity_id,
                View.viewed_at >= cutoff_date
            ).group_by(View.device_type).all()
            
            # Browser breakdown
            browser_stats = db.session.query(
                View.browser,
                func.count(View.id)
            ).filter(
                View.entity_type == entity_type,
                View.entity_id == entity_id,
                View.viewed_at >= cutoff_date,
                View.browser.isnot(None)
            ).group_by(View.browser).all()
            
            # Geographic breakdown
            country_stats = db.session.query(
                View.country,
                func.count(View.id)
            ).filter(
                View.entity_type == entity_type,
                View.entity_id == entity_id,
                View.viewed_at >= cutoff_date,
                View.country.isnot(None)
            ).group_by(View.country).all()
            
            # Daily views for trend analysis
            daily_views = db.session.query(
                func.date(View.viewed_at).label('date'),
                func.count(View.id).label('views')
            ).filter(
                View.entity_type == entity_type,
                View.entity_id == entity_id,
                View.viewed_at >= cutoff_date
            ).group_by(func.date(View.viewed_at)).order_by('date').all()
            
            # Engagement metrics
            avg_duration = db.session.query(
                func.avg(View.duration_seconds)
            ).filter(
                View.entity_type == entity_type,
                View.entity_id == entity_id,
                View.viewed_at >= cutoff_date,
                View.duration_seconds.isnot(None)
            ).scalar() or 0
            
            avg_scroll = db.session.query(
                func.avg(View.scroll_percentage)
            ).filter(
                View.entity_type == entity_type,
                View.entity_id == entity_id,
                View.viewed_at >= cutoff_date,
                View.scroll_percentage.isnot(None)
            ).scalar() or 0
            
            # Referrer analysis
            referrer_stats = db.session.query(
                func.case([
                    (View.referrer.like('%google%'), 'Google'),
                    (View.referrer.like('%facebook%'), 'Facebook'),
                    (View.referrer.like('%twitter%'), 'Twitter'),
                    (View.referrer.like('%instagram%'), 'Instagram'),
                    (View.referrer.is_(None), 'Direct'),
                ], else_='Other').label('source'),
                func.count(View.id)
            ).filter(
                View.entity_type == entity_type,
                View.entity_id == entity_id,
                View.viewed_at >= cutoff_date
            ).group_by('source').all()
            
            return {
                'period_days': period_days,
                'total_views': total_views,
                'unique_users': unique_users,
                'unique_sessions': unique_sessions,
                'unique_ips': unique_ips,
                'avg_duration_seconds': float(avg_duration) if avg_duration else 0,
                'avg_scroll_percentage': float(avg_scroll) if avg_scroll else 0,
                'device_breakdown': {device: count for device, count in device_stats},
                'browser_breakdown': {browser: count for browser, count in browser_stats},
                'country_breakdown': {country: count for country, count in country_stats},
                'referrer_breakdown': {source: count for source, count in referrer_stats},
                'daily_trends': [
                    {
                        'date': day.isoformat() if hasattr(day, 'isoformat') else str(day),
                        'views': views
                    }
                    for day, views in daily_views
                ]
            }
            
        except Exception as e:
            print(f"Error getting analytics: {e}")
            return {}
    
    @staticmethod
    def get_popular_content(entity_type, limit=10, period_days=7):
        """Get most popular content by views"""
        try:
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=period_days)
            
            popular = db.session.query(
                View.entity_id,
                func.count(View.id).label('view_count'),
                func.count(func.distinct(View.user_id)).label('unique_viewers'),
                func.count(func.distinct(View.ip_address)).label('unique_ips')
            ).filter(
                View.entity_type == entity_type,
                View.viewed_at >= cutoff_date
            ).group_by(
                View.entity_id
            ).order_by(
                func.count(View.id).desc()
            ).limit(limit).all()
            
            return [
                {
                    'entity_id': entity_id,
                    'view_count': view_count,
                    'unique_viewers': unique_viewers,
                    'unique_ips': unique_ips
                }
                for entity_id, view_count, unique_viewers, unique_ips in popular
            ]
            
        except Exception as e:
            print(f"Error getting popular content: {e}")
            return []
    
    def get_summary(self):
        """Get summary of this view record"""
        return {
            'id': self.id,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'user_id': self.user_id,
            'session_id': self.session_id,
            'ip_address': self.ip_address,
            'device_type': self.device_type,
            'browser': self.browser,
            'os': self.os,
            'country': self.country,
            'region': self.region,
            'city': self.city,
            'duration_seconds': self.duration_seconds,
            'scroll_percentage': self.scroll_percentage,
            'interactions_count': self.interactions_count,
            'referrer': self.referrer,
            'viewed_at': self.viewed_at.isoformat() if self.viewed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }