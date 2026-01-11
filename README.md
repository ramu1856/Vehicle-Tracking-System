# Vehicle Tracking System

A comprehensive Python-based web application for tracking vehicles, managing fleet operations, and maintaining vehicle records. Built with Flask, SQLAlchemy, and a RESTful API architecture.

## Features

### Core Functionality

1. **Vehicle Management**
   - Add, edit, and delete vehicles
   - Assign drivers to vehicles
   - Track vehicle status (Active, Idle, Maintenance, Out of Service)
   - Store vehicle details (plate number, make/model, VIN, mileage, etc.)

2. **Location Tracking**
   - Update vehicle location (manual input or API integration ready)
   - View latest location for each vehicle
   - Store and view location history
   - Filter by date range

3. **Trip Logs**
   - Start and end trips
   - Track trip distance, mileage, and timestamps
   - Store trip notes and locations
   - View trip history

4. **Maintenance & Documents**
   - Schedule maintenance reminders (date or mileage based)
   - Track service history and costs
   - Document expiry reminders (insurance, registration, etc.)
   - Store document details and expiry dates

5. **Dashboard & Reports**
   - Vehicle status overview
   - Utilization summary reports
   - Maintenance cost reports
   - Trip history reports
   - Expiry reminders

### User Roles

- **Admin**: Full access to all features
- **Manager**: Can manage vehicles, trips, maintenance, and documents
- **Driver**: Limited access to view assigned vehicles, start/end trips, and update locations

## Technology Stack

- **Backend**: Flask 3.0
- **Database**: SQLite (can be upgraded to PostgreSQL)
- **ORM**: SQLAlchemy
- **Authentication**: Flask-Login
- **API**: RESTful endpoints
- **Frontend**: HTML, CSS, JavaScript

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Setup Steps

1. **Clone or download the project**

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables** (optional)
   Create a `.env` file in the project root:
   ```
   SECRET_KEY=your-secret-key-here
   DATABASE_URL=sqlite:///vehicle_tracking.db
   ```
   If you don't create a `.env` file, default values will be used.

5. **Run the application**
   ```bash
   python run.py
   ```

6. **Access the application**
   Open your browser and navigate to: `http://localhost:5000`

### Default Login Credentials

After first run, a default admin user is created:
- **Username**: `admin`
- **Password**: `admin123`

**⚠️ Important**: Change the default password in production!

## Project Structure

```
Vehicle Tracking System/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── models.py            # Database models
│   ├── routes/              # API routes
│   │   ├── __init__.py
│   │   ├── auth.py          # Authentication endpoints
│   │   ├── vehicles.py      # Vehicle management
│   │   ├── locations.py     # Location tracking
│   │   ├── trips.py         # Trip management
│   │   ├── maintenance.py   # Maintenance records
│   │   ├── documents.py     # Document management
│   │   ├── dashboard.py     # Dashboard & reports
│   │   └── index.py         # Home page route
│   └── templates/
│       └── index.html       # Frontend template
├── static/
│   ├── css/
│   │   └── style.css        # Stylesheet
│   └── js/
│       └── app.js           # Frontend JavaScript
├── config.py                # Configuration
├── requirements.txt         # Python dependencies
├── run.py                   # Application entry point
└── README.md                # This file
```

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login
- `POST /api/auth/logout` - Logout
- `GET /api/auth/me` - Get current user info

### Vehicles
- `GET /api/vehicles` - Get all vehicles (with filters)
- `GET /api/vehicles/<id>` - Get vehicle by ID
- `POST /api/vehicles` - Create vehicle
- `PUT /api/vehicles/<id>` - Update vehicle
- `DELETE /api/vehicles/<id>` - Delete vehicle
- `PATCH /api/vehicles/<id>/status` - Update vehicle status

### Locations
- `GET /api/locations/vehicle/<id>/latest` - Get latest location
- `GET /api/locations/vehicle/<id>` - Get location history
- `POST /api/locations/vehicle/<id>` - Update location
- `GET /api/locations/<id>` - Get location by ID
- `DELETE /api/locations/<id>` - Delete location

### Trips
- `GET /api/trips` - Get all trips (with filters)
- `GET /api/trips/<id>` - Get trip by ID
- `POST /api/trips` - Start trip
- `POST /api/trips/<id>/end` - End trip
- `PUT /api/trips/<id>` - Update trip
- `DELETE /api/trips/<id>` - Delete trip

### Maintenance
- `GET /api/maintenance` - Get maintenance records
- `GET /api/maintenance/due` - Get maintenance due
- `GET /api/maintenance/<id>` - Get record by ID
- `POST /api/maintenance` - Create record
- `PUT /api/maintenance/<id>` - Update record
- `DELETE /api/maintenance/<id>` - Delete record

### Documents
- `GET /api/documents` - Get all documents
- `GET /api/documents/expiring` - Get expiring documents
- `GET /api/documents/<id>` - Get document by ID
- `POST /api/documents` - Create document
- `PUT /api/documents/<id>` - Update document
- `DELETE /api/documents/<id>` - Delete document

### Dashboard
- `GET /api/dashboard/overview` - Get dashboard overview
- `GET /api/dashboard/vehicles/summary` - Get vehicles summary
- `GET /api/dashboard/reports/utilization` - Get utilization report
- `GET /api/dashboard/reports/maintenance-cost` - Get cost report
- `GET /api/dashboard/reports/activity` - Get activity report

## Database Schema

The application uses the following main models:

- **User**: User accounts with roles (admin, manager, driver)
- **Vehicle**: Vehicle information and status
- **Location**: Location tracking records
- **Trip**: Trip logs with start/end times and locations
- **Maintenance**: Maintenance service records
- **Document**: Document expiry tracking

## Usage Examples

### Creating a Vehicle (via API)

```bash
curl -X POST http://localhost:5000/api/vehicles \
  -H "Content-Type: application/json" \
  -d '{
    "plate_number": "ABC-123",
    "make": "Toyota",
    "model": "Camry",
    "year": 2020,
    "vin": "4T1BF1FK5EU123456",
    "status": "active",
    "current_mileage": 50000
  }'
```

### Starting a Trip

```bash
curl -X POST http://localhost:5000/api/trips \
  -H "Content-Type: application/json" \
  -d '{
    "vehicle_id": 1,
    "start_time": "2024-01-15T10:00:00",
    "start_latitude": 40.7128,
    "start_longitude": -74.0060,
    "start_mileage": 50000
  }'
```

### Adding Maintenance Record

```bash
curl -X POST http://localhost:5000/api/maintenance \
  -H "Content-Type: application/json" \
  -d '{
    "vehicle_id": 1,
    "service_type": "oil_change",
    "service_date": "2024-01-15T10:00:00",
    "mileage_at_service": 50000,
    "cost": 50.00,
    "next_service_date": "2024-04-15T10:00:00",
    "next_service_mileage": 53000
  }'
```

## Development

### Running in Development Mode

The application runs in debug mode by default when using `run.py`. For production, set `debug=False` and use a production WSGI server like Gunicorn.

### Database Migration

Currently, the database is created automatically on first run. For production use, consider using Flask-Migrate for database migrations.

### Upgrading to PostgreSQL

To use PostgreSQL instead of SQLite, update the `DATABASE_URL` in your `.env` file:

```
DATABASE_URL=postgresql://user:password@localhost/vehicle_tracking
```

Make sure to install the PostgreSQL driver:
```bash
pip install psycopg2-binary
```

## Security Considerations

1. **Change default credentials**: Always change the default admin password
2. **Use environment variables**: Store sensitive keys in `.env` file (never commit to version control)
3. **Production secret key**: Use a strong, randomly generated secret key in production
4. **HTTPS**: Use HTTPS in production
5. **Input validation**: The API includes basic validation, but add more validation for production use
6. **File uploads**: The document file_path field is for reference only. Implement proper file upload handling if needed

## Future Enhancements

- GPS device integration
- Real-time location updates
- Mobile app integration
- Email notifications for maintenance due and document expiry
- File upload for documents
- Advanced analytics and visualization
- Export reports to PDF/Excel
- Multi-tenant support

## License

This project is provided as-is for educational and demonstration purposes.

## Support

For issues or questions, please check the code comments and API documentation in the source files.

## Contributing

This is a learning/demonstration project. Feel free to fork and modify as needed for your use case.
