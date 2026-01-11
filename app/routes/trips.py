from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Trip, Vehicle, Location
from datetime import datetime

bp = Blueprint('trips', __name__, url_prefix='/api/trips')

@bp.route('', methods=['GET'])
@login_required
def get_trips():
    """Get all trips with optional filters"""
    vehicle_id = request.args.get('vehicle_id', type=int)
    status = request.args.get('status')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    limit = request.args.get('limit', type=int, default=100)
    
    query = Trip.query
    
    # Apply filters
    if vehicle_id:
        vehicle = Vehicle.query.get(vehicle_id)
        if not vehicle:
            return jsonify({'error': 'Vehicle not found'}), 404
        # Drivers can only see their assigned vehicles
        if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
            return jsonify({'error': 'Access denied'}), 403
        query = query.filter_by(vehicle_id=vehicle_id)
    elif current_user.role == 'driver':
        # Drivers can only see trips for their assigned vehicles
        vehicle_ids = [v.id for v in Vehicle.query.filter_by(driver_id=current_user.id).all()]
        query = query.filter(Trip.vehicle_id.in_(vehicle_ids))
    
    if status:
        query = query.filter_by(status=status)
    
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            query = query.filter(Trip.start_time >= start_dt)
        except ValueError:
            return jsonify({'error': 'Invalid start_date format'}), 400
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            query = query.filter(Trip.start_time <= end_dt)
        except ValueError:
            return jsonify({'error': 'Invalid end_date format'}), 400
    
    trips = query.order_by(Trip.start_time.desc()).limit(limit).all()
    return jsonify([trip.to_dict() for trip in trips]), 200

@bp.route('/<int:trip_id>', methods=['GET'])
@login_required
def get_trip(trip_id):
    """Get trip by ID"""
    trip = Trip.query.get_or_404(trip_id)
    vehicle = Vehicle.query.get(trip.vehicle_id)
    
    # Drivers can only see their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    return jsonify(trip.to_dict()), 200

@bp.route('', methods=['POST'])
@login_required
def start_trip():
    """Start a new trip"""
    data = request.get_json()
    
    if not data or not all(k in data for k in ('vehicle_id', 'start_time')):
        return jsonify({'error': 'Missing required fields: vehicle_id, start_time'}), 400
    
    vehicle = Vehicle.query.get_or_404(data['vehicle_id'])
    
    # Drivers can only start trips for their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Permission denied'}), 403
    
    # Check if vehicle has an active trip
    active_trip = Trip.query.filter_by(vehicle_id=data['vehicle_id'], status='active').first()
    if active_trip:
        return jsonify({'error': 'Vehicle already has an active trip'}), 400
    
    try:
        start_time = datetime.fromisoformat(data['start_time'].replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        return jsonify({'error': 'Invalid start_time format'}), 400
    
    # Create start location if provided
    start_location_id = None
    if 'start_latitude' in data and 'start_longitude' in data:
        start_location = Location(
            vehicle_id=data['vehicle_id'],
            latitude=data['start_latitude'],
            longitude=data['start_longitude'],
            address=data.get('start_address'),
            timestamp=start_time
        )
        db.session.add(start_location)
        db.session.flush()
        start_location_id = start_location.id
    
    trip = Trip(
        vehicle_id=data['vehicle_id'],
        start_location_id=start_location_id,
        start_time=start_time,
        start_mileage=data.get('start_mileage', vehicle.current_mileage),
        notes=data.get('notes'),
        status='active'
    )
    
    try:
        db.session.add(trip)
        db.session.commit()
        return jsonify(trip.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:trip_id>/end', methods=['POST'])
@login_required
def end_trip(trip_id):
    """End an active trip"""
    trip = Trip.query.get_or_404(trip_id)
    
    if trip.status != 'active':
        return jsonify({'error': 'Trip is not active'}), 400
    
    vehicle = Vehicle.query.get(trip.vehicle_id)
    
    # Drivers can only end trips for their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json() or {}
    
    try:
        end_time = datetime.fromisoformat(data.get('end_time', datetime.utcnow().isoformat()).replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        end_time = datetime.utcnow()
    
    # Create end location if provided
    end_location_id = None
    if 'end_latitude' in data and 'end_longitude' in data:
        end_location = Location(
            vehicle_id=trip.vehicle_id,
            latitude=data['end_latitude'],
            longitude=data['end_longitude'],
            address=data.get('end_address'),
            timestamp=end_time
        )
        db.session.add(end_location)
        db.session.flush()
        end_location_id = end_location.id
    
    trip.end_time = end_time
    trip.end_location_id = end_location_id
    trip.end_mileage = data.get('end_mileage', vehicle.current_mileage)
    trip.distance_km = data.get('distance_km')
    trip.status = 'completed'
    
    if 'notes' in data:
        trip.notes = (trip.notes or '') + '\n' + data['notes'] if trip.notes else data['notes']
    
    # Update vehicle mileage
    if data.get('end_mileage'):
        vehicle.current_mileage = data['end_mileage']
    
    try:
        db.session.commit()
        return jsonify(trip.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:trip_id>', methods=['PUT'])
@login_required
def update_trip(trip_id):
    """Update trip details"""
    trip = Trip.query.get_or_404(trip_id)
    vehicle = Vehicle.query.get(trip.vehicle_id)
    
    # Drivers can only update their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json()
    
    if 'start_time' in data:
        try:
            trip.start_time = datetime.fromisoformat(data['start_time'].replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            return jsonify({'error': 'Invalid start_time format'}), 400
    
    if 'end_time' in data:
        try:
            trip.end_time = datetime.fromisoformat(data['end_time'].replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            return jsonify({'error': 'Invalid end_time format'}), 400
    
    if 'distance_km' in data:
        trip.distance_km = data['distance_km']
    if 'start_mileage' in data:
        trip.start_mileage = data['start_mileage']
    if 'end_mileage' in data:
        trip.end_mileage = data['end_mileage']
    if 'notes' in data:
        trip.notes = data['notes']
    if 'status' in data:
        if data['status'] not in ['active', 'completed', 'cancelled']:
            return jsonify({'error': 'Invalid status'}), 400
        trip.status = data['status']
    
    try:
        db.session.commit()
        return jsonify(trip.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:trip_id>', methods=['DELETE'])
@login_required
def delete_trip(trip_id):
    """Delete trip (admin/manager only)"""
    if current_user.role not in ['admin', 'manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    trip = Trip.query.get_or_404(trip_id)
    
    try:
        db.session.delete(trip)
        db.session.commit()
        return jsonify({'message': 'Trip deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
