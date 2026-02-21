# Database Models Documentation

## Apps and Models

| App | Models |
|-----|--------|
| **accounts** | User, Role |
| **complaints** | Complaint |
| **cases** | Case (abstract), ComplaintCase, CrimeSceneCase, Suspect |
| **evidence** | Evidence (abstract), Testimony, Biological, Vehicle, Identification, OtherEvidence |
| **detective_board** | DetectiveBoard, BoardItem, BoardConnection |
| **interrogations** | Interrogation |
| **trials** | Trial, Defendant, Verdict |
| **rewards** | Report, Reward |
| **payments** | Payment |
| **core** | (constants, utils, permissions) |

## Model Relationships

### User Relationships
- **Many-to-One** to `Role`: Each user has one main role
- **One-to-Many** to `Complaint` (as complainant): Each user can file multiple complaints
- **One-to-Many** to `Complaint` (as assigned_cadet): Each cadet can review multiple complaints
- **One-to-Many** to `Complaint` (as assigned_officer): Each officer can review multiple complaints
- **One-to-Many** to `ComplaintCase` (as complainant): Each user can be complainant in multiple cases
- **One-to-Many** to `ComplaintCase` (as assigned_cadet): Each cadet can handle multiple cases
- **One-to-Many** to `ComplaintCase` (as assigned_officer): Each officer can handle multiple cases
- **One-to-Many** to `CrimeSceneCase` (as reporting_officer): Each officer can report multiple crime scenes
- **One-to-Many** to `Evidence` (as recorded_by): Each user can record multiple evidence
- **One-to-Many** to `Evidence` (as verified_by): Each user can verify multiple evidence
- **One-to-Many** to `Testimony` (as witness): Each user can give multiple testimonies
- **One-to-Many** to `Biological` (as database_match): Each user can be matched in multiple biological evidence
- **One-to-Many** to `Identification` (as owner): Each user can own multiple ID documents
- **One-to-Many** to `DetectiveBoard` (as detective): Each detective can have multiple boards
- **One-to-Many** to `Interrogation` (as suspect): Each user can be interrogated multiple times
- **One-to-Many** to `Interrogation` (as interrogator): Each officer can conduct multiple interrogations
- **One-to-Many** to `Trial` (as judge): Each judge can preside over multiple trials
- **One-to-Many** to `Report` (as informant): Each user can submit multiple reports
- **One-to-Many** to `Report` (as reviewer): Each officer can review multiple reports
- **One-to-Many** to `Suspect`: Each user can be a suspect in multiple cases

### Role Relationships
- **One-to-Many** to `User`: Each role can be assigned to multiple users
- **One-to-One** to Django `Group`: Each role maps to a Group for permission management

### Complaint Relationships
- **Many-to-Many** to `User` (complainant): Each complaint can have multiple complainants
- **Many-to-One** to `User` (assigned_cadet): Each complaint is reviewed by one cadet
- **Many-to-One** to `User` (assigned_officer): Each complaint is reviewed by one officer
- **One-to-One** to `ComplaintCase`: Each approved complaint creates one complaint case

### Case (Abstract) Relationships
- **Many-to-Many** to `User` (complainant): Each case can have multiple complainants
- **Many-to-One** to `User` (detective): Each case has one detective assigned
- **Many-to-One** to `User` (sergeant): Each case has one sergeant assigned
- **Many-to-One** to `User` (captain): Each case has one captain assigned
- **One-to-Many** to `Evidence`: Each case can have multiple evidence
- **One-to-One** to `DetectiveBoard`: Each case has one detective board
- **One-to-Many** to `Suspect`: Each case can have multiple suspects
- **One-to-Many** to `Interrogation`: Each case can have multiple interrogations
- **One-to-One** to `Trial`: Each case has one trial

### ComplaintCase Relationships (inherits from Case)
- **One-to-One** to `Complaint`: Each complaint case links to one original complaint
- **One-to-Many** to `Interrogation`: Each case can have multiple interrogations
- **One-to-One** to `Trial`: Each case has one trial

### CrimeSceneCase Relationships (inherits from Case)
- **Many-to-One** to `User` (reporting_officer): Each crime scene case has one reporting officer
- **One-to-Many** to `Interrogation`: Each case can have multiple interrogations
- **One-to-One** to `Trial`: Each case has one trial

### Evidence (Abstract) Relationships
- **Many-to-One** to `Case`: Each evidence belongs to one case
- **Many-to-One** to `User` (recorded_by): Each evidence is recorded by one user
- **One-to-One** to specific evidence type table

### Testimony Relationships (inherits from Evidence)
- **One-to-One** to `Evidence`
- **Many-to-One** to `User` (witness): Each testimony has one witness

### Biological Relationships (inherits from Evidence)
- **One-to-One** to `Evidence`
- **Many-to-One** to `User` (database_match): Each biological evidence can match one user
- **Many-to-One** to `User` (coroner): Each biological evidence is verified by one coroner

### Vehicle Relationships (inherits from Evidence)
- **One-to-One** to `Evidence`

### Identification Relationships (inherits from Evidence)
- **One-to-One** to `Evidence`
- **Many-to-One** to `User` (owner): Each ID document belongs to one user

### OtherEvidence Relationships (inherits from Evidence)
- **One-to-One** to `Evidence`

### DetectiveBoard Relationships
- **One-to-One** to `Case`: Each board belongs to one case
- **One-to-Many** to `BoardItem`: Each board can have multiple items

### BoardItem Relationships
- **Many-to-One** to `DetectiveBoard`: Each item belongs to one board
- **Many-to-One** to `Evidence` (optional): Each item can represent one evidence
- **One-to-Many** to `BoardConnection` (as source): Each item can have multiple outgoing connections
- **One-to-Many** to `BoardConnection` (as target): Each item can have multiple incoming connections

### BoardConnection Relationships
- **Many-to-One** to `BoardItem` (from_item): Each connection has a source item
- **Many-to-One** to `BoardItem` (to_item): Each connection has a target item

### Suspect Relationships
- **Many-to-One** to `Case`: Each suspect belongs to one case
- **Many-to-One** to `User`: Each suspect is one user
- **One-to-Many** to `Interrogation`: Each suspect can have multiple interrogations
- **One-to-Many** to `Defendant`: Each suspect can be defendant in multiple trials

### Interrogation Relationships
- **Many-to-One** to `Case`: Each interrogation belongs to one case
- **Many-to-One** to `Suspect`: Each interrogation involves one suspect
- **Many-to-One** to `User` (interrogator): Each interrogation has interrogators (sergeant/detective)

### Trial Relationships
- **One-to-One** to `Case`: Each trial belongs to one case
- **Many-to-One** to `User` (judge): Each trial has one judge
- **One-to-Many** to `Defendant`: Each trial can have multiple defendants

### Defendant Relationships
- **Many-to-One** to `Trial`: Each defendant belongs to one trial
- **Many-to-One** to `Suspect`: Each defendant is one suspect
- **One-to-One** to `Verdict`: Each defendant has one verdict

### Verdict Relationships
- **One-to-One** to `Defendant`: Each verdict belongs to one defendant

### Report Relationships
- **Many-to-One** to `User` (informant): Each report has one informant
- **Many-to-One** to `User` (reviewer): Each report is reviewed by one officer
- **Many-to-One** to `Suspect` (optional): Each report can be about one suspect
- **Many-to-One** to `Case` (optional): Each report can be about one case
- **One-to-One** to `Reward`: Each approved report generates one reward

### Reward Relationships
- **One-to-One** to `Report`: Each reward comes from one report
- **One-to-One** to `Payment`: Each reward has one payment

### Payment Relationships
- **One-to-One** to `Reward` (if payment_type='reward')
- **One-to-One** to other models (bail, fine) via polymorphic relationship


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
| role_id(FK) | integer  | -     | -            |

#### Relationships:
- **Many-to-One** to `Role`: Each user has one main role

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
  "updated_at": "2025-02-18T10:30:00Z",
  "role_id": 1
}
```

---

### Role

| Field Name  |Type      |Unique |Default       |
|-------------|----------|-------|--------------|
| id(PK)      | integer  | ✓     | Auto         |
| name        | string   | ✓     | -            |
| group_id(FK)| integer  | ✓     | -            |
| is_active   | boolean  | -     | true         |
| created_at  | datetime | -     | auto_now_add |
| updated_at  | datetime | -     | auto_now     |

#### Relationships:
- **One-to-Many** to `User`: Each user has one main role
- **One-to-One** to Django `Group`: Each role maps to a Group for permission management

#### Initial Roles:
| name            | description                                          |
|-----------------|------------------------------------------------------|
| admin           | System administrator with full access                |
| chief           | Police chief, handles critical cases                 |
| captain         | Captain, approves cases for court                    |
| sergeant        | Sergeant, issues warrants, leads interrogations      |
| detective       | Detective, investigates cases, uses detective board  |
| police_officer  | Police officer, patrols and reports crimes           |
| patrol_officer  | Patrol officer, similar to police officer            |
| cadet           | Cadet, screens initial complaints                    |
| judge           | Judge, conducts trials                               |
| coroner         | Coroner, verifies biological evidence                |
| default         | -                                                    |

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

---

### Complaint

| Field Name           | Type      | Key  | Nullable | Default   | Description |
|----------------------|-----------|------|----------|-----------|-------------|
| id                   | integer   | PK   | No       | Auto      | Unique identifier |
| complainant_ids      | many2many | -    | No       | -         | complainant User IDs |
| text                 | text      | -    | No       | -         | Complaint description |
| crime_level          | integer   | -    | Yes      | -         | Estimated crime level by complainant (1-4) (by cadat) |
| location             | string    | -    | No       | -         | Incident location from complainant |
| occurred_at          | datetime  | -    | No       | -         | Incident datetime from complainant |
| status               | string    | -    | No       | 'pending' | Current status |
| review_count         | integer   | -    | No       | 0         | Number of reviews (max 3) |
| assigned_cadet_id    | integer   | FK   | Yes      | null      | → User.id (cadet reviewing the complaint) |
| assigned_officer_id  | integer   | FK   | Yes      | null      | → User.id (officer reviewing the complaint) |
| rejection_reasons    | array     | -    | Yes      | null      | Array of rejection reasons |
| created_at           | datetime  | -    | No       | now       | Creation timestamp |
| updated_at           | datetime  | -    | No       | now       | Last update timestamp |

#### Status Values:

| Status                    | Description                                   | Next Possible Status                    |
|---------------------------|-----------------------------------------------|-----------------------------------------|
| `pending`                 | Waiting for initial review                    | `under_cadet_review`                    |
| `under_cadet_review`      | Being reviewed by cadet                       | `returned_to_complainant`, `closed`, `under_officer_review` |
| `returned_to_complainant` | Sent back to complainant for corrections      | `under_cadet_review` (after correction) |
| `under_officer_review`    | Approved by cadet, waiting for officer review | `under_cadet_review`, `case_created`    |
| `case_created`            | Complaint case has been created               | `closed` (final state)                  |
| `closed`                  | Final state (rejected or case created)        | -                                       | <!-- Can remove->


#### Relationships:
- **Many-to-Many** to `User` (complainant): Each complainant can have multiple complaints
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
  "updated_at": "2025-02-18T15:45:00Z",
}
```

---

### Case (Abstract Base Class)

| Field Name      | Type      | Key  | Nullable | Default        | Description |
|-----------------|-----------|------|----------|----------------|-------------|
| id              | integer   | PK   | No       | Auto           | Unique identifier |
| title           | string    | -    | No       | -              | Case title |
| description     | text      | -    | Yes      | -              | Full description |
| crime_level     | integer   | -    | No       | 1              | 1:Minor, 2:Medium, 3:Major, 4:Critical | \\؟
| status          | string    | -    | No       |'investigation' | investigation/resolved/closed |  \\ check
| location        | string    | -    | No       | -              | Incident location |
| occurred_at     | datetime  | -    | No       | -              | Incident datetime |
| created_at      | datetime  | -    | No       | now            | Creation timestamp |
| updated_at      | datetime  | -    | No       | now            | Last update timestamp |
| detective       | integer   | FK   | Yes      | captan assign  | - |
| board detective | integer   | FK   | Yes      | null           | - |
| sergent         | integer   | FK   | Yes      | captan assign  | - |
| captan          | integer   | FK   | No       | random assign  | - |
| resolved_at     | datetime  | -    | Yes      | null           | Resolution timestamp |
| complainant_ids | many2many | FK   | No       | -              | Array of complainant User IDs |

**Note:** This model is `abstract = True`. It doesn't create a table in the database.

#### Relationships:
- **Many-to-Many** to `User` (complainant): Each complainant can have multiple complaints
- **One-to-One** to `User`: detective
- **One-to-Many** to `Evidence`: Evidence linked to the case.
- **One-to-One** to `DetectiveBoard`: The case's detective board.
- **One-to-One** to `User`: sergent
- **One-to-One** to `User`: captan.
- **One-to-Many** to `Suspect`: Each case can have multiple suspects

---

### ComplaintCase (inherits from Case)

| Field Name            | Type      | Key  | Nullable | Default   | Description |
|-----------------------|-----------|------|----------|-----------|-------------|
| id                    | integer   | PK   | No       | Auto      | Same as Case.id |
| complaint_id          | integer   | FK   | No       | -         | → Complaint.id (Link to original complaint) |

#### Relationships:
- **One-to-Many** to `Interrogation`: Interrogations conducted for the case.
- **One-to-One** to `Trial`: The case's trial.

---

### CrimeSceneCase (inherits from Case)

| Field Name            | Type      | Key  | Nullable | Default   | Description |
|-----------------------|-----------|------|----------|-----------|-------------|
| id                    | integer   | PK   | No       | Auto      | Same as Case.id |
| reporting_officer_id  | integer   | FK   | No       | -         | → User.id (Officer who reported) |
| witnesses             | json      | -    | Yes      | []        | List of local witnesses: `[{"name": "...", "phone": "...", "national_id": "..."}]` |  \\check

#### Relationships:
- **Many-to-One** to `User` (reporting_officer)
- **One-to-Many** to `Interrogation`
- **One-to-One** to `Trial`

#### Sample Data:
```json
{
  "id": 202,
  "title": "Bank Robbery on Elm Street",
  "description": "Three masked individuals robbed the bank",
  "crime_level": 3,
  "status": "investigation",
  "location": "123 Elm Street, Downtown",
  "occurred_at": "2025-02-15T14:30:00Z",
  "created_by_id": 7,
  "created_at": "2025-02-15T15:45:00Z",
  "updated_at": "2025-02-16T09:20:00Z",
  "resolved_at": null,
  "reporting_officer_id": 7,
  "witnesses": [
    {"name": "Jane Smith", "phone": "09121234567", "national_id": "1234567891"}
  ],
  "initial_evidence": "Security camera footage, shell casings"
}
```

---

### Evidence (Base Model)

| Field Name      | Type      | Key  | Nullable | Default   | Description |
|-----------------|-----------|------|----------|-----------|-------------|
| id              | integer   | PK   | No       | Auto      | Unique identifier |
| case_id         | integer   | FK   | No       | -         | → Case.id |
| title           | string    | -    | No       | -         | Evidence title |
| description     | text      | -    | Yes      | -         | Description |
| evidence_type   | string    | -    | No       | -         | `testimony` / `biological` / `vehicle` / `identification` / `other` | \\ check
| recorded_by_id  | integer   | FK   | No       | -         | → User.id |
| created_at      | datetime  | -    | No       | now       | Creation timestamp |
| updated_at      | datetime  | -    | No       | now       | Last update timestamp |

**Note:** This model is `abstract = True`. It doesn't create a table in the database.

#### Relationships:
- **Many-to-One** to `Case`
- **Many-to-One** to `User` (recorded_by, verified_by)
- **One-to-One** to specific evidence type table

---

### Testimony (inherits from Evidence)

| Field Name      | Type      | Key  | Nullable | Default   | Description |
|-----------------|-----------|------|----------|-----------|-------------|
| id              | integer   | PK   | No       | Auto      | Same as Evidence.id |
| witness_id      | integer   | FK   | No       | -         | → User.id (Witness User) |
| transcript      | text      | -    | No       | -         | Testimony transcript |
| media_files     | json      | -    | Yes      | []        | List of media files: `[{"type": "image", "url": "..."}]` |

#### Relationships:
- **One-to-One** to `Evidence`
- **Many-to-One** to `User` (witness)

---

### Biological (inherits from Evidence)

| Field Name         | Type      | Key  | Nullable | Default   | Description |
|--------------------|-----------|------|----------|-----------|-------------|
| id                 | integer   | PK   | No       | Auto      | Same as Evidence.id |
| sample_type        | string    | -    | No       | -         | `blood` / `hair` / `fingerprint` / `dna` / `other` |
| images             | json      | -    | Yes      | []        | List of image URLs |
| dna_result         | text      | -    | Yes      | -         | DNA analysis result |
| database_match_id  | integer   | FK   | Yes      | null      | → User.id (Matched person) |
| corenary           | integer   | FK   | Yes      | null      | → User.id |

#### Relationships:
- **One-to-One** to `Evidence`
- **Many-to-One** to `User` (database_match)

---

### Vehicle (inherits from Evidence)

| Field Name      | Type      | Key  | Nullable | Default   | Description |
|-----------------|-----------|------|----------|-----------|-------------|
| id              | integer   | PK   | No       | Auto      | Same as Evidence.id |
| number          | string    | -    | Yes      | -         | License or Chassis|
| is_licecse      | bool      | -    | No       | -         | - |
| model           | string    | -    | Yes      | -         | Vehicle model |
| color           | string    | -    | Yes      | -         | Vehicle color |
| images          | json      | -    | Yes      | []        | List of image URLs |

---

### Identification (inherits from Evidence)

| Field Name      | Type      | Key  | Nullable | Default   | Description |
|-----------------|-----------|------|----------|-----------|-------------|
| id              | integer   | PK   | No       | Auto      | Same as Evidence.id |
| owner_id        | integer   | FK   | No       | -         | → User.id (Document owner) | \\ name ?
| document_type   | string    | -    | No       | -         | `national_id` / `passport` / `driver_license` |
| key_values      | json      | -    | Yes      | {}        | Key-value pairs of document fields |

#### Relationships:
- **One-to-One** to `Evidence`
- **Many-to-One** to `User` (owner)

---

### OtherEvidence (inherits from Evidence)

| Field Name      | Type      | Key  | Nullable | Default   | Description |
|-----------------|-----------|------|----------|-----------|-------------|
| id              | integer   | PK   | No       | Auto      | Same as Evidence.id |
| files           | json      | -    | Yes      | []        | List of file URLs |

---

### DetectiveBoard

| Field Name      | Type      | Key  | Nullable | Default   | Description |
|-----------------|-----------|------|----------|-----------|-------------|
| id              | integer   | PK   | No       | Auto      | Unique identifier |
| case_id         | integer   | FK   | No       | -         | → Case.id (Unique) |
| created_at      | datetime  | -    | No       | now       | Creation timestamp |
| updated_at      | datetime  | -    | No       | now       | Last update timestamp |

#### Relationships:
- **One-to-One** to `Case`
- **One-to-Many** to `BoardItem`

---

### BoardItem

| Field Name      | Type      | Key  | Nullable | Default   | Description |
|-----------------|-----------|------|----------|-----------|-------------|
| id              | integer   | PK   | No       | Auto      | Unique identifier |
| board_id        | integer   | FK   | No       | -         | → DetectiveBoard.id |
| evidence_id     | integer   | FK   | Yes      | null      | → Evidence.id (if this item represents evidence) |
| note            | text      | -    | Yes      | -         | Note text (can be on evidence or standalone) |
| position_x      | integer   | -    | No       | 0         | X coordinate on the board |
| position_y      | integer   | -    | No       | 0         | Y coordinate on the board |
| created_at      | datetime  | -    | No       | now       | Creation timestamp |
| updated_at      | datetime  | -    | No       | now       | Last update timestamp |

#### Constraints:
- If `evidence_id` is NULL, then `note` must NOT be NULL (standalone note)
- If `evidence_id` is NOT NULL, `note` can be NULL or have content (note on evidence)

#### Indexes:
- `board_id`
- `evidence_id` (for finding which evidence is on boards)

#### Sample Data (Evidence with note):
```json
{
  "id": 1,
  "board_id": 5,
  "evidence_id": 10,
  "note": "This fingerprint matches the suspect",
  "position_x": 150,
  "position_y": 200,
  "created_at": "2025-02-21T10:30:00Z",
  "updated_at": "2025-02-21T10:30:00Z"
}
```
### Relationships:
 - Many-to-One to DetectiveBoard
 - Many-to-One to Evidence (optional)
 - One-to-Many to BoardConnection (as source or target)



---

### BoardConnection

| Field Name      | Type      | Key  | Nullable | Default   | Description |
|-----------------|-----------|------|----------|-----------|-------------|
| id              | integer   | PK   | No       | Auto      | Unique identifier |
| from_item_id    | integer   | FK   | No       | -         | → BoardItem.id (source item) |
| to_item_id      | integer   | FK   | No       | -         | → BoardItem.id (target item) |
| color           | string    | -    | No       | 'red'     | Connection color (red as per documentation) |
| created_at      | datetime  | -    | No       | now       | Creation timestamp |

**comment: can add note**

#### Constraints:
- `unique_together`: (`from_item_id`, `to_item_id`) - No duplicate connections
- `from_item_id` != `to_item_id` - Cannot connect to itself
- Both items must belong to the same board (application-level validation)

#### Indexes:
- `from_item_id`
- `to_item_id`
- (`from_item_id`, `to_item_id`)

#### Sample Data:

```json
{
  "id": 1,
  "from_item_id": 1,
  "to_item_id": 2,
  "color": "red",
  "created_at": "2025-02-21T10:35:00Z"
}
```
‍

## Suspect

| Field Name      | Type      | Key  | Nullable | Default       | Description |
|-----------------|-----------|------|----------|---------------|-------------|
| id              | integer   | PK   | No       | Auto          | Unique identifier |
| case_id         | integer   | FK   | No       | -             | → Case.id |
| user_id         | integer   | FK   | No       | -             | → User.id |
| status          | string    | -    | No       | 'identified'  | `identified` / `wanted` / `intense_wanted` / `arrested` / `released` / `convicted` / `acquitted` |
| wanted_score    | integer   | -    | No       | 0             | Calculated score for wanted list (max_days × max_crime_level) |
| arrest_date     | datetime  | -    | Yes      | null          | When the suspect was arrested |
| release_date    | datetime  | -    | Yes      | null          | When the suspect was released (bail/acquitted) |
| danger_level    | integer   | -    | No       | 1             | 1-4 (based on crime level, updated automatically) |
| notes           | text      | -    | Yes      | -             | Additional notes |
| created_at      | datetime  | -    | No       | now           | Creation timestamp |
| updated_at      | datetime  | -    | No       | now           | Last update timestamp |
| photo_url         | string    | -    | Yes      | -             | Suspect's photo |

#### Constraints:
- `unique_together`: (`case_id`, `user_id`) - A user can be a suspect in a case only once
- `wanted_score >= 0`
- `danger_level` between 1-4

#### Indexes:
- `status` (for filtering wanted suspects)
- `wanted_score` (for sorting wanted list)
- (`case_id`, `user_id`) (for unique constraint)

#### Sample Data:
```json
{
  "id": 1,
  "case_id": 201,
  "user_id": 5,
  "status": "wanted",
  "wanted_score": 120,
  "arrest_date": null,
  "release_date": null,
  "danger_level": 3,
  "notes": "Armed and dangerous, last seen in downtown",
  "created_at": "2025-02-21T10:30:00Z",
  "updated_at": "2025-02-21T10:30:00Z"
}
```

---

## Interrogation

| Field Name        | Type      | Key  | Nullable | Default   | Description |
|-------------------|-----------|------|----------|-----------|-------------|
| id                | integer   | PK   | No       | Auto      | Unique identifier |
| case_id           | integer   | FK   | No       | -         | → Case.id |
| suspect_id        | integer   | FK   | No       | -         | → Suspect.id |
| date              | datetime  | -    | No       | -         | Interrogation datetime |
| location          | string    | -    | Yes      | -         | Interrogation location |
| notes             | text      | -    | Yes      | -         | Interrogation notes |
| detective_score   | integer   | -    | No       | -         | 1-10 (Detective's suspicion score) |
| sergeant_score    | integer   | -    | No       | -         | 1-10 (Sergeant's suspicion score) |
| status            | string    | -    | Yes      | null      | ? pending - انجام شده - تایید شده - تایید شده ی اولیه (برای جرایم سطح بحرانی) |
| created_at        | datetime  | -    | No       | now       | Creation timestamp |
| updated_at        | datetime  | -    | No       | now       | Last update timestamp |

#### Constraints:
- `detective_score` between 1-10
- `sergeant_score` between 1-10

#### Relationships:
- **Many-to-One** to `Case`
- **Many-to-One** to `Suspect`

#### Sample Data:
```json
{
  "id": 1,
  "case_id": 201,
  "suspect_id": 1,
  "date": "2025-02-22T10:00:00Z",
  "location": "Police Station - Room 3",
  "notes": "Suspect was nervous, inconsistent answers",
  "detective_score": 8,
  "sergeant_score": 7,
 ++
  "created_at": "2025-02-22T11:30:00Z",
  "updated_at": "2025-02-22T11:30:00Z"
}
```
---


### Trial 

| Field Name | Type     | Key | Nullable | Default | Description        |
| ---------- | -------- | --- | -------- | ------- | ------------------ |
| id         | integer  | PK  | No       | Auto    | Unique identifier  |
| case_id    | integer  | FK  | No       | -       | → Case.id (Unique) |
| judge_id   | integer  | FK  | No       | -       | → User.id          |
| court_date | datetime | -   | No       | -       | Court date         |
| documents  | json     | -   | Yes      | {}      | Court documents    |
| created_at | datetime | -   | No       | now     | Creation timestamp |

#### Relationships:
- **One-to-One** to `Case`
- **Many-to-One** to `User` (judge)
- **One-to-Many** to `Defendant`

---

### Defendant 

| Field Name        | Type      | Key  | Nullable | Default   | Description |
|-------------------|-----------|------|----------|-----------|-------------|
| id                | integer   | PK   | No       | Auto      | Unique identifier |
| trial_id          | integer   | FK   | No       | -         | → Trial.id |
| suspect_id        | integer   | FK   | No       | -         | → Suspect.id |
| created_at        | datetime  | -    | No       | now       | Creation timestamp |

#### Relationships:
- **Many-to-One** to `Trial`
- **Many-to-One** to `Suspect`
- **One-to-One** to `Verdict`

---

### Verdict

| Field Name        | Type      | Key  | Nullable | Default   | Description |
|-------------------|-----------|------|----------|-----------|-------------|
| id                | integer   | PK   | No       | Auto      | Unique identifier |
| defendant_id      | integer   | FK   | No       | -         | → Defendant.id (Unique) |
| result            | string    | -    | No       | -         | `guilty` / `innocent` |
| sentence          | text      | -    | Yes      | -         | Sentence if guilty |
| crime_level       | integer   | -    | No       | -         | 1-4 |
| issued_at         | datetime  | -    | No       | now       | When verdict was issued |
| notes             | text      | -    | Yes      | -         | Judge's notes |

#### Relationships:
- **One-to-One** to `Defendant`

---

## Relationships Summary

```
Case (1) ——— (1) Trial
Trial (1) ——— (N) Defendant
Defendant (1) ——— (1) Verdict
Defendant (N) ——— (1) Suspect
```

---


### Report

| Field Name       | Type     | Key | Nullable | Default   | Description                                     |
| ---------------- | -------- | --- | -------- | --------- | ----------------------------------------------- |
| id               | integer  | PK  | No       | Auto      | Unique identifier                               |
| informant_id     | integer  | FK  | No       | -         | → User.id                                       |
| suspect_id       | integer  | FK  | Yes      | null      | → Suspect.id                                    |
| case_id          | integer  | FK  | Yes      | null      | → Case.id                                       |
| information      | text     | -   | No       | -         | Information provided                            |
| status           | string   | -   | No       | 'pending' | `pending` / `approved` / `rejected` / #complete |
| reviewed_by_id   | integer  | FK  | Yes      | null      | → User.id                                       |
| reviewed_at      | datetime | -   | Yes      | null      | -                                               |
| rejection_reason | text     | -   | Yes      | null      | -                                               |
| created_at       | datetime | -   | No       | now       | -                                               |
| updated_at       | datetime | -   | No       | now       | -                                               |

---

### Reward

| Field Name        | Type      | Key  | Nullable | Default   | Description |
|-------------------|-----------|------|----------|-----------|-------------|
| id                | integer   | PK   | No       | Auto      | Unique identifier |
| report_id         | integer   | FK   | No       | -         | → Report.id |
| amount            | integer   | -    | No       | -         | Calculated amount |
| reward_code       | string    | -    | No       | -         | Unique claim code |
| status            | string    | -    | No       | 'pending' | `pending` / `paid` |
| paid_at           | datetime  | -    | Yes      | null      | - |
| created_at        | datetime  | -    | No       | now       | - |
| updated_at        | datetime  | -    | No       | now       | - |


---

### Payment

| Field Name        | Type      | Key  | Nullable | Default   | Description |
|-------------------|-----------|------|----------|-----------|-------------|
| id                | integer   | PK   | No       | Auto      | Unique identifier |
| payment_type      | string    | -    | No       | -         | `bail` / `fine` / `reward` |
| related_object_id | integer   | -    | No       | -         | ID of related object (polymorphic) |
| related_object_type| string   | -    | No       | -         | Model name: `reward` / `bail` / `fine` |
| amount            | integer   | -    | No       | -         | Payment amount |
| status            | string    | -    | No       | 'pending' | `pending` / `paid` / `failed` |
| gateway           | string    | -    | Yes      | null      | Payment gateway: `zarinpal` / `idpay` / `bitpay` |
| authority         | string    | -    | Yes      | null      | Gateway authority code |
| paid_at           | datetime  | -    | Yes      | null      | Payment timestamp |
| callback_url      | string    | -    | No       | -         | Return URL after payment |
| created_at        | datetime  | -    | No       | now       | Creation timestamp |
| updated_at        | datetime  | -    | No       | now       | Last update timestamp |
