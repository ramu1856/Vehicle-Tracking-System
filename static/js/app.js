const API_BASE = '/api';

let currentUser = null;

// Authentication
async function login() {
    const username = document.getElementById('login-username').value;
    const password = document.getElementById('login-password').value;
    
    if (!username || !password) {
        alert('Please enter username and password');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ username, password }),
            credentials: 'include'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentUser = data.user;
            updateUI();
            showDashboard();
        } else {
            alert(data.error || 'Login failed');
        }
    } catch (error) {
        console.error('Login error:', error);
        alert('Login failed. Please try again.');
    }
}

async function logout() {
    try {
        await fetch(`${API_BASE}/auth/logout`, {
            method: 'POST',
            credentials: 'include'
        });
        currentUser = null;
        updateUI();
        document.getElementById('main-content').innerHTML = `
            <div class="welcome">
                <h2>Welcome to Vehicle Tracking System</h2>
                <p>Please login to access the system</p>
            </div>
        `;
    } catch (error) {
        console.error('Logout error:', error);
    }
}

async function checkAuth() {
    try {
        const response = await fetch(`${API_BASE}/auth/me`, {
            credentials: 'include'
        });
        if (response.ok) {
            const data = await response.json();
            currentUser = data;
            updateUI();
        }
    } catch (error) {
        console.error('Auth check error:', error);
    }
}

function updateUI() {
    const loginForm = document.getElementById('login-form');
    const userInfo = document.getElementById('user-info');
    const navMenu = document.getElementById('nav-menu');
    const userName = document.getElementById('user-name');
    
    if (currentUser) {
        loginForm.style.display = 'none';
        userInfo.style.display = 'block';
        navMenu.style.display = 'flex';
        userName.textContent = `${currentUser.full_name || currentUser.username} (${currentUser.role})`;
    } else {
        loginForm.style.display = 'flex';
        userInfo.style.display = 'none';
        navMenu.style.display = 'none';
    }
}

// Dashboard
async function showDashboard() {
    try {
        const [overviewRes, vehiclesRes] = await Promise.all([
            fetch(`${API_BASE}/dashboard/overview`, { credentials: 'include' }),
            fetch(`${API_BASE}/dashboard/vehicles/summary`, { credentials: 'include' })
        ]);
        
        const overview = await overviewRes.json();
        const vehicles = await vehiclesRes.json();
        
        const statusBadges = Object.entries(overview.status_counts).map(([status, count]) => {
            const statusClass = status.replace('_', '-');
            return `
                <div class="stat-card">
                    <h3>${status.charAt(0).toUpperCase() + status.slice(1).replace('_', ' ')}</h3>
                    <div class="value">${count}</div>
                </div>
            `;
        }).join('');
        
        const vehiclesHtml = vehicles.map(v => `
            <tr>
                <td>${v.plate_number}</td>
                <td>${v.make} ${v.model}</td>
                <td><span class="status-badge status-${v.status}">${v.status}</span></td>
                <td>${v.driver_name || 'Unassigned'}</td>
                <td>${v.current_mileage || 0}</td>
                <td>
                    <button class="btn btn-primary" onclick="editVehicle(${v.id})">Edit</button>
                    ${currentUser.role !== 'driver' ? `<button class="btn btn-danger" onclick="deleteVehicle(${v.id})">Delete</button>` : ''}
                </td>
            </tr>
        `).join('');
        
        document.getElementById('main-content').innerHTML = `
            <h2>Dashboard</h2>
            <div class="dashboard-grid">
                <div class="stat-card">
                    <h3>Total Vehicles</h3>
                    <div class="value">${overview.total_vehicles}</div>
                </div>
                ${statusBadges}
                <div class="stat-card">
                    <h3>Active Trips</h3>
                    <div class="value">${overview.active_trips}</div>
                </div>
                <div class="stat-card">
                    <h3>Maintenance Due</h3>
                    <div class="value">${overview.maintenance_due}</div>
                </div>
                <div class="stat-card">
                    <h3>Documents Expiring</h3>
                    <div class="value">${overview.documents_expiring}</div>
                </div>
            </div>
            <h3>Vehicles</h3>
            ${currentUser.role !== 'driver' ? '<button class="btn btn-primary" onclick="showAddVehicle()">Add Vehicle</button>' : ''}
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>Plate Number</th>
                            <th>Make/Model</th>
                            <th>Status</th>
                            <th>Driver</th>
                            <th>Mileage</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${vehiclesHtml}
                    </tbody>
                </table>
            </div>
        `;
    } catch (error) {
        console.error('Dashboard error:', error);
        alert('Error loading dashboard');
    }
}

// Vehicles
async function showVehicles() {
    try {
        const response = await fetch(`${API_BASE}/vehicles`, { credentials: 'include' });
        const vehicles = await response.json();
        
        const vehiclesHtml = vehicles.map(v => `
            <tr>
                <td>${v.plate_number}</td>
                <td>${v.make} ${v.model}</td>
                <td>${v.year || 'N/A'}</td>
                <td>${v.vin || 'N/A'}</td>
                <td><span class="status-badge status-${v.status}">${v.status}</span></td>
                <td>${v.driver_name || 'Unassigned'}</td>
                <td>${v.current_mileage || 0}</td>
                <td>
                    <button class="btn btn-primary" onclick="editVehicle(${v.id})">Edit</button>
                    <button class="btn btn-secondary" onclick="viewVehicleLocations(${v.id})">Locations</button>
                    ${currentUser.role !== 'driver' ? `<button class="btn btn-danger" onclick="deleteVehicle(${v.id})">Delete</button>` : ''}
                </td>
            </tr>
        `).join('');
        
        document.getElementById('main-content').innerHTML = `
            <h2>Vehicles</h2>
            ${currentUser.role !== 'driver' ? '<button class="btn btn-primary" onclick="showAddVehicle()">Add Vehicle</button>' : ''}
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>Plate Number</th>
                            <th>Make/Model</th>
                            <th>Year</th>
                            <th>VIN</th>
                            <th>Status</th>
                            <th>Driver</th>
                            <th>Mileage</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${vehiclesHtml}
                    </tbody>
                </table>
            </div>
        `;
    } catch (error) {
        console.error('Vehicles error:', error);
        alert('Error loading vehicles');
    }
}

// Trips
async function showTrips() {
    try {
        const response = await fetch(`${API_BASE}/trips?limit=50`, { credentials: 'include' });
        const trips = await response.json();
        
        const tripsHtml = trips.map(t => `
            <tr>
                <td>${t.id}</td>
                <td>${t.vehicle_id}</td>
                <td>${new Date(t.start_time).toLocaleString()}</td>
                <td>${t.end_time ? new Date(t.end_time).toLocaleString() : 'Active'}</td>
                <td>${t.distance_km || 'N/A'}</td>
                <td><span class="status-badge status-${t.status}">${t.status}</span></td>
                <td>
                    <button class="btn btn-primary" onclick="viewTrip(${t.id})">View</button>
                    ${t.status === 'active' ? `<button class="btn btn-success" onclick="endTrip(${t.id})">End Trip</button>` : ''}
                </td>
            </tr>
        `).join('');
        
        document.getElementById('main-content').innerHTML = `
            <h2>Trips</h2>
            <button class="btn btn-primary" onclick="showStartTrip()">Start Trip</button>
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Vehicle ID</th>
                            <th>Start Time</th>
                            <th>End Time</th>
                            <th>Distance (km)</th>
                            <th>Status</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${tripsHtml}
                    </tbody>
                </table>
            </div>
        `;
    } catch (error) {
        console.error('Trips error:', error);
        alert('Error loading trips');
    }
}

// Maintenance
async function showMaintenance() {
    try {
        const [recordsRes, dueRes] = await Promise.all([
            fetch(`${API_BASE}/maintenance?limit=50`, { credentials: 'include' }),
            fetch(`${API_BASE}/maintenance/due`, { credentials: 'include' })
        ]);
        
        const records = await recordsRes.json();
        const due = await dueRes.json();
        
        const recordsHtml = records.map(r => `
            <tr>
                <td>${r.service_type}</td>
                <td>${r.vehicle_id}</td>
                <td>${new Date(r.service_date).toLocaleDateString()}</td>
                <td>${r.cost ? '$' + r.cost : 'N/A'}</td>
                <td>${r.provider || 'N/A'}</td>
                <td>${r.next_service_date ? new Date(r.next_service_date).toLocaleDateString() : 'N/A'}</td>
            </tr>
        `).join('');
        
        const dueHtml = due.map(r => `
            <tr>
                <td>${r.service_type}</td>
                <td>${r.vehicle_id}</td>
                <td>${r.next_service_date ? new Date(r.next_service_date).toLocaleDateString() : 'N/A'}</td>
                <td>${r.next_service_mileage || 'N/A'}</td>
            </tr>
        `).join('');
        
        document.getElementById('main-content').innerHTML = `
            <h2>Maintenance</h2>
            <button class="btn btn-primary" onclick="showAddMaintenance()">Add Maintenance Record</button>
            <h3>Maintenance Due</h3>
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>Service Type</th>
                            <th>Vehicle ID</th>
                            <th>Next Service Date</th>
                            <th>Next Service Mileage</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${dueHtml}
                    </tbody>
                </table>
            </div>
            <h3>Maintenance History</h3>
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>Service Type</th>
                            <th>Vehicle ID</th>
                            <th>Service Date</th>
                            <th>Cost</th>
                            <th>Provider</th>
                            <th>Next Service</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${recordsHtml}
                    </tbody>
                </table>
            </div>
        `;
    } catch (error) {
        console.error('Maintenance error:', error);
        alert('Error loading maintenance records');
    }
}

// Documents
async function showDocuments() {
    try {
        const [documentsRes, expiringRes] = await Promise.all([
            fetch(`${API_BASE}/documents?limit=50`, { credentials: 'include' }),
            fetch(`${API_BASE}/documents/expiring?days=30`, { credentials: 'include' })
        ]);
        
        const documents = await documentsRes.json();
        const expiring = await expiringRes.json();
        
        const expiringHtml = expiring.map(d => `
            <tr>
                <td>${d.document_type}</td>
                <td>${d.vehicle_id}</td>
                <td>${new Date(d.expiry_date).toLocaleDateString()}</td>
                <td>${d.document_number || 'N/A'}</td>
            </tr>
        `).join('');
        
        const documentsHtml = documents.map(d => `
            <tr>
                <td>${d.document_type}</td>
                <td>${d.vehicle_id}</td>
                <td>${d.issue_date ? new Date(d.issue_date).toLocaleDateString() : 'N/A'}</td>
                <td>${new Date(d.expiry_date).toLocaleDateString()}</td>
                <td>${d.document_number || 'N/A'}</td>
            </tr>
        `).join('');
        
        document.getElementById('main-content').innerHTML = `
            <h2>Documents</h2>
            <button class="btn btn-primary" onclick="showAddDocument()">Add Document</button>
            <h3>Expiring Documents (Next 30 Days)</h3>
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>Type</th>
                            <th>Vehicle ID</th>
                            <th>Expiry Date</th>
                            <th>Number</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${expiringHtml}
                    </tbody>
                </table>
            </div>
            <h3>All Documents</h3>
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>Type</th>
                            <th>Vehicle ID</th>
                            <th>Issue Date</th>
                            <th>Expiry Date</th>
                            <th>Number</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${documentsHtml}
                    </tbody>
                </table>
            </div>
        `;
    } catch (error) {
        console.error('Documents error:', error);
        alert('Error loading documents');
    }
}

// Reports
async function showReports() {
    try {
        const [utilizationRes, costRes] = await Promise.all([
            fetch(`${API_BASE}/dashboard/reports/utilization`, { credentials: 'include' }),
            fetch(`${API_BASE}/dashboard/reports/maintenance-cost`, { credentials: 'include' })
        ]);
        
        const utilization = await utilizationRes.json();
        const cost = await costRes.json();
        
        const utilizationHtml = utilization.utilization.map(u => `
            <tr>
                <td>${u.plate_number}</td>
                <td>${u.total_trips}</td>
                <td>${u.total_distance_km}</td>
                <td>${u.total_hours}</td>
                <td>${u.average_trip_distance_km}</td>
            </tr>
        `).join('');
        
        document.getElementById('main-content').innerHTML = `
            <h2>Reports</h2>
            <h3>Vehicle Utilization</h3>
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>Vehicle</th>
                            <th>Total Trips</th>
                            <th>Total Distance (km)</th>
                            <th>Total Hours</th>
                            <th>Avg Trip Distance (km)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${utilizationHtml}
                    </tbody>
                </table>
            </div>
            <h3>Maintenance Cost Summary</h3>
            <div class="stat-card">
                <h3>Total Cost</h3>
                <div class="value">$${cost.total_cost}</div>
            </div>
        `;
    } catch (error) {
        console.error('Reports error:', error);
        alert('Error loading reports');
    }
}

// Initialize
checkAuth();
