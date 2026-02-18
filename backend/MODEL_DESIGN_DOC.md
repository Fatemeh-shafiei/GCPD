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