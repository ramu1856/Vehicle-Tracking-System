from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Vehicle, Trip, Maintenance, Document, Location
from datetime import datetime, timedelta
from sqlalchemy import func

bp = Blueprint('dashboard', __name__, url_prefix='/api/dashboard')

@bp.route('/overview', methods=['GET'])
@login_required
def get_overview():
    """Get dashboard overview with vehicle status summary"""
    # Base query - filter by user role
    vehicle_query = Vehicle.query
    
    if current_user.role == 'driver':
        vehicle_query = vehicle_query.filter_by(driver_id=current_user.id)
    
    total_vehicles = vehicle_query.count()
    
    # Get counts by status
    status_counts = {}
    for status in ['active', 'idle', 'maintenance', 'out_of_service']:
        query = Vehicle.query.filter_by(status=status)
        if current_user.role == 'driver':
            query = query.filter_by(driver_id=current_user.id)
        status_counts[status] = query.count()
    
    # Get active trips
    active_trips_query = Trip.query.filter_by(status='active')
    if current_user.role == 'driver':
        vehicle_ids = [v.id for v in Vehicle.query.filter_by(driver_id=current_user.id).all()]
        active_trips_query = active_trips_query.filter(Trip.vehicle_id.in_(vehicle_ids))
    active_trips_count = active_trips_query.count()
    
    # Get maintenance due count
    maintenance_due_query = Maintenance.query.filter(Maintenance.next_service_date.isnot(None))
    if current_user.role == 'driver':
        vehicle_ids = [v.id for v in Vehicle.query.filter_by(driver_id=current_user.id).all()]
        maintenance_due_query = maintenance_due_query.filter(Maintenance.vehicle_id.in_(vehicle_ids))
    
    now = datetime.utcnow()
    maintenance_due_count = 0
    for record in maintenance_due_query.all():
        is_due = False
        if record.next_service_date and record.next_service_date <= now:
            is_due = True
        if record.next_service_mileage and record.vehicle:
            if record.vehicle.current_mileage >= record.next_service_mileage:
                is_due = True
        if is_due:
            maintenance_due_count += 1
    
    # Get documents expiring soon (next 30 days)
    expiry_threshold = datetime.utcnow() + timedelta(days=30)
    documents_query = Document.query.filter(Document.expiry_date <= expiry_threshold)
    if current_user.role == 'driver':
        vehicle_ids = [v.id for v in Vehicle.query.filter_by(driver_id=current_user.id).all()]
        documents_query = documents_query.filter(Document.vehicle_id.in_(vehicle_ids))
    documents_expiring_count = documents_query.count()
    
    return jsonify({
        'total_vehicles': total_vehicles,
        'status_counts': status_counts,
        'active_trips': active_trips_count,
        'maintenance_due': maintenance_due_count,
        'documents_expiring': documents_expiring_count
    }), 200

@bp.route('/vehicles/summary', methods=['GET'])
@login_required
def get_vehicles_summary():
    """Get vehicles with their latest status"""
    query = Vehicle.query
    
    if current_user.role == 'driver':
        query = query.filter_by(driver_id=current_user.id)
    
    vehicles = query.order_by(Vehicle.plate_number).all()
    
    vehicles_data = []
    for vehicle in vehicles:
        # Get latest location
        latest_location = Location.query.filter_by(vehicle_id=vehicle.id)\
            .order_by(Location.timestamp.desc()).first()
        
        # Get active trip
        active_trip = Trip.query.filter_by(vehicle_id=vehicle.id, status='active').first()
        
        vehicle_dict = vehicle.to_dict()
        vehicle_dict['latest_location'] = latest_location.to_dict() if latest_location else None
        vehicle_dict['active_trip'] = active_trip.to_dict() if active_trip else None
        
        vehicles_data.append(vehicle_dict)
    
    return jsonify(vehicles_data), 200

@bp.route('/reports/utilization', methods=['GET'])
@login_required
def get_utilization_report():
    """Get vehicle utilization summary report"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    vehicle_id = request.args.get('vehicle_id', type=int)
    
    # Parse dates
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'error': 'Invalid start_date format'}), 400
    else:
        start_dt = datetime.utcnow() - timedelta(days=30)  # Default: last 30 days
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'error': 'Invalid end_date format'}), 400
    else:
        end_dt = datetime.utcnow()
    
    # Base query
    trip_query = Trip.query.filter(
        Trip.status == 'completed',
        Trip.start_time >= start_dt,
        Trip.start_time <= end_dt
    )
    
    vehicle_query = Vehicle.query
    
    if vehicle_id:
        vehicle = Vehicle.query.get(vehicle_id)
        if not vehicle:
            return jsonify({'error': 'Vehicle not found'}), 404
        if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
            return jsonify({'error': 'Access denied'}), 403
        trip_query = trip_query.filter_by(vehicle_id=vehicle_id)
        vehicle_query = vehicle_query.filter_by(id=vehicle_id)
    elif current_user.role == 'driver':
        vehicle_ids = [v.id for v in Vehicle.query.filter_by(driver_id=current_user.id).all()]
        trip_query = trip_query.filter(Trip.vehicle_id.in_(vehicle_ids))
        vehicle_query = vehicle_query.filter(Vehicle.id.in_(vehicle_ids))
    
    vehicles = vehicle_query.all()
    trips = trip_query.all()
    
    utilization_data = []
    for vehicle in vehicles:
        vehicle_trips = [t for t in trips if t.vehicle_id == vehicle.id]
        total_distance = sum(t.distance_km or 0 for t in vehicle_trips)
        total_trips = len(vehicle_trips)
        total_hours = sum(
            (t.end_time - t.start_time).total_seconds() / 3600
            for t in vehicle_trips if t.end_time
        )
        
        utilization_data.append({
            'vehicle_id': vehicle.id,
            'plate_number': vehicle.plate_number,
            'make': vehicle.make,
            'model': vehicle.model,
            'total_trips': total_trips,
            'total_distance_km': round(total_distance, 2),
            'total_hours': round(total_hours, 2),
            'average_trip_distance_km': round(total_distance / total_trips, 2) if total_trips > 0 else 0
        })
    
    return jsonify({
        'period': {
            'start_date': start_dt.isoformat(),
            'end_date': end_dt.isoformat()
        },
        'utilization': utilization_data
    }), 200

@bp.route('/reports/maintenance-cost', methods=['GET'])
@login_required
def get_maintenance_cost_report():
    """Get maintenance cost report"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    vehicle_id = request.args.get('vehicle_id', type=int)
    
    # Parse dates
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'error': 'Invalid start_date format'}), 400
    else:
        start_dt = datetime.utcnow() - timedelta(days=365)  # Default: last year
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'error': 'Invalid end_date format'}), 400
    else:
        end_dt = datetime.utcnow()
    
    query = Maintenance.query.filter(
        Maintenance.service_date >= start_dt,
        Maintenance.service_date <= end_dt
    )
    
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
    
    records = query.all()
    
    total_cost = sum(r.cost or 0 for r in records)
    
    # Group by vehicle
    by_vehicle = {}
    by_service_type = {}
    
    for record in records:
        # By vehicle
        if record.vehicle_id not in by_vehicle:
            by_vehicle[record.vehicle_id] = {
                'vehicle_id': record.vehicle_id,
                'plate_number': record.vehicle.plate_number,
                'make': record.vehicle.make,
                'model': record.vehicle.model,
                'total_cost': 0,
                'service_count': 0
            }
        by_vehicle[record.vehicle_id]['total_cost'] += record.cost or 0
        by_vehicle[record.vehicle_id]['service_count'] += 1
        
        # By service type
        if record.service_type not in by_service_type:
            by_service_type[record.service_type] = {
                'service_type': record.service_type,
                'total_cost': 0,
                'service_count': 0
            }
        by_service_type[record.service_type]['total_cost'] += record.cost or 0
        by_service_type[record.service_type]['service_count'] += 1
    
    return jsonify({
        'period': {
            'start_date': start_dt.isoformat(),
            'end_date': end_dt.isoformat()
        },
        'total_cost': round(total_cost, 2),
        'by_vehicle': list(by_vehicle.values()),
        'by_service_type': list(by_service_type.values())
    }), 200

@bp.route('/reports/activity', methods=['GET'])
@login_required
def get_activity_report():
    """Get vehicle activity report (trips and locations)"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    vehicle_id = request.args.get('vehicle_id', type=int)
    
    # Parse dates
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'error': 'Invalid start_date format'}), 400
    else:
        start_dt = datetime.utcnow() - timedelta(days=7)  # Default: last 7 days
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'error': 'Invalid end_date format'}), 400
    else:
        end_dt = datetime.utcnow()
    
    vehicle_query = Vehicle.query
    
    if vehicle_id:
        vehicle = Vehicle.query.get(vehicle_id)
        if not vehicle:
            return jsonify({'error': 'Vehicle not found'}), 404
        if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
            return jsonify({'error': 'Access denied'}), 403
        vehicle_query = vehicle_query.filter_by(id=vehicle_id)
    elif current_user.role == 'driver':
        vehicle_ids = [v.id for v in Vehicle.query.filter_by(driver_id=current_user.id).all()]
        vehicle_query = vehicle_query.filter(Vehicle.id.in_(vehicle_ids))
    
    vehicles = vehicle_query.all()
    vehicle_ids_list = [v.id for v in vehicles]
    
    # Get trips
    trips = Trip.query.filter(
        Trip.vehicle_id.in_(vehicle_ids_list),
        Trip.start_time >= start_dt,
        Trip.start_time <= end_dt
    ).order_by(Trip.start_time.desc()).all()
    
    # Get location updates
    locations = Location.query.filter(
        Location.vehicle_id.in_(vehicle_ids_list),
        Location.timestamp >= start_dt,
        Location.timestamp <= end_dt
    ).order_by(Location.timestamp.desc()).limit(1000).all()
    
    activity = []
    for vehicle in vehicles:
        vehicle_trips = [t.to_dict() for t in trips if t.vehicle_id == vehicle.id]
        vehicle_locations = [l.to_dict() for l in locations if l.vehicle_id == vehicle.id]
        
        activity.append({
            'vehicle': vehicle.to_dict(),
            'trips': vehicle_trips,
            'location_updates': vehicle_locations,
            'trip_count': len(vehicle_trips),
            'location_update_count': len(vehicle_locations)
        })
    
    return jsonify({
        'period': {
            'start_date': start_dt.isoformat(),
            'end_date': end_dt.isoformat()
        },
        'activity': activity
    }), 200
