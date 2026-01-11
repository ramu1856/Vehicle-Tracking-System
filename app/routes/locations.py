from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Location, Vehicle
from datetime import datetime

bp = Blueprint('locations', __name__, url_prefix='/api/locations')

@bp.route('/vehicle/<int:vehicle_id>/latest', methods=['GET'])
@login_required
def get_latest_location(vehicle_id):
    """Get latest location for a vehicle"""
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    
    # Drivers can only see their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    location = Location.query.filter_by(vehicle_id=vehicle_id)\
        .order_by(Location.timestamp.desc())\
        .first()
    
    if not location:
        return jsonify({'error': 'No location found for this vehicle'}), 404
    
    return jsonify(location.to_dict()), 200

@bp.route('/vehicle/<int:vehicle_id>', methods=['GET'])
@login_required
def get_location_history(vehicle_id):
    """Get location history for a vehicle"""
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    
    # Drivers can only see their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    # Optional filters
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    limit = request.args.get('limit', type=int, default=100)
    
    query = Location.query.filter_by(vehicle_id=vehicle_id)
    
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            query = query.filter(Location.timestamp >= start_dt)
        except ValueError:
            return jsonify({'error': 'Invalid start_date format'}), 400
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            query = query.filter(Location.timestamp <= end_dt)
        except ValueError:
            return jsonify({'error': 'Invalid end_date format'}), 400
    
    locations = query.order_by(Location.timestamp.desc()).limit(limit).all()
    return jsonify([loc.to_dict() for loc in locations]), 200

@bp.route('/vehicle/<int:vehicle_id>', methods=['POST'])
@login_required
def update_location(vehicle_id):
    """Update vehicle location"""
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    
    # Drivers can only update their own vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json()
    
    if not data or not all(k in data for k in ('latitude', 'longitude')):
        return jsonify({'error': 'Missing required fields: latitude, longitude'}), 400
    
    # Validate coordinates
    try:
        lat = float(data['latitude'])
        lon = float(data['longitude'])
        if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
            return jsonify({'error': 'Invalid coordinates'}), 400
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid coordinate format'}), 400
    
    location = Location(
        vehicle_id=vehicle_id,
        latitude=lat,
        longitude=lon,
        address=data.get('address'),
        notes=data.get('notes'),
        timestamp=datetime.fromisoformat(data['timestamp']) if data.get('timestamp') else datetime.utcnow()
    )
    
    try:
        db.session.add(location)
        db.session.commit()
        return jsonify(location.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:location_id>', methods=['GET'])
@login_required
def get_location(location_id):
    """Get location by ID"""
    location = Location.query.get_or_404(location_id)
    vehicle = Vehicle.query.get(location.vehicle_id)
    
    # Drivers can only see their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    return jsonify(location.to_dict()), 200

@bp.route('/<int:location_id>', methods=['DELETE'])
@login_required
def delete_location(location_id):
    """Delete location (admin/manager only)"""
    if current_user.role not in ['admin', 'manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    location = Location.query.get_or_404(location_id)
    
    try:
        db.session.delete(location)
        db.session.commit()
        return jsonify({'message': 'Location deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
