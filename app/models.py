from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(UserMixin, db.Model):
    """User model for authentication and role management"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='driver')  # admin, manager, driver
    full_name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    vehicles = db.relationship('Vehicle', backref='assigned_driver', lazy=True, foreign_keys='Vehicle.driver_id')
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check password against hash"""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Vehicle(db.Model):
    """Vehicle model"""
    __tablename__ = 'vehicles'
    
    id = db.Column(db.Integer, primary_key=True)
    plate_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    make = db.Column(db.String(50), nullable=False)
    model = db.Column(db.String(50), nullable=False)
    year = db.Column(db.Integer)
    vin = db.Column(db.String(17), unique=True, index=True)
    color = db.Column(db.String(30))
    status = db.Column(db.String(20), nullable=False, default='active')  # active, idle, maintenance, out_of_service
    driver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    current_mileage = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    locations = db.relationship('Location', backref='vehicle', lazy=True, cascade='all, delete-orphan')
    trips = db.relationship('Trip', backref='vehicle', lazy=True, cascade='all, delete-orphan')
    maintenance_records = db.relationship('Maintenance', backref='vehicle', lazy=True, cascade='all, delete-orphan')
    documents = db.relationship('Document', backref='vehicle', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convert vehicle to dictionary"""
        return {
            'id': self.id,
            'plate_number': self.plate_number,
            'make': self.make,
            'model': self.model,
            'year': self.year,
            'vin': self.vin,
            'color': self.color,
            'status': self.status,
            'driver_id': self.driver_id,
            'driver_name': self.assigned_driver.full_name if self.assigned_driver else None,
            'current_mileage': self.current_mileage,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Vehicle {self.plate_number}>'

class Location(db.Model):
    """Location tracking model"""
    __tablename__ = 'locations'
    
    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False, index=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    address = db.Column(db.String(255))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    notes = db.Column(db.Text)
    
    def to_dict(self):
        """Convert location to dictionary"""
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'address': self.address,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'notes': self.notes
        }
    
    def __repr__(self):
        return f'<Location {self.id} - Vehicle {self.vehicle_id}>'

class Trip(db.Model):
    """Trip log model"""
    __tablename__ = 'trips'
    
    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False, index=True)
    start_location_id = db.Column(db.Integer, db.ForeignKey('locations.id'), nullable=True)
    end_location_id = db.Column(db.Integer, db.ForeignKey('locations.id'), nullable=True)
    start_time = db.Column(db.DateTime, nullable=False, index=True)
    end_time = db.Column(db.DateTime)
    distance_km = db.Column(db.Float)
    start_mileage = db.Column(db.Integer)
    end_mileage = db.Column(db.Integer)
    notes = db.Column(db.Text)
    status = db.Column(db.String(20), default='active')  # active, completed, cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert trip to dictionary"""
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'start_location_id': self.start_location_id,
            'end_location_id': self.end_location_id,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'distance_km': self.distance_km,
            'start_mileage': self.start_mileage,
            'end_mileage': self.end_mileage,
            'notes': self.notes,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<Trip {self.id} - Vehicle {self.vehicle_id}>'

class Maintenance(db.Model):
    """Maintenance record model"""
    __tablename__ = 'maintenance'
    
    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False, index=True)
    service_type = db.Column(db.String(100), nullable=False)  # oil_change, tire_rotation, inspection, etc.
    service_date = db.Column(db.DateTime, nullable=False, index=True)
    mileage_at_service = db.Column(db.Integer)
    cost = db.Column(db.Float)
    provider = db.Column(db.String(100))
    next_service_date = db.Column(db.DateTime, index=True)
    next_service_mileage = db.Column(db.Integer)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert maintenance to dictionary"""
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'service_type': self.service_type,
            'service_date': self.service_date.isoformat() if self.service_date else None,
            'mileage_at_service': self.mileage_at_service,
            'cost': self.cost,
            'provider': self.provider,
            'next_service_date': self.next_service_date.isoformat() if self.next_service_date else None,
            'next_service_mileage': self.next_service_mileage,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<Maintenance {self.id} - Vehicle {self.vehicle_id}>'

class Document(db.Model):
    """Document expiry tracking model"""
    __tablename__ = 'documents'
    
    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=False, index=True)
    document_type = db.Column(db.String(50), nullable=False)  # insurance, registration, license, etc.
    document_number = db.Column(db.String(100))
    issue_date = db.Column(db.DateTime)
    expiry_date = db.Column(db.DateTime, nullable=False, index=True)
    file_path = db.Column(db.String(255))  # Path to uploaded file if any
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert document to dictionary"""
        return {
            'id': self.id,
            'vehicle_id': self.vehicle_id,
            'document_type': self.document_type,
            'document_number': self.document_number,
            'issue_date': self.issue_date.isoformat() if self.issue_date else None,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'file_path': self.file_path,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Document {self.id} - Vehicle {self.vehicle_id}>'
