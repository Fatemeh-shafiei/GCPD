# Model Design

## ER
https://1drv.ms/u/c/016509b555fba3d4/IQBHACwobhFSS6zFD0hVXlZfAQvKcvZ3HGjHp7mg8HsnElk?e=ldcPDV

## Models

### User

| Field Name  |Type      |Unique |Default       |
|-------------|----------|-------|--------------|
| username(PK)| string   | ✓     | -            |
| password    | string   | -     | -            |
| email       | string   | ✓     | -            |
| phone       | string   | ✓     | -            |
| national_id | string   | ✓     | -            |
| first_name  | string   | -     | -            |
| last_name   | string   | -     | -            |
| is_active   | boolean  | -     | true         |
| created_at  | datetime | -     | auto_now_add |
| updated_at  | datetime | -     | auto_now     |

#### Relationships:

- Many-to-One to Role: Each user has one main role

#### Sample Data:

```json
{
  "id": 1,
  "username": "jdoe",
  "email": "john.doe@police.gov",
  "phone": "09123456789",
  "national_id": "1234567890",
  "first_name": "John",
  "last_name": "Doe",
  "is_active": true,
  "main_role_id": 3,
  "created_at": "2025-02-18T10:30:00Z",
  "updated_at": "2025-02-18T10:30:00Z"
}
```

### Role

| Field Name  |Type      |Unique |Default       |
|-------------|----------|-------|--------------|
| id(PK)      | integer  | ✓     | Auto         |
| name        | string   | ?     | -            |
| group_i(FK) | integer  | ✓     | -            |
| is_active   | boolean  | -     | true         |
| created_at  | datetime | -     | auto_now_add |
| updated_at  | datetime | -     | auto_now     |

#### Relationships:

- One-to-Many to Role: Each user has one main role
- One-to-One to Django Group: Each role maps to a Group for permission management

#### Initial Roles:

|name	        | description                                          |
|---------------|------------------------------------------------------|
|admin	        | System administrator with full access                |
|chief          | Police chief, handles critical cases                 |
|captain        | Captain, approves cases for court                    |
|sergeant	    | Sergeant, issues warrants, leads interrogations      |
|detective	    | Detective, investigates cases, uses detective board  |
|police_officer | Police officer, patrols and reports crimes           |
|patrol_officer | Patrol officer, similar to police officer            |
|cadet	        | Cadet, screens initial complaints                    |
|judge	        | Judge, conducts trials                               |
|coroner        | Coroner, verifies biological evidence                |

#### Sample Data:

```json
{
  "id": 3,
  "name": "detective",
  "description": "Responsible for case investigation and evidence analysis",
  "group_id": 5,
  "is_active": true,
  "created_at": "2025-02-18T10:30:00Z",
  "updated_at": "2025-02-18T10:30:00Z"
}
```

### Complaint

| Field Name           | Type      | Key  | Nullable | Default   |
|----------------------|-----------|------|----------|-----------|
| id                   | integer   | PK   | No       | Auto      | 
| complainant_ids      | json      | -    | No       | -         |
| text                 | text      | -    | No       | -         |
| crime_level          | integer   | -    | No       | -         |
| location             | string    | -    | No       | -         |
| occurred_at          | datetime  | -    | No       | -         |
| status               | string    | -    | No       | 'pending' |
| review_count         | integer   | -    | No       | 0         | 
| assigned_cadet_id    | integer   | FK   | Yes      | null      |
| assigned_officer_id  | integer   | FK   | Yes      | null      |
| rejection_reasons    | json      | -    | Yes      | null      |
| created_at           | datetime  | -    | No       | now       |
| updated_at           | datetime  | -    | No       | now       | 
| case_id              | integer   | FK   | Yes      | null      | 

#### Status Values

| Status                    | Description                                   | Next Possible Status                    |
|---------------------------|-----------------------------------------------|-----------------------------------------|
| `pending`                 | Waiting for initial review                    | `under_cadet_review`                    |
| `under_cadet_review`      | Being reviewed by cadet | `returned_to_complainant`, `closed`, `under_officer_review`   |
| `returned_to_complainant` | Sent back to complainant for corrections      | `under_cadet_review` (after correction) |
| `under_officer_review`    | Approved by cadet, waiting for officer review | `under_cadet_review`, `case_created`    |
| `case_created`            | Complaint case has been created               | `closed` (final state)                  |
| `closed`                  | Final state (rejected or case created)        | -                                       |

#### Relationships

- **Many-to-One** to `User` (complainant): Each complainant can have multiple complaints
- **Many-to-One** to `User` (assigned_cadet): Each cadet can review multiple complaints
- **Many-to-One** to `User` (assigned_officer): Each officer can review multiple complaints
- **One-to-One** to `ComplaintCase`: When finally approved, a complaint case is created from this complaint

#### Sample Data:
```json
{
  "id": 101,
  "complainant_ids": [5],
  "text": "My wallet was stolen at the mall",
  "crime_level": 2,
  "location": "Grand Mall, 2nd floor",
  "occurred_at": "2025-02-18T14:30:00Z",
  "status": "under_cadet_review",
  "review_count": 1,
  "assigned_cadet_id": 12,
  "assigned_officer_id": null,
  "rejection_reasons": null,
  "created_at": "2025-02-18T15:45:00Z",
  "updated_at": "2025-02-18T15:45:00Z"
}
```