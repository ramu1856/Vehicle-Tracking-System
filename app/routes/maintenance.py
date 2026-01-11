from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Maintenance, Vehicle
from datetime import datetime

bp = Blueprint('maintenance', __name__, url_prefix='/api/maintenance')

@bp.route('', methods=['GET'])
@login_required
def get_maintenance_records():
    """Get all maintenance records with optional filters"""
    vehicle_id = request.args.get('vehicle_id', type=int)
    service_type = request.args.get('service_type')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    limit = request.args.get('limit', type=int, default=100)
    
    query = Maintenance.query
    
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
        # Drivers can only see maintenance for their assigned vehicles
        vehicle_ids = [v.id for v in Vehicle.query.filter_by(driver_id=current_user.id).all()]
        query = query.filter(Maintenance.vehicle_id.in_(vehicle_ids))
    
    if service_type:
        query = query.filter_by(service_type=service_type)
    
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            query = query.filter(Maintenance.service_date >= start_dt)
        except ValueError:
            return jsonify({'error': 'Invalid start_date format'}), 400
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            query = query.filter(Maintenance.service_date <= end_dt)
        except ValueError:
            return jsonify({'error': 'Invalid end_date format'}), 400
    
    records = query.order_by(Maintenance.service_date.desc()).limit(limit).all()
    return jsonify([record.to_dict() for record in records]), 200

@bp.route('/due', methods=['GET'])
@login_required
def get_maintenance_due():
    """Get maintenance records that are due (by date or mileage)"""
    vehicle_id = request.args.get('vehicle_id', type=int)
    
    query = Maintenance.query.filter(Maintenance.next_service_date.isnot(None))
    
    if vehicle_id:
        vehicle = Vehicle.query.get(vehicle_id)
        if not vehicle:
            return jsonify({'error': 'Vehicle not found'}), 404
        if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
            return jsonify({'error': 'Access denied'}), 403
        query = query.filter_by(vehicle_id=vehicle_id)
    elif current_user.role == 'driver':
        vehicle_ids = [v.id for v in Vehicle.query.filter_by(driver_id=current_user.id).all()]
        query = query.filter(Maintenance.vehicle_id.in_(vehicle_ids))
    
    now = datetime.utcnow()
    due_records = []
    
    for record in query.all():
        is_due = False
        due_reason = []
        
        # Check date-based due
        if record.next_service_date and record.next_service_date <= now:
            is_due = True
            due_reason.append('date')
        
        # Check mileage-based due
        if record.next_service_mileage and record.vehicle:
            if record.vehicle.current_mileage >= record.next_service_mileage:
                is_due = True
                due_reason.append('mileage')
        
        if is_due:
            record_dict = record.to_dict()
            record_dict['due_reason'] = due_reason
            due_records.append(record_dict)
    
    return jsonify(due_records), 200

@bp.route('/<int:maintenance_id>', methods=['GET'])
@login_required
def get_maintenance_record(maintenance_id):
    """Get maintenance record by ID"""
    record = Maintenance.query.get_or_404(maintenance_id)
    vehicle = Vehicle.query.get(record.vehicle_id)
    
    # Drivers can only see their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    return jsonify(record.to_dict()), 200

@bp.route('', methods=['POST'])
@login_required
def create_maintenance_record():
    """Create a new maintenance record"""
    data = request.get_json()
    
    if not data or not all(k in data for k in ('vehicle_id', 'service_type', 'service_date')):
        return jsonify({'error': 'Missing required fields: vehicle_id, service_type, service_date'}), 400
    
    vehicle = Vehicle.query.get_or_404(data['vehicle_id'])
    
    # Drivers can only create maintenance for their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Permission denied'}), 403
    
    try:
        service_date = datetime.fromisoformat(data['service_date'].replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        return jsonify({'error': 'Invalid service_date format'}), 400
    
    next_service_date = None
    if data.get('next_service_date'):
        try:
            next_service_date = datetime.fromisoformat(data['next_service_date'].replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            return jsonify({'error': 'Invalid next_service_date format'}), 400
    
    record = Maintenance(
        vehicle_id=data['vehicle_id'],
        service_type=data['service_type'],
        service_date=service_date,
        mileage_at_service=data.get('mileage_at_service'),
        cost=data.get('cost'),
        provider=data.get('provider'),
        next_service_date=next_service_date,
        next_service_mileage=data.get('next_service_mileage'),
        notes=data.get('notes')
    )
    
    try:
        db.session.add(record)
        db.session.commit()
        return jsonify(record.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:maintenance_id>', methods=['PUT'])
@login_required
def update_maintenance_record(maintenance_id):
    """Update maintenance record"""
    record = Maintenance.query.get_or_404(maintenance_id)
    vehicle = Vehicle.query.get(record.vehicle_id)
    
    # Drivers can only update their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json()
    
    if 'service_type' in data:
        record.service_type = data['service_type']
    if 'service_date' in data:
        try:
            record.service_date = datetime.fromisoformat(data['service_date'].replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            return jsonify({'error': 'Invalid service_date format'}), 400
    if 'mileage_at_service' in data:
        record.mileage_at_service = data['mileage_at_service']
    if 'cost' in data:
        record.cost = data['cost']
    if 'provider' in data:
        record.provider = data['provider']
    if 'next_service_date' in data:
        if data['next_service_date']:
            try:
                record.next_service_date = datetime.fromisoformat(data['next_service_date'].replace('Z', '+00:00'))
            except (ValueError, AttributeError):
                return jsonify({'error': 'Invalid next_service_date format'}), 400
        else:
            record.next_service_date = None
    if 'next_service_mileage' in data:
        record.next_service_mileage = data['next_service_mileage']
    if 'notes' in data:
        record.notes = data['notes']
    
    try:
        db.session.commit()
        return jsonify(record.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:maintenance_id>', methods=['DELETE'])
@login_required
def delete_maintenance_record(maintenance_id):
    """Delete maintenance record (admin/manager only)"""
    if current_user.role not in ['admin', 'manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    record = Maintenance.query.get_or_404(maintenance_id)
    
    try:
        db.session.delete(record)
        db.session.commit()
        return jsonify({'message': 'Maintenance record deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
