# Database Models Documentation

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
  "updated_at": "2025-02-18T10:30:00Z"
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
| complainant_ids      | json      | -    | No       | -         | Array of complainant User IDs |
| text                 | text      | -    | No       | -         | Complaint description |
| crime_level          | integer   | -    | No       | -         | Estimated crime level by complainant (1-4) |
| location             | string    | -    | No       | -         | Incident location from complainant |
| occurred_at          | datetime  | -    | No       | -         | Incident datetime from complainant |
| status               | string    | -    | No       | 'pending' | Current status |
| review_count         | integer   | -    | No       | 0         | Number of reviews (max 3) |
| assigned_cadet_id    | integer   | FK   | Yes      | null      | → User.id (cadet reviewing the complaint) |
| assigned_officer_id  | integer   | FK   | Yes      | null      | → User.id (officer reviewing the complaint) |
| rejection_reasons    | json      | -    | Yes      | null      | Array of rejection reasons |
| created_at           | datetime  | -    | No       | now       | Creation timestamp |
| updated_at           | datetime  | -    | No       | now       | Last update timestamp |
| case_id              | integer   | FK   | Yes      | null      | → ComplaintCase.id (when approved) |

#### Status Values:

| Status                    | Description                                   | Next Possible Status                    |
|---------------------------|-----------------------------------------------|-----------------------------------------|
| `pending`                 | Waiting for initial review                    | `under_cadet_review`                    |
| `under_cadet_review`      | Being reviewed by cadet                       | `returned_to_complainant`, `closed`, `under_officer_review` |
| `returned_to_complainant` | Sent back to complainant for corrections      | `under_cadet_review` (after correction) |
| `under_officer_review`    | Approved by cadet, waiting for officer review | `under_cadet_review`, `case_created`    |
| `case_created`            | Complaint case has been created               | `closed` (final state)                  |
| `closed`                  | Final state (rejected or case created)        | -                                       |

#### Relationships:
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
  "updated_at": "2025-02-18T15:45:00Z",
  "case_id": null
}
```

---

### Case (Abstract Base Class)

| Field Name      | Type      | Key  | Nullable | Default       | Description |
|-----------------|-----------|------|----------|---------------|-------------|
| id              | integer   | PK   | No       | Auto          | Unique identifier |
| title           | string    | -    | No       | -             | Case title |
| description     | text      | -    | Yes      | -             | Full description |
| crime_level     | integer   | -    | No       | 1             | 1:Minor, 2:Medium, 3:Major, 4:Critical |
| status          | string    | -    | No       | 'investigation' | investigation/resolved/closed |
| location        | string    | -    | No       | -             | Incident location |
| occurred_at     | datetime  | -    | No       | -             | Incident datetime |
| created_by_id   | integer   | FK   | No       | -             | → User.id (Case creator) |
| created_at      | datetime  | -    | No       | now           | Creation timestamp |
| updated_at      | datetime  | -    | No       | now           | Last update timestamp |
| resolved_at     | datetime  | -    | Yes      | null          | Resolution timestamp |

**Note:** This model is `abstract = True`. It doesn't create a table in the database.

---

### ComplaintCase (inherits from Case)

| Field Name            | Type      | Key  | Nullable | Default   | Description |
|-----------------------|-----------|------|----------|-----------|-------------|
| id                    | integer   | PK   | No       | Auto      | Same as Case.id |
| complainant_ids       | json      | -    | No       | -         | Array of complainant User IDs |
| complaint_text        | text      | -    | No       | -         | Original complaint text |
| complaint_id          | integer   | FK   | No       | -         | → Complaint.id (Link to original complaint) |
| assigned_cadet_id     | integer   | FK   | Yes      | null      | → User.id (Cadet who reviewed) |
| assigned_officer_id   | integer   | FK   | Yes      | null      | → User.id (Officer who approved) |

#### Relationships:
- **One-to-One** to `Complaint`: Each complaint case is linked to one initial complaint.
- **One-to-Many** to `Evidence`: Evidence linked to the case.
- **One-to-One** to `DetectiveBoard`: The case's detective board.
- **One-to-Many** to `Interrogation`: Interrogations conducted for the case.
- **One-to-One** to `Trial`: The case's trial.

#### Sample Data:
```json
{
  "id": 201,
  "title": "Theft at Grand Mall",
  "description": "Wallet stolen from visitor",
  "crime_level": 2,
  "status": "investigation",
  "location": "Grand Mall, 2nd floor",
  "occurred_at": "2025-02-18T14:30:00Z",
  "created_by_id": 8,
  "created_at": "2025-02-19T10:00:00Z",
  "updated_at": "2025-02-19T10:00:00Z",
  "resolved_at": null,
  "complainant_ids": [5, 18],
  "complaint_text": "My wallet was stolen at the mall...",
  "complaint_id": 101,
  "assigned_cadet_id": 12,
  "assigned_officer_id": 8
}
```

---

### CrimeSceneCase (inherits from Case)

| Field Name            | Type      | Key  | Nullable | Default   | Description |
|-----------------------|-----------|------|----------|-----------|-------------|
| id                    | integer   | PK   | No       | Auto      | Same as Case.id |
| reporting_officer_id  | integer   | FK   | No       | -         | → User.id (Officer who reported) |
| witnesses             | json      | -    | Yes      | []        | List of local witnesses: `[{"name": "...", "phone": "...", "national_id": "..."}]` |
| initial_evidence      | text      | -    | Yes      | -         | Initial evidence description |

#### Relationships:
- **Many-to-One** to `User` (reporting_officer)
- **One-to-Many** to `Evidence`
- **One-to-One** to `DetectiveBoard`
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
| evidence_type   | string    | -    | No       | -         | `testimony` / `biological` / `vehicle` / `identification` / `other` |
| recorded_by_id  | integer   | FK   | No       | -         | → User.id |
| recorded_at     | datetime  | -    | No       | now       | Recording timestamp |
| is_verified     | boolean   | -    | No       | false     | Verification status |
| verified_by_id  | integer   | FK   | Yes      | null      | → User.id |
| verified_at     | datetime  | -    | Yes      | null      | Verification timestamp |
| created_at      | datetime  | -    | No       | now       | Creation timestamp |
| updated_at      | datetime  | -    | No       | now       | Last update timestamp |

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

#### Relationships:
- **One-to-One** to `Evidence`
- **Many-to-One** to `User` (database_match)

---

### Vehicle (inherits from Evidence)

| Field Name      | Type      | Key  | Nullable | Default   | Description |
|-----------------|-----------|------|----------|-----------|-------------|
| id              | integer   | PK   | No       | Auto      | Same as Evidence.id |
| plate_number    | string    | -    | Yes      | -         | License plate |
| chassis_number  | string    | -    | Yes      | -         | Chassis/VIN number |
| model           | string    | -    | Yes      | -         | Vehicle model |
| color           | string    | -    | Yes      | -         | Vehicle color |
| images          | json      | -    | Yes      | []        | List of image URLs |

#### Constraints:
- Either `plate_number` or `chassis_number` must be provided.

---

### Identification (inherits from Evidence)

| Field Name      | Type      | Key  | Nullable | Default   | Description |
|-----------------|-----------|------|----------|-----------|-------------|
| id              | integer   | PK   | No       | Auto      | Same as Evidence.id |
| owner_id        | integer   | FK   | No       | -         | → User.id (Document owner) |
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
| detective_id    | integer   | FK   | Yes      | null      | → User.id |
| layout_data     | json      | -    | Yes      | {}        | Board layout: `{"items": [...], "connections": [...]}` |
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
| evidence_id     | integer   | FK   | Yes      | null      | → Evidence.id |
| note            | text      | -    | Yes      | -         | Text note |
| position_x      | integer   | -    | No       | 0         | X coordinate |
| position_y      | integer   | -    | No       | 0         | Y coordinate |
| connections     | json      | -    | Yes      | []        | List of connected BoardItem IDs |

#### Constraints:
- Either `evidence_id` or `note` must be provided.

---

### Interrogation

| Field Name        | Type      | Key  | Nullable | Default   | Description |
|-------------------|-----------|------|----------|-----------|-------------|
| id                | integer   | PK   | No       | Auto      | Unique identifier |
| case_id           | integer   | FK   | No       | -         | → Case.id |
| suspect_id        | integer   | FK   | No       | -         | → User.id (Suspect User) |
| interrogators     | json      | -    | No       | -         | `[sergeant_id, detective_id]` |
| date              | datetime  | -    | No       | -         | Interrogation datetime |
| notes             | text      | -    | Yes      | -         | Notes |
| detective_score   | integer   | -    | No       | -         | 1-10 |
| sergeant_score    | integer   | -    | No       | -         | 1-10 |
| final_verdict     | string    | -    | Yes      | null      | `innocent` / `guilty` |
| created_at        | datetime  | -    | No       | now       | Creation timestamp |
| updated_at        | datetime  | -    | No       | now       | Last update timestamp |

#### Relationships:
- **Many-to-One** to `Case`
- **Many-to-One** to `User` (suspect)

---

### Trial

| Field Name        | Type      | Key  | Nullable | Default   | Description |
|-------------------|-----------|------|----------|-----------|-------------|
| id                | integer   | PK   | No       | Auto      | Unique identifier |
| case_id           | integer   | FK   | No       | -         | → Case.id (Unique) |
| judge_id          | integer   | FK   | No       | -         | → User.id |
| defendant_id      | integer   | FK   | No       | -         | → User.id (Defendant User) |
| verdict           | string    | -    | Yes      | null      | `innocent` / `guilty` |
| sentence          | text      | -    | Yes      | -         | Sentence description |
| court_date        | datetime  | -    | No       | -         | Court date |
| documents         | json      | -    | Yes      | {}        | Related court documents |
| created_at        | datetime  | -    | No       | now       | Creation timestamp |
| updated_at        | datetime  | -    | No       | now       | Last update timestamp |

#### Relationships:
- **One-to-One** to `Case`
- **Many-to-One** to `User` (judge)
- **Many-to-One** to `User` (defendant)

---

### Reward

| Field Name        | Type      | Key  | Nullable | Default   | Description |
|-------------------|-----------|------|----------|-----------|-------------|
| id                | integer   | PK   | No       | Auto      | Unique identifier |
| informant_id      | integer   | FK   | No       | -         | → User.id |
| case_id           | integer   | FK   | Yes      | null      | → Case.id |
| suspect_id        | integer   | FK   | Yes      | null      | → User.id (Suspect User) |
| information       | text      | -    | No       | -         | Information provided |
| status            | string    | -    | No       | 'pending' | `pending` / `approved` / `rejected` / `paid` |
| verified_by_id    | integer   | FK   | Yes      | null      | → User.id |
| reward_code       | string    | -    | Yes      | null      | Unique claim code |
| amount            | integer   | -    | Yes      | null      | Calculated amount |
| paid_at           | datetime  | -    | Yes      | null      | Payment timestamp |
| created_at        | datetime  | -    | No       | now       | Creation timestamp |
| updated_at        | datetime  | -    | No       | now       | Last update timestamp |

#### Relationships:
- **Many-to-One** to `User` (informant, verified_by)
- **Many-to-One** to `Case`
- **Many-to-One** to `User` (suspect)
- **One-to-One** to `Payment`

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

---

## Summary of Relationships

```
User (1) ——— (N) Role

User (1) ——— (N) Complaint (as complainant)
User (1) ——— (N) Complaint (as assigned_cadet/officer)

User (1) ——— (N) ComplaintCase (as complainant/cadet/officer)
User (1) ——— (N) CrimeSceneCase (as reporting_officer)

User (1) ——— (N) Evidence (as recorded_by/verified_by)
User (1) ——— (N) Testimony (as witness)
User (1) ——— (N) Biological (as database_match)
User (1) ——— (N) Identification (as owner)

User (1) ——— (N) DetectiveBoard (as detective)
User (1) ——— (N) Interrogation (as suspect/interrogator)
User (1) ——— (N) Trial (as judge/defendant)
User (1) ——— (N) Reward (as informant/verified_by/suspect)

Complaint (1) ——— (1) ComplaintCase

Case (abstract) ——— (N) Evidence
Case (abstract) ——— (1) DetectiveBoard
Case (abstract) ——— (N) Interrogation
Case (abstract) ——— (1) Trial

Evidence (1) ——— (1) Testimony/Biological/Vehicle/Identification/Other

DetectiveBoard (1) ——— (N) BoardItem
BoardItem (1) ——— (1) Evidence (optional)

Reward (1) ——— (1) Payment
```