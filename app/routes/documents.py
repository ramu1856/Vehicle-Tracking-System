from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Document, Vehicle
from datetime import datetime

bp = Blueprint('documents', __name__, url_prefix='/api/documents')

@bp.route('', methods=['GET'])
@login_required
def get_documents():
    """Get all documents with optional filters"""
    vehicle_id = request.args.get('vehicle_id', type=int)
    document_type = request.args.get('document_type')
    limit = request.args.get('limit', type=int, default=100)
    
    query = Document.query
    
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
        # Drivers can only see documents for their assigned vehicles
        vehicle_ids = [v.id for v in Vehicle.query.filter_by(driver_id=current_user.id).all()]
        query = query.filter(Document.vehicle_id.in_(vehicle_ids))
    
    if document_type:
        query = query.filter_by(document_type=document_type)
    
    documents = query.order_by(Document.expiry_date.asc()).limit(limit).all()
    return jsonify([doc.to_dict() for doc in documents]), 200

@bp.route('/expiring', methods=['GET'])
@login_required
def get_expiring_documents():
    """Get documents expiring within specified days (default 30)"""
    days = request.args.get('days', type=int, default=30)
    vehicle_id = request.args.get('vehicle_id', type=int)
    
    query = Document.query
    
    if vehicle_id:
        vehicle = Vehicle.query.get(vehicle_id)
        if not vehicle:
            return jsonify({'error': 'Vehicle not found'}), 404
        if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
            return jsonify({'error': 'Access denied'}), 403
        query = query.filter_by(vehicle_id=vehicle_id)
    elif current_user.role == 'driver':
        vehicle_ids = [v.id for v in Vehicle.query.filter_by(driver_id=current_user.id).all()]
        query = query.filter(Document.vehicle_id.in_(vehicle_ids))
    
    from datetime import timedelta
    expiry_threshold = datetime.utcnow() + timedelta(days=days)
    
    expiring_docs = query.filter(Document.expiry_date <= expiry_threshold)\
        .order_by(Document.expiry_date.asc()).all()
    
    return jsonify([doc.to_dict() for doc in expiring_docs]), 200

@bp.route('/<int:document_id>', methods=['GET'])
@login_required
def get_document(document_id):
    """Get document by ID"""
    doc = Document.query.get_or_404(document_id)
    vehicle = Vehicle.query.get(doc.vehicle_id)
    
    # Drivers can only see their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    return jsonify(doc.to_dict()), 200

@bp.route('', methods=['POST'])
@login_required
def create_document():
    """Create a new document record"""
    data = request.get_json()
    
    if not data or not all(k in data for k in ('vehicle_id', 'document_type', 'expiry_date')):
        return jsonify({'error': 'Missing required fields: vehicle_id, document_type, expiry_date'}), 400
    
    vehicle = Vehicle.query.get_or_404(data['vehicle_id'])
    
    # Drivers can only create documents for their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Permission denied'}), 403
    
    try:
        expiry_date = datetime.fromisoformat(data['expiry_date'].replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        return jsonify({'error': 'Invalid expiry_date format'}), 400
    
    issue_date = None
    if data.get('issue_date'):
        try:
            issue_date = datetime.fromisoformat(data['issue_date'].replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            return jsonify({'error': 'Invalid issue_date format'}), 400
    
    doc = Document(
        vehicle_id=data['vehicle_id'],
        document_type=data['document_type'],
        document_number=data.get('document_number'),
        issue_date=issue_date,
        expiry_date=expiry_date,
        file_path=data.get('file_path'),
        notes=data.get('notes')
    )
    
    try:
        db.session.add(doc)
        db.session.commit()
        return jsonify(doc.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:document_id>', methods=['PUT'])
@login_required
def update_document(document_id):
    """Update document record"""
    doc = Document.query.get_or_404(document_id)
    vehicle = Vehicle.query.get(doc.vehicle_id)
    
    # Drivers can only update their assigned vehicles
    if current_user.role == 'driver' and vehicle.driver_id != current_user.id:
        return jsonify({'error': 'Permission denied'}), 403
    
    data = request.get_json()
    
    if 'document_type' in data:
        doc.document_type = data['document_type']
    if 'document_number' in data:
        doc.document_number = data['document_number']
    if 'issue_date' in data:
        if data['issue_date']:
            try:
                doc.issue_date = datetime.fromisoformat(data['issue_date'].replace('Z', '+00:00'))
            except (ValueError, AttributeError):
                return jsonify({'error': 'Invalid issue_date format'}), 400
        else:
            doc.issue_date = None
    if 'expiry_date' in data:
        try:
            doc.expiry_date = datetime.fromisoformat(data['expiry_date'].replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            return jsonify({'error': 'Invalid expiry_date format'}), 400
    if 'file_path' in data:
        doc.file_path = data['file_path']
    if 'notes' in data:
        doc.notes = data['notes']
    
    doc.updated_at = datetime.utcnow()
    
    try:
        db.session.commit()
        return jsonify(doc.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/<int:document_id>', methods=['DELETE'])
@login_required
def delete_document(document_id):
    """Delete document (admin/manager only)"""
    if current_user.role not in ['admin', 'manager']:
        return jsonify({'error': 'Permission denied'}), 403
    
    doc = Document.query.get_or_404(document_id)
    
    try:
        db.session.delete(doc)
        db.session.commit()
        return jsonify({'message': 'Document deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
