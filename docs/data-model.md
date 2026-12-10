# Data model

The application stores its data in SQLite through Flask-SQLAlchemy. The tables
are defined in `app/models.py`. GitHub draws the diagram below automatically.

```mermaid
erDiagram
    USER ||--o{ BOOKING : makes
    USER ||--o{ FAULT_REPORT : reports
    USER |o--o{ MAINTENANCE_TASK : "is assigned"
    EQUIPMENT ||--o{ BOOKING : "is booked in"
    EQUIPMENT ||--o{ FAULT_REPORT : has
    EQUIPMENT ||--o{ MAINTENANCE_TASK : needs
    USER |o--o{ AUDIT_EVENT : "is recorded in"

    USER {
        int id PK
        string name
        string email UK
        string password_hash
        string role
        datetime created_at
        int failed_logins
        datetime locked_until
    }
    EQUIPMENT {
        int id PK
        string asset_tag UK
        string name
        text description
        string location
        string status
        datetime created_at
        datetime updated_at
    }
    BOOKING {
        int id PK
        int equipment_id FK
        int user_id FK
        datetime start_time
        datetime end_time
        string purpose
        string status
        datetime created_at
    }
    FAULT_REPORT {
        int id PK
        int equipment_id FK
        int reported_by_id FK
        string title
        text description
        string severity
        string status
        datetime created_at
        datetime resolved_at
    }
    MAINTENANCE_TASK {
        int id PK
        int equipment_id FK
        int technician_id FK
        string description
        date due_date
        string status
        datetime completed_at
        datetime created_at
    }
    AUDIT_EVENT {
        int id PK
        datetime created_at
        int user_id FK
        string action
        string details
    }
```

## Allowed values

| Field | Values |
|---|---|
| User role | admin, technician, staff |
| Equipment status | available, booked, under_maintenance, out_of_service |
| Booking status | active, cancelled |
| Fault severity | low, medium, high, critical |
| Fault status | open, in_progress, resolved |
| Maintenance status | scheduled, in_progress, completed, cancelled |

## Notes

- Passwords are stored only as salted hashes (`User.set_password`), never as plain text.
- Deleting a piece of equipment also deletes its bookings, fault reports and
  maintenance tasks (`cascade="all, delete-orphan"`).
- A maintenance task with no technician (`technician_id` empty) is unassigned.
- Sample data (`flask --app app seed`) is synthetic and uses dates relative to
  today, so there is always an upcoming booking and an overdue maintenance task.
