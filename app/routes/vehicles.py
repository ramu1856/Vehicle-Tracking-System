from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Vehicle, User
from datetime import datetime

bp = Blueprint('vehicles', __name__, url_prefix='/api/vehicles')

def check_permission(action='view'):
    """Check if user has permission to perform action"""
    if current_user.role == 'admin':
        return True
    if current_user.role == 'manager' and action in ['view', 'create', 'update', 'delete']:
        return True
    if current_user.role == 'driver' and action == 'view':
        return True
    return False

@bp.route('', methods=['GET'])
@login_required
def get_vehicles():
    """Get all vehicles or filter by status/driver"""
    status = request.args.get('status')
    driver_id = request.args.get('driver_id', type=int)
    
    query = Vehicle.query
    
    # Apply filters
    if status:
        query = query.filter_by(status=status)
    if driver_id:
        query = query.filter_by(driver_id=driver_id)
    
    # Drivers can only see their assigned vehicles
    if current_user.role == 'driver':
        query = query.filter_by(driver_id=current_user.id)
    
    vehicles = query.order_by(Vehicle.plate_number).all()
    return jsonify([v.to_dict() for v in vehicles]), 200

@bp.route('/<int:vehicle_id>', methods=['GET'])
@login_required
def get_vehicle(vehicle_id):
    """Get vehicle by ID"""
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    
    # Drivers can only see their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    return jsonify(vehicle.to_dict()), 200

@bp.route('', methods=['POST'])
@login_required
def create_vehicle():
    """Create a new vehicle"""
    if not check_permission('create'):
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json()
    
    if not data or not all(k in data for k in ('plate_number', 'make', 'model')):
        return jsonify({'error': 'Missing required fields: plate_number, make, model'}), 400
    
    # Check if plate number already exists
    if Vehicle.query.filter_by(plate_number=data['plate_number']).first():
        return jsonify({'error': 'Plate number already exists'}), 400
    
    # Check if VIN already exists (if provided)
    if data.get('vin') and Vehicle.query.filter_by(vin=data['vin']).first():
        return jsonify({'error': 'VIN already exists'}), 400
    
    # Validate driver if provided
    if data.get('driver_id'):
        driver = User.query.get(data['driver_id'])
        if not driver or driver.role != 'driver':
            return jsonify({'error': 'Invalid driver ID'}), 400
    
    vehicle = Vehicle(
        plate_number=data['plate_number'],
        make=data['make'],
        model=data['model'],
        year=data.get('year'),
        vin=data.get('vin'),
        color=data.get('color'),
        status=data.get('status', 'active'),
        driver_id=data.get('driver_id'),
        current_mileage=data.get('current_mileage', 0),
        notes=data.get('notes')
    )
    
    try:
        db.session.add(vehicle)
        db.session.commit()
        return jsonify(vehicle.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:vehicle_id>', methods=['PUT'])
@login_required
def update_vehicle(vehicle_id):
    """Update vehicle"""
    if not check_permission('update'):
        return jsonify({'error': 'Permission denied'}), 403
    
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    data = request.get_json()
    
    # Update fields
    if 'plate_number' in data and data['plate_number'] != vehicle.plate_number:
        if Vehicle.query.filter_by(plate_number=data['plate_number']).first():
            return jsonify({'error': 'Plate number already exists'}), 400
        vehicle.plate_number = data['plate_number']
    
    if 'make' in data:
        vehicle.make = data['make']
    if 'model' in data:
        vehicle.model = data['model']
    if 'year' in data:
        vehicle.year = data['year']
    if 'vin' in data:
        if data['vin'] != vehicle.vin and Vehicle.query.filter_by(vin=data['vin']).first():
            return jsonify({'error': 'VIN already exists'}), 400
        vehicle.vin = data['vin']
    if 'color' in data:
        vehicle.color = data['color']
    if 'status' in data:
        vehicle.status = data['status']
    if 'driver_id' in data:
        if data['driver_id']:
            driver = User.query.get(data['driver_id'])
            if not driver or driver.role != 'driver':
                return jsonify({'error': 'Invalid driver ID'}), 400
        vehicle.driver_id = data['driver_id']
    if 'current_mileage' in data:
        vehicle.current_mileage = data['current_mileage']
    if 'notes' in data:
        vehicle.notes = data['notes']
    
    vehicle.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        return jsonify(vehicle.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:vehicle_id>', methods=['DELETE'])
@login_required
def delete_vehicle(vehicle_id):
    """Delete vehicle"""
    if not check_permission('delete'):
        return jsonify({'error': 'Permission denied'}), 403
    
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    
    try:
        db.session.delete(vehicle)
        db.session.commit()
        return jsonify({'message': 'Vehicle deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:vehicle_id>/status', methods=['PATCH'])
@login_required
def update_status(vehicle_id):
    """Update vehicle status"""
    vehicle = Vehicle.query.get_or_404(vehicle_id)
    
    # Drivers can only update their own vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json()
    if not data or 'status' not in data:
        return jsonify({'error': 'Status required'}), 400
    
    valid_statuses = ['active', 'idle', 'maintenance', 'out_of_service']
    if data['status'] not in valid_statuses:
        return jsonify({'error': f'Invalid status. Must be one of: {", ".join(valid_statuses)}'}), 400
    
    vehicle.status = data['status']
    vehicle.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        return jsonify(vehicle.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
